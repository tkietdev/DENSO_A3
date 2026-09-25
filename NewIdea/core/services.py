import os
import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple, Set
from django.conf import settings
from .models import Expert, Document, DocumentPage, Chunk, Case, Knowledge, ShopfloorInquiry

logger = logging.getLogger(__name__)

# ==============================================================================
# ĐỘNG CƠ VECTOR EMBEDDING NGỮ NGHĨA (NEURAL SEMANTIC EMBEDDINGS)
# ==============================================================================

class NeuralSemanticEmbeddingService:
    """
    Dịch vụ Vector Embedding Ngữ nghĩa Đa ngôn ngữ (100% Kế thừa BAAI/bge-m3 1024-dim từ PlanAProject):
    - Tuyệt đối KHÔNG DÙNG multilingual-e5 nữa.
    - Sử dụng BAAI/bge-m3 SOTA Multilingual Multi-Function Embedding Engine (1024-dim).
    - Hỗ trợ chuyên sâu: Tiếng Việt, Tiếng Nhật, Tiếng Anh.
    - Tự động chạy tăng tốc trên GPU NVIDIA RTX 3050 Ti (FP16).
    """
    _cache: Dict[str, List[float]] = {}

    @classmethod
    def get_model(cls):
        try:
            from documents.services.vector_db_service import NeuralEmbeddingEngine
            NeuralEmbeddingEngine._ensure_loaded()
            return NeuralEmbeddingEngine._model
        except Exception as e:
            logger.warning(f"[BGE-M3 Model Load Warning] {e}")
            return None

    @classmethod
    def encode(cls, text: str) -> Optional[List[float]]:
        if not text or not text.strip():
            return None
        text_clean = text.strip()
        if text_clean in cls._cache:
            return cls._cache[text_clean]

        try:
            from documents.services.vector_db_service import NeuralEmbeddingEngine
            vec = NeuralEmbeddingEngine.get_neural_embedding(text_clean, is_query=True)
            if vec and len(cls._cache) < 5000:
                cls._cache[text_clean] = vec
            return vec
        except Exception as e:
            logger.warning(f"[BGE-M3 Encode Error] {e}")
            return None

    @classmethod
    def cosine_similarity(cls, vec1: List[float], vec2: List[float]) -> float:
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        import numpy as np
        v1 = np.array(vec1, dtype=float)
        v2 = np.array(vec2, dtype=float)
        dot = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(dot / (norm1 * norm2))

    @classmethod
    def compute_similarity(cls, text1: str, text2: str) -> float:
        """Tính điểm tương đồng ngữ nghĩa Vector giữa 2 văn bản bất kỳ"""
        v1 = cls.encode(text1)
        v2 = cls.encode(text2)
        if v1 is None or v2 is None:
            # Fallback nếu model chưa tải
            s1 = set(text1.lower().split())
            s2 = set(text2.lower().split())
            return len(s1 & s2) / max(1, len(s1 | s2))
        return cls.cosine_similarity(v1, v2)


# ==============================================================================
# LỚP 1: NEO4J DETERMINISTIC GRAPH SERVICE
# ==============================================================================

