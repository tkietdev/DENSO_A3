import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import django

# Khởi tạo môi trường Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import Document, DocumentPage, Chunk, Expert, Case, DigitalThreadNode, DeviationAlert

def seed_data():
    print("[DENSO] Bat dau nap du lieu Hero Demo & Digital Thread...", flush=True)

    # 1. Chuyên gia
    exp_hung, _ = Expert.objects.get_or_create(
        expert_code='EXP001',
        defaults={
            'name': 'Kỹ sư Nguyễn Văn Hùng',
            'department': 'Bảo trì Cơ điện (Maintenance)',
            'position': 'Senior Line Master',
            'experience_years': 15,
            'description': 'Chuyên gia xử lý thủy lực, khí nén và cân chỉnh máy ép tự động.'
        }
    )

    exp_long, _ = Expert.objects.get_or_create(
        expert_code='EXP002',
        defaults={
            'name': 'Kỹ sư Lê Hoàng Long',
            'department': 'Kỹ thuật Sản xuất (Production Engineering - PE)',
            'position': 'PE Leader Line 3',
            'experience_years': 8,
            'description': 'Phụ trách quy trình Model Changeover và kiểm soát sai lệch thông số kỹ thuật.'
        }
    )

    # 2. Tài liệu Bản vẽ Rev.C (Mới nhất)
    doc_dwg, _ = Document.objects.get_or_create(
        doc_code='DOC-DWG-HP4',
        defaults={
            'title': 'Bản vẽ Kỹ thuật Bơm Cao Áp DENSO-HP4 (Rev.C)',
            'doc_type': 'DRAWING',
            'description': 'Bản vẽ 2D thiết kế cụm thân bơm và đồ gá stator. Cập nhật moment siết bu lông M6 lên 12.5 Nm.',
            'language': 'Japanese/English/Vietnamese',
            'status': 'PROCESSED'
        }
    )
    p_dwg, _ = DocumentPage.objects.get_or_create(document=doc_dwg, page_number=1, defaults={'ocr_text': 'DENSO HP4 COMMON RAIL PUMP - TORQUE SPEC M6: 12.5 Nm'})
    Chunk.objects.get_or_create(
        page=p_dwg,
        chunk_type='figure',
        defaults={
            'content': 'Bản vẽ CAD cụm stator DENSO-HP4: Bulong M6x20 cấp bền 8.8, Moment siết tiêu chuẩn: 12.5 N.m ± 0.5 N.m. Yêu cầu đồ gá định vị DENSO-JIG-4402.',
            'bbox_json': '[210, 145, 380, 520]'
        }
    )

    # 3. Tài liệu SOP Station 3 (Bản Rev.B cũ chưa cập nhật)
    doc_sop, _ = Document.objects.get_or_create(
        doc_code='DOC-SOP-HP4',
        defaults={
            'title': 'SOP-ST03: Hướng dẫn Lắp ráp Cụm Stator HP4 (Rev.B)',
            'doc_type': 'SOP',
            'description': 'Tài liệu thao tác dán tại Station 3 dây chuyền Line 3 (Lưu trữ từ đợt Model cũ).',
            'language': 'Vietnamese',
            'status': 'PROCESSED'
        }
    )
    p_sop, _ = DocumentPage.objects.get_or_create(document=doc_sop, page_number=1, defaults={'ocr_text': 'SOP LẮP RÁP STATOR TRẠM 3 - SIẾT 4 BU LÔNG M6: 10.0 Nm'})
    Chunk.objects.get_or_create(
        page=p_sop,
        chunk_type='table',
        defaults={
            'content': 'Bước 4: Sử dụng súng siết lực điện tử, chỉnh lực 10.0 N.m, siết chéo 4 bu lông M6 định vị stator trên Jig DENSO-JIG-4402.',
            'bbox_json': '[450, 100, 620, 480]'
        }
    )

    # 4. Ca sự cố thực tế E-102
    case_e102, _ = Case.objects.get_or_create(
        case_code='CASE-102',
        defaults={
            'title': 'Sự cố kẹt áp suất khí nén E-102 tại trạm Station 2 Line 3',
            'machine': 'PRESS-02 (Máy ép Line 3)',
            'part_code': 'SOL-24V-01',
            'symptom': 'Áp suất khí nén đầu vào tụt dưới 0.4 MPa, máy dừng khẩn cấp báo mã E-102.',
            'root_cause': 'Keo bôi trơn dây chuyền tràn vào cuộn hút van điện từ Solenoid 24V SMC làm kẹt ty van và hỏng gioăng O-ring.',
            'solution': 'Tháo vệ sinh buồng van Solenoid bằng dung môi an toàn, thay gioăng O-ring chịu dầu, hiệu chuẩn van xả áp.',
            'result': 'Resolved (Đã khắc phục)',
            'expert': exp_hung
        }
    )

    # 5. Digital Thread 1: HP4 Stator Lineage
    dt_hp4, created_dt1 = DigitalThreadNode.objects.get_or_create(
        thread_code='DT-HP4-ST3',
        defaults={
            'part_id': 'DENSO-HP4',
            'part_name': 'Bơm Cao Áp Common Rail HP4',
            'machine_id': 'PRESS-LINE3-ST3',
            'process_step': 'Station 3 (Gá Stator & Siết Bu lông)',
            'jig_id': 'DENSO-JIG-4402',
            'spec_version': 'Rev.C (Bản vẽ CAD mới)',
            'sop_version': 'Rev.B (SOP hiện hành tại xưởng)',
            'defect_code': 'DEF-OVERTORQUE-01',
            'countermeasure_code': 'CM-CALIB-12.5NM',
            'owner_engineer': exp_long,
            'document': doc_dwg,
            'active_in_production': True
        }
    )

    # 6. Digital Thread 2: E-102 Root Cause Lineage
    dt_e102, created_dt2 = DigitalThreadNode.objects.get_or_create(
        thread_code='DT-E102-ST2',
        defaults={
            'part_id': 'SOL-24V-01',
            'part_name': 'Van Điện Từ Solenoid 24V SMC',
            'machine_id': 'PRESS-02',
            'process_step': 'Station 2 (Cấp Áp Suất Khí Nén)',
            'jig_id': 'JIG-PNEU-02',
            'spec_version': 'Rev.A',
            'sop_version': 'Ver 2.1',
            'defect_code': 'E-102',
            'countermeasure_code': 'CM-102-A',
            'owner_engineer': exp_hung,
            'document': doc_sop,
            'case': case_e102,
            'active_in_production': True
        }
    )

    # 7. Deviation Alert: Document Drift giữa Drawing Rev.C (12.5 Nm) và SOP Rev.B (10.0 Nm)
    dev_alert, created_dev = DeviationAlert.objects.get_or_create(
        alert_code='DEV-HP4-TORQUE',
        defaults={
            'title': 'Document Drift: Mâu thuẫn thông số Torque Bu lông M6 Stator HP4',
            'param_name': 'Torque Bu lông M6',
            'source_doc': doc_dwg,
            'source_val': '12.5 Nm (Bản vẽ CAD Rev.C)',
            'target_doc': doc_sop,
            'target_val': '10.0 Nm (SOP Trạm 3 Rev.B)',
            'deviation_delta': '+2.5 Nm (Chênh lệch 25%)',
            'severity': 'CRITICAL',
            'risk_score': 0.98,
            'recommended_action': 'CẢNH BÁO NGUY CƠ RÒ RỈ HOẶC LỎNG STATOR: Cần kiểm tra lại torque spec ở Station 3 trước khi chạy ca đêm. Yêu cầu cài đặt cờ lê lực 12.5 Nm theo Bản vẽ Rev.C và PE duyệt cập nhật SOP.',
            'process_station': 'Station 3',
            'is_resolved': False
        }
    )

    print("[DENSO] Khoi tao thanh cong:", flush=True)
    print(f"  - Digital Thread 1: {dt_hp4.thread_code} -> {dt_hp4.part_id} @ {dt_hp4.process_step}", flush=True)
    print(f"  - Digital Thread 2: {dt_e102.thread_code} -> Defect {dt_e102.defect_code}", flush=True)
    print(f"  - Deviation Alert: [{dev_alert.severity}] {dev_alert.param_name}: {dev_alert.source_val} vs {dev_alert.target_val}", flush=True)

if __name__ == '__main__':
    seed_data()
