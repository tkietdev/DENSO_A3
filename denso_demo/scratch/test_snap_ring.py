import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from core.services import KnowledgeIntelligenceService

svc = KnowledgeIntelligenceService()
q = "cách tháo phe cài giữ trục máy nén để thay thế mà không làm biến dạng rãnh"
res = svc.process_chat(q)

print("\n=== RESPONSE TYPE ===")
print(res.get('response_type'))

print("\n=== VISUAL TARGET ===")
vt = res.get('visual_target')
if vt:
    print(f"Doc: {vt.get('doc_code')}, Page: {vt.get('page_number')}, BBox: {vt.get('bbox')}")
    print(f"Label: {vt.get('label')}")
else:
    print("None")

print("\n=== TOP 4 CITATIONS ===")
for c in res.get('citations', [])[:4]:
    print(f"- {c.get('title')}: {c.get('type')} ({c.get('confidence')})")

print("\n=== ANSWER PREVIEW ===")
print((res.get('answer') or '')[:300])
