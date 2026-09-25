import os, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEMO_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from core.services import KnowledgeIntelligenceService

test_queries = [
    {
        "intent": "Bảo dưỡng & Căn chỉnh Bearing",
        "question": "Quy trình căn chỉnh khe hở bạc đạn bearing trục chính B-230 và dung sai cho phép là bao nhiêu?",
        "expected_doc": "SOP-023"
    },
    {
        "intent": "Lắp đặt Snap Ring máy nén",
        "question": "Làm thế nào để lắp đặt vòng chặn snap ring cho máy nén compressor đúng kỹ thuật tránh biến dạng?",
        "expected_doc": "PA-DOC-065"
    },
    {
        "intent": "Lỗi Ly Hợp A/C nhấp nháy đèn",
        "question": "Xe bị lỗi ly hợp điều hòa không hoạt động (A/C Clutch Inoperative) và đèn A/C nhấp nháy thì kiểm tra nguyên nhân gì?",
        "expected_doc": "PA-DOC-063"
    },
    {
        "intent": "Chẩn đoán Starter",
        "question": "Cách chẩn đoán sự cố máy khởi động starter khi động cơ không quay?",
        "expected_doc": "PA-DOC-079"
    },
    {
        "intent": "Lắp ráp Cụm Stator Bơm HP4",
        "question": "Hướng dẫn các bước lắp ráp cụm Stator bơm cao áp HP4 theo tiêu chuẩn kỹ thuật",
        "expected_doc": "DOC-SOP-HP4"
    },
    {
        "intent": "Chẩn đoán Ly Hợp và Van Giãn Nở",
        "question": "Bảng tra cứu sơ đồ chẩn đoán sự cố ly hợp (Clutch) và van tiết lưu giãn nở (Expansion)",
        "expected_doc": "PA-DOC-081"
    }
]

print("================================================================================")
print("🚀 KIỂM THỬ TRUY VẤN TRI THỨC VÀ ĐỘ CHÍNH XÁC TÀI LIỆU (GPU ACCELERATED)")
print("================================================================================\n")

service = KnowledgeIntelligenceService()

for idx, t in enumerate(test_queries, 1):
    q = t["question"]
    exp = t["expected_doc"]
    print(f"[{idx}/6] MỤC ĐÍCH: {t['intent']}")
    print(f"  ❓ Câu hỏi: {q}")
    print(f"  🎯 Tài liệu kỳ vọng: {exp}")
    
    res = service.process_chat(q)
    
    has_gap = res.get('has_gap', False)
    citations = res.get('citations', [])
    vis = res.get('visual_target') or {}
    matched_doc = vis.get('doc_code') or (citations[0].get('doc_code') if citations else None)
    
    print(f"  📄 Tài liệu tìm được: {matched_doc} (Trang {vis.get('page_number')})")
    print(f"  📍 Bounding Box: {vis.get('bbox')}")
    print(f"  🔍 Trích dẫn: {len(citations)} đoạn")
    
    # Check correctness
    is_correct = (matched_doc == exp) or any(c.get('doc_code') == exp for c in citations)
    status_str = "✅ ĐÚNG TÀI LIỆU" if is_correct else f"❌ SAI (Tìm thấy: {matched_doc})"
    print(f"  📊 Kết quả: {status_str}")
    
    # Answer summary
    ans = res.get('answer', '').replace('\n', ' ')[:140]
    print(f"  💬 Câu trả lời tóm tắt: {ans}...\n")
    print("-" * 80)
