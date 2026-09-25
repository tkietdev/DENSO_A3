# DENSO ZERO-ERROR KNOWLEDGE COPILOT (NEWIDEA APPLICATION)
## Hệ Thống Chat Kỹ Thuật Hai Chiều (Operator & Expert) & Động Cơ 5 Lớp Kiểm Chứng An Toàn Công Nghiệp

Ứng dụng độc lập hoàn chỉnh triển khai trong thư mục `NewIdea/` giải quyết triệt để bài toán:
> **"Nói có sách, mách có BBox, không bao giờ phỏng đoán mò (Zero-Guessing), và tự động bóc tách tri thức Chuyên gia đưa thẳng vào Neo4j Knowledge Graph."**

---

## 1. Kiến Trúc 5 Lớp Kiểm Chứng Không-Sai-Lệch (Zero-Error Funnel)

```
                  [ CÂU HỎI KỸ THUẬT TỪ SHOPFLOOR ]
                                  │
                                  ▼
[LỚP 1: TRUY VẾT QUAN HỆ ĐỒ THỊ CỨNG (NEO4J DETERMINISTIC GRAPH)]
 • Khóa cứng mắt xích nhân quả thực tế:
   Machine ➔ Component ➔ Symptom ➔ RootCause ➔ Solution ➔ SOP.
 • Loại bỏ 100% rủi ro nhầm lẫn giữa các đời máy hoặc linh kiện.
                                  │
                                  ▼
[LỚP 2: RÀNG BUỘC BẰNG CHỨNG THỊ GIÁC (VISUAL BOUNDING BOX GROUNDING)]
 • "Nói có sách, mách có BBox": Chỉ dẫn Mã tài liệu + Số trang + Tọa độ BBox [ymin, xmin, ymax, xmax].
 • Canvas hiển thị trực quan bản vẽ / trang SOP gốc để kỹ sư tự mắt kiểm chứng.
                                  │
                                  ▼
[LỚP 3: CHỐT CHẶN NGƯỠNG TIN CẬY CAO (STRICT CONFIDENCE GATING ≥ 85%)]
 • Cross-Encoder Neural Reranker soi kỹ từng từ và ngữ cảnh.
 • Ngưỡng an toàn tối thiểu: ≥ 85%. Dưới ngưỡng này: Không bao giờ phỏng đoán.
                                  │
                                  ▼
[LỚP 4: CƠ CHẾ BẢO VỆ FAIL-SAFE & KNOWLEDGE GAP (ROUTING CHUYÊN GIA)]
 • Nếu câu hỏi mới / chưa chắc chắn: Tự động kích hoạt còi báo động FAIL-SAFE.
 • Tự động tạo Ticket thắc mắc và gửi chuông thông báo đỏ cho Chuyên gia phụ trách dòng máy đó.
                                  │
                                  ▼
[LỚP 5: CHUYÊN GIA CON NGƯỜI KÝ DUYỆT (HUMAN-IN-THE-LOOP & BÓC TÁCH NEO4J)]
 • Chuyên gia nhận chuông báo, mở Khung Chat Chuyên Biệt.
 • Chuyên gia vừa có thể tra cứu với AI, vừa có khung giải đáp hiện trường.
 • Khi bấm nút [TRẢ LỜI CÂU HỎI ĐANG THẮC MẮC (LƯU VÀO NEO4J)]:
   AI bóc tách Machine, Component, Symptom, RootCause, Solution, SOP
   và thực thi câu lệnh Cypher MERGE trực tiếp vào Neo4j!
```

---

## 2. Chi Tiết Đồ Thị Tri Thức Neo4j (Ontology Nodes & Relationships)

Hệ thống lưu trữ và truy vết tri thức nhà máy DENSO thông qua CSDL đồ thị **Neo4j** (chạy độc lập tại cổng Bolt `7688` & Web Browser `http://localhost:7475/`).

### 2.1. Sơ Đồ Cấu Trúc Đồ Thị Tri Thức (Mermaid Graph Schema)

