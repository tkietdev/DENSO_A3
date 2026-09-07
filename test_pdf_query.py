import os
import sys
import time
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from colpali_indexer import ColPaliVisualIndexer
from graph_rag_engine import Neo4jGraphRAGEngine
from hybrid_retriever import HybridRerankRetriever
from bbox_calculator import BoundingBoxCalculator
from local_vlm_client import LocalVLMClient

def test_single_pdf_query(pdf_path: str, question: str, output_image_path: str = "annotated_pdf_result.png"):
    print("=" * 80)
    print(f"📄 [KIỂM TRA DỮ LIỆU PDF TRỰC QUAN]: {os.path.basename(pdf_path)}")
    print(f"❓ Câu hỏi: {question}")
    print("=" * 80)

    # 1. Khởi tạo Pipeline
    indexer = ColPaliVisualIndexer()
    graph_engine = Neo4jGraphRAGEngine()
    retriever = HybridRerankRetriever()
    vlm_client = LocalVLMClient()

    # 2. Ingest PDF
    doc_id = f"test_{int(time.time())}"
    print(f"\n[BƯỚC 1] Đang render & Ingest PDF: '{pdf_path}'...")
    images = indexer.render_pdf_to_images(pdf_path, dpi=200)
    print(f"  -> Đã trích xuất thành công {len(images)} trang ảnh PDF.")

    ingest_info = indexer.index_pdf_document(pdf_path, doc_id=doc_id)
    print(f"  -> Đã lập chỉ mục {ingest_info['indexed_patches']} visual patches vào Vector Store.")

    # 3. Hybrid Retrieval
    print(f"\n[BƯỚC 2] Thực hiện Tri-Stage Retrieval (ColPali Visual + Neo4j Graph + BM25)...")
    t0 = time.time()
    graph_cand = graph_engine.find_related_nodes_by_query(question)
    visual_cand = indexer.search_visual_pages(question, top_k=3)
    bm25_cand = [{"document_title": g["document_title"], "page_number": g["page_number"], "text": g["primary_chunk_text"]} for g in graph_cand]

    fused = retriever.compute_rrf_scores(visual_cand, bm25_cand, graph_cand, k=60)
    top_candidates = retriever.rerank_candidates(question, fused, top_k=3)

    # 4. VLM Grounded Response
    print(f"\n[BƯỚC 3] VLM Engine phân tích và tạo câu trả lời Grounded...")
    vlm_resp = vlm_client.generate_grounded_response(question, top_candidates)
    latency_ms = round((time.time() - t0) * 1000, 1)

    target_page_idx = max(0, min(len(images) - 1, vlm_resp.get("page_number", 1) - 1))
    target_img = images[target_page_idx].copy()
    bbox = vlm_resp.get("bounding_box", [100, 100, 500, 300])

    # 5. Vẽ Bounding Box đỏ trực tiếp lên trang PDF
    print(f"\n[BƯỚC 4] Vẽ Visual Bounding Box {bbox} lên Trang {target_page_idx + 1}...")
    draw = ImageDraw.Draw(target_img)
    # Vẽ khung chữ nhật viền đỏ dày 4px
    draw.rectangle(bbox, outline="red", width=5)
    # Gắn nhãn Citation Tag
    label_text = f"DENSO Citation | Page {target_page_idx + 1} | Conf: {int(vlm_resp.get('confidence', 0.98)*100)}%"
    draw.rectangle([bbox[0], max(0, bbox[1] - 30), bbox[0] + 350, bbox[1]], fill="red")
    draw.text((bbox[0] + 10, max(0, bbox[1] - 25)), label_text, fill="white")

    target_img.save(output_image_path)
    print(f"  -> Đã lưu ảnh kết quả khoanh vùng Bounding Box tại: '{output_image_path}'")

    print("\n" + "=" * 80)
    print("🎯 KẾT QUẢ TRẢ VỀ CHO NGƯỜI DÙNG:")
    print("=" * 80)
    print(f"💬 Câu trả lời : \n{vlm_resp['answer']}")
    print(f"📄 Tài liệu     : {vlm_resp.get('document_name')}")
    print(f"📖 Số trang    : Trang {vlm_resp.get('page_number')}")
    print(f"📍 Bounding Box: {bbox}")
    print(f"⚡ Độ trễ       : {latency_ms} ms")
    print("=" * 80)

if __name__ == "__main__":
    sample_pdf = "PlanAProject/sample_documents/DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf"
    if not os.path.exists(sample_pdf):
        sample_pdf = "PlanAProject/sample_documents/Sample_Technical_Doc.pdf"
    
    test_query = "Nếu máy báo lỗi E-102, linh kiện đầu tiên cần kiểm tra theo quy trình là gì?"
    if len(sys.argv) > 1:
        test_query = " ".join(sys.argv[1:])

    test_single_pdf_query(sample_pdf, test_query)
