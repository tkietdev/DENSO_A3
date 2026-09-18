import os
import sys
import json

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client
from core.models import Document, DeviationAlert, DigitalThreadNode
from core.visual_service import VisualService
from core.defect_inspection_service import DefectInspectionService
from core.services import DeviationEngineService

def test_all_breakthroughs():
    print("====================================================================")
    print("🚀 KIỂM THỬ ĐỒNG BỘ 3 ĐỘT PHÁ LINE-SENSEI (DENSO FACTORY MEMORY)")
    print("====================================================================")

    # ----------------------------------------------------------------------
    # 1. TEST ĐỘT PHÁ 1: Visual Inspection & Bounding Box Canvas
    # ----------------------------------------------------------------------
    print("\n[TEST 1] Đột phá 1: Visual Service & Bounding Box Canvas...")
    page_dwg = VisualService.get_or_create_page_image('DOC-DWG-HP4', 1)
    page_sop = VisualService.get_or_create_page_image('DOC-SOP-HP4', 1)

    print(f"  ✓ Sinh ảnh bản vẽ CAD DWG: {page_dwg['annotated_image_url']}")
    print(f"  ✓ Sinh ảnh quy trình SOP:  {page_sop['annotated_image_url']}")

    client = Client()
    resp_page = client.get('/api/document-page/DOC-DWG-HP4/?page=1')
    assert resp_page.status_code == 200, f"Lỗi HTTP {resp_page.status_code}"
    data_page = resp_page.json()
    assert data_page['success'] is True
    print(f"  ✓ API /api/document-page/ trả về hợp lệ: raw={data_page['page']['raw_image_url']}")

    # ----------------------------------------------------------------------
    # 2. TEST ĐỘT PHÁ 2: Contradiction & Spec Drift Audit Engine
    # ----------------------------------------------------------------------
    print("\n[TEST 2] Đột phá 2: Contradiction & Spec Drift Audit Engine...")
    audit = DeviationEngineService.run_spec_drift_audit()
    print(f"  ✓ Mã kiểm toán: {audit['audit_code']}")
    print(f"  ✓ Đánh giá chung: {audit['verdict']} (Risk: {int(audit['overall_risk_score']*100)}%)")
    print(f"  ✓ Số mâu thuẫn xung đột: {audit['conflicts_count']} | Cảnh báo: {audit['warnings_count']}")

    assert audit['conflicts_count'] >= 1, "Phải phát hiện ít nhất 1 mâu thuẫn xung đột (Torque M6)"
    assert audit['overall_risk_score'] >= 0.90, "Điểm rủi ro phải ở mức Critical >= 90%"

    # Test API endpoint
    resp_audit = client.post('/api/run-audit/', data=json.dumps({}), content_type='application/json')
    assert resp_audit.status_code == 200
    assert resp_audit.json()['success'] is True
    print("  ✓ API /api/run-audit/ thực thi thành công!")

    # Test audit view render
    resp_audit_view = client.get('/audit/')
    assert resp_audit_view.status_code == 200
    print("  ✓ Màn hình /audit/ tải template thành công!")

    # ----------------------------------------------------------------------
    # 3. TEST ĐỘT PHÁ 3: Visual-to-Knowledge Pipeline (DiffusionAD)
    # ----------------------------------------------------------------------
    print("\n[TEST 3] Đột phá 3: Visual-to-Knowledge Pipeline & DiffusionAD...")
    presets = DefectInspectionService.get_presets()
    print(f"  ✓ Khởi tạo {len(presets)} presets linh kiện thực địa nhà máy")

    solenoid_insp = DefectInspectionService.inspect_preset('solenoid_valve')
    print(f"  ✓ Phân tích dị thường preset Solenoid Valve: Score={solenoid_insp['anomaly_score']*100:.1f}%")
    print(f"  ✓ Heatmap DiffusionAD URL: {solenoid_insp['heatmap_image_url']}")
    print(f"  ✓ Gợi ý truy hồi Copilot: '{solenoid_insp['suggested_query']}'")

    # Test API inspect
    resp_insp = client.post('/api/inspect-defect/', data=json.dumps({'preset_id': 'solenoid_valve'}), content_type='application/json')
    assert resp_insp.status_code == 200
    assert resp_insp.json()['success'] is True
    print("  ✓ API /api/inspect-defect/ thực thi thành công!")

    # Test visual inspection view render
    resp_vis_view = client.get('/visual-inspection/')
    assert resp_vis_view.status_code == 200
    print("  ✓ Màn hình /visual-inspection/ tải template thành công!")

    # ----------------------------------------------------------------------
    # 4. TEST COPILOT CHAT VỚI 3 DẠNG PHẢN HỒI
    # ----------------------------------------------------------------------
    print("\n[TEST 4] Test LINE-SENSEI Copilot với 3 dạng phản hồi chuẩn...")
    
    # 4.1 Test Mismatch Alert (Hero Case)
    resp_chat_hero = client.post('/api/chat/', data=json.dumps({'question': 'Torque bu long M6 Jig stator HP4'}), content_type='application/json')
    data_hero = resp_chat_hero.json()
    assert data_hero['response_type'] == 'CAUTION_MISMATCH_ALERT'
    print("  ✓ Hero Case -> Kích hoạt đúng dạng: CAUTION_MISMATCH_ALERT (12.5 Nm vs 10.0 Nm)")

    # 4.2 Test Clarifying Question
    resp_chat_clarify = client.post('/api/chat/', data=json.dumps({'question': 'kiem tra'}), content_type='application/json')
    data_clarify = resp_chat_clarify.json()
    assert data_clarify['response_type'] == 'CLARIFY_QUESTION'
    print("  ✓ Câu hỏi thiếu context -> Kích hoạt đúng dạng: CLARIFY_QUESTION")

    # 4.3 Test Digital Thread Answer
    resp_chat_thread = client.post('/api/chat/', data=json.dumps({'question': 'Ma loi E-102 tram Station 2'}), content_type='application/json')
    data_thread = resp_chat_thread.json()
    assert len(data_thread.get('digital_thread', [])) > 0
    print("  ✓ Câu hỏi sự cố E-102 -> Trả về Digital Thread Lineage thành công!")

    print("\n====================================================================")
    print("🎉 TOÀN BỘ 3 ĐỘT PHÁ ĐÃ ĐƯỢC THỰC THI & HOẠT ĐỘNG HOÀN HẢO 100%!")
    print("====================================================================")

if __name__ == '__main__':
    test_all_breakthroughs()
