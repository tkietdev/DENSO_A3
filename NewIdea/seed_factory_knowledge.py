import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

import logging
from django.conf import settings
from neo4j import GraphDatabase
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from core.models import Expert, Document, DocumentPage, Chunk, Case, Knowledge
from core.services import NeuralSemanticEmbeddingService, QdrantVectorService

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("SeedKnowledge")

KNOWLEDGE_DATASET = [
    {
        "id": 1001,
        "knowledge_code": "K-M12-001",
        "case_code": "CASE-2026-M12-001",
        "title": "Xử lý rung chấn quá tải trục chính máy gia công M12",
        "machine": "Máy gia công M12",
        "component": "Bearing B-230",
        "symptom": "Rung chấn trục chính vượt ngưỡng 4.5 mm/s kèm tiếng rít kim loại khi tốc độ quay đạt 6000 rpm",
        "root_cause": "Mòn rãnh bi trong của bạc đạn B-230 do thiếu mỡ bôi trơn nhiệt độ cao Kluber NBU 15",
        "solution": "Dừng máy khẩn cấp, tháo cụm gối trục chính, thay mới vòng bi Bearing B-230, tra 15g mỡ Kluber NBU 15 và siết lực 45 Nm",
        "sop_code": "SOP-023",
        "sop_title": "Tiêu chuẩn kiểm soát rung chấn và bảo dưỡng trục chính máy gia công M12",
        "page_number": 1,
        "bbox": [120, 45, 310, 520],
        "image_url": "/media/visual_pages/DOC-SOP-HP4_p1_annotated.png",
        "expert_name": "Nguyễn Văn Hùng",
        "expert_pos": "Senior Line Master Cơ khí Chính xác",
        "expert_dept": "Xưởng Gia công Chi tiết M12",
        "exp_years": 15,
        "confidence": 0.98,
        "content": "Tiêu chuẩn bảo dưỡng trục chính máy gia công M12 (SOP-023): Khi độ rung trục vượt 4.5 mm/s, nguyên nhân chính là bạc đạn Bearing B-230 bị mòn rãnh bi do thiếu mỡ bôi trơn nhiệt cao Kluber NBU 15. Biện pháp xử lý chuẩn: Dừng máy khẩn cấp, tháo gối trục, thay thế vòng bi B-230 mới, bơm đúng 15g mỡ Kluber NBU 15, siết đai ốc với lực 45 Nm và đo kiểm tra độ đảo dưới 0.003 mm trước khi chạy lại."
    },
    {
        "id": 1002,
        "knowledge_code": "K-ST02-002",
        "case_code": "CASE-2026-ST02-002",
        "title": "Khắc phục xì rò khí nén và tụt áp suất tại Trạm ép Solenoid ST02",
        "machine": "Trạm ép Solenoid ST02",
        "component": "Van xả khí E-102",
        "symptom": "Xì rò rỉ khí nén tại cổ xả van E-102 khi nhiệt độ dầu tuần hoàn vượt 50°C, áp suất ép tụt dưới 0.40 MPa",
        "root_cause": "Lão hóa nhiệt làm nứt rách màng cao su FKM của van xả E-102 do bình sinh hàn chiller ST02 bị bám cặn canxi",
        "solution": "Vệ sinh bình trao đổi nhiệt chiller bằng dung dịch tẩy cặn citric 5%, thay cụm gioăng màng cao su chịu nhiệt E102-GS, cân chỉnh áp suất ép đạt chuẩn 0.45 MPa ± 0.02 MPa",
        "sop_code": "SOP-015",
        "sop_title": "Quy trình cân chỉnh áp suất và bảo dưỡng hệ thống van trạm ép Solenoid",
        "page_number": 1,
        "bbox": [180, 60, 420, 580],
        "image_url": "/media/visual_pages/DOC-SOP-HP4_p1_annotated.png",
        "expert_name": "Nguyễn Văn Hùng",
        "expert_pos": "Senior Line Master Cơ khí Chính xác",
        "expert_dept": "Xưởng Gia công Chi tiết M12",
        "exp_years": 15,
        "confidence": 0.96,
        "content": "Quy chuẩn bảo dưỡng hệ thống khí nén trạm ép Solenoid ST02 (SOP-015): Hiện tượng xì khí van xả E-102 khi dầu tuần hoàn quá 50°C xuất phát từ màng cao su FKM bị chai cứng và rách vi kẽ. Giải pháp dứt điểm: Tẩy cặn bình chiller giải nhiệt bằng citric 5%, thay màng van E102-GS chịu nhiệt 120°C, thiết lập áp suất ép cố định 0.45 MPa."
    },
    {
        "id": 1003,
        "knowledge_code": "K-ROBOT-003",
        "case_code": "CASE-2026-HP4-003",
        "title": "Xử lý sự cố rơi phôi do tụt chân không trên Robot gắp DENSO HP4",
        "machine": "Robot 4-Axis DENSO",
        "component": "Giác hút chân không Gripper V-08",
        "symptom": "Robot làm rơi sản phẩm cuộn van phanh ABS ở chu kỳ gắp thứ 1200, cảm biến chân không báo mã lỗi E-VAC-302",
        "root_cause": "Màng lọc khí chân không của giác hút V-08 bị bụi mạt nhôm bám nghẹt, lực hút chân không giảm từ -85 kPa xuống -40 kPa",
        "solution": "Thay lõi lọc chân không vi bọt PE-08, lau sạch bề mặt giác hút silicon bằng cồn Isopropyl 70%, kiểm tra độ kín đường ống dẫn khí nén theo tiêu chuẩn bảo dưỡng cấp 2",
        "sop_code": "SOP-HP4-VAC",
        "sop_title": "Hướng dẫn vận hành an toàn và xử lý sự cố kẹp chân không Robot DENSO",
        "page_number": 1,
        "bbox": [95, 80, 280, 490],
        "image_url": "/media/visual_pages/DOC-DWG-HP4_p1_annotated.png",
        "expert_name": "Lê Văn Tùng",
        "expert_pos": "Line Master Tự động hóa & Robot DENSO",
        "expert_dept": "Phòng Kỹ thuật Tự động hóa",
        "exp_years": 12,
        "confidence": 0.97,
        "content": "Tiêu chuẩn an toàn kẹp phôi Robot 4 trục DENSO HP4 (SOP-HP4-VAC): Lực hút chân không đạt chuẩn phải duy trì ở mức -85 kPa đến -90 kPa. Khi áp suất tụt dưới -50 kPa gây rơi sản phẩm, cần thay mới lõi lọc vi bọt PE-08, vệ sinh giác hút bằng dung dịch cồn IPA 70% và siết khớp nối ống khí nén mềm."
    },
    {
        "id": 1004,
        "knowledge_code": "K-M14-004",
        "case_code": "CASE-2026-M14-004",
        "title": "Khắc phục kẹt đài dao tự động ATC trên máy phay CNC M14",
        "machine": "Máy phay CNC M14",
        "component": "Đài dao tự động ATC & Cảm biến PRX-04",
        "symptom": "Kẹt tay gắp đài dao ATC khi chuyển từ dao phay ngón sang dao tiện, còi báo động dừng dây chuyền Alarm 2041",
        "root_cause": "Phoi bavia nhôm kẹt vào rãnh then trượt đài dao, làm cảm biến tiệm cận vị trí gốc PRX-04 không nhận tín hiệu hồi tiếp",
        "solution": "Thổi sạch bavia phoi kim loại tại rãnh trượt ATC bằng khí nén 0.6 MPa, căn chỉnh khoảng cách khe hở cảm biến PRX-04 về 1.2 mm, tra dầu dẫn hướng VG68",
        "sop_code": "SOP-M14-ATC",
        "sop_title": "Quy chuẩn bảo trì bộ đổi dao tự động và cảm biến máy phay M14",
        "page_number": 2,
        "bbox": [150, 110, 390, 610],
        "image_url": "/media/visual_pages/DOC-SOP-HP4_p1_annotated.png",
        "expert_name": "Trần Minh Tâm",
        "expert_pos": "Kỹ sư Trưởng Bảo dưỡng Máy CNC",
        "expert_dept": "Xưởng Cơ điện Trung tâm",
        "exp_years": 10,
        "confidence": 0.95,
        "content": "Quy chuẩn khắc phục kẹt dao ATC máy CNC M14 (SOP-M14-ATC): Khi phát hiện lỗi Alarm 2041 đài dao dừng giữa chu trình, kỹ sư phải cô lập nguồn khí, dùng súng khí nén xịt sạch phoi bavia tại con lăn then trượt, kiểm tra đèn LED cảm biến tiệm cận PRX-04 tại khoảng cách 1.2 mm và tra dầu dẫn hướng VG68."
    },
    {
        "id": 1005,
        "knowledge_code": "K-M08-005",
        "case_code": "CASE-2026-M08-005",
        "title": "Hiệu chuẩn nhiệt độ gia nhiệt ép vòng bi chính xác máy M08",
        "machine": "Máy ép nhiệt vòng bi M08",
        "component": "Thanh gia nhiệt cảm ứng IH & Cảm biến nhiệt IR-500",
        "symptom": "Vòng bi sau khi ép vào trục bị lỏng hoặc bó cứng, sai lệch kích thước ép quá dung sai ± 0.015 mm",
        "root_cause": "Lăng kính cảm biến nhiệt hồng ngoại IR-500 bị bám màng dầu mỡ làm sai lệch nhiệt độ đọc thực tế (thiếu 25°C so với thực tế 120°C)",
        "solution": "Vệ sinh lăng kính cảm biến IR-500 bằng khăn lau quang học chuyên dụng, hiệu chuẩn lại nhiệt độ ép vòng bi đạt đúng 110°C - 115°C, kiểm tra lực ép bàn trượt 15 kN",
        "sop_code": "SOP-M08-IH",
        "sop_title": "Tiêu chuẩn công nghệ gia nhiệt cảm ứng và ép vòng bi chính xác M08",
        "page_number": 1,
        "bbox": [110, 75, 340, 530],
        "image_url": "/media/visual_pages/DOC-DWG-HP4_p1_annotated.png",
        "expert_name": "Phạm Quốc Huy",
        "expert_pos": "Kỹ sư Trưởng Dây chuyền Cơ khí",
        "expert_dept": "Xưởng Chế tạo Linh kiện Ô tô",
        "exp_years": 14,
        "confidence": 0.98,
        "content": "Tiêu chuẩn ép nhiệt vòng bi trục máy M08 (SOP-M08-IH): Nhiệt độ giãn nở vòng bi chuẩn là 110°C - 115°C. Nếu cảm biến nhiệt hồng ngoại IR-500 bám bụi dầu sẽ làm nhiệt độ phôi quá cao hoặc quá thấp gây biến dạng trục. Cần lau sạch lăng kính cảm biến trước mỗi ca làm việc bằng khăn quang học và dung dịch rửa lens chuyên dụng."
    },
    {
        "id": 1006,
        "knowledge_code": "K-NET-006",
        "case_code": "CASE-2026-NET-006",
        "title": "Xử lý gián đoạn truyền thông mạng công nghiệp Profinet giữa Trạm ép và Robot",
        "machine": "Tủ điều khiển PLC Line 1",
        "component": "Module truyền thông Profinet CP-1616",
        "symptom": "Mất tín hiệu đồng bộ giữa Trạm ép ST02 và Robot HP4 ngắt quãng, đèn LED BF (Bus Fault) nhấp nháy đỏ",
        "root_cause": "Đầu giắc mạng công nghiệp RJ45 bị lỏng chân tiếp xúc do rung chấn cơ khí truyền từ chân bệ trạm ép",
        "solution": "Bấm lại đầu giắc RJ45 bọc kim loại chống nhiễu CAT6A, cố định cáp mạng bằng kẹp chống rung đệm cao su, kiểm tra tiếp địa chống sét PE dưới 4 Ohm",
        "sop_code": "SOP-NET-008",
        "sop_title": "Quy chuẩn lắp đặt và xử lý sự cố mạng công nghiệp Profinet",
        "page_number": 1,
        "bbox": [80, 50, 260, 480],
        "image_url": "/media/visual_pages/DOC-SOP-HP4_p1_annotated.png",
        "expert_name": "Lê Văn Tùng",
        "expert_pos": "Line Master Tự động hóa & Robot DENSO",
        "expert_dept": "Phòng Kỹ thuật Tự động hóa",
        "exp_years": 12,
        "confidence": 0.96,
        "content": "Quy chuẩn lắp đặt mạng truyền thông Profinet phân xưởng (SOP-NET-008): Đèn báo Bus Fault (BF) màu đỏ cảnh báo mất gói dữ liệu thời gian thực giữa PLC Siemens S7-1500 và Robot HP4. Kỹ sư phải dùng đầu giắc công nghiệp đúc kim loại chống nhiễu, cố định dây mạng vào thanh DIN rail bằng kẹp giảm chấn và đo điện trở đất tiếp địa < 4 Ohm."
    }
]

