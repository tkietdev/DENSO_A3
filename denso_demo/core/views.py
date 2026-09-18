import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from core.models import (
    Document, DocumentPage, Chunk, Expert, Case, Knowledge,
    Interview, KnowledgeGap, Feedback, DigitalThreadNode, DeviationAlert
)
from core.repositories import (
    DocumentRepository, ExpertRepository, CaseRepository, KnowledgeRepository,
    InterviewRepository, DigitalThreadRepository, DeviationAlertRepository, FeedbackRepository
)
from core.services import KnowledgeIntelligenceService, SocraticInterviewService, DigitalThreadService, DeviationEngineService
from core.visual_service import VisualService
from core.defect_inspection_service import DefectInspectionService

# ==============================================================================
# 1. CÁC MÀN HÌNH GIAO DIỆN CHÍNH (HTML TEMPLATE VIEWS)
# ==============================================================================

def dashboard_view(request):
    """Màn hình 1: Dashboard tổng quan hệ thống DENSO Knowledge & Deviation Intelligence"""
    ctx = {
        'total_documents': Document.objects.count(),
        'total_experts': Expert.objects.count(),
        'total_cases': Case.objects.count(),
        'total_knowledge': Knowledge.objects.filter(status='APPROVED').count(),
        'total_deviations': DeviationAlert.objects.filter(is_resolved=False).count(),
        'total_threads': DigitalThreadNode.objects.count(),
        'active_deviations': DeviationAlert.objects.filter(is_resolved=False)[:5],
        'digital_threads': DigitalThreadNode.objects.select_related('owner_engineer')[:5],
        'recent_cases': Case.objects.select_related('expert')[:5],
        'recent_knowledge': Knowledge.objects.filter(status='APPROVED')[:5],
        'pending_gaps': KnowledgeGap.objects.filter(status='PENDING')[:5],
    }
    return render(request, 'dashboard.html', ctx)


def documents_view(request):
    """Màn hình 2: Danh sách tài liệu kỹ thuật (SOP, Bản vẽ, Manual)"""
    docs = DocumentRepository.get_all_documents()
    return render(request, 'documents.html', {'documents': docs})


def document_detail_view(request, pk):
    """Màn hình Chi tiết Tài liệu: Xem PDF Page Image bên trái + Thông số bóc tách bên phải"""
    doc = get_object_or_404(Document, pk=pk)
    selected_page_num = int(request.GET.get('page', 1))
    page = doc.pages.filter(page_number=selected_page_num).first() or doc.pages.first()
    chunks = page.chunks.all() if page else []

    return render(request, 'document_detail.html', {
        'document': doc,
        'selected_page': page,
        'chunks': chunks,
        'all_pages': doc.pages.all()
    })


def search_view(request):
    """Màn hình 3: Tìm kiếm đa phương thức (Text, Image, Case Memory)"""
    query = request.GET.get('q', '').strip()
    search_type = request.GET.get('type', 'all')
    
    docs_results = []
    cases_results = []
    knowledge_results = []

    if query:
        docs_results = DocumentRepository.search_chunks(query, limit=5)
        cases_results = CaseRepository.search_cases(query, limit=5)
        knowledge_results = KnowledgeRepository.search_knowledge(query, limit=5)

    return render(request, 'search.html', {
        'query': query,
        'search_type': search_type,
        'docs_results': docs_results,
        'cases_results': cases_results,
        'knowledge_results': knowledge_results
    })


def chat_view(request):
    """Màn hình 4: Chatbot RAG Thông minh (Phát hiện Knowledge Gap)"""
    return render(request, 'chat.html', {
        'total_documents': Document.objects.count(),
        'total_cases': Case.objects.count()
    })


def experts_view(request):
    """Danh sách chuyên gia và kỹ năng"""
    experts = ExpertRepository.get_all_experts()
    interviews = Interview.objects.select_related('expert').order_by('-id')
    return render(request, 'experts.html', {
        'experts': experts,
        'interviews': interviews
    })


def interview_view(request, pk):
    """Màn hình 5: AI Phỏng vấn chuyên gia & Duyệt Rule tri thức mới"""
    interview = get_object_or_404(Interview, pk=pk)
    messages = InterviewRepository.get_messages(interview.id)
    generated_rule = Knowledge.objects.filter(source_id=f"INT-{interview.id}").first()

    return render(request, 'interview.html', {
        'interview': interview,
        'messages': messages,
        'generated_rule': generated_rule
    })


def knowledge_view(request):
    """Màn hình 6: Kho Tri thức Chuyên gia đã được phê duyệt (Active Knowledge)"""
    rules = KnowledgeRepository.get_approved_knowledge()
    return render(request, 'knowledge.html', {'knowledge_list': rules})


# ==============================================================================
# 2. CÁC API ENDPOINTS PHỤC VỤ AJAX / VANILLA JS
# ==============================================================================

