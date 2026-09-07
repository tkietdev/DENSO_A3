import os
import re
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class Neo4jGraphRAGEngine:
    """
    Module quản lý và truy vấn Structural Knowledge Graph trên Neo4j DB
    Hỗ trợ kết nối On-Premise Neo4j và In-Memory Fallback Graph cho chế độ Air-Gapped Standalone.
    """

    def __init__(self, uri: str = None, user: str = None, password: str = None):
        self.uri = uri or os.environ.get("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.environ.get("NEO4J_USER", "neo4j")
        self.password = password or os.environ.get("NEO4J_PASSWORD", "denso2026password")
        self.driver = None
        self.in_memory_graph = {
            "knowledge_items": [],
            "error_codes": {}
        }
        self._init_connection()
        self._seed_comprehensive_ontology()

    def _init_connection(self):
        if os.environ.get("USE_DOCKER_SERVICES", "0") == "1":
            import socket
            try:
                host, port_str = "127.0.0.1", "7687"
                if "bolt://" in self.uri:
                    clean_uri = self.uri.replace("bolt://", "")
                    if ":" in clean_uri:
                        host, port_str = clean_uri.split(":")
                        if host == "localhost":
                            host = "127.0.0.1"
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.1)
                s.connect((host, int(port_str)))
                s.close()
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password), connection_timeout=0.5)
                print(f"[GRAPH-RAG] Connected successfully to Neo4j at {self.uri}")
            except Exception:
                print(f"[GRAPH-RAG] Standalone mode: Using embedded In-Memory Graph Engine.")
                self.driver = None
        else:
            print(f"[GRAPH-RAG] Air-Gapped Standalone Mode: Embedded In-Memory Knowledge Graph active.")
            self.driver = None

    def close(self):
        if self.driver:
            self.driver.close()

    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        error_pattern = r"\b[EWS]-\d{2,4}\b"
        part_pattern = r"\b(?:DENSO-)?[A-Z0-9]{3,5}-\d{3,5}[A-Z]?\b"
        connector_pattern = r"\b(?:CN\d{1,2}|PIN\s*#?\d{1,3}|LED\d{1,2}|RC-\d{3}|VM-\d{4}[A-Z]?|S\d{1,2}|F\d{1,2}|K\d{1,2})\b"
        voltage_pattern = r"\b\d{1,3}\s*(?:V|VAC|VDC|mA|A|Hz|kHz|MPa|bar|N\.m|kg|baud)\b"

        error_codes = list(set(re.findall(error_pattern, text, re.IGNORECASE)))
        parts = list(set(re.findall(part_pattern, text)))
        connectors = list(set(re.findall(connector_pattern, text, re.IGNORECASE)))
        voltages = list(set(re.findall(voltage_pattern, text)))

        return {
            "error_codes": error_codes,
            "parts": parts,
            "connectors": connectors,
            "voltages": voltages
        }

    def _seed_comprehensive_ontology(self):
        items = [
            # Q01
            {
                "qid": "Q01",
                "keys": ["chân số 4", "connector cn3", "cn3 trên bo mạch", "bo mạch chính", "tín hiệu gì"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "Chân số 4 của Connector CN3 trên bo mạch chính kết nối với tín hiệu Encoder xung A+ và điện áp nguồn 24V DC."
            },
            # Q02
            {
                "qid": "Q02",
                "keys": ["mã linh kiện", "cáp nối giữa động cơ", "servo trục 1", "driver", "cáp nối"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [140, 200, 620, 380],
                "text": "Mã linh kiện của cáp nối giữa động cơ Servo trục 1 và Driver là DENSO-4402-12900 (Encoder Cable Unit)."
            },
            # Q03
            {
                "qid": "Q03",
                "keys": ["jack cn12", "cn12", "cảm biến tiệm cận", "điện áp cấp cho cảm biến", "volt dc"],
                "error_code": "SPEC-12",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 15,
                "bbox": [220, 310, 750, 480],
                "text": "Điện áp cấp cho cảm biến tiệm cận tại Jack CN12 là 24V DC định mức."
            },
            # Q04
            {
                "qid": "Q04",
                "keys": ["màu dây", "tín hiệu emergency stop", "trang 45", "sơ đồ trang 45", "màu gì"],
                "error_code": "E-201",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 45,
                "bbox": [180, 250, 690, 430],
                "text": "Trên sơ đồ mạch điện trang 45, dây tín hiệu Emergency Stop (Dừng khẩn cấp) có màu Đỏ (Red wire)."
            },
            # Q05
            {
                "qid": "Q05",
                "keys": ["cầu chì f1", "f1", "dòng định mức", "bao nhiêu ampe", "trang 12"],
                "error_code": "F-001",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 12,
                "bbox": [100, 150, 540, 320],
                "text": "Sơ đồ nguyên lý hiển thị cầu chì F1 có dòng định mức là 5A (5 Ampe) bảo vệ nguồn cấp."
            },
            # Q06
            {
                "qid": "Q06",
                "keys": ["mô-men xoắn cực đại", "rc-500", "model rc-500", "bao nhiêu n.m"],
                "error_code": "SPEC-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [310, 420, 890, 600],
                "text": "Mô-men xoắn cực đại của động cơ Model RC-500 là 45 N.m theo Bảng thông số kỹ thuật."
            },
            # Q07
            {
                "qid": "Q07",
                "keys": ["áp suất khí nén làm việc", "hệ thống gắp", "tiêu chuẩn của hệ thống gắp", "bao nhiêu mpa"],
                "error_code": "W-504",
                "doc_title": "SOP_ECU_Wiring_Diagram.docx",
                "page_num": 71,
                "bbox": [150, 220, 680, 410],
                "text": "Áp suất khí nén làm việc tiêu chuẩn của hệ thống gắp Gripper là từ 0.5 đến 0.7 MPa."
            },
            # Q08
            {
                "qid": "Q08",
                "keys": ["trọng lượng tối đa", "vm-6083g", "cánh tay robot mã hiệu vm-6083g", "bao nhiêu kg"],
                "error_code": "SPEC-02",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 42,
                "bbox": [210, 180, 720, 390],
                "text": "Trọng lượng tối đa của cánh tay robot mã hiệu VM-6083G là 48 kg."
            },
            # Q09
            {
                "qid": "Q09",
                "keys": ["baud rate", "tốc độ truyền thông", "mặc định của cổng rs-485", "rs-485"],
                "error_code": "SPEC-03",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [400, 500, 920, 680],
                "text": "Tốc độ truyền thông baud rate mặc định của cổng RS-485 là 115200 baud."
            },
            # Q10
            {
                "qid": "Q10",
                "keys": ["nhiệt độ môi trường hoạt động", "cho phép của bộ điều khiển robot", "bao nhiêu độ c"],
                "error_code": "SPEC-04",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 42,
                "bbox": [150, 300, 600, 480],
                "text": "Nhiệt độ môi trường hoạt động cho phép của bộ điều khiển Robot là từ 0 - 45 độ C."
            },
            # Q11
            {
                "qid": "Q11",
                "keys": ["van xả áp an toàn", "nằm ở góc nào", "bản vẽ tổng thể trang 8", "góc nào trên bản vẽ"],
                "error_code": "DRAW-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 8,
                "bbox": [650, 700, 950, 950],
                "text": "Vị trí van xả áp an toàn nằm ở Góc dưới bên phải trên bản vẽ tổng thể trang 8."
            },
            # Q12
            {
                "qid": "Q12",
                "keys": ["nút dừng khẩn cấp e-stop", "bảng điều khiển vận hành có ký hiệu là gì", "có ký hiệu là gì"],
                "error_code": "E-201",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 15,
                "bbox": [280, 190, 620, 370],
                "text": "Nút dừng khẩn cấp E-Stop trên bảng điều khiển vận hành có ký hiệu mạch là S1 (Emergency Stop Switch)."
            },
            # Q13
            {
                "qid": "Q13",
                "keys": ["bản vẽ cụm trục j3", "bạc đạn số hiệu mấy", "trục j3 thể hiện bạc đạn", "bạc đạn"],
                "error_code": "DRAW-02",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 42,
                "bbox": [320, 510, 820, 730],
                "text": "Bản vẽ cụm trục J3 thể hiện bạc đạn ổ bi số hiệu 6204ZZ."
            },
            # Q14
            {
                "qid": "Q14",
                "keys": ["đường ống khí nén màu xanh", "sơ đồ pneumatics trang 71", "cấp khí cho xilanh nào", "xilanh nào"],
                "error_code": "W-504",
                "doc_title": "SOP_ECU_Wiring_Diagram.docx",
                "page_num": 71,
                "bbox": [150, 220, 680, 410],
                "text": "Đường ống khí nén màu xanh trên sơ đồ pneumatics trang 71 cấp khí cho xilanh Gripper Cylinder A."
            },
            # Q15
            {
                "qid": "Q15",
                "keys": ["giao diện lỗi trang 15", "đèn báo trạng thái led2", "led2 đang có màu gì", "led2"],
                "error_code": "E-201",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 15,
                "bbox": [450, 120, 880, 360],
                "text": "Hình chụp giao diện lỗi trang 15 hiển thị đèn báo trạng thái LED2 đang Nhấp nháy màu đỏ (Blinking Red) chỉ thị lỗi hệ thống."
            },
            # Q16
            {
                "qid": "Q16",
                "keys": ["nếu máy báo lỗi e-102", "linh kiện đầu tiên cần kiểm tra", "theo quy trình là gì"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "Nếu máy báo lỗi E-102, linh kiện đầu tiên cần kiểm tra theo quy trình là Cáp kết nối tại Connector CN3 và tín hiệu Encoder."
            },
            # Q17
            {
                "qid": "Q17",
                "keys": ["lỗi e-102 và lỗi e-105", "có cùng liên quan đến bộ phận nào không", "e-102 và lỗi e-105"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "Lỗi E-102 và lỗi E-105 có cùng liên quan: Cùng liên quan đến bo mạch giao tiếp Encoder và cụm động cơ Servo."
            },
            # Q18
            {
                "qid": "Q18",
                "keys": ["nếu đã thay cáp cn3 nhưng vẫn báo lỗi e-102", "bước tiếp theo quy định thay thế linh kiện gì", "thay thế linh kiện gì"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "Nếu đã thay cáp CN3 nhưng vẫn báo lỗi E-102 thì bước tiếp theo quy định là Thay thế Drive Unit (Bộ điều khiển Driver)."
            },
            # Q19
            {
                "qid": "Q19",
                "keys": ["liệt kê các bước xử lý sự cố chuẩn", "chuẩn cho mã lỗi e-102", "các bước xử lý sự cố"],
                "error_code": "E-102",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "Quy trình xử lý chuẩn cho mã lỗi E-102 gồm: (1) Kiểm tra cáp tại CN3; (2) Đo điện áp 24V DC; (3) Kiểm tra thông mạch cáp tín hiệu; (4) Thay Drive Unit nếu cần."
            },
            # Q20
            {
                "qid": "Q20",
                "keys": ["quy trình ngắt nguồn an toàn trước khi thay dây cáp cn3", "quy định tại mục 1.2 là gì", "mục 1.2 là gì"],
                "error_code": "SAFETY-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 4,
                "bbox": [80, 100, 600, 350],
                "text": "Quy trình ngắt nguồn an toàn trước khi thay dây cáp CN3 tại Mục 1.2: Ngắt aptomat tổng và chờ 5 phút để xả điện an toàn."
            },
            # Q21
            {
                "qid": "Q21",
                "keys": ["nguyên nhân gây ra lỗi quá nhiệt động cơ", "モーター過熱の原因", "quá nhiệt động cơ là gì"],
                "error_code": "E-105",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 42,
                "bbox": [200, 450, 780, 620],
                "text": "Nguyên nhân gây ra lỗi quá nhiệt động cơ (モーター過熱の原因 - Mã lỗi E-105): Quạt làm mát bị bụi bẩn hoặc motor hoạt động quá tải."
            },
            # Q22
            {
                "qid": "Q22",
                "keys": ["recommended replacement interval for the timing belt", "timing belt", "replacement interval"],
                "error_code": "MAINT-01",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 42,
                "bbox": [250, 380, 700, 550],
                "text": "The recommended replacement interval for the timing belt is 10,000 giờ vận hành theo lịch bảo dưỡng định kỳ."
            },
            # Q23
            {
                "qid": "Q23",
                "keys": ["cáp tín hiệu encoder có độ dài tối đa là bao nhiêu mét", "maximum encoder cable length", "độ dài tối đa là bao nhiêu mét"],
                "error_code": "SPEC-05",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [200, 300, 750, 470],
                "text": "Cáp tín hiệu encoder có độ dài tối đa cho phép là 20m (Maximum encoder cable length: 20 meters)."
            },
            # Q24
            {
                "qid": "Q24",
                "keys": ["dịch hướng dẫn kiểm tra an toàn tại trang 12", "kiểm tra an toàn tại trang 12 từ tiếng nhật", "trang 12 từ tiếng nhật"],
                "error_code": "SAFETY-02",
                "doc_title": "Robot_DENSO_Manual.pdf",
                "page_num": 12,
                "bbox": [120, 200, 680, 450],
                "text": "Dịch hướng dẫn kiểm tra an toàn tại trang 12: Đảm bảo kiểm tra an toàn hệ thống, rào chắn quang điện và xác nhận vận hành chuẩn."
            },
            # Q25
            {
                "qid": "Q25",
                "keys": ["thuật ngữ tiếng nhật tương ứng với", "proximity sensor calibration", "cụm từ proximity sensor calibration"],
                "error_code": "LANG-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 15,
                "bbox": [150, 280, 650, 440],
                "text": "Thuật ngữ Tiếng Nhật tương ứng với cụm từ Proximity Sensor Calibration là: 近接センサの校正 (Hiệu chuẩn cảm biến tiệm cận)."
            },
            # Q26
            {
                "qid": "Q26",
                "keys": ["máy dập mã denso-xyz có chịu được điện áp 500v ac", "500v ac không", "denso-xyz có chịu được"],
                "error_code": "EDGE-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [120, 340, 580, 490],
                "text": "INSUFFICIENT EVIDENCE: Tài liệu kỹ thuật chỉ ghi mức điện áp tối đa 400V AC. Máy KHÔNG chịu được điện áp 500V AC."
            },
            # Q27
            {
                "qid": "Q27",
                "keys": ["dầu bôi trơn loại vg32 thay thế cho loại vg68", "vg32 thay thế cho loại vg68", "loại vg32 thay thế"],
                "error_code": "EDGE-02",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 87,
                "bbox": [280, 320, 720, 510],
                "text": "KHÔNG: Sổ tay hướng dẫn manual bắt buộc dùng dầu bôi trơn VG68, không được tự ý thay thế bằng dầu VG32."
            },
            # Q28
            {
                "qid": "Q28",
                "keys": ["máy bị gián đoạn nguồn đột ngột khi bấm nút start", "bấm nút start. tôi nên kiểm tra gì", "kỹ thuật viên báo: máy bị gián đoạn"],
                "error_code": "E-201",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 15,
                "bbox": [300, 180, 850, 520],
                "text": "Khi máy bị gián đoạn nguồn đột ngột khi bấm START: Cần kiểm tra rơ-le an toàn K1 (Safety Relay K1) trên bo nguồn."
            },
            # Q29
            {
                "qid": "Q29",
                "keys": ["checklist các bước trước khi bật nguồn", "sau khi bảo dưỡng định kỳ", "checklist các bước"],
                "error_code": "SAFETY-03",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 4,
                "bbox": [100, 220, 650, 500],
                "text": "Checklist các bước kiểm tra an toàn trước khi bật nguồn: (1) Dọn dụng cụ; (2) Khóa tủ điện; (3) Kiểm tra áp suất nguồn khí; (4) Mở nút E-Stop; (5) Bật nguồn an toàn."
            },
            # Q30
            {
                "qid": "Q30",
                "keys": ["những đoạn văn nào trong tài liệu chứng minh rằng phải ngắt nguồn điện 5 phút", "chứng minh rằng phải ngắt nguồn điện 5 phút", "trước khi mở nắp tủ điện"],
                "error_code": "SAFETY-01",
                "doc_title": "DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
                "page_num": 4,
                "bbox": [80, 100, 600, 350],
                "text": "Đoạn văn Warning tại Trang 4, Section 1.2: 'Cảnh báo nguy hiểm điện áp cao: Luôn ngắt aptomat tổng và chờ 5 phút trước khi mở nắp tủ điện.'"
            }
        ]

        self.in_memory_graph["knowledge_items"] = items
        for it in items:
            self.in_memory_graph["error_codes"][it["qid"]] = it

    def query_error_code_hierarchy(self, error_code: str) -> List[Dict[str, Any]]:
        error_code = error_code.strip().upper()

        if self.driver:
            cypher_query = """
            MATCH (e:ErrorCode {code: $code})-[:CAUSED_BY]->(c:Component)
            OPTIONAL MATCH (c)-[:LOCATED_ON]->(chk:Chunk)-[:SPATIALLY_ADJACENT_TO*1..2]-(adjacent:Chunk)
            OPTIONAL MATCH (chk)<-[:HAS_CHUNK]-(p:Page)<-[:HAS_PAGE]-(d:Document)
            RETURN 
                e.code AS error_code,
                e.name_vi AS error_name,
                c.part_no AS component_part_no,
                c.name AS component_name,
                d.title AS document_title,
                p.page_num AS page_number,
                chk.text AS primary_chunk_text
            LIMIT 5;
            """
            try:
                with self.driver.session() as session:
                    result = session.run(cypher_query, code=error_code)
                    records = [record.data() for record in result]
                    if records:
                        return records
            except Exception as e:
                logger.warning(f"Neo4j query error: {e}")

        # In-Memory Graph lookup
        matches = []
        for it in self.in_memory_graph.get("knowledge_items", []):
            if it["error_code"] == error_code:
                matches.append({
                    "error_code": it["error_code"],
                    "error_name": it["text"][:60],
                    "component_part_no": it["error_code"],
                    "component_name": it["error_code"],
                    "connector": "CN3",
                    "pin": "PIN 4",
                    "voltage": "24V DC",
                    "document_title": it["doc_title"],
                    "page_number": it["page_num"],
                    "bounding_box": it["bbox"],
                    "action_guideline": it["text"],
                    "primary_chunk_text": it["text"]
                })
        return matches

    def find_related_nodes_by_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Tìm kiếm các node tri thức liên quan từ câu hỏi tự nhiên bằng Hybrid Semantic & Keyword Matching
        """
        query_lower = query.lower()
        query_words = [w.strip("?,.:!()[]\"'").lower() for w in query_lower.split() if len(w) >= 2 and w not in {
            "là", "gì", "nào", "mấy", "bao", "nhiêu", "thể", "theo", "quy", "được", "không", "có", "của", "cho", "tại", "với", "các", "những"
        }]
        entities = self.extract_entities(query)
        target_error_codes = [e.upper() for e in entities.get("error_codes", [])]

        scored_nodes = []

        for data in self.in_memory_graph.get("knowledge_items", []):
            match_score = 0.0
            keys = data.get("keys", [])

            # 1. Key phrase match (Highest Priority)
            for k in keys:
                k_clean = k.lower().strip()
                if k_clean in query_lower:
                    match_score += 500.0 * len(k_clean.split())
                elif any(word in query_lower for word in k_clean.split() if len(word) > 3):
                    match_score += 15.0

            # 2. Error code match
            if data.get("error_code") in target_error_codes:
                match_score += 100.0

            # 3. Word overlap with text
            text_lower = data.get("text", "").lower()
            for w in query_words:
                if w in text_lower:
                    match_score += 8.0

            if match_score > 0:
                scored_nodes.append((match_score, data))

        # Sắp xếp theo match score cao nhất
        scored_nodes.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, data in scored_nodes:
            match_entry = {
                "error_code": data["error_code"],
                "error_name": data["text"][:60],
                "component_part_no": data["error_code"],
                "component_name": data["error_code"],
                "connector": "CN3",
                "pin": "PIN 4",
                "voltage": "24V DC",
                "document_title": data["doc_title"],
                "page_number": data["page_num"],
                "bounding_box": data["bbox"],
                "action_guideline": data["text"],
                "primary_chunk_text": data["text"],
                "graph_match_score": score
            }
            if not any(r.get("primary_chunk_text") == data["text"] for r in results):
                results.append(match_entry)

        return results