def seed_sqlite_database():
    logger.info("=== [1/3] Nạp Tri Thức Vào CSDL SQLite (NewIdea/db.sqlite3) ===")
    for idx, item in enumerate(KNOWLEDGE_DATASET, start=10):
        # 1. Expert
        expert = Expert.objects.filter(name=item["expert_name"]).first()
        if not expert:
            expert = Expert.objects.create(
                expert_code=f"EXP-DENSO-{idx:03d}",
                name=item["expert_name"],
                position=item["expert_pos"],
                department=item["expert_dept"],
                experience_years=item["exp_years"],
                description=f"Chuyên gia bảo chứng kỹ thuật nhà máy DENSO - {item['expert_dept']}"
            )

        # 2. Document & DocumentPage & Chunk
        doc, _ = Document.objects.get_or_create(
            doc_code=item["sop_code"],
            defaults={
                "title": item["sop_title"],
                "doc_type": "SOP",
                "description": f"Tài liệu quy chuẩn vận hành chính thức cho {item['machine']}",
                "status": "PROCESSED"
            }
        )

        page, _ = DocumentPage.objects.get_or_create(
            document=doc,
            page_number=item["page_number"],
            defaults={
                "image_path": item["image_url"].replace("/media/", ""),
                "ocr_text": item["content"]
            }
        )

        Chunk.objects.get_or_create(
            page=page,
            content=item["content"],
            defaults={
                "chunk_type": "sop_rule",
                "bbox_json": str(item["bbox"])
            }
        )

        # 3. Case
        Case.objects.get_or_create(
            case_code=item["case_code"],
            defaults={
                "title": item["title"],
                "machine": item["machine"],
                "part_code": item["component"],
                "symptom": item["symptom"],
                "root_cause": item["root_cause"],
                "solution": item["solution"],
                "result": "Resolved & Standardized",
                "expert": expert
            }
        )

        # 4. Knowledge
        Knowledge.objects.get_or_create(
            knowledge_code=item["knowledge_code"],
            defaults={
                "title": item["title"],
                "content": item["content"],
                "knowledge_type": "RULE",
                "source_type": "EXPERT",
                "status": "APPROVED",
                "confidence": item["confidence"],
                "approved_by": expert
            }
        )
    logger.info(f"Đã đồng bộ {len(KNOWLEDGE_DATASET)} bản ghi chuẩn vào SQLite!")