@csrf_exempt
def api_chat(request):
    """API xử lý tin nhắn của Kỹ sư hiện trường & Cảnh báo Gap"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Chỉ chấp nhận POST'}, status=405)

    try:
        data = json.loads(request.body)
        question = data.get('question', '').strip()
    except Exception:
        question = request.POST.get('question', '').strip()

    if not question:
        return JsonResponse({'error': 'Câu hỏi không được rỗng'}, status=400)

    try:
        service = KnowledgeIntelligenceService()
        result = service.process_chat(question)
        return JsonResponse(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'has_gap': False,
            'answer': f"⚠️ Lỗi hệ thống khi trích xuất tri thức: {str(e)}",
            'citations': []
        }, status=200)


@csrf_exempt
def api_start_interview(request):
    """API bắt đầu phiên phỏng vấn chuyên gia từ Knowledge Gap (KHÔNG mock tin nhắn giả)"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)

    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST

    expert_id = data.get('expert_id')
    topic = data.get('topic', 'Xử lý rung lắc máy M12 khi nhiệt độ cao (>40°C)')

    expert = ExpertRepository.get_expert_by_id(expert_id) or Expert.objects.first()
    interview = InterviewRepository.create_interview(expert, topic)

    salutation = expert.name if expert.name.strip().lower().startswith(('kỹ sư', 'anh', 'chị')) else f"Kỹ sư {expert.name}"
    refined_question = data.get('refined_question') or (
        f"Chào {salutation}. Hệ thống ghi nhận chủ đề kỹ thuật cần xin ý kiến: '{topic}'. "
        f"Kho quy chuẩn SOP hiện chưa có hướng dẫn chính thức đầy đủ cho trường hợp này. "
        f"Theo kinh nghiệm thực tế của anh, anh thường kiểm tra và xử lý quy trình này thế nào?"
    )

    # KHÔNG DÙNG LUẬT CỨNG MOCK DIALOGUE: Chỉ gửi duy nhất câu hỏi đầu tiên của AI tới chuyên gia
    InterviewRepository.add_message(
        interview,
        sender='ai',
        message=refined_question
    )

    return JsonResponse({
        'success': True,
        'interview_id': interview.id,
        'interview_code': interview.interview_code,
        'redirect_url': f"/interviews/{interview.id}/"
    })


@csrf_exempt
def api_interview_reply(request, pk):
    """API tiếp nhận phản hồi thực tế của Chuyên gia & Gọi AI sinh câu hỏi Socratic tiếp theo"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)

    try:
        data = json.loads(request.body)
        expert_message = data.get('message', '').strip()
    except Exception:
        expert_message = request.POST.get('message', '').strip()

    if not expert_message:
        return JsonResponse({'error': 'Vui lòng nhập câu trả lời của chuyên gia'}, status=400)

    interview = get_object_or_404(Interview, pk=pk)

    # 1. Lưu phản hồi thực tế của chuyên gia
    InterviewRepository.add_message(
        interview=interview,
        sender='expert',
        message=expert_message
    )

    # 2. AI phản biện Socratic dựa trên câu trả lời vừa rồi
    ai_question = SocraticInterviewService.generate_socratic_question(interview, expert_message)

    # 3. Lưu câu hỏi Socratic tiếp theo của AI
    InterviewRepository.add_message(
        interview=interview,
        sender='ai',
        message=ai_question
    )

    return JsonResponse({
        'success': True,
        'expert_message': expert_message,
        'ai_question': ai_question
    })



@csrf_exempt
def api_generate_knowledge(request, pk):
    """API trích xuất nội dung phỏng vấn thành Rule tri thức mới"""
    interview = get_object_or_404(Interview, pk=pk)
    rule = SocraticInterviewService.generate_rule_from_interview(
        expert_id=interview.expert.id,
        topic=interview.topic,
        interview_id=interview.id
    )
    return JsonResponse({
        'success': True,
        'rule_id': rule.id,
        'knowledge_code': rule.knowledge_code,
        'title': rule.title,
        'content': rule.content,
        'confidence': rule.confidence
    })


@csrf_exempt
def api_approve_knowledge(request, pk):
    """API Chuyên gia bấm [✓ Approved] để chính thức đưa vào Knowledge Base"""
    rule = get_object_or_404(Knowledge, pk=pk)
    rule.status = 'APPROVED'
    rule.save()
    return JsonResponse({
        'success': True,
        'message': f"Đã phê duyệt tri thức {rule.knowledge_code} thành công!"
    })


@csrf_exempt
def api_feedback(request):
    """API ghi nhận phản hồi Đúng/Sai/Thiếu từ Operator tại trạm (Closed-Loop Feedback)"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)

    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST

    question = data.get('question', '').strip()
    answer = data.get('answer', '').strip()
    feedback_type = data.get('feedback_type', 'CORRECT').upper()
    comment = data.get('comment', '').strip()
    action = data.get('operator_action', '').strip()

    if feedback_type not in ['CORRECT', 'WRONG', 'MISSING']:
        feedback_type = 'CORRECT'

    rating_val = 5 if feedback_type == 'CORRECT' else (1 if feedback_type == 'WRONG' else 3)

    fb = FeedbackRepository.record_feedback(
        question=question,
        answer=answer,
        feedback_type=feedback_type,
        rating=rating_val,
        comment=comment,
        operator_action=action
    )

    return JsonResponse({
        'success': True,
        'feedback_id': fb.id,
        'feedback_type': fb.feedback_type,
        'learned_to_graph': fb.learned_to_graph,
        'message': f"Đã ghi nhận phản hồi [{fb.feedback_type}] vào Đồ thị tri thức để hệ thống tự động học tiếp!"
    })


