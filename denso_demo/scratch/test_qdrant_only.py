import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from documents.services.vector_db_service import QdrantVectorDBService

vec = QdrantVectorDBService()
queries = [
    'cách tháo phe cài giữ trục máy nén để thay thế mà không làm biến dạng rãnh',
    'nguyên nhân bugi iridium bị bám muội đen đầu sứ cách điện',
    'độ mòn và khe hở má phanh đĩa DENSO'
]

for q in queries:
    print(f"\n==========================================")
    print(f"QUERY: {q}")
    print(f"==========================================")
    hits = vec.vector_search(query_text=q, top_k=4, collection_name='denso_chunks')
    for idx, h in enumerate(hits):
        t = (h.get('original_name') or '')[:40]
        c = (h.get('text') or '').replace('\n', ' ')[:70]
        print(f"  #{idx+1} [{h.get('doc_code')} P.{h.get('page_number')}]: {t} | Score: {h.get('score')} | {c}")