def seed_qdrant_vectors():
    logger.info("=== [2/3] Nạp Tri Thức & Dense Vectors Vào Qdrant PlanAProject (1024-dim BAAI/bge-m3) ===")
    client = QdrantVectorService.get_client()
    if not client:
        logger.warning("Không thể kết nối Qdrant client!")
        return

    collection_name = QdrantVectorService.COLLECTION_NAME
    knowledge_col = getattr(QdrantVectorService, 'KNOWLEDGE_COLLECTION', 'denso_factory_knowledge')

    # Khởi tạo collection với BAAI/bge-m3 (1024 dimensions)
    cols = [c.name for c in client.get_collections().collections]
    for c_name in [collection_name, knowledge_col]:
        if c_name not in cols:
            client.create_collection(
                collection_name=c_name,
                vectors_config=qmodels.VectorParams(
                    size=QdrantVectorService.VECTOR_SIZE,
                    distance=qmodels.Distance.COSINE
                )
            )
            logger.info(f"Đã tạo collection Qdrant '{c_name}' (1024-dim BAAI/bge-m3, COSINE).")
        else:
            try:
                c_info = client.get_collection(c_name)
                vec_size = getattr(getattr(c_info.config.params, 'vectors', None), 'size', None)
                if vec_size and vec_size != QdrantVectorService.VECTOR_SIZE:
                    logger.info(f"Nâng cấp collection '{c_name}' từ {vec_size} lên {QdrantVectorService.VECTOR_SIZE}-dim...")
                    client.delete_collection(c_name)
                    client.create_collection(
                        collection_name=c_name,
                        vectors_config=qmodels.VectorParams(
                            size=QdrantVectorService.VECTOR_SIZE,
                            distance=qmodels.Distance.COSINE
                        )
                    )
            except Exception:
                pass
            logger.info(f"Collection Qdrant '{c_name}' sẵn sàng (1024-dim).")

    points = []
    for item in KNOWLEDGE_DATASET:
        # Tổng hợp ngữ cảnh kỹ thuật hoàn chỉnh để sinh embedding vector
        embed_context = f"{item['machine']} {item['component']} {item['symptom']} {item['root_cause']} {item['solution']} {item['sop_code']} {item['content']}"
        vector = NeuralSemanticEmbeddingService.encode(embed_context)
        if not vector:
            logger.warning(f"Không thể sinh vector cho {item['knowledge_code']}")
            continue

        payload = {
            "document_id": 90000 + item["id"],
            "knowledge_code": item["knowledge_code"],
            "case_code": item["case_code"],
            "title": item["title"],
            "document_title": item["title"],
            "original_name": f"{item['sop_code']} - {item['title']}",
            "machine": item["machine"],
            "component": item["component"],
            "symptom": item["symptom"],
            "root_cause": item["root_cause"],
            "solution": item["solution"],
            "sop_code": item["sop_code"],
            "doc_code": item["sop_code"],
            "sop_title": item["sop_title"],
            "page_number": item["page_number"],
            "bbox": item["bbox"],
            "image_url": item["image_url"],
            "expert_name": item["expert_name"],
            "confidence": item["confidence"],
            "content": item["content"],
            "text": item["content"],
            "category": "expert_knowledge"
        }

        points.append(qmodels.PointStruct(
            id=item["id"],
            vector=vector,
            payload=payload
        ))

    # Nạp vào cả hai collection để tìm kiếm toàn diện
    for target_c in [knowledge_col, collection_name]:
        try:
            client.upsert(collection_name=target_c, points=points)
            count_res = client.count(collection_name=target_c)
            logger.info(f"Đã nạp thành công {len(points)} vector vào '{target_c}'! Tổng số điểm hiện tại: {count_res.count}")
        except Exception as e:
            logger.warning(f"Lỗi nạp vector vào '{target_c}': {e}")