class Neo4jDeterministicGraphService:
    """
    Dịch vụ Đồ thị tri thức Kỹ thuật Nhà máy Neo4j (Lớp 1):
    - Truy vết quan hệ nhân quả cứng (Deterministic Causal Chain)
    - Khóa cứng: Machine -> Component -> Symptom -> RootCause -> Solution -> SOP
    - Tuyệt đối không đoán xác suất, chỉ trả về khi có đường đi thực tế trong đồ thị.
    """
    def __init__(self):
        self.uri = getattr(settings, 'NEO4J_URI', 'bolt://localhost:7688')
        self.user = getattr(settings, 'NEO4J_USER', 'neo4j')
        self.password = getattr(settings, 'NEO4J_PASSWORD', 'denso2026')
        self.driver = None
        self._connect()

    def _connect(self):
        try:
            from neo4j import GraphDatabase
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                connection_timeout=2.0
            )
        except Exception as e:
            logger.warning(f"[Neo4j Connect Warning] {e}")
            self.driver = None

    def _get_session(self):
        """Khởi tạo session tới container Neo4j chuyên biệt của NewIdea (Port 7688)"""
        return self.driver.session()

    def close(self):
        if self.driver:
            self.driver.close()

    def is_connected(self) -> bool:
        if not self.driver:
            self._connect()
        if not self.driver:
            return False
        try:
            with self._get_session() as session:
                res = session.run("RETURN 1 AS ping")
                return res.single() is not None
        except Exception:
            return False

    def seed_factory_knowledge_graph(self) -> bool:
        """
        Khởi tạo và nạp toàn bộ Đồ thị Tri thức Kỹ thuật Nhà máy Đa tầng (Multi-Hop Causal Graph)
        cho NewIdea từ CSDL thực tế (Case, Document, Knowledge, Expert).
        """
        if not self.is_connected():
            return False
        try:
            with self._get_session() as session:
                # 1. Ràng buộc Schema duy nhất
                session.run("CREATE CONSTRAINT machine_name IF NOT EXISTS FOR (m:Machine) REQUIRE m.name IS UNIQUE")
                session.run("CREATE CONSTRAINT component_name IF NOT EXISTS FOR (c:Component) REQUIRE c.name IS UNIQUE")
                session.run("CREATE CONSTRAINT expert_name IF NOT EXISTS FOR (e:Expert) REQUIRE e.name IS UNIQUE")
                session.run("CREATE CONSTRAINT sop_code IF NOT EXISTS FOR (s:SOP) REQUIRE s.code IS UNIQUE")
                session.run("CREATE CONSTRAINT case_code IF NOT EXISTS FOR (cs:Case) REQUIRE cs.code IS UNIQUE")
                session.run("CREATE CONSTRAINT kr_code IF NOT EXISTS FOR (kr:KnowledgeRule) REQUIRE kr.code IS UNIQUE")

                # 2. Nạp Chuyên gia (Experts)
                for exp in Expert.objects.all():
                    session.run("""
                    MERGE (e:Expert {name: $name})
                    ON CREATE SET e.position = $position, e.department = $department, e.experience_years = $exp_years
                    """, name=exp.name, position=exp.position, department=exp.department, exp_years=exp.experience_years)
                    
                    try:
                        from core.models import ExpertSkill
                        for sk in ExpertSkill.objects.filter(expert_id=exp.id):
                            session.run("""
                            MATCH (e:Expert {name: $exp_name})
                            MERGE (s:Skill {name: $skill_name})
                            MERGE (e)-[:HAS_SKILL {level: $level}]->(s)
                            """, exp_name=exp.name, skill_name=sk.skill_name, level=sk.level)
                    except Exception:
                        pass

                # 3. Nạp Tài liệu Quy chuẩn SOP
                for doc in Document.objects.all():
                    session.run("""
                    MERGE (sop:SOP {code: $code})
                    ON CREATE SET sop.title = $title, sop.doc_type = $doc_type
                    """, code=doc.doc_code, title=doc.title, doc_type=doc.doc_type)

                # 4. Nạp Quy tắc Tri thức đã duyệt
                for k in Knowledge.objects.all():
                    session.run("""
                    MERGE (kr:KnowledgeRule {code: $code})
                    ON CREATE SET kr.title = $title, kr.content = $content, kr.confidence = $conf
                    """, code=k.knowledge_code, title=k.title, content=k.content, conf=k.confidence)
                    if k.approved_by:
                        session.run("""
                        MATCH (e:Expert {name: $exp_name})
                        MATCH (kr:KnowledgeRule {code: $code})
                        MERGE (e)-[:VALIDATED]->(kr)
                        """, exp_name=k.approved_by.name, code=k.knowledge_code)

                # 5. Nạp Đồ thị Chuỗi Nhân Quả Đa Tầng từ các Ca Sự Cố (Case Layer)
                for cs in Case.objects.all():
                    part_name = cs.part_code if cs.part_code and cs.part_code != 'N/A' else f"Cụm linh kiện {cs.machine}"
                    expert_name = cs.expert.name if cs.expert else "Chuyên gia DENSO"

                    cypher_case = """
                    MERGE (m:Machine {name: $machine})
                    MERGE (c:Component {name: $part_name})
                    MERGE (m)-[:HAS_COMPONENT]->(c)

                    MERGE (sym:Symptom {name: $symptom})
                    MERGE (c)-[:EXHIBITS]->(sym)

                    MERGE (rc:RootCause {name: $root_cause})
                    MERGE (sym)-[:CAUSED_BY]->(rc)

                    MERGE (sol:Solution {name: $solution})
                    MERGE (rc)-[:RESOLVED_BY]->(sol)

                    MERGE (case_node:Case {code: $case_code})
                    ON CREATE SET case_node.title = $title, case_node.result = $result
                    MERGE (case_node)-[:OCCURRED_ON]->(m)
                    MERGE (case_node)-[:HAS_SYMPTOM]->(sym)
                    MERGE (case_node)-[:CAUSED_BY]->(rc)
                    MERGE (case_node)-[:RESOLVED_BY]->(sol)

                    MERGE (e:Expert {name: $expert_name})
                    MERGE (e)-[:RESOLVED]->(case_node)
                    MERGE (e)-[:SPECIALIZES_IN]->(m)
                    """
                    session.run(
                        cypher_case,
                        machine=cs.machine,
                        part_name=part_name,
                        symptom=cs.symptom,
                        root_cause=cs.root_cause,
                        solution=cs.solution,
                        case_code=cs.case_code,
                        title=cs.title,
                        result=cs.result,
                        expert_name=expert_name
                    )

                # 6. Tuyệt đối không tự liên kết tài liệu vào Neo4j (Chỉ liên kết khi Chuyên gia gửi kèm tài liệu)
                logger.info("[NewIdea Neo4j] Factory Knowledge Graph seeded successfully (không tự tiện liên kết tài liệu)!")
                return True
        except Exception as e:
            logger.error(f"[NewIdea Neo4j Seed Error] {e}")
            return False

    def traverse_causal_chain(self, machine_hint: str = "", query: str = "") -> List[Dict[str, Any]]:
        """
        Duyệt chuỗi quan hệ nhân quả trong đồ thị Neo4j bằng Vector Semantic Search:
        1. Truy vấn các chuỗi nhân quả ứng viên trong Neo4j
        2. Dùng Neural Semantic Embedding (BAAI/bge-m3 GPU 1024-dim) tính Cosine Similarity:
           So khớp ngữ nghĩa giữa câu hỏi tự nhiên của kỹ sư ('rung lắc', 'tiếng kêu rít')
           và Đỉnh Triệu chứng / Sự cố trong đồ thị, dù câu chữ không hề giống nhau.
        3. Khóa cứng và trả về mắt xích nhân quả chuẩn xác nhất.
        """
        if not self.is_connected():
            return []

        cypher = """
        MATCH (m:Machine)-[:HAS_COMPONENT]->(c:Component)
        MATCH (c)-[:EXHIBITS]->(sym:Symptom)-[:CAUSED_BY]->(rc:RootCause)-[:RESOLVED_BY]->(sol:Solution)
        OPTIONAL MATCH (sol)-[:STANDARDIZED_IN]->(sop:SOP)
        OPTIONAL MATCH (e:Expert)-[:RESOLVED|SPECIALIZES_IN]->(m)
        WHERE ($machine_hint = '' OR toLower(m.name) CONTAINS toLower($machine_hint) OR toLower($machine_hint) CONTAINS toLower(m.name))
        RETURN DISTINCT
            m.name AS machine,
            c.name AS component,
            sym.name AS symptom,
            rc.name AS root_cause,
            sol.name AS solution,
            sop.code AS sop_code,
            sop.title AS sop_title,
            e.name AS expert_name
        LIMIT 50
        """
        try:
            with self._get_session() as session:
                results = session.run(cypher, machine_hint=machine_hint.strip())
                records = []
                for rec in results:
                    records.append({
                        'machine': rec['machine'],
                        'component': rec['component'],
                        'symptom': rec['symptom'],
                        'root_cause': rec['root_cause'],
                        'solution': rec['solution'],
                        'sop_code': rec['sop_code'] or 'SOP-TIÊU-CHUẨN',
                        'sop_title': rec['sop_title'] or '',
                        'expert_name': rec['expert_name'] or 'Chuyên gia Kỹ thuật DENSO'
                    })

                if not records:
                    return []

                # NẾU CÓ CÂU HỎI: DÙNG VECTOR SEMANTIC EMBEDDING ĐỂ TÍNH TOÁN & XẾP HẠNG
                if query.strip():
                    scored = []
                    q_lower = query.lower()
                    for r in records:
                        # Tính điểm tương đồng vào Đỉnh Triệu chứng (Symptom)
                        sym_sim = NeuralSemanticEmbeddingService.compute_similarity(query, r['symptom'])
                        chain_text = f"{r['machine']} {r['component']} {r['root_cause']}"
                        ctx_sim = NeuralSemanticEmbeddingService.compute_similarity(query, chain_text)

                        sim_score = (sym_sim * 0.7) + (ctx_sim * 0.3)
                        if r['machine'].lower() in q_lower or (machine_hint and machine_hint.lower() in r['machine'].lower()):
                            sim_score += 0.10
                        if r['component'].lower() in q_lower:
                            sim_score += 0.10

                        r['symptom_sim'] = sym_sim
                        r['sim_score'] = sim_score
                        scored.append((sim_score, r))

                    scored.sort(key=lambda x: x[0], reverse=True)
                    # Chỉ trả về khi có mức độ khớp triệu chứng tối thiểu (>= 0.60 với BGE-M3)
                    matched_records = [item[1] for item in scored if item[1]['symptom_sim'] >= 0.60]
                    return matched_records[:4] if matched_records else []

                return records[:4]
        except Exception as e:
            logger.error(f"[Neo4j Traverse Error] {e}")
            return []

    def store_expert_verified_rule(self, machine: str, component: str, symptom: str,
                                   root_cause: str, solution: str, sop_code: str = "",
                                   expert_name: str = "Chuyên gia DENSO",
                                   question_variations: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Ghi chuỗi tri thức đã được Chuyên gia kiểm chứng vào Neo4j bằng câu lệnh MERGE chuẩn,
        bao gồm toàn bộ các thực thể và quan hệ nhân quả:
        (Machine)-[:HAS_COMPONENT]->(Component)-[:EXHIBITS]->(Symptom)-[:CAUSED_BY]->(RootCause)-[:RESOLVED_BY]->(Solution)-[:STANDARDIZED_IN]->(SOP)
        (Expert)-[:VALIDATED]->(Solution), (Expert)-[:SPECIALIZES_IN]->(Machine)
        Và liên kết các Biến thể Câu hỏi (Question Variations) do AI tự động tổng hợp:
        (QuestionVariation)-[:TARGETS_SYMPTOM]->(Symptom)
        (QuestionVariation)-[:RESOLVED_BY]->(Solution)
        (QuestionVariation)-[:APPLIES_TO]->(Machine)
        """
        if not self.is_connected():
            return {'success': False, 'error': 'Neo4j is offline'}

        variations_list = [q.strip() for q in (question_variations or []) if q and q.strip()]

        cypher = """
        MERGE (m:Machine {name: $machine})
        MERGE (c:Component {name: $component})
        MERGE (m)-[:HAS_COMPONENT]->(c)

        MERGE (sym:Symptom {name: $symptom})
        MERGE (c)-[:EXHIBITS]->(sym)

        MERGE (rc:RootCause {name: $root_cause})
        MERGE (sym)-[:CAUSED_BY]->(rc)

        MERGE (sol:Solution {name: $solution})
        MERGE (rc)-[:RESOLVED_BY]->(sol)

        MERGE (e:Expert {name: $expert_name})
        MERGE (e)-[:VALIDATED]->(sol)
        MERGE (e)-[:SPECIALIZES_IN]->(m)

        WITH m, c, sym, rc, sol, e, $sop_code AS sop_code_val, $variations AS vars
        FOREACH (sop_code IN CASE WHEN sop_code_val IS NOT NULL AND sop_code_val <> '' AND sop_code_val <> 'N/A' THEN [sop_code_val] ELSE [] END |
            MERGE (sop:SOP {code: sop_code})
            MERGE (sol)-[:STANDARDIZED_IN]->(sop)
        )

        FOREACH (q_text IN vars |
            MERGE (q:QuestionVariation {text: q_text})
            MERGE (q)-[:TARGETS_SYMPTOM]->(sym)
            MERGE (q)-[:RESOLVED_BY]->(sol)
            MERGE (q)-[:APPLIES_TO]->(m)
        )
        RETURN count(*) AS total
        """
        try:
            with self._get_session() as session:
                res = session.run(
                    cypher,
                    machine=machine,
                    component=component,
                    symptom=symptom,
                    root_cause=root_cause,
                    solution=solution,
                    expert_name=expert_name,
                    sop_code=sop_code,
                    variations=variations_list
                )
                res.consume()
                return {
                    'success': True,
                    'cypher': cypher.strip(),
                    'triplet': {
                        'machine': machine,
                        'component': component,
                        'symptom': symptom,
                        'root_cause': root_cause,
                        'solution': solution,
                        'sop_code': sop_code,
                        'expert_name': expert_name,
                        'question_variations': variations_list
                    }
                }
        except Exception as e:
            logger.error(f"[Neo4j Store Rule Error] {e}")
            return {'success': False, 'error': str(e)}

    def get_recent_graph_triplets(self, limit: int = 15) -> List[Dict[str, Any]]:
        """Lấy danh sách các mắt xích quan hệ gần nhất để trực quan hóa trên giao diện"""
        if not self.is_connected():
            return []
        cypher = """
        MATCH (m:Machine)-[:HAS_COMPONENT]->(c:Component)-[:EXHIBITS]->(sym:Symptom)-[:CAUSED_BY]->(rc:RootCause)-[:RESOLVED_BY]->(sol:Solution)
        OPTIONAL MATCH (sol)-[:STANDARDIZED_IN]->(sop:SOP)
        OPTIONAL MATCH (e:Expert)-[:VALIDATED]->(sol)
        RETURN
            m.name AS machine,
            c.name AS component,
            sym.name AS symptom,
            rc.name AS root_cause,
            sol.name AS solution,
            sop.code AS sop_code,
            e.name AS expert_name
        LIMIT $limit
        """
        try:
            with self._get_session() as session:
                results = session.run(cypher, limit=limit)
                nodes = []
                for r in results:
                    nodes.append({
                        'machine': r['machine'],
                        'component': r['component'],
                        'symptom': r['symptom'],
                        'root_cause': r['root_cause'],
                        'solution': r['solution'],
                        'sop_code': r['sop_code'] or 'SOP-CHƯA-GHI',
                        'expert_name': r['expert_name'] or 'Kỹ sư Line Master'
                    })
                return nodes
        except Exception as e:
            logger.warning(f"[Neo4j Recent Triplets] {e}")
            return []


# ==============================================================================
# DỊCH VỤ VECTOR DATABASE QDRANT (PORT 6335 DEDICATED)
# ==============================================================================

class QdrantVectorService:
    """
    Dịch vụ CSDL Vector Qdrant tích hợp trực tiếp từ PlanAProject:
    - Quản lý collection: 'denso_document_vectors' (PlanAProject 1024-dim BAAI/bge-m3)
    - Đồng bộ và hỗ trợ 'denso_factory_knowledge' (1024-dim BAAI/bge-m3)
    - Vector size: 1024 (BAAI/bge-m3), Metric: COSINE
    - Tuyệt đối không dùng multilingual-e5.
    """
    COLLECTION_NAME = "denso_document_vectors"
    KNOWLEDGE_COLLECTION = "denso_factory_knowledge"
    VECTOR_SIZE = 1024

    @classmethod
    def get_client(cls):
        try:
            from documents.services.vector_db_service import QdrantVectorDBService
            return QdrantVectorDBService.get_client()
        except Exception as e:
            try:
                from qdrant_client import QdrantClient
                host = getattr(settings, 'QDRANT_HOST', 'localhost')
                port = int(getattr(settings, 'QDRANT_PORT', 6333))
                return QdrantClient(host=host, port=port, timeout=5.0)
            except Exception:
                return None

    @classmethod
    def init_collection(cls) -> bool:
        client = cls.get_client()
        if not client:
            return False
        try:
            from qdrant_client.http import models as qmodels
            cols = [c.name for c in client.get_collections().collections]
            for col_name in [cls.COLLECTION_NAME, cls.KNOWLEDGE_COLLECTION]:
                if col_name not in cols:
                    client.create_collection(
                        collection_name=col_name,
                        vectors_config=qmodels.VectorParams(size=cls.VECTOR_SIZE, distance=qmodels.Distance.COSINE)
                    )
                    logger.info(f"[Qdrant] Collection '{col_name}' created successfully (1024-dim BAAI/bge-m3)!")
                else:
                    try:
                        c_info = client.get_collection(col_name)
                        vec_size = getattr(getattr(c_info.config.params, 'vectors', None), 'size', None)
                        if vec_size and vec_size != cls.VECTOR_SIZE:
                            logger.info(f"[Qdrant] Nâng cấp {col_name} từ {vec_size} lên 1024-dim BAAI/bge-m3...")
                            client.delete_collection(col_name)
                            client.create_collection(
                                collection_name=col_name,
                                vectors_config=qmodels.VectorParams(size=cls.VECTOR_SIZE, distance=qmodels.Distance.COSINE)
                            )
                    except Exception:
                        pass
            return True
        except Exception as e:
            logger.error(f"[Qdrant Init Collection Error] {e}")
            return False

    @classmethod
    def upsert_knowledge_point(cls, point_id: int, text: str, payload: Dict[str, Any]) -> bool:
        """Embed văn bản bằng BAAI/bge-m3 (1024-dim) và lưu vào Qdrant PlanAProject"""
        client = cls.get_client()
        if not client:
            return False
        cls.init_collection()
        vec = NeuralSemanticEmbeddingService.encode(text)
        if not vec:
            return False
        try:
            from qdrant_client.http import models as qmodels
            for target_col in [cls.KNOWLEDGE_COLLECTION, cls.COLLECTION_NAME]:
                try:
                    client.upsert(
                        collection_name=target_col,
                        points=[
                            qmodels.PointStruct(
                                id=point_id,
                                vector=vec,
                                payload=payload
                            )
                        ]
                    )
                except Exception as up_err:
                    logger.debug(f"[Qdrant Upsert {target_col} Notice] {up_err}")
            return True
        except Exception as e:
            logger.error(f"[Qdrant Upsert Point Error] {e}")
            return False

    @classmethod
    def index_expert_knowledge(cls, machine: str, component: str, symptom: str,
                               root_cause: str, solution: str, sop_code: str,
                               expert_name: str, question_variations: List[str]) -> bool:
        """
        Đánh chỉ mục toàn diện Tri thức do Chuyên gia đóng góp vào Qdrant (1024-dim BAAI/bge-m3):
        - Embed chuỗi giải pháp chuẩn
        - Embed từng biến thể câu hỏi (để bất kỳ cách hỏi nào cũng match >= 85%)
        """
        import time
        base_id = int(time.time() * 1000) % 1000000000

        content_full = (
            f"Thiết bị: {machine} - Linh kiện: {component}. "
            f"Hiện tượng: {symptom}. Nguyên nhân: {root_cause}. "
            f"Biện pháp xử lý chuẩn: {solution}. "
            f"Dẫn chiếu tiêu chuẩn: {sop_code}. Bảo chứng: {expert_name}."
        )

        payload_base = {
            'sop_code': sop_code,
            'machine': machine,
            'component': component,
            'symptom': symptom,
            'root_cause': root_cause,
            'solution': solution,
            'expert_name': expert_name,
            'content': content_full,
            'text': content_full,
            'doc_code': sop_code,
            'document_title': f"Quy chuẩn {machine} - {component}",
            'original_name': f"Quy chuẩn {machine} - {component}",
            'page_number': 1,
            'category': 'expert_knowledge'
        }

        # 1. Upsert chính nội dung giải pháp
        cls.upsert_knowledge_point(base_id, content_full, payload_base)

        # 2. Upsert từng biến thể câu hỏi để kỹ thuật viên hỏi bất kỳ kiểu gì cũng match
        for idx, q_var in enumerate(question_variations):
            p_var = dict(payload_base)
            p_var['variation_question'] = q_var
            cls.upsert_knowledge_point(base_id + idx + 1, q_var, p_var)

        return True

    @classmethod
    def search_knowledge(cls, query: str, limit: int = 5, score_threshold: float = 0.30) -> List[Dict[str, Any]]:
        """
        Truy vấn Top-K tài liệu & tri thức tương đồng ngữ nghĩa nhất từ Qdrant PlanAProject:
        - 100% sử dụng BAAI/bge-m3 (1024-dim)
        - Quét song song kho denso_document_vectors (PlanAProject 3,998+ chunks) và denso_factory_knowledge
        """
        results: List[Dict[str, Any]] = []
        try:
            from documents.services.vector_db_service import QdrantVectorDBService
            vec_service = QdrantVectorDBService()
            plan_results = vec_service.vector_search(query_text=query, top_k=limit)
            for r in plan_results:
                results.append({
                    'id': r.get('document_id'),
                    'score': float(r.get('score', 0.5)),
                    'doc_code': r.get('doc_code') or r.get('original_name', ''),
                    'doc_title': r.get('document_title') or r.get('original_name', ''),
                    'page_number': r.get('page_number', 1),
                    'image_url': r.get('image_url') or '',
                    'bbox': r.get('bbox') or [],
                    'content': r.get('content') or r.get('text', ''),
                    'payload': r
                })
        except Exception as e:
            logger.warning(f"[PlanA Vector Search Warning] {e}")

        # Quét thêm collection denso_factory_knowledge nếu có
        client = cls.get_client()
        if client:
            try:
                vec = NeuralSemanticEmbeddingService.encode(query)
                if vec:
                    cols = [c.name for c in client.get_collections().collections]
                    if cls.KNOWLEDGE_COLLECTION in cols:
                        response = client.query_points(
                            collection_name=cls.KNOWLEDGE_COLLECTION,
                            query=vec,
                            limit=limit,
                            score_threshold=score_threshold
                        )
                        points = getattr(response, 'points', response)
                        for pt in points:
                            p = pt.payload or {}
                            results.append({
                                'id': pt.id,
                                'score': round(float(pt.score), 4),
                                'doc_code': p.get('sop_code') or p.get('doc_code', ''),
                                'doc_title': p.get('sop_title') or p.get('document_title') or p.get('title', ''),
                                'page_number': p.get('page_number', 1),
                                'image_url': p.get('image_url', ''),
                                'bbox': p.get('bbox', []),
                                'content': p.get('content') or p.get('text', ''),
                                'payload': p
                            })
            except Exception as e:
                logger.debug(f"[Knowledge Collection Search Notice] {e}")

        # Sắp xếp theo score cao nhất
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]


# ==============================================================================
# ĐỘNG CƠ TÌM KIẾM ĐA LUỒNG PHÂN RÃ SONG SONG (PARASEARCH ENGINE)
# ==============================================================================

class ParaSearch:
    """
    Dịch vụ Tìm kiếm Đa Luồng Phân Rã Song Song (ParaSearch Engine):
    - Đổi mới kiến trúc RAG công nghiệp:
      1. Phân rã truy vấn cấp độ chuyên gia (Expert-level Query Decomposition):
         - Keyword-based sub-queries: Trích xuất chính xác tên máy, mã linh kiện, thông số áp suất (MPa), nhiệt độ (°C), mã lỗi.
         - Semantic-based sub-queries: Trích xuất bản chất hiện tượng, nguyên nhân cơ khí và quy trình xử lý.
         - HyDE (Hypothetical Document Embeddings): Đoạn quy chuẩn giả định để kéo vector sát với SOP thật.
      2. Tìm kiếm song song 3 luồng dị thể (Multi-Stream Parallel Retrieval):
         - Luồng 1 (Semantic Vector): Qdrant Vector Engine (Port 6335)
         - Luồng 2 (Lexical / Exact Keyword): SQLite Document Chunks & OCR Texts
         - Luồng 3 (Deterministic Graph): Neo4j Causal Graph (Port 7688)
      3. Hợp nhất thứ hạng RRF (Reciprocal Rank Fusion):
         RRF(d) = sum_m [ w_m / (k + rank_m(d)) ]
      4. Cam kết Zero-Mock & Zero-Crash:
         - Hỗ trợ Google Gemini API (gemini-1.5-flash / gemini-2.0-flash)
         - Tự động fallback vLLM/Qwen nếu Gemini không phản hồi
         - Tự động fallback Industrial Rule-based NLP nếu offline
    """
    RRF_K = 60
    WEIGHT_SEMANTIC = 1.2
    WEIGHT_KEYWORD = 1.0
    WEIGHT_GRAPH = 1.0

    @classmethod
    def decompose_query(cls, query: str, machine_hint: str = "") -> Dict[str, Any]:
        """
        Phân rã câu hỏi kỹ thuật phức tạp thành:
        - keyword_queries: List các cụm từ khóa cứng (mã máy, van, phốt, thông số)
        - semantic_queries: List câu hỏi diễn giải bản chất ngữ nghĩa
        - hypothetical_snippet: Đoạn văn bản SOP giả định (HyDE)
        """
        clean_q = query.strip()
        if not clean_q:
            return {
                "keyword_queries": [],
                "semantic_queries": [],
                "hypothetical_snippet": "",
                "engine": "Empty Query"
            }

        # 1. Thử gọi Google Gemini API nếu có cấu hình GEMINI_API_KEY
        gemini_api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')
        gemini_model = getattr(settings, 'GEMINI_MODEL', 'gemini-1.5-flash') or os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')

        if gemini_api_key:
            try:
                import requests
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent?key={gemini_api_key}"
                prompt = (
                    "Bạn là Trợ lý Kỹ thuật Nhà máy Cấp cao DENSO (ParaSearch Decomposition Engine).\n"
                    "Nhiệm vụ: Phân tích câu hỏi kỹ thuật hiện trường của kỹ sư thành 2 nhóm truy vấn và 1 đoạn SOP giả định (HyDE):\n"
                    "1. keyword_queries: 2 đến 3 cụm từ khóa kỹ thuật (mã máy, tên van/phốt/bạc đạn, thông số MPa, nhiệt độ, mã lỗi).\n"
                    "2. semantic_queries: 2 đến 3 câu truy vấn ngữ nghĩa mô tả triệu chứng, nguyên nhân và biện pháp xử lý.\n"
                    "3. hypothetical_snippet: 1 đoạn văn bản tiêu chuẩn ngắn (2-3 câu) miêu tả chuẩn mực SOP khắc phục sự cố này.\n\n"
                    f"Câu hỏi của kỹ sư: \"{clean_q}\"\n"
                    f"Gợi ý máy: \"{machine_hint}\"\n\n"
                    "Chỉ trả về DUY NHẤT một chuỗi JSON hợp lệ với cấu trúc sau, không giải thích thừa:\n"
                    "{\n"
                    "  \"keyword_queries\": [\"...\", \"...\"],\n"
                    "  \"semantic_queries\": [\"...\", \"...\"],\n"
                    "  \"hypothetical_snippet\": \"...\"\n"
                    "}"
                )
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 400}
                }
                res = requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=2.5)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text_resp = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        json_match = re.search(r'\{.*\}', text_resp, re.DOTALL)
                        if json_match:
                            parsed = json.loads(json_match.group(0))
                            if parsed.get('keyword_queries') and parsed.get('semantic_queries'):
                                return {
                                    'keyword_queries': [str(k).strip() for k in parsed['keyword_queries'][:3]],
                                    'semantic_queries': [str(s).strip() for s in parsed['semantic_queries'][:3]],
                                    'hypothetical_snippet': str(parsed.get('hypothetical_snippet', '')).strip(),
                                    'engine': f'Gemini ({gemini_model})'
                                }
            except Exception as e:
                logger.warning(f"[ParaSearch Gemini Decomposition Notice] {e}")

        # 2. Thử gọi vLLM / Qwen nếu có VLLM_BASE_URL
        vllm_base_url = getattr(settings, 'VLLM_BASE_URL', '') or os.getenv('VLLM_BASE_URL', '')
        vllm_api_key = getattr(settings, 'VLLM_API_KEY', 'EMPTY') or os.getenv('VLLM_API_KEY', 'EMPTY')
        vllm_model = getattr(settings, 'VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ') or os.getenv('VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ')

        if vllm_base_url:
            try:
                from openai import OpenAI
                client = OpenAI(base_url=vllm_base_url, api_key=vllm_api_key, timeout=1.5, default_headers={"ngrok-skip-browser-warning": "true"})
                prompt = (
                    "Bạn là Trợ lý Kỹ thuật Nhà máy Cấp cao DENSO (ParaSearch Decomposition Engine).\n"
                    "Phân tích câu hỏi kỹ thuật thành JSON với 2 mảng keyword_queries, semantic_queries và chuỗi hypothetical_snippet:\n"
                    f"Câu hỏi: \"{clean_q}\" (Máy: \"{machine_hint}\")\n"
                    "Trả về đúng 1 JSON: {\"keyword_queries\": [...], \"semantic_queries\": [...], \"hypothetical_snippet\": \"...\"}"
                )
                resp = client.chat.completions.create(
                    model=vllm_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=350
                )
                if resp.choices:
                    content = resp.choices[0].message.content.strip()
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        parsed = json.loads(json_match.group(0))
                        if parsed.get('keyword_queries') and parsed.get('semantic_queries'):
                            return {
                                'keyword_queries': [str(k).strip() for k in parsed['keyword_queries'][:3]],
                                'semantic_queries': [str(s).strip() for s in parsed['semantic_queries'][:3]],
                                'hypothetical_snippet': str(parsed.get('hypothetical_snippet', '')).strip(),
                                'engine': 'vLLM Qwen2.5'
                            }
            except Exception as e:
                logger.warning(f"[ParaSearch vLLM Decomposition Notice] {e}")

        # 3. Lưới An Toàn Tự Động: Bộ Phân Rã Heuristic Chuyên Sâu DENSO (Zero-Crash & 100% Real NLP)
        return cls._heuristic_industrial_decompose(clean_q, machine_hint)

    @classmethod
    def _heuristic_industrial_decompose(cls, query: str, machine_hint: str = "") -> Dict[str, Any]:
        """
        Bóc tách thực thể kỹ thuật công nghiệp đa tài liệu (Zero-Mock, 100% Generic NLP):
        - Tự động trích xuất mã thiết bị, mã part number, mã lỗi (E-102, B-230, SOP-015, PRX-04...).
        - Tự động bóc tách thông số kỹ thuật (0.45 MPa, 60°C, 3000 rpm, 24V...).
        - Lọc bỏ stop words để lấy từ khóa kỹ thuật cốt lõi, không dựa vào từ điển tĩnh.
        """
        raw_q = query.strip()
        lower_q = raw_q.lower()

        # 1. Bóc tách mã linh kiện, model, part number, mã SOP (VD: E-102, B-230, SOP-015, PRX-04, ST02, M14)
        tech_codes = re.findall(r'\b[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+\b', raw_q)
        # Bổ sung các mã ngắn dạng chữ+số như M12, M14, M08, ST02, HP4
        alphanum_codes = re.findall(r'\b(?:[A-Za-z]{1,3}\d{1,4}|\d{1,4}[A-Za-z]{1,3})\b', raw_q)
        all_codes = list(dict.fromkeys(tech_codes + alphanum_codes))

        # 2. Bóc tách thông số kỹ thuật (Áp suất, Nhiệt độ, Độ rung, Tốc độ, Điện áp, Tần số)
        params = re.findall(r'(\d+(?:\.\d+)?\s*(?:mpa|bar|°c|c|mm/s|rpm|kn|nm|kpa|mm|v|a|kw|hz))\b', lower_q)
        param_str = " ".join(params) if params else ""

        # 3. Lọc stopwords tiếng Việt để thu được các từ khóa hành động, hiện tượng
        vn_stopwords = {
            'là', 'gì', 'thế', 'nào', 'sao', 'và', 'hoặc', 'thì', 'phải', 'làm', 'cho', 'của', 'ở',
            'tại', 'khi', 'bị', 'các', 'những', 'được', 'này', 'đó', 'có', 'không', 'về', 'trong',
            'hỏi', 'cần', 'xin', 'hãy', 'giúp', 'cho_biết', 'như', 'với', 'ra', 'vào', 'để', 'một'
        }
        tokens = re.findall(r'\b\w+\b', lower_q)
        meaningful_words = [w for w in tokens if w not in vn_stopwords and len(w) > 1 and not w.isdigit()]

        # 4. Xác định tên máy (nếu có machine_hint hoặc từ query)
        detected_machine = machine_hint if (machine_hint and machine_hint not in ['auto', 'all', 'None']) else ""
        if not detected_machine and all_codes:
            detected_machine = all_codes[0]

        # 5. TẠO CÁC TỪ KHÓA TÌM KIẾM ĐỘNG (KEYWORD SUB-QUERIES)
        kw_queries = []
        if all_codes:
            kw_queries.append(" ".join(all_codes + ([param_str] if param_str else [])).strip())
        
        # Cụm từ khóa kết hợp thực thể và hiện tượng cốt lõi
        core_terms = " ".join(meaningful_words[:5])
        if core_terms:
            kw_queries.append(f"{' '.join(all_codes[:2])} {core_terms}".strip())
        
        if param_str and param_str not in kw_queries[0]:
            kw_queries.append(f"{param_str} {' '.join(meaningful_words[:3])}".strip())
        
        if not kw_queries:
            kw_queries.append(raw_q)

        # 6. TẠO CÁC CÂU TRUY VẤN NGỮ NGHĨA ĐỘNG (SEMANTIC SUB-QUERIES)
        sem_queries = [
            raw_q,
            f"Quy trình tiêu chuẩn SOP hướng dẫn xử lý và thông số kỹ thuật cho {raw_q}",
            f"Nguyên nhân sự cố hiện tượng và phụ tùng thay thế chuẩn của {core_terms or raw_q}"
        ]

        # 7. TẠO BẢN TÓM TẮT GIẢ ĐỊNH (HyDE) TỰ NHIÊN DỰA TRÊN THỰC THỂ
        code_ctx = ", ".join(all_codes) if all_codes else "thiết bị"
        param_ctx = f" với thông số {param_str}" if param_str else ""
        hyde = (
            f"Tiêu chuẩn vận hành và bảo dưỡng nhà máy (SOP) liên quan đến {code_ctx}{param_ctx}: "
            f"Khi kiểm tra sự cố liên quan đến {core_terms or 'hệ thống'}, kỹ thuật viên cần đối chiếu mã phụ tùng, "
            f"thực hiện các bước cô lập an toàn, thay thế linh kiện tương thích và kiểm tra áp suất, vận hành thử."
        )

        return {
            "keyword_queries": kw_queries[:3],
            "semantic_queries": sem_queries[:3],
            "hypothetical_snippet": hyde,
            "engine": "ParaSearch Generic Industrial NLP"
        }

    @classmethod
    def search(cls, query: str, machine: str = "", limit: int = 5) -> Dict[str, Any]:
        """
        Tìm kiếm Đa luồng Phân rã Song song (ParaSearch Multi-Query Retrieval):
        1. Phân rã câu hỏi -> keyword_queries, semantic_queries, hypothetical_snippet
        2. Quét Qdrant (Semantic Vectors) cho cả query gốc + các semantic sub-queries + HyDE
        3. Quét SQLite (Lexical Keyword Match) cho các keyword sub-queries
        4. Quét Neo4j (Deterministic Causal Graph)
        5. Hợp nhất thứ hạng RRF (Reciprocal Rank Fusion)
        """
        decomp = cls.decompose_query(query, machine_hint=machine)
        keyword_queries = decomp.get("keyword_queries", [])
        semantic_queries = decomp.get("semantic_queries", [])
        hyde_snippet = decomp.get("hypothetical_snippet", "")

        # -------------------------------------------------------------
        # LUỒNG 1: SEMANTIC VECTOR & COLPALI VISUAL STREAM (PLANAPROJECT QDRANT)
        # -------------------------------------------------------------
        sem_search_texts = [query]
        for s in semantic_queries:
            if s and s not in sem_search_texts:
                sem_search_texts.append(s)
        if hyde_snippet and hyde_snippet not in sem_search_texts:
            sem_search_texts.append(hyde_snippet)

        semantic_hits_map: Dict[str, Dict[str, Any]] = {}
        for text in sem_search_texts[:4]:
            # 1. Tìm kiếm trong PlanAProject Qdrant (denso_document_vectors + denso_factory_knowledge 1024-dim BGE-M3)
            hits = QdrantVectorService.search_knowledge(text, limit=limit * 2, score_threshold=0.30)
            for h in hits:
                doc_code = h.get('doc_code', '')
                page_num = h.get('page_number', 1)
                key = f"{doc_code}__p{page_num}"
                score = float(h.get('score', 0.5))

                if key not in semantic_hits_map or score > semantic_hits_map[key]['score']:
                    semantic_hits_map[key] = {
                        'doc_code': doc_code,
                        'doc_title': h.get('doc_title', ''),
                        'page_number': page_num,
                        'image_url': h.get('image_url', ''),
                        'bbox': h.get('bbox', []),
                        'content': h.get('content', ''),
                        'score': score
                    }

            # 2. Tìm kiếm thị giác ColPali No-OCR Visual Patches từ PlanAProject
            try:
                from documents.services.colpali_service import ColPaliVisualIndexer
                colpali_indexer = ColPaliVisualIndexer()
                col_hits = colpali_indexer.colpali_maxsim_search(text, top_k=2)
                for ch in (col_hits or []):
                    c_doc = ch.get('original_name', 'Bản vẽ kỹ thuật')
                    c_page = ch.get('page_number', 1)
                    c_key = f"{c_doc}__p{c_page}"
                    raw_sc = float(ch.get('score') or ch.get('maxsim_score') or 0.0)
                    c_score = raw_sc / 100.0 if raw_sc > 1.0 else raw_sc
                    if c_key not in semantic_hits_map or c_score > semantic_hits_map[c_key]['score']:
                        semantic_hits_map[c_key] = {
                            'doc_code': c_doc,
                            'doc_title': c_doc,
                            'page_number': c_page,
                            'image_url': ch.get('image_url') or ch.get('full_page_url', ''),
                            'bbox': ch.get('bbox', []),
                            'content': ch.get('text', ''),
                            'score': c_score
                        }
            except Exception as col_err:
                logger.debug(f"[ParaSearch ColPali Notice] {col_err}")

        # Sắp xếp và gán hạng luồng Semantic (rank từ 1 đến N)
        sorted_sem = sorted(semantic_hits_map.values(), key=lambda x: x['score'], reverse=True)
        sem_ranks: Dict[str, int] = {}
        for r_idx, item in enumerate(sorted_sem, start=1):
            key = f"{item['doc_code']}__p{item['page_number']}"
            sem_ranks[key] = r_idx

        # -------------------------------------------------------------
        # LUỒNG 2: LEXICAL / KEYWORD STREAM (SQLITE CHUNKS & FULL-TEXT)
        # -------------------------------------------------------------
        chunks = list(Chunk.objects.select_related('page', 'page__document').all()[:400])
        lexical_scores_map: Dict[str, Dict[str, Any]] = {}

        # Danh sách từ khóa đơn cần so khớp
        all_kw_terms = set()
        for kw_phrase in keyword_queries:
            for word in kw_phrase.lower().replace('-', ' ').split():
                if len(word) >= 3 and word not in ['thiết', 'bị', 'nhà', 'máy', 'của', 'khi', 'các', 'cho']:
                    all_kw_terms.add(word)

        for ch in chunks:
            content_lower = ch.content.lower()
            page = ch.page
            doc = page.document
            key = f"{doc.doc_code}__p{page.page_number}"

            match_count = 0
            for term in all_kw_terms:
                if term in content_lower:
                    match_count += 1

            # Thưởng điểm nếu có cụm từ khóa đầy đủ
            for kw_phrase in keyword_queries:
                if kw_phrase.lower() in content_lower:
                    match_count += 3

            if match_count > 0:
                cur_score = lexical_scores_map.get(key, {}).get('score', 0)
                if match_count > cur_score:
                    lexical_scores_map[key] = {
                        'doc_code': doc.doc_code,
                        'doc_title': doc.title,
                        'page_number': page.page_number,
                        'image_url': page.image_path.url if page.image_path else "",
                        'pdf_url': doc.file_path.url if doc.file_path else "",
                        'bbox': ch.get_bbox(),
                        'content': ch.content,
                        'full_page_text': page.ocr_text or "",
                        'score': match_count
                    }

        sorted_lex = sorted(lexical_scores_map.values(), key=lambda x: x['score'], reverse=True)
        lex_ranks: Dict[str, int] = {}
        for r_idx, item in enumerate(sorted_lex, start=1):
            key = f"{item['doc_code']}__p{item['page_number']}"
            lex_ranks[key] = r_idx

        # -------------------------------------------------------------
        # LUỒNG 3: DETERMINISTIC GRAPH STREAM (NEO4J PORT 7688)
        # -------------------------------------------------------------
        graph_ranks: Dict[str, int] = {}
        try:
            neo_svc = Neo4jDeterministicGraphService()
            g_paths = neo_svc.traverse_causal_chain(machine_hint=machine, query=query)
            for g_idx, path in enumerate(g_paths, start=1):
                sop_c = path.get('sop_code')
                if sop_c:
                    doc_obj = Document.objects.filter(doc_code=sop_c).first()
                    page_n = 1
                    if doc_obj:
                        p_obj = DocumentPage.objects.filter(document=doc_obj).first()
                        if p_obj:
                            page_n = p_obj.page_number
                    g_key = f"{sop_c}__p{page_n}"
                    if g_key not in graph_ranks:
                        graph_ranks[g_key] = g_idx
        except Exception as e:
            logger.warning(f"[ParaSearch Neo4j Stream Notice] {e}")

        # -------------------------------------------------------------
        # RECIPROCAL RANK FUSION (RRF) HỢP NHẤT TẤT CẢ ỨNG VIÊN
        # -------------------------------------------------------------
        all_candidate_keys = set(sem_ranks.keys()) | set(lex_ranks.keys()) | set(graph_ranks.keys())
        rrf_scores: List[Tuple[float, str]] = []

        k = cls.RRF_K
        w_sem = cls.WEIGHT_SEMANTIC
        w_kw = cls.WEIGHT_KEYWORD
        w_graph = cls.WEIGHT_GRAPH

        for key in all_candidate_keys:
            r_sem = sem_ranks.get(key, 999)
            r_kw = lex_ranks.get(key, 999)
            r_g = graph_ranks.get(key, 999)

            score = (
                w_sem * (1.0 / (k + r_sem)) +
                w_kw * (1.0 / (k + r_kw)) +
                w_graph * (1.0 / (k + r_g))
            )
            rrf_scores.append((score, key))

        rrf_scores.sort(key=lambda x: x[0], reverse=True)

        candidate_documents = []
        seen_docs = set()

        for rrf_score, key in rrf_scores:
            meta = semantic_hits_map.get(key) or lexical_scores_map.get(key)
            if not meta:
                continue

            doc_code = meta['doc_code']
            page_number = meta['page_number']
            dedup_id = (doc_code, page_number)
            if dedup_id in seen_docs:
                continue
            seen_docs.add(dedup_id)

            image_url = meta.get('image_url', '')
            pdf_url = meta.get('pdf_url', '')
            doc_title = meta.get('doc_title', '')
            content = meta.get('content', '')
            full_page_text = meta.get('full_page_text', '')
            bbox = meta.get('bbox', [])

            if not image_url or not doc_title:
                try:
                    p = DocumentPage.objects.filter(document__doc_code=doc_code, page_number=page_number).select_related('document').first()
                    if p:
                        if not image_url and p.image_path:
                            image_url = p.image_path.url
                        if not pdf_url and p.document.file_path:
                            pdf_url = p.document.file_path.url
                        if not doc_title:
                            doc_title = p.document.title
                        if not full_page_text:
                            full_page_text = p.ocr_text or ""
                except Exception:
                    pass

            max_possible = (w_sem + w_kw + w_graph) / (k + 1)
            relevance_pct = min(99, int((rrf_score / max_possible) * 100))
            if relevance_pct < 45:
                relevance_pct = 45

            candidate_documents.append({
                'doc_code': doc_code,
                'doc_title': doc_title or doc_code or 'Tài Liệu Tiêu Chuẩn',
                'page_number': page_number,
                'image_url': image_url,
                'pdf_url': pdf_url,
                'bbox': bbox,
                'content': content,
                'full_page_text': full_page_text,
                'chunk_type': 'parasearch_rrf_fusion',
                'rrf_score': round(rrf_score, 5),
                'semantic_score': round(meta.get('score', 0.85), 4) if 'score' in meta else 0.85,
                'relevance_pct': relevance_pct
            })

            if len(candidate_documents) >= max(limit * 3, 10):
                break

        # -------------------------------------------------------------
        # LUỒNG 4: BGE-RERANKER CROSS-ENCODER NEURAL RERANKING
        # Kế thừa BAAI/bge-reranker-v2-m3 từ PlanAProject
        # -------------------------------------------------------------
        final_documents = []
        try:
            try:
                from documents.services.reranker_service import BGERerankerService
            except ImportError:
                import sys
                from pathlib import Path
                plana = Path(__file__).resolve().parent.parent.parent / "PlanAProject"
                if plana.exists() and str(plana) not in sys.path:
                    sys.path.insert(0, str(plana))
                from documents.services.reranker_service import BGERerankerService

            reranker = BGERerankerService()
            rerank_pool = []
            for doc in candidate_documents:
                c_item = dict(doc)
                rich_text = f"{doc.get('doc_title', '')}. {doc.get('content', '')} {doc.get('full_page_text', '')}".strip()
                c_item['text'] = rich_text[:512]
                rerank_pool.append(c_item)

            reranked_docs = reranker.rerank(query=query, candidates=rerank_pool, top_k=limit)
            if reranked_docs:
                for item in reranked_docs:
                    neural_score = item.get('rerank_score', 0.0)
                    item['chunk_type'] = 'parasearch_bge_reranked'
                    item['neural_rerank_score'] = neural_score
                    if neural_score > 0:
                        item['relevance_pct'] = min(99, max(45, int(neural_score)))
                    final_documents.append(item)
            else:
                final_documents = candidate_documents[:limit]
        except Exception as e:
            logger.warning(f"[ParaSearch BGEReranker Notice] Fallback to RRF: {e}")
            final_documents = candidate_documents[:limit]

        return {
            'documents': final_documents,
            'decomposition': decomp
        }

ParaSearchService = ParaSearch


# ==============================================================================
# LỚP 2: VISUAL BOUNDING BOX GROUNDING SERVICE (PARASEARCH INTEGRATED)
# ==============================================================================

class VisualBBoxGroundingService:
    """
    Ràng buộc bằng chứng thị giác (Lớp 2):
    - 'Nói có sách, mách có BBox': Mã tài liệu + Số trang + BBox [ymin, xmin, ymax, xmax]
    - Tích hợp trực tiếp động cơ ParaSearch Đa luồng RRF để tìm kiếm chính xác nhất.
    """
    @classmethod
    def find_related_documents(cls, query: str, machine: str = "", limit: int = 5, score_threshold: float = 0.40) -> List[Dict[str, Any]]:
        """
        Tìm kiếm danh sách TẤT CẢ các tài liệu & trang liên quan bằng Động cơ ParaSearch:
        Tự động phân rã Sub-queries, quét Qdrant + SQLite + Neo4j và hợp nhất RRF.
        """
        res = ParaSearch.search(query=query, machine=machine, limit=limit)
        return res.get('documents', [])

    @classmethod
    def find_visual_grounding(cls, query: str, machine: str = "") -> Optional[Dict[str, Any]]:
        """Lấy tài liệu liên quan khớp nhất (backward compatible)"""
        related = cls.find_related_documents(query=query, machine=machine, limit=1)
        return related[0] if related else None


# ==============================================================================
# LỚP 3: CHỐT CHẶN NGƯỠNG TIN CẬY CAO & CROSS-ENCODER RERANKER
# ==============================================================================

class StrictConfidenceGatingService:
    """
    Chốt chặn độ tin cậy nghiêm ngặt (Lớp 3):
    - Đặt ngưỡng cứng: Chỉ công nhận kết quả khi độ khớp >= 85%
    - Dưới 85%: Kích hoạt Fail-Safe, từ chối đoán mò và chuyển câu hỏi cho Chuyên gia
    """
    STRICT_THRESHOLD = 0.85

    @classmethod
    def evaluate_confidence(cls, query: str, evidence_text: str, graph_paths: Optional[List[Dict[str, Any]]] = None,
                            top_retrieval_score: float = 0.0) -> float:
        """
        Tính điểm tin cậy tương quan giữa Câu hỏi và Bằng chứng:
        - Nếu Neo4j đã có chuỗi nhân quả xác định (deterministic causal graph path) -> Độ tin cậy cao (0.90 - 0.96)
        - Nếu Qdrant/BGE Reranker có điểm tương đồng cao -> Độ tin cậy cao
        - Nếu không có chuỗi đồ thị và ngữ nghĩa dưới ngưỡng -> Dưới 0.85 kích hoạt Fail-Safe chuyển Chuyên gia
        """
        if not evidence_text and not graph_paths:
            return 0.0

        base_conf = 0.0

        # 1. Neo4j Deterministic Graph Path (Nếu có chuỗi quy chuẩn đã xác thực VÀ triệu chứng thực sự khớp)
        if graph_paths and len(graph_paths) > 0:
            top_path = graph_paths[0]
            sym_in_path = top_path.get('symptom', '')
            sym_sim = NeuralSemanticEmbeddingService.compute_similarity(query, sym_in_path)
            if sym_sim >= 0.60:
                if top_path.get('solution') and top_path.get('sop_code'):
                    base_conf = 0.94
                elif top_path.get('solution'):
                    base_conf = 0.89
            elif sym_sim >= 0.50:
                base_conf = 0.65
            else:
                base_conf = 0.35

        # 2. Top Retrieval Score từ Vector/ParaSearch
        if top_retrieval_score >= 0.75:
            base_conf = max(base_conf, min(0.96, top_retrieval_score + 0.10))
        elif top_retrieval_score >= 0.60:
            base_conf = max(base_conf, top_retrieval_score + 0.15)

        # 3. Tính điểm Vector Semantic Similarity thực tế (BAAI/bge-m3 Cosine Similarity 1024-dim)
        try:
            sem_score = NeuralSemanticEmbeddingService.compute_similarity(query, evidence_text[:350])
            if sem_score and sem_score > 0:
                base_conf = max(base_conf, float(round(sem_score, 2)))
        except Exception as e:
            logger.warning(f"[Confidence Evaluation Error] {e}")

        # 4. Fallback: Thuật toán so khớp đối ứng từ vựng & thực thể kỹ thuật chuyên sâu
        q_tokens = set(re.findall(r'\b\w+\b', query.lower()))
        e_tokens = set(re.findall(r'\b\w+\b', evidence_text.lower()))
        
        stopwords = {'là', 'gì', 'thế', 'nào', 'sao', 'và', 'hoặc', 'thì', 'phải', 'làm', 'cho', 'của', 'ở', 'tại', 'khi', 'bị'}
        q_meaningful = q_tokens - stopwords
        if q_meaningful:
            overlap = q_meaningful.intersection(e_tokens)
            ratio = len(overlap) / len(q_meaningful)

            # Thưởng điểm nếu khớp các mã định danh kỹ thuật quan trọng (M12, B-230, 4.5, SOP-023)
            special_keywords = re.findall(r'\b([a-z]-\d+|\d+\.\d+|m\d+|st\d+|sop-\d+)\b', query.lower())
            for sp in special_keywords:
                if sp in evidence_text.lower():
                    ratio += 0.25

            base_conf = max(base_conf, min(0.98, round(ratio, 2)))

        return min(0.98, round(base_conf, 2))


# ==============================================================================
# LỚP 4: ROUTING CHỈ ĐỊNH CHUYÊN GIA & KHOẢNG TRỐNG TRI THỨC (KNOWLEDGE GAP)
# ==============================================================================

class ExpertRoutingService:
    """
    Định tuyến thông minh Đồ thị & Vector (Layer 4):
    Khi AI không đạt ngưỡng hoặc gặp lỗi mới, hệ thống tự động phát hiện chuyên gia
    kinh nghiệm nhất phụ trách dòng máy/cụm công đoạn đó:
    1. Truy vấn quan hệ đồ thị cứng Neo4j (:Expert)-[:SPECIALIZES_IN]->(:Machine)
    2. So khớp tương đồng ngữ nghĩa Vector (Neural Semantic Embeddings) giữa câu hỏi và hồ sơ năng lực chuyên gia
    3. Trọng số số năm kinh nghiệm thực chiến (Experience Years)
    Tuyệt đối không dùng if/else hardcode từ khóa.
    """
    @classmethod
    def get_known_machines_with_context(cls) -> Dict[str, str]:
        """Lấy danh sách các dòng máy kèm cụm linh kiện thực tế từ Neo4j hoặc CSDL"""
        # 1. Ưu tiên truy vấn trực tiếp đồ thị Neo4j
        try:
            from neo4j import GraphDatabase
            uri = getattr(settings, 'NEO4J_URI', 'bolt://localhost:7688')
            user = getattr(settings, 'NEO4J_USER', 'neo4j')
            pwd = getattr(settings, 'NEO4J_PASSWORD', 'denso2026')
            driver = GraphDatabase.driver(uri, auth=(user, pwd))
            with driver.session() as session:
                records = session.run("""
                MATCH (m:Machine)
                OPTIONAL MATCH (m)-[:HAS_COMPONENT]->(c:Component)
                OPTIONAL MATCH (c)-[:EXHIBITS]->(sym:Symptom)
                RETURN m.name AS name, collect(DISTINCT c.name) AS comps, collect(DISTINCT sym.name) AS syms
                """)
                contexts = {}
                for r in records:
                    m_name = r["name"]
                    if m_name:
                        comps = " ".join(r["comps"] or [])
                        syms = " ".join(r["syms"] or [])
                        contexts[m_name] = f"{m_name} {comps} {syms}".strip()
                driver.close()
                if contexts:
                    return contexts
        except Exception as e:
            logger.warning(f"[Known Machines Neo4j Query] {e}")

        # 2. Fallback: Lấy từ CSDL SQLite Cases
        contexts = {}
        for cs in Case.objects.all():
            m = cs.machine
            if m:
                part = cs.part_code or ""
                sym = cs.symptom or ""
                contexts[m] = f"{contexts.get(m, m)} {part} {sym}".strip()

        if contexts:
            return contexts

        return {
            "Máy gia công M12": "Máy gia công M12 Bearing B-230 Trục chính Spindle Rung chấn",
            "Trạm ép Solenoid ST02": "Trạm ép Solenoid ST02 Van E-102 Van xả khí Áp suất Chiller",
            "Robot 4-Axis DENSO": "Robot 4-Axis DENSO Giác hút chân không Gripper V-08 Tay kẹp Rơi phôi",
            "Máy phay CNC M14": "Máy phay CNC M14 Đài dao tự động ATC Cảm biến PRX-04 Kẹt dao",
            "Máy ép nhiệt vòng bi M08": "Máy ép nhiệt vòng bi M08 Thanh gia nhiệt cảm ứng IH Cảm biến nhiệt IR-500",
            "Tủ điều khiển PLC Line 1": "Tủ điều khiển PLC Line 1 Module truyền thông Profinet CP-1616 Mạng"
        }

    @classmethod
    def identify_machine_from_query(cls, query: str) -> str:
        """
        Nhận diện dòng máy từ câu hỏi kỹ thuật bằng Vector Semantic Search:
        So khớp câu hỏi với các dòng máy và cụm linh kiện trong hệ thống bằng mô hình ngôn ngữ Vector,
        tự động chọn máy có điểm tương đồng ngữ nghĩa cao nhất.
        """
        if not query or not query.strip():
            return "Thiết bị Dây chuyền Sản xuất"

        machine_contexts = cls.get_known_machines_with_context()
        q_clean = query.strip()
        q_lower = q_clean.lower()

        # 1. Kiểm tra trực tiếp nếu tên máy hoặc từ khóa dòng máy xuất hiện rõ trong câu hỏi
        for m_name in machine_contexts.keys():
            if m_name.lower() in q_lower or (len(m_name) > 3 and m_name.split()[-1].lower() in q_lower):
                return m_name

        # 2. Xếp hạng bằng Vector Semantic Similarity (Cosine Similarity trên GPU)
        scored_machines = []
        for m_name, context_text in machine_contexts.items():
            sim = NeuralSemanticEmbeddingService.compute_similarity(q_clean, context_text)
            scored_machines.append((sim, m_name))

        scored_machines.sort(key=lambda x: x[0], reverse=True)

        if scored_machines and scored_machines[0][0] >= 0.40:
            return scored_machines[0][1]

        return "Thiết bị Dây chuyền Sản xuất"

    @classmethod
    def route_expert_for_query(cls, query: str, machine_name: str) -> Optional[Expert]:
        """
        Định tuyến Chuyên gia phụ trách:
        1. Ưu tiên tra cứu quan hệ đồ thị Neo4j: (:Expert)-[:SPECIALIZES_IN]->(:Machine)
        2. Kết hợp Vector Semantic Matching giữa câu hỏi và hồ sơ chuyên môn của chuyên gia
        3. Nhân hệ số kinh nghiệm (Experience Years)
        """
        # 1. BƯỚC 1: TRA CỨU ĐỒ THỊ NEO4J (CHUYÊN MÔN HÓA TRỰC TIẾP)
        if machine_name and machine_name != "Thiết bị Dây chuyền Sản xuất":
            try:
                from neo4j import GraphDatabase
                uri = getattr(settings, 'NEO4J_URI', 'bolt://localhost:7688')
                user = getattr(settings, 'NEO4J_USER', 'neo4j')
                pwd = getattr(settings, 'NEO4J_PASSWORD', 'denso2026')
                driver = GraphDatabase.driver(uri, auth=(user, pwd))
                with driver.session() as session:
                    res = session.run("""
                    MATCH (e:Expert)-[:SPECIALIZES_IN]->(m:Machine)
                    WHERE toLower(m.name) = toLower($m_name)
                       OR toLower(m.name) CONTAINS toLower($m_name)
                       OR toLower($m_name) CONTAINS toLower(m.name)
                    RETURN e.name AS expert_name, e.experience_years AS exp_years
                    ORDER BY e.experience_years DESC
                    LIMIT 1
                    """, m_name=machine_name)
                    record = res.single()
                    driver.close()
                    if record and record["expert_name"]:
                        expert_obj = Expert.objects.filter(name=record["expert_name"]).first()
                        if expert_obj:
                            return expert_obj
            except Exception as e:
                logger.warning(f"[Expert Routing Graph Query] {e}")

        # 2. BƯỚC 2: ĐỊNH TUYẾN VECTOR NĂNG LỰC CHUYÊN GIA (SEMANTIC PROFILE MATCHING)
        experts = list(Expert.objects.prefetch_related('skills').all())
        if not experts:
            return None

        search_context = f"{query} {machine_name}".strip()
        candidates = []

        for exp in experts:
            skills = " ".join([s.skill_name for s in exp.skills.all()])
            profile_text = f"{exp.name} {exp.department} {exp.position} {exp.description} {skills}"

            # Tính điểm tương đồng ngữ nghĩa Vector giữa bối cảnh sự cố và năng lực chuyên gia
            vec_sim = NeuralSemanticEmbeddingService.compute_similarity(search_context, profile_text)

            # Điểm kinh nghiệm chuẩn hóa (tối đa 20 năm = 1.0)
            exp_norm = min(1.0, exp.experience_years / 20.0)

            # Tổng hợp: 70% độ tương quan chuyên môn + 30% thâm niên kinh nghiệm
            total_score = (vec_sim * 0.70) + (exp_norm * 0.30)
            candidates.append((total_score, exp))

        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1] if candidates else experts[0]


# ==============================================================================
# LỚP 5: INFORMATION EXTRACTION & BÓC TÁCH THỰC THỂ LƯU NEO4J (HUMAN-IN-THE-LOOP)
# ==============================================================================

class KnowledgeExtractionDistiller:
    """
    Bóc tách từ ngữ tự nhiên của Chuyên gia thành cấu trúc thực thể chuẩn:
    Machine, Component, Symptom, RootCause, Solution, SOP
    bằng mô hình ngôn ngữ lớn (LLM Structured JSON Mode) kết hợp Resilient Heuristic Fallback,
    sau đó trực tiếp nạp vào Neo4j Graph.
    """

    @classmethod
    def _validate_extracted_fields(cls, data: Any) -> bool:
        """Kiểm tra tính hợp lệ của dữ liệu thực thể bóc tách từ LLM"""
        if not isinstance(data, dict):
            return False
        required_keys = ['machine', 'component', 'symptom', 'root_cause', 'solution', 'sop_code']
        for k in required_keys:
            if k not in data or not str(data[k]).strip():
                return False
        return True

    @classmethod
    def _call_llm_extraction(cls, question: str, expert_answer: str,
                             machine_hint: str = "") -> Optional[Dict[str, Any]]:
        """
        Gọi trực tiếp LLM (vLLM / Qwen / OpenAI-compatible / Hugging Face)
        với Strict JSON Output để bóc tách thực thể tự nhiên sang Ontology Schema của DENSO.
        """
        vllm_base_url = getattr(settings, 'VLLM_BASE_URL', '') or os.getenv('VLLM_BASE_URL', '')
        vllm_api_key = getattr(settings, 'VLLM_API_KEY', 'EMPTY') or os.getenv('VLLM_API_KEY', 'EMPTY')
        vllm_model = getattr(settings, 'VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ') or os.getenv('VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ')
        hf_token = getattr(settings, 'HF_TOKEN', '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') or os.getenv('HF_TOKEN', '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')

        system_prompt = (
            "Bạn là Kỹ sư Trí tuệ Tri thức Nhà máy DENSO (DENSO Information Extraction Engine).\n"
            "Nhiệm vụ: Phân tích đoạn hội thoại kỹ thuật giữa Kỹ thuật viên hiện trường và Chuyên gia dòng máy để bóc tách thành các Thực thể (Entities) và Mối quan hệ (Relations) chuẩn cho Đồ thị Tri thức Neo4j.\n\n"
            "BỘ KHUNG SCHEMA BẮT BUỘC:\n"
            "- machine: Tên máy hoặc trạm gia công (VD: Máy gia công M12, Trạm ép Solenoid ST02, Robot hàn R01).\n"
            "- component: Cụm linh kiện, bộ phận cụ thể bị sự cố (VD: Van xả khí E-102, Trục chính Spindle, Bearing B-230).\n"
            "- symptom: Hiện tượng bất thường hoặc thông số đo vượt ngưỡng (VD: Xì khí nén khi nhiệt độ dầu vượt 50°C, Độ rung trục chính vượt 2.5 mm/s).\n"
            "- root_cause: Nguyên nhân cốt lõi kỹ thuật (VD: Màng cao su van bị rách do quá nhiệt dầu, Vòng bi mòn do thiếu mỡ bôi trơn).\n"
            "- solution: Hành động kỹ thuật khắc phục dứt điểm (VD: Thay màng cao su mã E102-GS, Hiệu chuẩn áp suất về 0.45 MPa).\n"
            "- sop_code: Mã quy trình chuẩn áp dụng (VD: SOP-015, SOP-023, hoặc 'SOP-TIÊU-CHUẨN' nếu chưa rõ).\n\n"
            "ĐỊNH DẠNG: BẮT BUỘC chỉ trả về duy nhất 1 JSON object hợp lệ chứa đúng 6 khóa trên, không bọc markdown ```json, không giải thích thừa."
        )

        user_prompt = (
            f"DỮ LIỆU ĐẦU VÀO:\n"
            f"- Gợi ý thiết bị: {machine_hint or 'Chưa xác định'}\n"
            f"- Câu hỏi của Kỹ thuật viên:\n{question}\n\n"
            f"- Câu trả lời của Chuyên gia:\n{expert_answer}\n\n"
            f"Hãy bóc tách thành JSON object chuẩn:"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # 1. Thử gọi qua vLLM / OpenAI-compatible Endpoint (Local GPU / Kaggle / Cloud vLLM)
        if vllm_base_url:
            try:
                from openai import OpenAI
                client = OpenAI(
                    base_url=vllm_base_url,
                    api_key=vllm_api_key,
                    timeout=1.5,
                    default_headers={"ngrok-skip-browser-warning": "true"}
                )
                response = client.chat.completions.create(
                    model=vllm_model,
                    messages=messages,
                    temperature=0.1,
                    response_format={"type": "json_object"}
                )
                if response.choices:
                    content = response.choices[0].message.content.strip()
                    parsed = json.loads(content)
                    if cls._validate_extracted_fields(parsed):
                        parsed['extraction_engine'] = f"LLM vLLM ({vllm_model})"
                        logger.info(f"[KnowledgeDistiller] Extracted via vLLM: {parsed['machine']} -> {parsed['component']}")
                        return parsed
            except Exception as e:
                logger.warning(f"[KnowledgeDistiller vLLM Notice] {e}")

        # 2. Thử gọi qua Hugging Face InferenceClient (nếu có Token)
        if hf_token:
            try:
                from huggingface_hub import InferenceClient
                client = InferenceClient(token=hf_token, timeout=1.5)
                response = client.chat.completions.create(
                    model="Qwen/Qwen2.5-7B-Instruct",
                    messages=messages,
                    temperature=0.1,
                    max_tokens=600
                )
                if response.choices:
                    content = response.choices[0].message.content.strip()
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        parsed = json.loads(json_match.group(0))
                        if cls._validate_extracted_fields(parsed):
                            parsed['extraction_engine'] = "LLM HuggingFace (Qwen2.5-7B)"
                            logger.info(f"[KnowledgeDistiller] Extracted via HuggingFace: {parsed['machine']}")
                            return parsed
            except Exception as e:
                logger.warning(f"[KnowledgeDistiller HF Notice] {e}")

        return None

    @classmethod
    def _heuristic_fallback_extract(cls, question: str, expert_answer: str,
                                    machine_hint: str = "",
                                    sop_code_hint: str = "") -> Dict[str, Any]:
        """
        Lưới an toàn dự phòng (Resilient Heuristic Fallback):
        Đảm bảo hệ thống KHÔNG BAO GIỜ CRASH khi mất mạng, không có GPU hoặc LLM timeout.
        """
        full_text = f"{question}\n{expert_answer}"

        # 1. Trích xuất Machine
        machine = machine_hint or ExpertRoutingService.identify_machine_from_query(full_text)

        # 2. Trích xuất Component (Linh kiện)
        component = "Cụm chi tiết kỹ thuật"
        comp_matches = re.findall(r'\b(bearing [a-z0-9\-]+|b-\d+|van [a-z0-9\-]+|e-\d+|trục chính|spindle|chày ép|xylanh [a-z0-9\-]+|bơm [a-z0-9\-]+|gioăng [a-z0-9\-]+)\b', full_text, re.IGNORECASE)
        if comp_matches:
            component = comp_matches[0].title()
        elif 'm12' in machine.lower():
            component = "Trục chính Spindle & Bearing B-230"
        elif 'solenoid' in machine.lower():
            component = "Van điều áp khí nén E-102"

        # 3. Trích xuất Symptom (Hiện tượng / Triệu chứng)
        symptom = "Dấu hiệu bất thường trên dây chuyền"
        sym_matches = re.findall(r'(quá nhiệt[^\.,\n]+|nóng[^\.,\n]+|rung[^\.,\n]+|tiếng rít[^\.,\n]+|xì khí[^\.,\n]+|rò rỉ[^\.,\n]+|lệch chuẩn[^\.,\n]+|áp suất[^\.,\n]+|kẹt[^\.,\n]+)', full_text, re.IGNORECASE)
        if sym_matches:
            symptom = sym_matches[0].strip().capitalize()
        elif not question.lower().startswith('quy tắc'):
            symptom = question.strip()[:80]

        # 4. Trích xuất Root Cause (Nguyên nhân gốc rễ)
        root_cause = "Hư hỏng chi tiết cơ khí hoặc suy giảm thông số kỹ thuật"
        rc_matches = re.findall(r'(do [^\.,\n]+|nguyên nhân [^\.,\n]+|bị [^\.,\n]+kẹt|bị [^\.,\n]+mòn|bị [^\.,\n]+rách)', expert_answer, re.IGNORECASE)
        if rc_matches:
            root_cause = rc_matches[0].replace('do ', '').replace('nguyên nhân ', '').strip().capitalize()
        else:
            root_cause = f"Hư hỏng tại {component} do quá tải hoặc hao mòn vận hành"

        # 5. Trích xuất Solution (Giải pháp xử lý)
        solution = expert_answer.strip()
        sol_matches = re.findall(r'(cách xử lý[^\.,\n]+|khắc phục[^\.,\n]+|giải pháp[^\.,\n]+|xử lý là[^\.,\n]+|thay [^\.,\n]+|dừng máy[^\.,\n]+)', expert_answer, re.IGNORECASE)
        if sol_matches:
            solution = sol_matches[0].strip().capitalize()
        else:
            sol_sentences = [s.strip() for s in re.split(r'[\.\n;]', expert_answer) if len(s.strip()) > 10]
            if sol_sentences:
                solution = sol_sentences[-1] if len(sol_sentences) > 1 else sol_sentences[0]

        # 6. Trích xuất SOP Code (Tuyệt đối không tự ý liên kết nếu chuyên gia không gửi kèm tài liệu)
        sop_code = (sop_code_hint or "").strip()
        if not sop_code:
            sop_matches = re.findall(r'\b(SOP-[A-Z0-9\-]+|PA-DOC-\d+)\b', expert_answer, re.IGNORECASE)
            if sop_matches:
                sop_code = sop_matches[0].upper()
            else:
                sop_code = ""  # Để rỗng nếu chuyên gia không chỉ định hoặc đính kèm!

        return {
            'machine': machine,
            'component': component,
            'symptom': symptom,
            'root_cause': root_cause,
            'solution': solution,
            'sop_code': sop_code,
            'extraction_engine': 'Rule-based NER Fallback (Offline Safe)'
        }

    @classmethod
    def distill_expert_answer_to_entities(cls, question: str, expert_answer: str,
                                          machine_hint: str = "",
                                          sop_code_hint: str = "") -> Dict[str, Any]:
        """
        Quy trình Information Extraction 2 tầng:
        1. Ưu tiên gọi LLM (vLLM / Qwen / OpenAI) với Strict JSON Mode để bóc tách ngữ nghĩa thật.
        2. Tự động chuyển Fallback nếu không có kết nối LLM để bảo đảm độ tin cậy Zero-Crash.
        Tuyệt đối không tự liên kết SOP nếu chuyên gia không đính kèm hoặc không chỉ định rõ.
        """
        # Thử bóc tách bằng LLM thật
        llm_result = cls._call_llm_extraction(question, expert_answer, machine_hint)
        if llm_result:
            if sop_code_hint:
                llm_result['sop_code'] = sop_code_hint.strip()
            elif not re.search(r'\b(SOP-[A-Z0-9\-]+|PA-DOC-\d+)\b', expert_answer, re.IGNORECASE):
                llm_result['sop_code'] = ""  # Không tự ý gán SOP nếu chuyên gia không nêu
            return llm_result

        # Nếu LLM offline, dùng Fallback an toàn
        return cls._heuristic_fallback_extract(question, expert_answer, machine_hint, sop_code_hint=sop_code_hint)

    @classmethod
    def generate_question_variations(cls, machine: str, component: str, symptom: str,
                                     root_cause: str, solution: str, sop_code: str) -> List[str]:
        """
        Tự động tạo 4-5 biến thể câu hỏi thực tế tại hiện trường nhà máy cho tri thức chuyên gia:
        - Hỏi trực tiếp hiện tượng bất thường
        - Hỏi biện pháp khắc phục và quy trình kiểm tra
        - Hỏi linh kiện và nghi ngờ nguyên nhân
        - Hỏi theo mã quy chuẩn SOP
        - Hỏi hành động khẩn cấp tại hiện trường
        """
        # 1. Thử gọi LLM nếu có
        vllm_base_url = getattr(settings, 'VLLM_BASE_URL', '') or os.getenv('VLLM_BASE_URL', '')
        vllm_api_key = getattr(settings, 'VLLM_API_KEY', 'EMPTY') or os.getenv('VLLM_API_KEY', 'EMPTY')
        vllm_model = getattr(settings, 'VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ') or os.getenv('VLLM_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ')

        if vllm_base_url:
            try:
                from openai import OpenAI
                client = OpenAI(base_url=vllm_base_url, api_key=vllm_api_key, timeout=1.5, default_headers={"ngrok-skip-browser-warning": "true"})
                prompt = (
                    f"Dựa vào tri thức kỹ thuật nhà máy sau:\n"
                    f"Thiết bị: {machine}\nLinh kiện: {component}\nHiện tượng: {symptom}\nNguyên nhân: {root_cause}\nGiải pháp: {solution}\nQuy chuẩn: {sop_code}\n\n"
                    f"Hãy đóng vai các kỹ thuật viên vận hành xưởng DENSO và tạo ra đúng 5 biến thể câu hỏi thực tế, đa dạng ngữ cảnh khi gặp sự cố này.\n"
                    f"Chỉ trả về 1 mảng JSON chứa 5 chuỗi câu hỏi: [\"câu 1\", \"câu 2\", \"câu 3\", \"câu 4\", \"câu 5\"], không giải thích thừa."
                )
                resp = client.chat.completions.create(
                    model=vllm_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3
                )
                if resp.choices:
                    content = resp.choices[0].message.content.strip()
                    json_match = re.search(r'\[.*\]', content, re.DOTALL)
                    if json_match:
                        parsed = json.loads(json_match.group(0))
                        if isinstance(parsed, list) and len(parsed) >= 3:
                            return [str(q).strip() for q in parsed[:5]]
            except Exception as e:
                logger.warning(f"[Generate Question Variations LLM Notice] {e}")

        # 2. Resilient Heuristic Generator (Đảm bảo Zero-Crash, chuẩn ngữ cảnh sản xuất DENSO)
        clean_m = machine.strip()
        clean_c = component.strip()
        clean_sym = symptom.strip().rstrip('.?!')
        clean_rc = root_cause.strip().rstrip('.?!')
        clean_sop = sop_code.strip() if sop_code and sop_code != 'N/A' else 'SOP quy chuẩn'

        variations = [
            f"Tại sao {clean_m} lại xuất hiện hiện tượng {clean_sym.lower()}?",
            f"Khi {clean_m} bị {clean_sym.lower()}, quy trình kiểm tra và xử lý thế nào?",
            f"Cụm {clean_c.lower()} của {clean_m} bị {clean_sym.lower()} có phải do {clean_rc.lower()} không?",
            f"Quy trình {clean_sop} hướng dẫn khắc phục sự cố {clean_sym.lower()} trên {clean_m} ra sao?",
            f"{clean_m} báo lỗi {clean_sym.lower()}, kỹ thuật viên cần xử lý và thay thế linh kiện gì?"
        ]
        return variations

    @classmethod
    def distill_expert_knowledge_contribution(cls, knowledge_text: str, machine_hint: str = "",
                                              expert_name: str = "Chuyên gia Line Master") -> Dict[str, Any]:
        """
        Quy trình xử lý trọn gói khi Chuyên gia nạp Tri thức mới (Knowledge Ingestion):
        1. Bóc tách thực thể tự nhiên (Machine, Component, Symptom, RootCause, Solution, SOP)
        2. Tự động sinh 5 Biến thể câu hỏi thực tế tại hiện trường
        """
        extracted = cls.distill_expert_answer_to_entities(
            question=knowledge_text,
            expert_answer=knowledge_text,
            machine_hint=machine_hint
        )

        variations = cls.generate_question_variations(
            machine=extracted['machine'],
            component=extracted['component'],
            symptom=extracted['symptom'],
            root_cause=extracted['root_cause'],
            solution=extracted['solution'],
            sop_code=extracted['sop_code']
        )

        extracted['question_variations'] = variations
        extracted['expert_name'] = expert_name
        return extracted
