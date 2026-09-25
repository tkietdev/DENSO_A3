import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'PlanAProject'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from documents.services.vector_db_service import QdrantVectorDBService
from documents.services.reranker_service import BGERerankerService
from core.models import Chunk
from django.db.models import Q

qs = QdrantVectorDBService()
reranker = BGERerankerService()

query = "cách chỉnh shim và đo khe hở thước lá đĩa ép puly khi ly hợp bị trượt"

# 1. Thu thập ứng viên đa tầng (Vector Search + Semantic Tokens)
candidates = []
seen_ids = set()

# A. Neural Dense Vector Search từ Qdrant
v_hits = qs.vector_search(query, top_k=25, collection_name='denso_chunks')
for h in v_hits:
    cid = h.get('chunk_id')
    if cid and cid not in seen_ids:
        seen_ids.add(cid)
        candidates.append({
            'chunk_id': cid,
            'doc_code': h.get('doc_code', ''),
            'page_number': h.get('page_number', 1),
            'text': h.get('content') or h.get('text') or '',
            'bbox': h.get('bbox') or [],
            'initial_score': h.get('score', 0.0)
        })

print(f"Tổng số ứng viên thu được từ Qdrant: {len(candidates)}")

# 2. Rerank 100% bằng Neural Cross-Encoder (BAAI/bge-reranker-v2-m3)
reranked = reranker.rerank(query, candidates, top_k=10)

print("\n=== TOP KẾT QUẢ SAU NEURAL CROSS-ENCODER RERANKING ===")
for i, r in enumerate(reranked):
    doc = r.get('doc_code')
    page = r.get('page_number')
    score = r.get('rerank_score')
    text_snippet = (r.get('text') or '').encode('ascii', 'ignore').decode('ascii')[:80]
    print(f"#{i+1}: {doc} P{page} (Cross-Encoder: {score}%) | {text_snippet}")
