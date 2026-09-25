import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from core.repositories import DocumentRepository

test_queries = [
    'cách tháo phe cài giữ trục máy nén để thay thế mà không làm biến dạng rãnh',
    'nguyên nhân bugi iridium bị bám muội đen đầu sứ cách điện',
    'độ mòn và khe hở má phanh đĩa DENSO'
]

for q in test_queries:
    print(f"\n==========================================")
    print(f"QUERY: {q}")
    print(f"==========================================")
    hits = DocumentRepository.search_chunks(q, limit=4)
    for idx, h in enumerate(hits):
        t = h.get('document_title', '')[:40]
        c = h.get('content', '').replace('\n', ' ')[:70]
        print(f"  #{idx+1} [{h.get('doc_code')} P.{h.get('page_number')}]: {t} | Score: {h.get('score')} | {c}")