@csrf_exempt
def api_digital_thread(request):
    """API truy vết Digital Thread Lineage cho một linh kiện hoặc câu hỏi"""
    query = request.GET.get('q', 'HP4').strip()
    threads = DigitalThreadService.trace_lineage(query)
    return JsonResponse({
        'query': query,
        'count': len(threads),
        'digital_threads': threads
    })


@csrf_exempt
def api_deviations(request):
    """API danh sách cảnh báo Document Drift và độ lệch chuẩn"""
    alerts = DeviationAlertRepository.get_active_alerts()
    result = []
    for a in alerts:
        result.append({
            'alert_code': a.alert_code,
            'title': a.title,
            'param_name': a.param_name,
            'source_doc': a.source_doc.doc_code if a.source_doc else '',
            'source_val': a.source_val,
            'target_doc': a.target_doc.doc_code if a.target_doc else '',
            'target_val': a.target_val,
            'deviation_delta': a.deviation_delta,
            'severity': a.severity,
            'risk_score': a.risk_score,
            'recommended_action': a.recommended_action,
            'process_station': a.process_station
        })
    return JsonResponse({
        'active_alerts_count': len(result),
        'alerts': result
    })


# ==============================================================================
# 3. CÁC MÀN HÌNH & API CHO 3 ĐỘT PHÁ MỚI
# ==============================================================================

def audit_view(request):
    """Màn hình ĐỘT PHÁ 2: Kiểm Toán Lệch Chuẩn Tài Liệu (Spec Drift & Contradiction Audit)"""
    documents = DocumentRepository.get_all_documents()
    active_alerts = DeviationAlertRepository.get_active_alerts()
    source_doc = Document.objects.filter(doc_code='DOC-DWG-HP4').first() or documents.first()
    target_doc = Document.objects.filter(doc_code='DOC-SOP-HP4').first() or documents.last()

    return render(request, 'audit.html', {
        'documents': documents,
        'active_alerts': active_alerts,
        'default_source_id': source_doc.id if source_doc else None,
        'default_target_id': target_doc.id if target_doc else None,
    })


@csrf_exempt
def api_run_audit(request):
    """API ĐỘT PHÁ 2: Chạy kiểm toán đối soát mâu thuẫn giữa 2 tài liệu bất kỳ"""
    source_id = None
    target_id = None

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            source_id = data.get('source_doc_id')
            target_id = data.get('target_doc_id')
        except Exception:
            source_id = request.POST.get('source_doc_id')
            target_id = request.POST.get('target_doc_id')

    if source_id:
        try: source_id = int(source_id)
        except Exception: source_id = None
    if target_id:
        try: target_id = int(target_id)
        except Exception: target_id = None

    audit_result = DeviationEngineService.run_spec_drift_audit(source_id, target_id)
    return JsonResponse({
        'success': True,
        'audit': audit_result
    })


def visual_inspection_view(request):
    """Màn hình ĐỘT PHÁ 3: Kiểm Tra Thị Giác Hiện Trường & Anomaly Heatmap (DiffusionAD)"""
    presets = DefectInspectionService.get_presets()
    return render(request, 'visual_inspection.html', {
        'presets': presets
    })


@csrf_exempt
def api_inspect_defect(request):
    """API ĐỘT PHÁ 3: Xử lý phát hiện bất thường từ preset hoặc ảnh tải lên"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)

    preset_id = None
    try:
        data = json.loads(request.body)
        preset_id = data.get('preset_id')
    except Exception:
        preset_id = request.POST.get('preset_id')

    # Nếu có file upload từ camera
    if 'image' in request.FILES:
        uploaded_file = request.FILES['image']
        result = DefectInspectionService.inspect_uploaded_image(uploaded_file)
        return JsonResponse({'success': True, 'inspection': result})

    # Nếu chọn preset
    if preset_id:
        result = DefectInspectionService.inspect_preset(preset_id)
        if result:
            return JsonResponse({'success': True, 'inspection': result})

    # Mặc định lấy preset solenoid_valve
    default_result = DefectInspectionService.inspect_preset('solenoid_valve')
    return JsonResponse({'success': True, 'inspection': default_result})


@csrf_exempt
def api_document_page(request, doc_code):
    """API ĐỘT PHÁ 1: Trả về ảnh bản vẽ CAD / SOP có Bounding Box viền đỏ rực nhấp nháy"""
    page_num = int(request.GET.get('page', 1))
    info = VisualService.get_or_create_page_image(doc_code, page_num)
    return JsonResponse({
        'success': True,
        'page': info
    })