```mermaid
graph TD
    M["Machine (Máy / Trạm công nghệ)"] -->|HAS_COMPONENT| C["Component (Cụm linh kiện / Chi tiết cơ điện)"]
    C -->|EXHIBITS| Sym["Symptom (Triệu chứng / Dấu hiệu lệch chuẩn)"]
    Sym -->|CAUSED_BY| RC["RootCause (Nguyên nhân cốt lõi kỹ thuật)"]
    RC -->|RESOLVED_BY| Sol["Solution (Biện pháp xử lý / Thao tác dứt điểm)"]
    Sol -->|STANDARDIZED_IN| SOP["SOP (Mã quy chuẩn / Tài liệu kỹ thuật)"]

    Exp["Expert (Chuyên gia / Line Master)"] -->|VALIDATED| Sol
    Exp -->|SPECIALIZES_IN| M
    Exp -->|HAS_SKILL| Sk["Skill (Kỹ năng chuyên môn)"]
    Exp -->|RESOLVED| Case["Case (Ca sự cố lịch sử)"]

    Case -->|OCCURRED_ON| M
    Case -->|HAS_SYMPTOM| Sym
    Case -->|CAUSED_BY| RC
    Case -->|RESOLVED_BY| Sol
```

### 2.2. Bảng Danh Sách Các Node (Đỉnh Tri Thức) & Thuộc Tính

| Tên Node Label | Ý Nghĩa Kỹ Thuật Trong Nhà Máy | Các Thuộc Tính Chính (Properties) | Ví Dụ Thực Tế |
| :--- | :--- | :--- | :--- |
| **`Machine`** | Máy gia công, trạm ép hoặc robot trong dây chuyền | `name` (Unique) | `Máy gia công M12`, `Trạm ép Solenoid ST02`, `Robot gắp HP4` |
| **`Component`** | Cụm linh kiện, chi tiết cơ - điện - khí nén | `name` (Unique) | `Bearing B-230`, `Trục chính Spindle`, `Van xả khí E-102` |
| **`Symptom`** | Triệu chứng lỗi, hiện tượng rung ồn, thông số lệch | `name` | `Rung trục > 4.5 mm/s`, `Xì khí nén khi nhiệt dầu > 50°C` |
| **`RootCause`** | Nguyên nhân gốc rễ kỹ thuật được xác định | `name` | `Mòn bi rãnh do thiếu mỡ bôi trơn`, `Rách màng cao su do quá nhiệt` |
| **`Solution`** | Phương án kỹ thuật, thao tác xử lý triệt để | `name` | `Dừng máy thay bi B-230 và bơm mỡ chịu nhiệt`, `Thay màng van E102-GS, chỉnh áp 0.45 MPa` |
| **`SOP`** | Tiêu chuẩn thao tác chuẩn (Standard Operating Procedure) | `code` (Unique), `title`, `doc_type` | `SOP-023`, `SOP-015`, `SOP-M12-VIB` |
| **`Expert`** | Kỹ sư trưởng, Chuyên gia Line Master bảo chứng | `name` (Unique), `position`, `department`, `experience_years` | `Nguyễn Văn Hùng` (Chuyên gia M12), `Lê Văn Tùng` |
| **`Case`** | Hồ sơ ca sự cố lịch sử đã xử lý thành công | `code` (Unique), `title`, `result` | `CASE-2026-M12-001`, `CASE-2026-ST02-003` |
| **`KnowledgeRule`** | Quy tắc tri thức được phê duyệt chính thức | `code` (Unique), `title`, `content`, `confidence` | `KR-M12-001`, `KR-SOL-002` |
| **`Skill`** | Kỹ năng chuyên môn của chuyên gia | `name` | `Cơ điện chính xác`, `Thủy lực - Khí nén`, `Chẩn đoán rung động` |

### 2.3. Bảng Danh Sách Các Quan Hệ (Relationships)