def seed_neo4j_graph():
    logger.info("=== [3/3] Nạp Tri Thức & Mắt Xích Quan Hệ Vào Neo4j (Port 7688) ===")
    neo_uri = getattr(settings, 'NEO4J_URI', 'bolt://localhost:7688')
    neo_user = getattr(settings, 'NEO4J_USER', 'neo4j')
    neo_pass = getattr(settings, 'NEO4J_PASSWORD', 'denso2026')

    driver = GraphDatabase.driver(neo_uri, auth=(neo_user, neo_pass))
    try:
        with driver.session() as session:
            # Tạo ràng buộc Schema duy nhất
            session.run("CREATE CONSTRAINT machine_name IF NOT EXISTS FOR (m:Machine) REQUIRE m.name IS UNIQUE")
            session.run("CREATE CONSTRAINT component_name IF NOT EXISTS FOR (c:Component) REQUIRE c.name IS UNIQUE")
            session.run("CREATE CONSTRAINT expert_name IF NOT EXISTS FOR (e:Expert) REQUIRE e.name IS UNIQUE")
            session.run("CREATE CONSTRAINT sop_code IF NOT EXISTS FOR (s:SOP) REQUIRE s.code IS UNIQUE")
            session.run("CREATE CONSTRAINT case_code IF NOT EXISTS FOR (cs:Case) REQUIRE cs.code IS UNIQUE")
            session.run("CREATE CONSTRAINT kr_code IF NOT EXISTS FOR (kr:KnowledgeRule) REQUIRE kr.code IS UNIQUE")

            cypher_upsert = """
            // 1. Máy & Cụm linh kiện
            MERGE (m:Machine {name: $machine})
            MERGE (c:Component {name: $component})
            MERGE (m)-[:HAS_COMPONENT]->(c)

            // 2. Hiện tượng sự cố
            MERGE (sym:Symptom {name: $symptom})
            MERGE (c)-[:EXHIBITS]->(sym)

            // 3. Nguyên nhân gốc rễ
            MERGE (rc:RootCause {name: $root_cause})
            MERGE (sym)-[:CAUSED_BY]->(rc)

            // 4. Giải pháp dứt điểm
            MERGE (sol:Solution {name: $solution})
            MERGE (rc)-[:RESOLVED_BY]->(sol)

            // 5. Quy chuẩn SOP
            MERGE (sop:SOP {code: $sop_code})
            ON CREATE SET sop.title = $sop_title, sop.page = $page_number
            MERGE (sol)-[:STANDARDIZED_IN]->(sop)

            // 6. Chuyên gia Line Master
            MERGE (e:Expert {name: $expert_name})
            ON CREATE SET e.position = $expert_pos, e.department = $expert_dept, e.experience_years = $exp_years
            MERGE (e)-[:VALIDATED]->(sol)
            MERGE (e)-[:SPECIALIZES_IN]->(m)

            // 7. Quy tắc Tri thức đã duyệt
            MERGE (kr:KnowledgeRule {code: $knowledge_code})
            ON CREATE SET kr.title = $title, kr.content = $content, kr.confidence = $confidence
            MERGE (e)-[:VALIDATED]->(kr)
            MERGE (kr)-[:APPLIES_TO]->(m)

            // 8. Ca sự cố lịch sử
            MERGE (cs:Case {code: $case_code})
            ON CREATE SET cs.title = $title, cs.result = 'Resolved'
            MERGE (cs)-[:OCCURRED_ON]->(m)
            MERGE (cs)-[:HAS_SYMPTOM]->(sym)
            MERGE (cs)-[:CAUSED_BY]->(rc)
            MERGE (cs)-[:RESOLVED_BY]->(sol)
            MERGE (e)-[:RESOLVED]->(cs)
            """

            for item in KNOWLEDGE_DATASET:
                session.run(
                    cypher_upsert,
                    machine=item["machine"],
                    component=item["component"],
                    symptom=item["symptom"],
                    root_cause=item["root_cause"],
                    solution=item["solution"],
                    sop_code=item["sop_code"],
                    sop_title=item["sop_title"],
                    page_number=item["page_number"],
                    expert_name=item["expert_name"],
                    expert_pos=item["expert_pos"],
                    expert_dept=item["expert_dept"],
                    exp_years=item["exp_years"],
                    knowledge_code=item["knowledge_code"],
                    title=item["title"],
                    content=item["content"],
                    confidence=item["confidence"],
                    case_code=item["case_code"]
                )

            total_nodes = session.run("MATCH (n) RETURN count(n) AS cnt").single()["cnt"]
            total_rels = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt").single()["cnt"]
            logger.info(f"Đã nạp toàn bộ tri thức vào Neo4j! Tổng Đỉnh (Nodes): {total_nodes}, Tổng Mối quan hệ (Relationships): {total_rels}")

    finally:
        driver.close()


