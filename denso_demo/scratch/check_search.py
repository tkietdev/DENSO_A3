import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

q = "cách chỉnh shim và đo khe hở thước lá đĩa ép puly khi ly hợp bị trượt"
from core.repositories import DocumentRepository
hits = DocumentRepository.search_chunks(q, limit=6)
print(f"Total hits returned: {len(hits)}")
for i, h in enumerate(hits):
    doc = h.get('doc_code') or ''
    p = h.get('page_number', 1)
    s = h.get('score', 0)
    cnt = (h.get('content') or '').encode('ascii', 'ignore').decode('ascii')[:70]
    print(f"#{i+1}: {doc} P{p} score={s} | {cnt}")
