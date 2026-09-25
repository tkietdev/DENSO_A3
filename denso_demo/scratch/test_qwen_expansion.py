import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from core.services import QwenAIService

qwen = QwenAIService()
test_queries = [
    "cách chỉnh shim và đo khe hở thước lá đĩa ép puly khi ly hợp bị trượt",
    "làm sao để biết van tiết lưu bị tắc hay đóng băng khi áp suất thấp tụt sâu",
    "robot đang chạy tự nhiên báo lỗi quá tải trục J4 mòn vòng bi"
]

for q in test_queries:
    prompt = (
        f"Bạn là AI chuyên gia kỹ thuật DENSO. Đối với câu hỏi hiện trường: '{q}', "
        f"hãy trích xuất các từ khóa kỹ thuật cốt lõi và thuật ngữ tiếng Anh tương đương "
        f"thường gặp trong tài liệu hướng dẫn nhà máy (tên chi tiết, hiện tượng sự cố, thông số). "
        f"Chỉ trả về các từ khóa cách nhau bởi dấu phẩy."
    )
    resp = qwen._call_llm([{"role": "user", "content": prompt}], max_tokens=60, temperature=0.0)
    print(f"\n[QUERY]: {q}")
    print(f"[EXPANDED KEYWORDS]: {resp}")
