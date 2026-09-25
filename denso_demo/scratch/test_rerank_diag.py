import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from core.models import Chunk, Document
from documents.services.reranker_service import BGERerankerService

reranker = BGERerankerService()
q = 'cách tháo phe cài giữ trục máy nén để thay thế mà không làm biến dạng rãnh'

doc = Document.objects.filter(doc_code='PA-DOC-065').first()
chunks = list(Chunk.objects.filter(page__document=doc)[:5])
cands = [{'chunk_id': c.id, 'text': c.content, 'doc_code': 'PA-DOC-065', 'page_number': c.page.page_number} for c in chunks]

# Thêm 2 chunk không liên quan
other_chunks = list(Chunk.objects.filter(page__document__doc_code='PA-DOC-001')[:2])
cands.extend([{'chunk_id': c.id, 'text': c.content, 'doc_code': 'PA-DOC-001', 'page_number': c.page.page_number} for c in other_chunks])

ranked = reranker.rerank(q, cands, top_k=5)
print('=== RERANK RESULTS ===')
for r in ranked:
    txt = r['text'].replace('\n', ' ')[:70]
    print(f"{r['doc_code']} P.{r['page_number']} | Rerank Score: {r['rerank_score']} | {txt}")