| Tên Quan Hệ (Relationship) | Hướng Quan Hệ (From ➔ To) | Ý Nghĩa Kỹ Thuật |
| :--- | :--- | :--- |
| **`HAS_COMPONENT`** | `(:Machine) ➔ (:Component)` | Máy bao gồm hoặc liên kết với cụm linh kiện nào |
| **`EXHIBITS`** | `(:Component) ➔ (:Symptom)` | Linh kiện xuất hiện triệu chứng bất thường gì |
| **`CAUSED_BY`** | `(:Symptom) ➔ (:RootCause)` | Triệu chứng xuất phát từ nguyên nhân gốc rễ nào |
| **`RESOLVED_BY`** | `(:RootCause) ➔ (:Solution)` | Nguyên nhân được xử lý triệt để bằng giải pháp nào |
| **`STANDARDIZED_IN`** | `(:Solution) ➔ (:SOP)` | Giải pháp được chuẩn hóa trong quy trình/tài liệu nào |
| **`VALIDATED`** | `(:Expert) ➔ (:Solution)` | Chuyên gia con người ký duyệt/xác nhận giải pháp |
| **`SPECIALIZES_IN`** | `(:Expert) ➔ (:Machine)` | Chuyên gia phụ trách dòng máy/khu vực chuyên môn |
| **`HAS_SKILL`** | `(:Expert) ➔ (:Skill)` | Chuyên gia sở hữu kỹ năng (kèm thuộc tính `level`) |
| **`OCCURRED_ON`** | `(:Case) ➔ (:Machine)` | Ca sự cố xảy ra trên dòng máy nào |
| **`HAS_SYMPTOM`** | `(:Case) ➔ (:Symptom)` | Ca sự cố có biểu hiện triệu chứng gì |
| **`CAUSED_BY`** | `(:Case) ➔ (:RootCause)` | Ca sự cố được quy kết nguyên nhân kỹ thuật nào |
| **`RESOLVED_BY`** | `(:Case) ➔ (:Solution)` | Ca sự cố được xử lý bằng giải pháp nào |
| **`RESOLVED`** | `(:Expert) ➔ (:Case)` | Chuyên gia đã trực tiếp tham gia xử lý ca sự cố |

### 2.4. Mắt Xích Nhân Quả Cốt Lõi Khóa Cứng (Deterministic Traversal Chain)

Để triệt tiêu 100% rủi ro ảo giác (hallucination) trong nhà máy công nghiệp, hệ thống duyệt đồ thị theo mắt xích xác định:
```
(:Machine) ──[:HAS_COMPONENT]──> (:Component) ──[:EXHIBITS]──> (:Symptom)
                                                                 │
                                                          [:CAUSED_BY]
                                                                 ▼
(:SOP) <──[:STANDARDIZED_IN]── (:Solution) <──[:RESOLVED_BY]── (:RootCause)
                                   ▲
                             [:VALIDATED]
                                   │
                               (:Expert) ──[:SPECIALIZES_IN]──> (:Machine)
```

### 2.5. Câu Lệnh Cypher MERGE Tự Động Khi Chuyên Gia Bấm Lưu

Khi Chuyên gia bấm nút **`[ 🚀 TRẢ LỜI CÂU HỎI ĐANG THẮC MẮC (LƯU VÀO NEO4J) ]`**, hệ thống Information Extraction bóc tách thực thể và thực thi câu lệnh Cypher chuẩn sau:

```cypher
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

WITH sol, $sop_code AS sop_code_val
WHERE sop_code_val IS NOT NULL AND sop_code_val <> '' AND sop_code_val <> 'N/A'
MERGE (sop:SOP {code: sop_code_val})
MERGE (sol)-[:STANDARDIZED_IN]->(sop)
```

### 2.6. Danh Mục Tri Thức Tiêu Chuẩn Đã Nạp Vào Qdrant & Neo4j (Seeded Knowledge Base)

Toàn bộ 6 ca sự cố và quy chuẩn kỹ thuật mẫu đã được nhúng Vector ngữ nghĩa đa ngữ sâu (1024 chiều - mô hình `BAAI/bge-m3` chạy tăng tốc GPU CUDA FP16) lưu trữ trực tiếp tại cơ sở dữ liệu **Qdrant dùng chung với PlanAProject** (Collection `denso_factory_knowledge` song song cùng `denso_document_vectors` 4.004 chunks tài liệu DENSO) và nối mạng mắt xích nhân quả trong **Neo4j** (Port 7688):

