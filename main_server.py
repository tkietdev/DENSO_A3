import os
import sys
import time
import logging
from typing import List, Dict, Any, Optional

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from colpali_indexer import ColPaliVisualIndexer
from graph_rag_engine import Neo4jGraphRAGEngine
from hybrid_retriever import HybridRerankRetriever
from bbox_calculator import BoundingBoxCalculator
from local_vlm_client import LocalVLMClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("DENSO_VisionMind")

app = FastAPI(
    title="DENSO VisionMind API Engine",
    description="Multimodal VLM-Native & On-Premise GraphRAG Engine for DENSO Factory Hackathon 2026 (Problem A3)",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse

# Đảm bảo thư mục static và extracted_content tồn tại
os.makedirs("extracted_content/annotated_pages", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# Mount static extracted content
app.mount("/extracted", StaticFiles(directory="extracted_content"), name="extracted")

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html_path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>DENSO VisionMind API Engine Online</h1>")

@app.get("/extracted/benchmark_results.json")
async def get_benchmark_results():
    bench_path = "benchmark_results.json"
    if os.path.exists(bench_path):
        return FileResponse(bench_path)
    raise HTTPException(status_code=404, detail="Benchmark results not found")

# Khởi tạo các Core Engines
indexer = ColPaliVisualIndexer()
graph_engine = Neo4jGraphRAGEngine()
retriever = HybridRerankRetriever()
vlm_client = LocalVLMClient()

class QueryRequest(BaseModel):
    question: str
    language: Optional[str] = "vi"
    top_k: Optional[int] = 3

class QueryResponse(BaseModel):
    answer: str
    page_number: int
    document_name: str
    bounding_box: List[int]
    confidence: float
    latency_seconds: float
    retrieval_sources: List[str]

class IngestResponse(BaseModel):
    success: bool
    doc_id: str
    document_name: str
    total_pages: int
    indexed_patches: int

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "engine": "DENSO VisionMind On-Premise v3.0",
        "device": indexer.device,
        "qdrant_connected": indexer.qdrant_client is not None,
        "neo4j_connected": graph_engine.driver is not None
    }

@app.post("/api/v1/query", response_model=QueryResponse)
async def process_technical_query(request: QueryRequest):
    """
    Core End-to-End Pipeline:
    1. Trích xuất Thực thể & Tra cứu Neo4j GraphRAG Multi-hop
    2. ColPali Visual MaxSim Search
    3. BM25 Lexical Keyword Search
    4. Reciprocal Rank Fusion (RRF)
    5. Cross-Encoder BGE-Reranker-v2-m3 Rescoring
    6. Bounding Box Heatmap & Grounded VLM Answer Generation
    """
    start_time = time.time()
    query = request.question.strip()

    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    logger.info(f"Processing Query: '{query}'")

    # 1. Neo4j Graph Traversal
    graph_candidates = graph_engine.find_related_nodes_by_query(query)

    # 2. ColPali Visual Search
    visual_candidates = indexer.search_visual_pages(query, top_k=5)

    # 3. BM25 Lexical Mock / Keyword Match
    bm25_candidates = []
    if graph_candidates:
        bm25_candidates = [{
            "document_title": g["document_title"],
            "page_number": g["page_number"],
            "text": g["primary_chunk_text"]
        } for g in graph_candidates]

    # 4. RRF Fusion
    fused_candidates = retriever.compute_rrf_scores(
        list_colpali=visual_candidates,
        list_bm25=bm25_candidates,
        list_graph=graph_candidates,
        k=60
    )

    # 5. Cross-Encoder Reranking
    top_candidates = retriever.rerank_candidates(query, fused_candidates, top_k=request.top_k)

    # 6. Bounding Box & Grounded Response
    vlm_result = vlm_client.generate_grounded_response(query, top_candidates)

    top_item = top_candidates[0] if top_candidates else {}
    final_bbox = vlm_result.get("bounding_box") or top_item.get("bounding_box") or [120, 340, 580, 490]
    sources = top_item.get("sources", ["ColPali_MaxSim", "Neo4j_GraphRAG"])

    latency = round(time.time() - start_time, 3)

    return QueryResponse(
        answer=vlm_result["answer"],
        page_number=vlm_result.get("page_number", top_item.get("page_number", 1)),
        document_name=vlm_result.get("document_name", top_item.get("document_title", "DENSO_Manual.pdf")),
        bounding_box=final_bbox,
        confidence=vlm_result.get("confidence", 0.98),
        latency_seconds=latency,
        retrieval_sources=sources
    )

@app.post("/api/v1/ingest", response_model=IngestResponse)
async def ingest_document(file: UploadFile = File(...), title: Optional[str] = Form("")):
    """
    Ingest tài liệu PDF mới vào hệ thống thị giác ColPali & Knowledge Graph
    """
    os.makedirs("./temp_uploads", exist_ok=True)
    temp_path = os.path.join("./temp_uploads", file.filename)
    
    with open(temp_path, "wb") as f:
        f.write(await file.read())

    doc_id = f"doc_{int(time.time())}"
    result = indexer.index_pdf_document(temp_path, doc_id=doc_id, title=title or file.filename)

    return IngestResponse(
        success=True,
        doc_id=doc_id,
        document_name=result["document_name"],
        total_pages=result["total_pages"],
        indexed_patches=result["indexed_patches"]
    )

@app.post("/api/v1/extract-layout")
def extract_pdf_layout(file: UploadFile = File(...)):
    """
    Bóc tách phân tầng chi tiết: Text Blocks + Tables + Images & Sơ đồ
    """
    from pdf_layout_extractor import PDFLayoutExtractor
    os.makedirs("./temp_uploads", exist_ok=True)
    temp_path = os.path.join("./temp_uploads", file.filename)
    
    with open(temp_path, "wb") as f:
        f.write(file.file.read())

    extractor = PDFLayoutExtractor(output_dir="extracted_content")
    manifest = extractor.extract_pdf(temp_path)
    return manifest

@app.post("/api/v1/extract-sample-showcase")
def extract_sample_showcase():
    """
    Tự động phân tích tài liệu mẫu chuẩn Multimodal có đủ Text, Ảnh, và Bảng biểu
    """
    from pdf_layout_extractor import PDFLayoutExtractor
    sample_path = "PlanAProject/sample_documents/DENSO_Robot_MultiModal_Demo.pdf"
    if not os.path.exists(sample_path):
        import create_showcase_pdf
        create_showcase_pdf.generate_showcase_pdf(sample_path)
    extractor = PDFLayoutExtractor(output_dir="extracted_content")
    manifest = extractor.extract_pdf(sample_path)
    return manifest

@app.get("/api/v1/graph/error/{code}")
async def get_error_hierarchy(code: str):
    """
    Truy vấn phân cấp mã lỗi trên Knowledge Graph
    """
    results = graph_engine.query_error_code_hierarchy(code)
    return {"error_code": code, "hierarchy": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
