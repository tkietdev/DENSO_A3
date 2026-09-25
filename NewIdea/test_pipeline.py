import os
import sys
import django
import json

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

os.environ['TEMP'] = r'D:\temp'
os.environ['TMP'] = r'D:\temp'
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from core.models import ShopfloorInquiry, Knowledge, Expert

def test_full_pipeline():
    print("=" * 65)
    print(" BẮT ĐẦU KIỂM THỬ TOÀN DIỆN NEWIDEA ZERO-ERROR ENGINE & NEO4J DISTILLATION")
    print("=" * 65)

    client = Client()

    # 1. TEST GIAO DIỆN CHAT CHÍNH
    print("\n[BƯỚC 1]: Kiểm tra Giao diện Chat Dùng Chung (/chat/)...")
    res = client.get('/chat/')
    assert res.status_code == 200, f"Chat view error: {res.status_code}"
    print("  -> Thành công: HTTP 200 OK")

    # 2. TEST LỚP 1 & 2: CÂU HỎI ĐÃ CÓ BẰNG CHỨNG & BBOX
    print("\n[BƯỚC 2]: Kỹ thuật viên hỏi câu hỏi đã có quy chuẩn SOP-023...")
    q1 = "Máy M12 rung 4.8 mm/s thì xử lý thế nào?"
    res = client.post('/api/ask/', data=json.dumps({
        'query': q1,
        'operator_name': 'Kỹ thuật viên Nguyễn Văn Tuấn (Trạm 3)',
        'machine': 'Máy gia công M12'
    }), content_type='application/json')
    assert res.status_code == 200
    data1 = res.json()
    print(f"  -> Trạng thái: {data1.get('status')}")
    print(f"  -> Độ tin cậy: {int(data1.get('confidence', 0) * 100)}%")
    assert data1.get('fail_safe') is False, "Câu hỏi này phải đạt chuẩn không bị fail-safe"
    assert data1.get('visual_grounding') is not None, "Phải có minh chứng BBox"
    print(f"  -> BBox: {data1['visual_grounding'].get('bbox')} tại {data1['visual_grounding'].get('doc_code')}")

    # 3. TEST LỚP 4: SỰ CỐ MỚI -> KÍCH HOẠT FAIL-SAFE & ROUTING CHUYÊN GIA
    print("\n[BƯỚC 3]: Kỹ thuật viên hỏi sự cố mới chưa có SOP chắc chắn (Kích hoạt Fail-Safe)...")
    q2 = "Robot 4-Axis DENSO bị giật trục số 6 và báo mã lỗi ALARM-E999 lạ chưa từng gặp thì xử lý sao?"
    res = client.post('/api/ask/', data=json.dumps({
        'query': q2,
        'operator_name': 'Kỹ thuật viên Trần Văn Hùng',
        'machine': 'Robot 4-Axis DENSO'
    }), content_type='application/json')
    assert res.status_code == 200
    data2 = res.json()
    print(f"  -> Trạng thái: {data2.get('status')}")
    print(f"  -> Kích hoạt Fail-Safe: {data2.get('fail_safe')}")
    assert data2.get('fail_safe') is True, "Phải kích hoạt Fail-Safe vì câu hỏi mới!"
    ticket_id = data2.get('ticket_id')
    ticket_code = data2.get('ticket_code')
    expert_name = data2.get('assigned_expert', {}).get('name')
    print(f"  -> Đã tạo Ticket: [{ticket_code}] - Chỉ định Chuyên gia: {expert_name}")

    # 4. TEST API THÔNG BÁO CHO CHUYÊN GIA
    print("\n[BƯỚC 4]: Kiểm tra Chuông thông báo của Chuyên gia (/api/notifications/)...")
    res = client.get('/api/notifications/')
    assert res.status_code == 200
    notif_data = res.json()
    print(f"  -> Số lượng thông báo chờ giải đáp: {notif_data.get('count')}")
    assert notif_data.get('count') > 0, "Phải có ít nhất 1 thông báo chờ!"

    # 5. TEST GIAO DIỆN KHUNG CHAT CHUYÊN GIA
    print(f"\n[BƯỚC 5]: Chuyên gia bấm vào thông báo mở Khung Chat Chuyên Biệt (/expert/ticket/{ticket_id}/)...")
    res = client.get(f'/expert/ticket/{ticket_id}/')
    assert res.status_code == 200, f"Expert view error: {res.status_code}"
    print("  -> Thành công: HTTP 200 OK (Khung chat chuyên gia tải hoàn hảo)")

    # 6. TEST HÀNH ĐỘNG CỐT LÕI: CHUYÊN GIA BẤM [TRẢ LỜI CÂU HỎI ĐANG THẮC MẮC] -> LƯU NEO4J
    print(f"\n[BƯỚC 6]: Chuyên gia bấm [TRẢ LỜI CÂU HỎI ĐANG THẮC MẮC (LƯU VÀO NEO4J)]...")
    expert_answer_text = (
        "Nguyên nhân do van xả khí E-102 bị kẹt màng cao su khi nhiệt độ dầu vượt 50°C. "
        "Cách xử lý: Tắt nguồn khí, tháo cụm van và ngâm rửa bằng dung môi Isopropyl, "
        "sau đó tra mỡ chịu nhiệt Kluber theo SOP-015."
    )
    res = client.post('/api/expert_answer/', data=json.dumps({
        'ticket_id': ticket_id,
        'expert_answer': expert_answer_text,
        'expert_name': expert_name
    }), content_type='application/json')
    assert res.status_code == 200
    answer_data = res.json()
    assert answer_data.get('success') is True, "Lưu câu trả lời chuyên gia phải thành công"
    ent = answer_data.get('extracted_entities', {})
    print(f"  -> Bóc tách thực thể thành công:")
    print(f"     + Thiết bị (Machine): {ent.get('machine')}")
    print(f"     + Linh kiện (Component): {ent.get('component')}")
    print(f"     + Triệu chứng (Symptom): {ent.get('symptom')}")
    print(f"     + Nguyên nhân (RootCause): {ent.get('root_cause')}")
    print(f"     + Giải pháp (Solution): {ent.get('solution')}")
    print(f"     + Quy chuẩn (SOP): {ent.get('sop_code')}")
    print(f"  -> Trạng thái đồng bộ Neo4j: {answer_data.get('neo4j_synced')}")
    print(f"  -> Câu lệnh Cypher thực thi:")
    for line in answer_data.get('cypher', '').split('\n')[:5]:
        print(f"     {line}")

    # 7. KIỂM TRA TICKET ĐÃ ĐƯỢC CHUYỂN TRẠNG THÁI SANG RESOLVED
    ticket = ShopfloorInquiry.objects.get(id=ticket_id)
    assert ticket.status == 'RESOLVED', "Ticket phải ở trạng thái RESOLVED!"
    print(f"\n[BƯỚC 7]: Ticket [{ticket_code}] chuyển trạng thái thành công sang: {ticket.status}")

    print("\n" + "=" * 65)
    print(" ✅ TOÀN BỘ 7 BƯỚC KIỂM THỬ ĐÃ ĐẠT KẾT QUẢ HOÀN HẢO 100%!")
    print("=" * 65)

if __name__ == '__main__':
    test_full_pipeline()