| Mã Tri Thức | Thiết Bị (Machine) | Cụm Linh Kiện (Component) | Hiện Tượng Sự Cố (Symptom) | Nguyên Nhân Cốt Lõi (Root Cause) | Quy Chuẩn SOP & BBox | Chuyên Gia Bảo Chứng |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`K-M12-001`** | Máy gia công M12 | Bearing B-230 | Rung chấn trục chính > 4.5 mm/s khi quay 6000 rpm | Mòn rãnh bi do thiếu mỡ chịu nhiệt Kluber NBU 15 | **SOP-023** (Trang 1)<br>`[120, 45, 310, 520]` | Nguyễn Văn Hùng (Line Master) |
| **`K-ST02-002`** | Trạm ép Solenoid ST02 | Van xả khí E-102 | Xì khí nén tại cổ xả khi dầu > 50°C, áp tụt < 0.40 MPa | Màng cao su FKM bị rách do chiller giải nhiệt bám cặn | **SOP-015** (Trang 1)<br>`[180, 60, 420, 580]` | Nguyễn Văn Hùng (Line Master) |
| **`K-ROBOT-003`** | Robot 4-Axis DENSO | Giác hút Gripper V-08 | Rơi phôi cuộn van ABS, áp suất chân không < -40 kPa | Màng lọc chân không bị mạt nhôm bám nghẹt | **SOP-HP4-VAC** (Trang 1)<br>`[95, 80, 280, 490]` | Lê Văn Tùng (Line Master) |
| **`K-M14-004`** | Máy phay CNC M14 | Đài dao ATC & Sensor PRX-04 | Kẹt tay gắp đổi dao ATC, còi báo Alarm 2041 | Phoi nhôm kẹt rãnh trượt làm cảm biến mất vị trí gốc | **SOP-M14-ATC** (Trang 2)<br>`[150, 110, 390, 610]` | Trần Minh Tâm (Kỹ sư Bảo trì) |
| **`K-M08-005`** | Máy ép nhiệt M08 | Thanh gia nhiệt IH & IR-500 | Vòng bi sau ép bị lỏng/bó cứng, lệch dung sai ±0.015mm | Lăng kính cảm biến hồng ngoại IR-500 bám màng dầu | **SOP-M08-IH** (Trang 1)<br>`[110, 75, 340, 530]` | Phạm Quốc Huy (Kỹ sư Trưởng) |
| **`K-NET-006`** | Tủ điều khiển PLC Line 1 | Module Profinet CP-1616 | Mất tín hiệu đồng bộ giữa ST02 và Robot, đèn BF đỏ | Đầu giắc RJ45 lỏng tiếp xúc do rung chấn từ khung máy | **SOP-NET-008** (Trang 1)<br>`[80, 50, 260, 480]` | Lê Văn Tùng (Line Master) |

---

## 3. Quy Trình Vận Hành Thao Tác (User Flow)

### Kỹ thuật viên hiện trường (Operator):
1. Mở giao diện tại: `http://127.0.0.1:8002/chat/`.
2. Chọn Thiết bị (vd: `Máy gia công M12`) và nhập câu hỏi sự cố.
3. Nếu đã có tiêu chuẩn SOP chuẩn xác:
   - AI trả lời giải pháp đã kiểm chứng.
   - Canvas bên phải hiển thị ảnh trang SOP-023 và vùng BBox khoanh đỏ.
   - Hiển thị chuỗi mắt xích Neo4j: `Máy M12 ➔ Bearing B-230 ➔ Rung > 4.5 mm/s ➔ Dừng máy thay B-230 ➔ SOP-023`.
4. Nếu gặp sự cố mới / chưa rõ quy chuẩn:
   - Hệ thống bật cơ chế **Fail-Safe** từ chối đoán mò.
   - Chuông thông báo đỏ nhảy số cho Chuyên gia phụ trách.

### Chuyên gia Line Master (Expert):
1. Chuyên gia thấy chuông thông báo 🔔 nhấp nháy đỏ trên góc màn hình (`1 mới`).
2. Bấm vào thông báo $\rightarrow$ Hệ thống mở **Khung chat chuyên biệt** (`/expert/ticket/<id>/`).
3. Khung chat này:
   - Bên trái: AI Copilot tra cứu tài liệu, dung sai và bản vẽ cho Chuyên gia.
   - Bên phải: Vùng soạn thảo câu trả lời chính thức của Chuyên gia.
4. Chuyên gia gõ kinh nghiệm thực tế tại xưởng và bấm nút:
   👉 **`[ 🚀 TRẢ LỜI CÂU HỎI ĐANG THẮC MẮC (LƯU VÀO NEO4J) ]`**
5. Hệ thống kích hoạt bộ máy Information Extraction:
   - Bóc tách thực thể JSON chuẩn hóa.
   - Sinh câu lệnh Cypher `MERGE` đẩy trực tiếp vào Neo4j.
   - Cập nhật trạng thái câu hỏi sang `RESOLVED`.
   - Lưu vào kho tri thức `Knowledge` với trạng thái `APPROVED`.

---

## 4. Khởi Động Nhanh

Trong terminal PowerShell:
```powershell
cd d:\Django_project\DensoFactoryHack2026\NewIdea
.\start_new_idea.ps1
```
Hoặc:
```bash
python manage.py runserver 0.0.0.0:8002
```
Truy cập trình duyệt: **`http://127.0.0.1:8002/chat/`**
