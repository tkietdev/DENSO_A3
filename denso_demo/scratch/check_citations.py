import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from core.services import KnowledgeIntelligenceService

s = KnowledgeIntelligenceService()
res = s.process_chat('Quy trình lắp ráp và lực siết bu lông vòng bi B-230')

citations = res.get('citations', [])
with open('scratch/check_citations_out.txt', 'w', encoding='utf-8') as f:
    f.write(f"TOTAL CITATIONS: {len(citations)}\n")
    for c in citations:
        title = c.get('title', '')
        conf = c.get('confidence', '')
        score = c.get('score', 0)
        ctype = c.get('type', '')
        f.write(f" - [{conf}] (score={score}) type={ctype} : {title}\n")

print("WROTE OUTPUT TO scratch/check_citations_out.txt")
