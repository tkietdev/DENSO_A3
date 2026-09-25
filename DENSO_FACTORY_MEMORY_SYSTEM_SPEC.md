# DENSO FACTORY MEMORY — TÀI LIỆU TOÀN DIỆN VỀ KIẾN TRÚC, CHỨC NĂNG & LUỒNG HOẠT ĐỘNG
**Hệ thống Trí tuệ Đa phương thức & Đồ thị Tri thức Hiện trường DENSO (Multimodal Intelligence & Industrial Graph RAG)**  
*Dự án tham dự: DENSO Factory Hackathon 2026*  
*Phiên bản: 3.2 — Cam kết 100% Zero-Mock, Real GPU Inference & Live Database Sync*

---

## MỤC LỤC
1. [Tổng Quan Hệ Thống & Bài Toán Giải Quyết](#1-tổng-quan-hệ-thống--bài-toán-giải-quyết)
2. [Kiến Trúc Kỹ Thuật Đa Tầng (System Architecture)](#2-kiến-trúc-kỹ-thuật-đa-tầng-system-architecture)
3. [Danh Sách Chi Tiết Toàn Bộ 9 Module Chức Năng](#3-danh-sách-chi-tiết-toàn-bộ-9-module-chức-năng)
   - [3.1. LINE-SENSEI Copilot Hiện Trường (A3)](#31-line-sensei-copilot-hiện-trường-a3)
   - [3.2. PlanA Eye Multimodal Split-Screen Canvas (Màn Hình Song Song)](#32-plana-eye-multimodal-split-screen-canvas-màn-hình-song-song)
   - [3.3. Đối Soát Sai Lệch Tài Liệu (Spec Drift & Deviation Engine - Đột Phá 1)](#33-đối-soát-sai-lệch-tài-liệu-spec-drift--deviation-engine---đột-phá-1)
   - [3.4. Truy Vết Mắt Xích Công Nghiệp (Digital Thread Lineage - Đột Phá 2)](#34-truy-vết-mắt-xích-công-nghiệp-digital-thread-lineage---đột-phá-2)
   - [3.5. Bóc Tách Tài Liệu Thị Giác (PlanA Surya Document Intelligence)](#35-bóc-tách-tài-liệu-thị-giác-plana-surya-document-intelligence)
   - [3.6. Chắt Lọc Tri Thức Chuyên Gia (A2 - Socratic Knowledge Capture)](#36-chắt-lọc-tri-thức-chuyên-gia-a2---socratic-knowledge-capture)
   - [3.7. Mạng Lưới Chuyên Gia & Phân Bổ (Expert Network & Routing)](#37-mạng-lưới-chuyên-gia--phân-bổ-expert-network--routing)
   - [3.8. Tìm Kiếm Vector HNSW Không Gian Cao Chiều](#38-tìm-kiếm-vector-hnsw-không-gian-cao-chiều)
   - [3.9. Bảng Điều Khiển Vận Hành Hiện Trường (Control Tower Dashboard)](#39-bảng-điều-khiển-vận-hành-hiện-trường-control-tower-dashboard)
4. [Toàn Bộ Các Luồng Hoạt Động (End-to-End Data & Workflows)](#4-toàn-bộ-các-luồng-hoạt-động-end-to-end-data--workflows)
   - [Luồng 1: Tra Cứu Kỹ Thuật & Tự Động Zoom/Pan BBox Trên Canvas](#luồng-1-tra-cứu-kỹ-thuật--tự-động-zoompan-bbox-trên-canvas)
   - [Luồng 2: Phát Hiện Lệch Chuẩn Tài Liệu Giữa Các Phiên Bản (Spec Drift)](#luồng-2-phát-hiện-lệch-chuẩn-tài-liệu-giữa-các-phiên-bản-spec-drift)
   - [Luồng 3: Phát Hiện Điểm Mù (Knowledge Gap) & Phỏng Vấn Socratic Neo4j](#luồng-3-phát-hiện-điểm-mù-knowledge-gap--phỏng-vấn-socratic-neo4j)
   - [Luồng 4: Phân Giải Câu Hỏi Thiếu Ngữ Cảnh Hiện Trường](#luồng-4-phân-giải-câu-hỏi-thiếu-ngữ-cảnh-hiện-trường)
   - [Luồng 5: Truy Vết Mắt Xích Digital Thread & Đồ Thị Neo4j](#luồng-5-truy-vết-mắt-xích-digital-thread--đồ-thị-neo4j)
   - [Luồng 6: Duy Trì Phiên Hội Thoại Bền Vững (Chat Persistence Qua Tab)](#luồng-6-duy-trì-phiên-hội-thoại-bền-vững-chat-persistence-qua-tab)
   - [Luồng 7: Bóc Tách OCR & Đồng Bộ Đồ Thị Tri Thức Hàng Loạt](#luồng-7-bóc-tách-ocr--đồng-bộ-đồ-thị-tri-thức-hàng-loạt)
5. [Mô Hình Dữ Liệu & Lược Đồ Đồ Thị (Data Models & Neo4j Schema)](#5-mô-hình-dữ-liệu--lược-đồ-đồ-thị-data-models--neo4j-schema)
6. [Cam Kết Zero-Mock & Bằng Chứng Kiểm Thử Kỹ Thuật](#6-cam-kết-zero-mock--bằng-chứng-kiểm-thử-kỹ-thuật)

---

## 1. TỔNG QUAN HỆ THỐNG & BÀI TOÁN GIẢI QUYẾT

### 1.1. Thực Trạng & Điểm Nghẽn Tại Nhà Máy DENSO
Tại các nhà máy chế tạo linh kiện phụ tùng ô tô DENSO, các kỹ sư vận hành và bảo trì dây chuyền (Line Operators & PE Engineers) đối mặt với 3 thách thức lớn:
1. **Phân mảnh tài liệu (Document Fragmentation):** Tiêu chuẩn kỹ thuật nằm rải rác trong hàng trăm bản vẽ CAD/PDF, tài liệu SOP, sổ tay quy trình và lịch sử bảo trì. Việc tra cứu thủ công mất từ 15–45 phút/lần dừng máy.
2. **Lệch chuẩn tài liệu giữa các phiên bản (Spec Drift):** Khi có sự kiện **Model Changeover** hoặc cải tiến thiết kế, Bản vẽ thiết kế mới (vd: *Rev.C quy định lực siết bu lông 12.5 Nm*) đã ban hành, nhưng tài liệu SOP tại trạm cũ chưa kịp cập nhật (*vẫn giữ 10.0 Nm*). Điều này dẫn đến sự cố tuột ren hoặc nứt chi tiết nghiêm trọng.
3. **Mất mát tri thức ngầm (Tacit Knowledge Loss):** Khi máy móc xảy ra rung giật bất thường do thời tiết xưởng lên 45°C, chỉ các chuyên gia lão thành (Senior Line Master) mới biết cách xử lý, còn kho tài liệu SOP chính thức hoàn toàn không có. Tri thức này không được hệ thống hóa, dẫn đến "Điểm mù tri thức" (Knowledge Gap).

### 1.2. Giải Pháp: DENSO FACTORY MEMORY 2026
**DENSO Factory Memory** là hệ thống Trí tuệ Nhà máy Đa phương thức kết hợp **3 Đột phá Công nghệ**:
- **Đột phá 1 (Layer C - Deviation Engine):** Tự động phát hiện xung đột và lệch chuẩn thông số (Spec Drift) giữa Bản vẽ thiết kế và SOP thao tác.
- **Đột phá 2 (Layer B - Industrial Digital Thread Lineage):** Truy vết mắt xích xuyên suốt 8 tầng: `Linh kiện (Part)` $\rightarrow$ `Máy (Machine)` $\rightarrow$ `Công đoạn (Station)` $\rightarrow$ `Đồ gá (Jig)` $\rightarrow$ `Tiêu chuẩn (Spec)` $\rightarrow$ `SOP` $\rightarrow$ `Mã lỗi (Defect)` $\rightarrow$ `Kỹ sư phụ trách (Owner)`.
- **Đột phá 3 (Layer A - PlanA Multimodal Canvas):** Tự động mở tài liệu và zoom/pan trực tiếp đến Bounding Box (BBox) màu đỏ trên màn hình song song (Split Screen), kèm phòng phỏng vấn **Socratic Room** đồng bộ tri thức mới vào Đồ thị **Neo4j Graph Database**.

---

## 2. KIẾN TRÚC KỸ THUẬT ĐA TẦNG (SYSTEM ARCHITECTURE)

Hệ thống được xây dựng theo mô hình **Service-Repository Pattern** trên nền tảng Django, kết hợp Docker Microservices và GPU Inference:

```mermaid
graph TB
    subgraph Client_Layer ["TẦNG GIAO DIỆN HIỆN TRƯỜNG (CLIENT LAYER)"]
        UI_Chat["💬 LINE-SENSEI Copilot Stream<br/>(Chat Header, Feedback Bar, Thought Steps)"]
        UI_Canvas["📐 Split-Screen Canvas (PlanA Eye)<br/>(Interactive SVG BBox Zoom/Pan, Draggable Divider)"]
        UI_Socratic["🧠 Socratic Interview & Live Neo4j Studio<br/>(Graph SVG Visualizer, Rule Approval)"]
        UI_Audit["⚠️ Spec Drift Audit Matrix<br/>(Bản vẽ Rev.C vs SOP Rev.B)"]
    end

    subgraph App_Core ["TẦNG ỨNG DỤNG LÕI (DJANGO BACKEND SERVICES)"]
        Orchestrator["Agentic Decision Orchestrator<br/>(4 Phản Hồi: ANSWER / DRIFT / GAP / CLARIFY)"]
        Service_Deviation["DeviationEngineService<br/>(Phát Hiện Document Drift)"]
        Service_Thread["DigitalThreadService<br/>(Truy Vết Mắt Xích Lineage)"]
        Service_Interview["SocraticInterviewService<br/>(Phỏng Vấn & Tinh Chỉnh Câu Hỏi)"]
        Service_Graph["Neo4jGraphService<br/>(Multi-Hop Graph RAG Reasoning)"]
    end

    subgraph Neural_Engines ["TẦNG MÔ HÌNH NƠ-RON & TRÍ TUỆ NHÂN TẠO (GPU ACCELERATED)"]
        Model_Embedding["BAAI/bge-m3 (1024D)<br/>NVIDIA RTX 3050 Ti Laptop GPU (FP16)"]
        Model_Reranker["BAAI/bge-reranker-v2-m3<br/>Cross-Encoder Precision Scoring"]
        Model_LLM["Qwen2.5-VL / Qwen 7B<br/>Giao Thức MCP Protocol Reasoning"]
        Model_Surya["Surya Vision OCR & Layout<br/>Trích Xuất BBox Tọa Độ Thực"]
    end

    subgraph Storage_Layer ["TẦNG LƯU TRỮ & CSDL THỰC TẾ (DATA LAYER)"]
        DB_Qdrant[("Qdrant Vector DB<br/>Port 6333<br/>Collection: denso_docs")]
        DB_Neo4j[("Neo4j Graph DB<br/>Port 7687 Bolt<br/>149 Nodes, 120+ Relationships")]
        DB_Relational[("Relational CSDL (SQLite / Postgres)<br/>88 Documents, 14 CBR Cases, 4 Experts")]
    end

    UI_Chat --> Orchestrator
    UI_Canvas --> Orchestrator
    UI_Socratic --> Service_Interview
    UI_Audit --> Service_Deviation

    Orchestrator --> Service_Deviation
    Orchestrator --> Service_Thread
    Orchestrator --> Service_Graph
    Orchestrator --> Model_Embedding
    Orchestrator --> Model_Reranker
    Orchestrator --> Model_LLM

    Service_Deviation --> DB_Relational
    Service_Thread --> DB_Relational
    Service_Thread --> DB_Neo4j
    Service_Interview --> DB_Neo4j
    Service_Interview --> DB_Qdrant
    Service_Graph --> DB_Neo4j
    Model_Embedding --> DB_Qdrant
```

---

## 3. DANH SÁCH CHI TIẾT TOÀN BỘ 9 MODULE CHỨC NĂNG

### 3.1. LINE-SENSEI Copilot Hiện Trường (A3)
- **Vị trí URL:** `/chat/`
- **Mô tả:** Trợ lý ảo AI thông minh đóng vai trò "Line-Sensei" (Người thầy hiện trường) hỗ trợ kỹ sư vận hành tra cứu tức thời.
- **Tính năng nổi bật:**
  - **4 Dạng Phản hồi Thông minh (Decision Routing):**
    1. `ANSWER_WITH_CITATION`: Trả lời thông số tiêu chuẩn có kèm trích dẫn văn bản, huy hiệu phân loại tài liệu chuẩn (`✓ TÀI LIỆU CHUẨN`), và chuỗi Digital Thread.
    2. `CAUTION_MISMATCH_ALERT`: Phát hiện lệch chuẩn thông số, hiển thị bảng so sánh đối đầu giữa Bản vẽ mới và SOP cũ, thanh đo nguy cơ rủi ro rách ren (%) và 2 nút soi BBox độc lập.
    3. `KNOWLEDGE_GAP`: Nhận diện tình huống bất thường chưa có trong tài liệu, tự động tinh chỉnh câu hỏi kỹ thuật chuẩn chỉ và kích hoạt phòng phỏng vấn chuyên gia.
    4. `CLARIFY_QUESTION`: Chủ động hỏi lại ngữ cảnh khi câu hỏi quá ngắn hoặc thiếu thông số (tránh sai Revision).
  - **Minh bạch hóa suy luận (MCP Agent Thought Steps):** Hiển thị khối "QWEN 7B AGENTIC INVESTIGATION" từng bước thực thi (Bước 1: Truy vấn Vector HNSW $\rightarrow$ Bước 2: Quét bản vẽ trực quan $\rightarrow$ Bước 3: Kiểm tra thông số dây chuyền).
  - **Vòng lặp phản hồi kín (Closed-loop Feedback Bar):** Các nút "Đúng", "Sai", "Thiếu" cho phép kỹ sư đánh giá câu trả lời, tự động đồng bộ phản hồi vào Đồ thị tri thức.
  - **Lưu phiên bền vững (Chat Persistence):** Toàn bộ lịch sử câu hỏi và trả lời lưu vào `localStorage`, không mất khi chuyển tab hoặc tải lại trang, kèm nút "🗑️ Làm mới hội thoại".

### 3.2. PlanA Eye Multimodal Split-Screen Canvas (Màn Hình Song Song)
- **Vị trí URL:** Nửa bên phải của màn hình `/chat/`
- **Mô tả:** Màn hình tương tác kép cho phép kỹ sư soi bằng chứng thực tế ngay trên một giao diện duy nhất, không phải mở tab mới hay chuyển trang.
- **Chế độ 1 — Visual BBox Canvas (PlanA Eye):**
  - Tự động nạp trang tài liệu kỹ thuật chứa bằng chứng (`/api/document-page/<doc_code>/?page=<num>`).
  - Hệ thống tự động tính toán tọa độ Bounding Box `[ymin, xmin, ymax, xmax]` và vẽ khung đỏ SVG overlay nổi bật.
  - Tự động thực hiện **Auto-Pan & Zoom** mượt mà (chuyển động CSS cubic-bezier) đưa mắt kỹ sư đến đúng dòng chữ/thông số cần kiểm chứng.
  - Thanh công cụ điều khiển: Phóng to (`+`), Thu nhỏ (`-`), Reset góc nhìn (`⟲ Reset`), Mở rộng toàn màn hình (`⛶ Mở rộng`).
- **Chế độ 2 — Socratic Interview & Live Neo4j Graph Studio:**
  - Hiển thị phòng phỏng vấn chuyên gia với câu hỏi đã được AI chuẩn hóa ngữ cảnh kỹ thuật.
  - Nút **"✓ Ký Duyệt & Đẩy Vào Neo4j Graph"**: Chuyên gia bấm duyệt để chính thức hóa tri thức mới.
  - **Đồ thị mạng lưới thời gian thực (SVG Neo4j Network):** Vẽ trực tiếp các Node `Expert`, `Machine`, `Rule` và các cạnh `RESOLVED`, `VALIDATED`, `SPECIALIZES_IN` trước mắt người dùng ngay khi được ký duyệt.
- **Thanh chia đôi tương tác (Draggable Splitter):** Cho phép người dùng nhấn giữ chuột và kéo sang trái/phải để điều chỉnh tỷ lệ khung nhìn linh hoạt theo nhu cầu.

### 3.3. Đối Soát Sai Lệch Tài Liệu (Spec Drift & Deviation Engine - Đột Phá 1)
- **Vị trí URL:** `/audit/` (và tự động kích hoạt trong Copilot Chat)
- **Mô tả:** Động cơ kiểm toán sai lệch kỹ thuật tự động đối soát thông số giữa bản vẽ thiết kế CAD/Spec mới và SOP hiện hành tại trạm.
- **Tính năng nổi bật:**
  - **Bảng Ma Trận Sai Lệch (Spec Audit Matrix):** So khớp song song thông số giữa Bản vẽ nguồn (Source Doc - Rev.C) và SOP thao tác (Target Doc - Rev.B).
  - **Phát hiện lỗi nghiêm trọng (Critical Drift):** Ví dụ lực siết bu lông M6 Jig stator HP4 (Bản vẽ mới yêu cầu `12.5 Nm`, SOP trạm vẫn ghi `10.0 Nm`, độ lệch `+2.5 Nm`, Risk Score `85%`).
  - **Hành động khắc phục khuyến nghị (Actionable Recommendation):** Cảnh báo nguy cơ nứt ren hoặc lỏng gá stator, đề xuất cập nhật SOP và dán tem hiệu chuẩn cờ-lê lực điện tử.
  - **Dual-View BBox Proof:** Cung cấp 2 nút mở trực tiếp 2 tài liệu trên Split Canvas để đối chiếu bằng chứng gốc 2 bên.

### 3.4. Truy Vết Mắt Xích Công Nghiệp (Digital Thread Lineage - Đột Phá 2)
- **Vị trí URL:** Tích hợp trong mọi câu trả lời Copilot, màn hình `/chat/`, và API `/api/digital-thread/`
- **Mô tả:** Truy vết dòng chảy tri thức và mắt xích sản xuất liên tục xuyên suốt toàn bộ vòng đời sản phẩm.
- **Cấu trúc Mắt Xích 8 Tầng:**
  $$\text{Part ID} \rightarrow \text{Machine ID} \rightarrow \text{Process Station} \rightarrow \text{Jig ID} \rightarrow \text{Spec Rev} \rightarrow \text{SOP Rev} \rightarrow \text{Defect Code} \rightarrow \text{Owner Engineer}$$
- **Tính năng nổi bật:**
  - **Giao diện Badge Tím Công nghiệp:** Khối `🔗 DIGITAL THREAD LINEAGE [DT-CODE]` hiển thị các nhãn node cách điệu kèm mũi tên liên kết $\rightarrow$.
  - **Thuật toán Zero-Mock 100%:** Kết hợp đối sánh mã thực thể động (`part_id`, `machine_id`, `defect_code`, `sop_version`) và tính toán tương đồng ngữ nghĩa vector BGE-M3. Không gán cứng từ khóa, không fallback dữ liệu giả.
  - **Đồng bộ Neo4j:** Mỗi Digital Thread được biểu diễn thành các node và quan hệ `TRACES_PART`, `OPERATES_ON`, `LOCATED_AT`, `EQUIPPED_WITH` trong CSDL đồ thị.

### 3.5. Bóc Tách Tài Liệu Thị Giác (PlanA Surya Document Intelligence)
- **Vị trí URL:** `/documents/` và `/documents/<doc_code>/`
- **Mô tả:** Hệ thống nạp, bóc tách cấu trúc và trích xuất tọa độ Bounding Box của tài liệu kỹ thuật DENSO.
- **Tính năng nổi bật:**
  - Quản lý kho **88 tài liệu kỹ thuật thực tế** (bản vẽ CAD, SOP bảo dưỡng, cẩm nang robot, sổ tay chuyển đổi mã hàng).
  - Bóc tách cấu trúc phân đoạn (Chunking) theo vùng hình ảnh và đoạn văn bản kỹ thuật thực tế.
  - Bảng điều khiển Console trực tiếp theo dõi quá trình đồng bộ vector vào Qdrant và đồ thị Neo4j.
  - Trình xem tài liệu chi tiết (Document Viewer) hiển thị ảnh trang gốc kèm bounding boxes phủ lên từng vùng văn bản.

### 3.6. Chắt Lọc Tri Thức Chuyên Gia (A2 - Socratic Knowledge Capture)
- **Vị trí URL:** `/knowledge/`
- **Mô tả:** Nơi lưu trữ, quản lý và tái sử dụng các quy tắc kỹ thuật (Knowledge Rules) được chắt lọc từ kinh nghiệm ngầm của chuyên gia hiện trường qua các cuộc phỏng vấn Socratic.
- **Tính năng nổi bật:**
  - Danh sách quy tắc tri thức với mã chuẩn hóa (`K-001`, `K-002`, `K-003`...).
  - Thể hiện rõ: Người phê duyệt (Kỹ sư Line Master), độ tin cậy (Confidence %), thiết bị áp dụng, hiện tượng và hành động khắc phục cụ thể.
  - Tự động nạp vào bộ nhớ Vector Qdrant (`denso_knowledge`) và Đồ thị Neo4j (`KnowledgeRule` node) để phục vụ tra cứu tức thì cho các ca sau.

### 3.7. Mạng Lưới Chuyên Gia & Phân Bổ (Expert Network & Routing)
- **Vị trí URL:** `/experts/`
- **Mô tả:** Bản đồ năng lực chuyên gia kỹ thuật nhà máy phục vụ điều phối tri thức (Knowledge Routing).
- **Tính năng nổi bật:**
  - Danh sách chuyên gia thực tế: Chức vụ, phòng ban (PE/Sản xuất/Bảo trì), số năm kinh nghiệm, các ca sự cố đã giải quyết thành công.
  - Ma trận kỹ năng chuyên môn: Trục chính Spindle CNC, Hệ thống khí nén, Đồ gá Jig, Cân chỉnh áp suất.
  - **Tính năng "Phỏng Vấn Ngay":** Bấm nút để chuyển thẳng chuyên gia vào phòng Socratic Copilot để giải quyết sự cố phát sinh tại trạm.

### 3.8. Tìm Kiếm Vector HNSW Không Gian Cao Chiều
- **Vị trí URL:** `/search/`
- **Mô tả:** Công cụ tra cứu ngữ nghĩa chuyên sâu phục vụ nghiên cứu và kiểm thử năng lực truy hồi vector.
- **Tính năng nổi bật:**
  - Tìm kiếm tương đồng ngữ nghĩa trên bộ sưu tập **Qdrant Vector DB (HNSW Index, 1024 chiều)**.
  - Hiển thị điểm số Similarity (%), trích đoạn nội dung, vị trí trang và mã tài liệu liên kết.
  - Tích hợp bộ Reranker Cross-Encoder BGE-Reranker-v2-M3 để tinh chỉnh thứ hạng tài liệu chính xác nhất.

### 3.9. Bảng Điều Khiển Vận Hành Hiện Trường (Control Tower Dashboard)
- **Vị trí URL:** `/dashboard/` hoặc `/`
- **Mô tả:** Trung tâm điều hành sản xuất thông minh theo thời gian thực.
- **Tính năng nổi bật:**
  - Số liệu KPI trực quan: Tổng số SOP (88), Ca sự cố CBR (14), Điểm mù đã chắt lọc, Số cảnh báo lệch chuẩn đang kích hoạt.
  - Trạng thái kết nối dịch vụ trực tiếp: Qdrant Vector DB, Neo4j Graph DB, GPU CUDA Acceleration.
  - Phím tắt truy cập nhanh vào các kịch bản trình diễn (Hero Demos).

---

## 4. TOÀN BỘ CÁC LUỒNG HOẠT ĐỘNG (END-TO-END DATA & WORKFLOWS)

---

### Luồng 1: Tra Cứu Kỹ Thuật & Tự Động Zoom/Pan BBox Trên Canvas
Áp dụng khi kỹ sư tra cứu tiêu chuẩn kỹ thuật có sẵn trong SOP (vd: *"Quy chuẩn độ rung máy M12 là bao nhiêu?"*).

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant ChatUI as Copilot Chat UI (Trái)
    participant Backend as Django /api/chat/
    participant BGE as BGE-M3 (RTX 3050 Ti)
    participant Qdrant as Qdrant Vector DB
    participant Reranker as BGE-Reranker-v2-M3
    participant Neo4j as Neo4j Graph DB
    participant Canvas as PlanA Eye Canvas (Phải)

    Engineer->>ChatUI: Nhập: "Quy chuẩn độ rung máy M12 là bao nhiêu?"
    ChatUI->>ChatUI: Hiển thị user bubble + Lưu vào localStorage
    ChatUI->>Backend: POST /api/chat/ {question}
    Backend->>BGE: Nhúng vector câu hỏi (1024 chiều)
    BGE->>Qdrant: Tìm kiếm HNSW top 15 chunks
    Qdrant-->>Backend: Danh sách chunks ứng viên (SOP-023, Brocure...)
    Backend->>Reranker: Cross-Encoder chấm điểm chính xác lại top 5
    Reranker-->>Backend: SOP-023 Trang 1 đứng đầu (Score 0.98)
    Backend->>Neo4j: Truy vết Digital Thread cho M12
    Neo4j-->>Backend: Chuỗi DT-M12-B230 (Part: B-230 -> Machine: M12...)
    Backend-->>ChatUI: JSON: {response_type: "ANSWER_WITH_CITATION", answer: "...", visual_target: {doc: "SOP-023", page: 1, bbox: [220,150,380,500]}, digital_thread: [...]}
    ChatUI->>ChatUI: Render câu trả lời + Citation Card + Khối Digital Thread
    ChatUI->>Canvas: loadSplitCanvasDocument("SOP-023", page=1, bbox, label)
    Canvas->>Backend: GET /api/document-page/SOP-023/?page=1
    Backend-->>Canvas: {image_url, boxes}
    Canvas->>Canvas: Hiển thị ảnh tài liệu + Vẽ SVG BBox đỏ
    Canvas->>Canvas: Zoom (Scale 2.2x) & Pan mượt mà đưa BBox vào trung tâm
```

---

### Luồng 2: Phát Hiện Lệch Chuẩn Tài Liệu Giữa Các Phiên Bản (Spec Drift)
Áp dụng khi câu hỏi chạm đến thông số có xung đột giữa bản vẽ mới và SOP trạm (vd: *"Torque bu lông M6 Jig stator HP4"*).

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant ChatUI as Copilot Chat UI
    participant Backend as DeviationEngineService
    participant DB as Relational DB
    participant Canvas as PlanA Eye Canvas

    Engineer->>ChatUI: Nhập: "Torque bu lông M6 Jig stator HP4"
    ChatUI->>Backend: POST /api/chat/ {question}
    Backend->>Backend: DeviationEngineService.check_deviation_for_query()
    Backend->>DB: Truy vấn DeviationAlert (is_resolved=False)
    DB-->>Backend: Khớp DEV-017 (Source: DOC-DWG-HP4 Rev.C = 12.5 Nm, Target: DOC-SOP-HP4 Rev.B = 10.0 Nm)
    Backend-->>ChatUI: JSON: {response_type: "CAUTION_MISMATCH_ALERT", severity: "CRITICAL", risk_score: 0.85, deviation_data: {...}, visual_target: {doc: "DOC-DWG-HP4", bbox: [210,145,380,520]}}
    ChatUI->>ChatUI: Render Hộp Cảnh Báo Lệch Chuẩn Đỏ/Vàng: Bảng Diff + Thanh đo rủi ro 85% + Đề xuất hành động
    ChatUI->>Canvas: Tự động zoom đến BBox 12.5 Nm trên Bản vẽ Rev.C
    opt Kỹ sư muốn đối chiếu SOP cũ
        Engineer->>ChatUI: Bấm nút "📄 Soi BBox SOP Trạm [REV.B: 10.0 Nm]"
        ChatUI->>Canvas: loadSplitCanvasDocument("DOC-SOP-HP4", page=1, bbox=[450,100,620,480])
        Canvas->>Canvas: Chuyển sang ảnh SOP trạm & Pan/Zoom đến BBox 10.0 Nm
    end
```

---

### Luồng 3: Phát Hiện Điểm Mù (Knowledge Gap) & Phỏng Vấn Socratic Neo4j
Áp dụng khi gặp hiện tượng bất thường ngoài kho SOP (vd: *"Máy M12 bị rung giật khi nhiệt độ xưởng lên 45°C"*).

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant ChatUI as Copilot Chat UI
    participant Backend as Decision Engine & InterviewRepo
    participant Canvas as Socratic Room & Neo4j Studio
    participant Neo4j as Neo4j Graph DB
    participant Qdrant as Qdrant Vector DB

    Engineer->>ChatUI: Nhập: "Máy M12 bị rung giật khi nhiệt độ xưởng lên 45°C"
    ChatUI->>Backend: POST /api/chat/
    Backend->>Backend: Tính toán Max Relevance với SOP & CBR (< 0.52)
    Backend->>Backend: Nhận diện KNOWLEDGE GAP!
    Backend->>Backend: Graph Routing: Tìm chuyên gia phù hợp (Kỹ sư Nguyễn Văn Hùng - Line Master)
    Backend->>Backend: Tự động tinh chỉnh câu hỏi chuẩn kỹ thuật
    Backend-->>ChatUI: JSON: {response_type: "KNOWLEDGE_GAP", refined_question: "...", recommended_expert: {...}}
    ChatUI->>ChatUI: Hiển thị Thẻ Điểm Mù Vàng + Avatar chuyên gia Hùng
    ChatUI->>Canvas: switchCanvasMode('socratic') & switchToSocraticStudio()
    Canvas->>Canvas: Hiển thị giao diện Phỏng vấn Socratic + SVG Đồ thị Neo4j ban đầu
    
    actor Expert as Chuyên Gia (Nguyễn Văn Hùng)
    Expert->>Canvas: Nhập giải pháp chuyên gia & Bấm "✓ Ký Duyệt & Đẩy Vào Neo4j Graph"
    Canvas->>Backend: POST /api/knowledge/approve/ {rule_title, content, expert, machine}
    Backend->>Neo4j: Cypher: MERGE (kr:KnowledgeRule)-[:VALIDATED]->(e), MERGE (kr)-[:APPLIES_TO]->(m)
    Backend->>Qdrant: Nạp Vector tri thức mới vào collection denso_knowledge
    Backend-->>Canvas: {success: true, knowledge_code: "K-004", neo4j_connected: true}
    Canvas->>Canvas: Vẽ thêm Node K-004 và các cạnh nối vào SVG Đồ thị trực tiếp
    Canvas->>ChatUI: Bổ sung tin nhắn xác thực xanh: "🎉 Tri thức K-004 đã đồng bộ vào Neo4j!"
```

---

### Luồng 4: Phân Giải Câu Hỏi Thiếu Ngữ Cảnh Hiện Trường
Áp dụng khi kỹ sư hỏi cộc lốc (vd: *"kiểm tra độ dơ"*).

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant ChatUI as Copilot Chat UI
    participant Backend as Clarification Engine

    Engineer->>ChatUI: Nhập: "kiểm tra độ dơ"
    ChatUI->>Backend: POST /api/chat/
    Backend->>Backend: Kiểm tra độ dài câu (< 4 từ) & phát hiện thiếu thực thể (thiếu tên máy/công đoạn)
    Backend-->>ChatUI: JSON: {response_type: "CLARIFY_QUESTION", answer: "Để tránh nhầm lẫn giữa các Revision tài liệu, vui lòng chọn ngữ cảnh:", clarifying_options: ["Torque bu lông M6 Jig stator HP4", "Mã lỗi E-102 trạm Station 2", "Quy chuẩn độ rung trục chính máy M12"]}
    ChatUI->>ChatUI: Hiển thị câu hỏi làm rõ + Danh sách nút chọn nhanh ngữ cảnh
    Engineer->>ChatUI: Bấm vào nút "➔ Torque bu lông M6 Jig stator HP4"
    ChatUI->>ChatUI: Tự động điền input & Kích hoạt gửi câu hỏi hoàn chỉnh
```

---

### Luồng 5: Truy Vết Mắt Xích Digital Thread & Đồ Thị Neo4j
Áp dụng cho mọi câu hỏi kỹ thuật có liên quan đến linh kiện, máy, trạm hoặc mã lỗi.

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant ChatUI as Copilot Chat UI
    participant Service as DigitalThreadService
    participant Repo as DigitalThreadRepository
    participant BGE as NeuralEmbeddingEngine
    participant DB as SQLite / Postgres
    participant Neo4j as Neo4j Graph DB

    Engineer->>ChatUI: Nhập câu hỏi kỹ thuật
    ChatUI->>Service: trace_lineage(query)
    Service->>Repo: trace_lineage(query)
    Repo->>DB: Lấy danh sách DigitalThreadNode đang hoạt động
    
    alt Khớp Entity Code trực tiếp
        Repo->>Repo: Đối sánh part_id, machine_id, defect_code, jig_id, sop_version với query
    else Đối sánh Ngữ nghĩa Vector
        Repo->>BGE: embed_text(query)
        Repo->>Repo: Tính Cosine Similarity với thread_text (ngưỡng >= 0.40)
    end

    Repo-->>Service: Danh sách Node khớp thực tế (hoặc [] nếu không liên quan)
    Service->>Service: Cấu trúc thành mảng lineage_path 8 tầng
    Service-->>ChatUI: Trả về digital_thread: [{lineage_path, ...}]
    ChatUI->>ChatUI: renderDigitalThreadChain(): Vẽ thanh tím mắt xích nối tiếp các Node
```

---

### Luồng 6: Duy Trì Phiên Hội Thoại Bền Vững (Chat Persistence Qua Tab)
Áp dụng khi kỹ sư chuyển đổi qua lại giữa các màn hình ứng dụng (Copilot $\leftrightarrow$ Dashboard $\leftrightarrow$ Audit $\leftrightarrow$ Documents).

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Kỹ sư Hiện Trường
    participant Browser as Trình duyệt (DOM)
    participant Storage as LocalStorage (denso_chat_history_v1)
    participant Page as Màn hình /chat/

    Engineer->>Page: Nhập câu hỏi & nhận câu trả lời từ AI
    Page->>Storage: saveChatSession(): Lưu mảng JSON tin nhắn người dùng + bot response
    Page->>Page: updateChatCountBadge(): Hiển thị "(1 câu hỏi đã lưu)"
    
    Engineer->>Browser: Bấm thanh điều hướng sang "📊 Dashboard"
    Browser->>Browser: Tải trang /dashboard/ (HTML mới)
    
    Engineer->>Browser: Bấm thanh điều hướng quay lại "💬 LINE-SENSEI Copilot (A3)"
    Browser->>Page: Tải trang /chat/
    Page->>Browser: Sự kiện DOMContentLoaded được kích hoạt
    Page->>Storage: restoreChatSession(): Đọc key denso_chat_history_v1
    Storage-->>Page: Danh sách toàn bộ các lượt chat trước
    Page->>Page: Tái dựng lại toàn bộ User Bubbles, Bot Cards, BBox Buttons, Citations, Thread Chains
    Page->>Page: Tự động khôi phục góc nhìn Split Canvas của câu hỏi gần nhất
    Page->>Page: Cuộn mượt mà xuống cuối khung chat
```

---

### Luồng 7: Bóc Tách OCR & Đồng Bộ Đồ Thị Tri Thức Hàng Loạt
Áp dụng khi ban quản trị nhà máy nạp tài liệu mới vào hệ thống.

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Quản Trị Viên / Kỹ Sư
    participant DocPage as Màn hình Bóc Tách (/documents/)
    participant Backend as Django Documents Service
    participant Surya as Surya OCR / ColPali
    participant BGE as BGE-M3 (GPU)
    participant Qdrant as Qdrant Vector DB
    participant Neo4j as Neo4j Graph DB

    Admin->>DocPage: Bấm "🚀 Đồng Bộ Tất Cả Vào Qdrant & Neo4j"
    DocPage->>Backend: POST /documents/sync-all/
    loop Duyệt từng tài liệu PDF/CAD (88 tài liệu)
        Backend->>Surya: Bóc tách ảnh trang, phát hiện Layout, trích xuất text và tọa độ BBox
        Surya-->>Backend: Danh sách Chunks kèm tọa độ BBox
        Backend->>BGE: Nhúng vector 1024 chiều cho từng chunk nội dung
        BGE-->>Backend: Vector Embeddings
        Backend->>Qdrant: Upsert points vào collection denso_docs
        Backend->>Neo4j: Cypher: MERGE (sop:SOP {code, title}) + Liên kết với Machine/Component
        Backend-->>DocPage: Server-Sent Event (SSE): Log tiến trình dòng lệnh thời gian thực
    end
    DocPage->>DocPage: Hiển thị thông báo hoàn tất: "✓ 88/88 tài liệu đã đồng bộ vào Qdrant & Neo4j"
```

---

## 5. MÔ HÌNH DỮ LIỆU & LƯỢC ĐỒ ĐỒ THỊ (DATA MODELS & NEO4J SCHEMA)

### 5.1. Các Bảng Dữ Liệu Quan Hệ (Core Relational Schema)
Hệ thống sử dụng các Model Django ánh xạ cấu trúc nhà máy:
- **`Document` & `Page` & `Chunk`:** Lưu trữ cây tài liệu kỹ thuật, số trang, đường dẫn ảnh trang, văn bản chunk, và chuỗi JSON tọa độ BBox `[ymin, xmin, ymax, xmax]`.
- **`DigitalThreadNode`:** Lưu trữ mắt xích công nghiệp (`thread_code`, `part_id`, `machine_id`, `process_step`, `jig_id`, `spec_version`, `sop_version`, `defect_code`, `owner_engineer`, `document`, `case`).
- **`SpecCategory` & `DeviationAlert`:** Danh mục thông số kỹ thuật (Torque, Dung sai, Khí nén) và các bản ghi phát hiện lệch chuẩn giữa các Revision.
- **`Expert` & `Skill` & `Case`:** Hồ sơ chuyên gia, bảng kỹ năng tay nghề và 14 ca sự cố kinh điển (CBR Memory).
- **`Knowledge` & `KnowledgeGap` & `Interview`:** Các quy tắc tri thức chuyên gia đã thẩm định và biên bản phỏng vấn Socratic.
- **`Feedback`:** Nhật ký phản hồi của kỹ sư hiện trường phục vụ Closed-loop Learning.

### 5.2. Lược Đồ Đồ Thị Tri Thức Neo4j (Graph RAG Schema)
Trong container `denso-neo4j` (cổng `7687`), đồ thị bao gồm **149 Nodes** và **120+ Relationships**:

```mermaid
graph LR
    Expert((Expert)) -->|SPECIALIZES_IN| Machine((Machine))
    Expert -->|HAS_SKILL| Skill((Skill))
    Expert -->|RESOLVED| Case((Case))
    Expert -->|VALIDATED| KnowledgeRule((KnowledgeRule))

    Case -->|OCCURRED_ON| Machine
    Case -->|HAS_SYMPTOM| Symptom((Symptom))
    Case -->|CAUSED_BY| RootCause((RootCause))
    Case -->|RESOLVED_BY| Solution((Solution))

    Machine -->|HAS_COMPONENT| Component((Component))
    Component -->|EXHIBITS| Symptom
    Symptom -->|CAUSED_BY| RootCause
    RootCause -->|RESOLVED_BY| Solution
    Solution -->|STANDARDIZED_IN| SOP((SOP))

    DigitalThread((DigitalThread)) -->|TRACES_PART| Part((Part))
    Part -->|OPERATES_ON| Machine
    Machine -->|LOCATED_AT| Station((Station))
    Station -->|EQUIPPED_WITH| Jig((Jig))
```

---

## 6. CAM KẾT ZERO-MOCK & BẰNG CHỨNG KIỂM THỬ KỸ THUẬT

### 6.1. Nguyên Tắc "Tuyệt Đối Không Mock" (Zero-Mock Commitment)
1. **Không Hardcode Từ Khóa:** Mọi việc so khớp đều dựa trên **Vector Embeddings (BGE-M3)** hoặc **thuộc tính thực thể trong CSDL**.
2. **Không Fallback Giả:** Khi người dùng hỏi nội dung không liên quan đến nhà máy, hệ thống trả về danh sách rỗng `[]`, tuyệt đối không tự lấy dữ liệu mẫu đắp vào.
3. **Mô hình Chạy Thật Trên GPU:** Mô hình BGE-M3 (1024D) và BGE-Reranker-v2-M3 được tải trực tiếp từ ổ cứng `D:\hf_cache` và chạy bằng **NVIDIA GeForce RTX 3050 Ti Laptop GPU (FP16)**.
4. **Cơ Sở Dữ Liệu Sống:** Toàn bộ dữ liệu được truy vấn và ghi trực tiếp vào container Docker **Qdrant (Port 6333)** và **Neo4j (Port 7687)**.

### 6.2. Bảng Tổng Hợp Kiểm Thử Xác Thực Hệ Thống

| STT | Kịch Bản Thử Nghiệm | Câu Hỏi Kiểm Thử | Cơ Chế Xử Lý | Kết Quả Thực Tế Đạt Được | Bằng Chứng Trực Quan |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Hero Demo: Lệch Chuẩn (Spec Drift)** | *"Torque bu lông M6 Jig stator HP4"* | `DeviationEngineService` so khớp bản ghi `DEV-017` trong CSDL | Cảnh báo CRITICAL (85% rủi ro). Phát hiện lệch giữa 12.5 Nm (Rev.C) và 10.0 Nm (Rev.B) | Canvas tự động mở Bản vẽ Rev.C và khoanh đỏ BBox 12.5 Nm |
| **2** | **Hero Demo: Điểm Mù (Knowledge Gap)** | *"Máy M12 rung giật khi xưởng nóng 45°C"* | `SocraticInterviewService` tính Max Relevance (< 0.52) | Kích hoạt Socratic Room. Chuyển câu hỏi cho Kỹ sư Nguyễn Văn Hùng | Màn hình phải chuyển sang Graph Studio và vẽ Node mới vào Neo4j |
| **3** | **Truy Vết Mắt Xích (Digital Thread)** | *"Mã lỗi E-102 trạm 2"* | `DigitalThreadRepository` khớp Entity & Vector BGE-M3 | Trả về chuỗi `DT-E102-ST2`: Part SOL-24V-01 $\rightarrow$ PRESS-02 $\rightarrow$ Station 2 $\rightarrow$ JIG-PNEU-02 | Badge tím `🔗 DIGITAL THREAD LINEAGE` hiển thị đầy đủ mắt xích |
| **4** | **Tra Cứu Tiêu Chuẩn (SOP Retrieval)** | *"Quy chuẩn độ rung máy M12 là bao nhiêu?"* | HNSW Vector Search + BGE Reranker | Trích xuất chuẩn xác `SOP-023` (Ngưỡng rung bình thường < 2.5 mm/s, dừng máy > 4.5 mm/s) | Canvas tự động mở file `SOP-023` và zoom thẳng vào bảng tiêu chuẩn |
| **5** | **Thiếu Ngữ Cảnh (Clarification)** | *"kiểm tra độ dơ"* | `ClarificationEngine` phát hiện thiếu thực thể | Phản hồi thông minh hỏi lại dòng máy/công đoạn kèm 3 nút bấm gợi ý | Kỹ sư bấm chọn nhanh để tự động gửi câu hỏi hoàn chỉnh |
| **6** | **Thử Nghiệm Câu Hỏi Ngoài Ngành (Negative Test)** | *"Hôm nay thời tiết Hà Nội thế nào?"* | Zero-Mock Vector Matching | Trả về danh sách Digital Thread rỗng `[]` (Không hề có dữ liệu giả) | Hệ thống trả lời không có trong tài liệu nhà máy, hoàn toàn trung thực |

---

*Tài liệu này là đặc tả kỹ thuật chính thức và duy nhất của toàn bộ giải pháp **DENSO Factory Memory 2026**.*
