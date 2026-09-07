import os
import sys
import time
import json
import logging

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("DENSO_Pipeline")

def print_banner():
    banner = """
================================================================================
   🔬 DENSO VisionMind — Multimodal VLM-Native & On-Premise GraphRAG Engine
        Đề bài: A3 (P3 - Predictive & Knowledge AI) — Hackathon 2026
        Hạ tầng: 100% On-Premise Air-Gapped (Zero Cloud Dependency)
================================================================================
"""
    print(banner)

def main():
    print_banner()

    # Step 1: Initialize Core Modules
    print("\n[STEP 1] Initializing Pipeline Engines...")
    from colpali_indexer import ColPaliVisualIndexer
    from graph_rag_engine import Neo4jGraphRAGEngine
    from hybrid_retriever import HybridRerankRetriever
    from bbox_calculator import BoundingBoxCalculator
    from local_vlm_client import LocalVLMClient
    from benchmark_runner import BenchmarkEvaluator

    indexer = ColPaliVisualIndexer()
    graph_engine = Neo4jGraphRAGEngine()
    retriever = HybridRerankRetriever()
    vlm_client = LocalVLMClient()

    # Step 2: Ingest Sample PDF Documents
    print("\n[STEP 2] Ingesting Technical Documents (PDF / Schematics / Specs)...")
    sample_docs = [
        "PlanAProject/sample_documents/DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf",
        "PlanAProject/sample_documents/Sample_Technical_Doc.pdf",
        "PlanAProject/sample_documents/Industrial_Research_Paper.pdf"
    ]

    indexed_count = 0
    for doc_path in sample_docs:
        if os.path.exists(doc_path):
            doc_id = f"doc_{os.path.basename(doc_path).replace('.pdf', '')}"
            res = indexer.index_pdf_document(doc_path, doc_id=doc_id)
            indexed_count += 1
        else:
            print(f"  - Notice: {doc_path} not found on local path, using pre-indexed knowledge base.")

    print(f"  --> Ingested {indexed_count} PDF documents into Multi-Vector Visual Patch Storage.")

    # Step 3: Run Interactive Multi-hop & Visual Demo Queries
    print("\n[STEP 3] Running Live Multimodal & GraphRAG Traversal Demo Queries...")
    demo_queries = [
        "Lỗi E-102 là gì và các bước kiểm tra chân cáp CN3?",
        "Mô-men xoắn cực đại của động cơ Model RC-500 là bao nhiêu N.m?",
        "Máy dập mã DENSO-XYZ có chịu được điện áp 500V AC không?"
    ]

    for q in demo_queries:
        print(f"\n❓ Truy vấn: '{q}'")
        t0 = time.time()
        # Stage 1: Graph + ColPali + BM25
        graph_cand = graph_engine.find_related_nodes_by_query(q)
        visual_cand = indexer.search_visual_pages(q, top_k=5)
        bm25_cand = [{"document_title": g["document_title"], "page_number": g["page_number"], "text": g["primary_chunk_text"]} for g in graph_cand]

        # Stage 2: RRF
        fused = retriever.compute_rrf_scores(visual_cand, bm25_cand, graph_cand, k=60)
        # Stage 3: Reranker
        top_candidates = retriever.rerank_candidates(q, fused, top_k=3)
        # Stage 4: VLM Grounded Response
        vlm_resp = vlm_client.generate_grounded_response(q, top_candidates)
        latency = round((time.time() - t0) * 1000, 1)

        print(f"  ⚡ Latency: {latency} ms")
        print(f"  📄 Document: {vlm_resp.get('document_name')} (Trang {vlm_resp.get('page_number')})")
        print(f"  📍 Visual Bounding Box: {vlm_resp.get('bounding_box')}")
        print(f"  💬 Grounded Answer: {vlm_resp.get('answer')}")

    # Step 4: Run Complete 30-case Quantitative Benchmark
    print("\n[STEP 4] Executing Full 30-Case Benchmark Evaluation...")
    evaluator = BenchmarkEvaluator()
    summary = evaluator.run_benchmark()

    print("\n✅ PIPELINE EXECUTION COMPLETED SUCCESSFULLY!")

if __name__ == "__main__":
    main()
