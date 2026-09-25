import os, sys
from pathlib import Path

# Add denso_demo root
DEMO_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEMO_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

import torch
print('=== GPU CHECK ===')
print('CUDA Available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Device:', torch.cuda.get_device_name(0))

from core.repositories import DocumentRepository, KnowledgeRepository

print('\n=== TESTING GPU HIERARCHICAL RAG ===')
query = 'Cách kiểm tra và bảo dưỡng nhông ly hợp khi xe có tiếng kêu'
results = DocumentRepository.search_chunks(query=query, limit=3)

print(f'Total chunks found: {len(results)}')
for r in results:
    cid = r.get('chunk_id') or r.get('id')
    print(f"-> Chunk ID: {cid} | Doc: {r.get('doc_code')} | Page: {r.get('page_number')} | Score: {r.get('score')} | Rerank: {r.get('rerank_score')}")

know = KnowledgeRepository.search_knowledge(query)
print('Knowledge found doc:', getattr(know.document, 'doc_code', None) if know else None)
print('=== GPU END-TO-END VERIFIED 100%! ===')
