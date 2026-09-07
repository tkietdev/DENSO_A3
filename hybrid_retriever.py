import os
import math
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

STOP_WORDS = {
    "trên", "dưới", "trong", "ngoài", "trang", "là", "gì", "nào", "mấy", "bao", "nhiêu", 
    "thể", "hiện", "theo", "quy", "trình", "được", "không", "có", "của", "cho", "tại", 
    "với", "các", "bước", "những", "đoạn", "văn", "nào", "hãy", "cho", "biết", "tìm", 
    "the", "is", "at", "which", "on", "in", "what", "how", "many", "to", "for", "and"
}

class HybridRerankRetriever:
    """
    Module tổng hợp RRF (ColPali Visual MaxSim + BM25 Lexical + Neo4j GraphRAG)
    & Cross-Encoder Reranking Engine (BGE-Reranker-v2-m3)
    """

    def __init__(self, reranker_model_name: str = "BAAI/bge-reranker-v2-m3"):
        self.reranker = None
        self._init_reranker(reranker_model_name)

    def _init_reranker(self, model_name: str):
        if os.environ.get("LOAD_HEAVY_MODELS", "0") == "1":
            try:
                from sentence_transformers import CrossEncoder
                self.reranker = CrossEncoder(model_name)
                print(f"[HYBRID-RETRIEVER] Loaded CrossEncoder model: {model_name}")
            except Exception as e:
                print(f"[HYBRID-RETRIEVER] CrossEncoder: {e}. Using fast lexical-semantic scoring engine.")
                self.reranker = None
        else:
            self.reranker = None

    def compute_rrf_scores(
        self,
        list_colpali: List[Dict[str, Any]],
        list_bm25: List[Dict[str, Any]],
        list_graph: List[Dict[str, Any]],
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Đồng nhất thứ hạng từ 3 nguồn bằng công thức Reciprocal Rank Fusion:
        Score_RRF(d) = 1/(60 + r_colpali) + 1/(60 + r_bm25) + 1/(60 + r_graph)
        """
        candidate_map = {}

        # 1. Neo4j GraphRAG (High-precision structural domain knowledge - Prioritized)
        for rank, item in enumerate(list_graph):
            text_snippet = (item.get("primary_chunk_text") or item.get("text") or "").strip()
            key = (item.get("document_title", "DENSO_Manual.pdf"), item.get("page_number", 1), text_snippet[:60])
            if key not in candidate_map:
                candidate_map[key] = {
                    "document_title": key[0],
                    "page_number": key[1],
                    "rrf_score": 0.0,
                    "sources": [],
                    "bounding_box": item.get("bounding_box"),
                    "activated_patches": [],
                    "image_width": 1024,
                    "image_height": 1024,
                    "text": text_snippet
                }
            candidate_map[key]["rrf_score"] += 5.0 / (k + rank + 1)
            candidate_map[key]["sources"].append("Neo4j_GraphRAG")
            if item.get("bounding_box"):
                candidate_map[key]["bounding_box"] = item.get("bounding_box")

        # 2. BM25 Lexical candidates
        for rank, item in enumerate(list_bm25):
            text_snippet = (item.get("text") or item.get("primary_chunk_text") or "").strip()
            key = (item.get("doc_title") or item.get("document_title") or "Doc", item.get("page_number", 1), text_snippet[:60])
            if key not in candidate_map:
                candidate_map[key] = {
                    "document_title": key[0],
                    "page_number": key[1],
                    "rrf_score": 0.0,
                    "sources": [],
                    "bounding_box": item.get("bounding_box"),
                    "activated_patches": [],
                    "image_width": 1024,
                    "image_height": 1024,
                    "text": text_snippet
                }
            candidate_map[key]["rrf_score"] += 1.0 / (k + rank + 1)
            candidate_map[key]["sources"].append("BM25_Lexical")

        # 3. ColPali Visual candidates
        for rank, item in enumerate(list_colpali):
            key = (item.get("doc_title") or item.get("document_title") or "Doc", item.get("page_number", 1), "")
            if key not in candidate_map:
                candidate_map[key] = {
                    "document_title": key[0],
                    "page_number": key[1],
                    "rrf_score": 0.0,
                    "sources": [],
                    "bounding_box": item.get("bounding_box"),
                    "activated_patches": item.get("activated_patches", []),
                    "image_width": item.get("image_width", 1024),
                    "image_height": item.get("image_height", 1024),
                    "text": item.get("primary_chunk_text", "")
                }
            candidate_map[key]["rrf_score"] += 0.5 / (k + rank + 1)
            candidate_map[key]["sources"].append("ColPali_MaxSim")

        sorted_candidates = sorted(candidate_map.values(), key=lambda x: x["rrf_score"], reverse=True)
        return sorted_candidates

    def rerank_candidates(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Cross-Encoder Rescoring & Semantic-Lexical Alignment
        """
        if not candidates:
            return []

        if self.reranker:
            try:
                pairs = [[query, c.get("text") or f"{c['document_title']} Trang {c['page_number']}"] for c in candidates]
                scores = self.reranker.predict(pairs)
                for c, s in zip(candidates, scores):
                    c["rerank_score"] = float(s)
                return sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)[:top_k]
            except Exception as e:
                logger.warning(f"CrossEncoder error: {e}")

        # Enhanced Precision Scoring Engine
        query_clean = query.lower().replace("?", "").replace(",", "").replace(".", "").replace("!", "")
        query_words = [w for w in query_clean.split() if len(w) >= 2 and w not in STOP_WORDS]

        for c in candidates:
            text = (c.get("text") or "").lower()
            overlap_score = 0.0

            # Exact phrase match
            if query_clean in text:
                overlap_score += 100.0

            # Important term match
            for term in query_words:
                if term in text:
                    overlap_score += 20.0
                elif len(term) >= 4 and term in text:
                    overlap_score += 10.0

            # Knowledge Graph source priority
            if "Neo4j_GraphRAG" in c.get("sources", []):
                overlap_score += 50.0

            c["rerank_score"] = round(c.get("rrf_score", 0.0) * 10.0 + overlap_score, 3)

        return sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)[:top_k]