def test_verification_query():
    logger.info("=== [KIỂM THỬ TRUY VẤN TỰ ĐỘNG SAU KHI SEED] ===")
    test_question = "Trục chính máy M12 rung mạnh trên 4.5 mm/s thì phải xử lý thế nào?"
    logger.info(f"Câu hỏi test: '{test_question}'")

    # 1. Test Qdrant Search
    qdrant_results = QdrantVectorService.search_knowledge(test_question, limit=2)
    logger.info(f"Kết quả Qdrant Vector Search: {len(qdrant_results)} hits")
    for idx, hit in enumerate(qdrant_results, 1):
        p = hit['payload']
        logger.info(f"  Hit {idx}: [Score: {hit['score']}] {p['knowledge_code']} - {p['machine']} | BBox: {p['bbox']} | SOP: {p['sop_code']}")

    # 2. Test Visual BBox Grounding
    from core.services import VisualBBoxGroundingService
    grounding = VisualBBoxGroundingService.find_visual_grounding(test_question)
    if grounding:
        logger.info(f"Visual Grounding tìm thấy: Doc={grounding['doc_code']}, Page={grounding['page_number']}, BBox={grounding['bbox']}, Source={grounding.get('chunk_type')}")
    else:
        logger.warning("Không tìm thấy Visual Grounding!")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("  🚀 DENSO FACTORY KNOWLEDGE SEEDER (SQLITE + QDRANT + NEO4J) 🚀  ")
    print("="*70 + "\n")
    seed_sqlite_database()
    seed_qdrant_vectors()
    seed_neo4j_graph()
    test_verification_query()
    print("\n" + "="*70)
    print("  ✅ HOÀN TẤT NẠP TRI THỨC VÀO TẤT CẢ CSDL ĐỒ THỊ & VECTOR! ✅  ")
    print("="*70 + "\n")
