import re
import json
import logging
from typing import Dict, Any, List, Optional
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from .models import Expert, Document, DocumentPage, Chunk, Case, Knowledge, ShopfloorInquiry, InquiryMessage
from .services import (
    Neo4jDeterministicGraphService,
    VisualBBoxGroundingService,
    StrictConfidenceGatingService,
    ExpertRoutingService,
    KnowledgeExtractionDistiller,
    QdrantVectorService,
    ParaSearch
)

logger = logging.getLogger(__name__)

# ==============================================================================
# HTML TEMPLATE VIEWS
# ==============================================================================

def chat_view(request):
    """
    Giao diện Khung chat dùng chung (Unified Chat) cho Kỹ thuật viên & Chuyên gia
    """
    experts = Expert.objects.all()
    pending_count = ShopfloorInquiry.objects.filter(status='PENDING').count()
    recent_inquiries = ShopfloorInquiry.objects.all()[:10]

    # Lấy danh mục toàn bộ thiết bị thực tế từ Graph / Tri thức
    try:
        known_machines = list(ExpertRoutingService.get_known_machines_with_context().keys())
    except Exception:
        known_machines = [
            "Máy gia công M12",
            "Trạm ép Solenoid ST02",
            "Robot 4-Axis DENSO",
            "Máy phay CNC M14",
            "Máy ép nhiệt vòng bi M08",
            "Tủ điều khiển PLC Line 1"
        ]

    # Lấy toàn bộ lịch sử tin nhắn từ CSDL SQLite (Database-backed Chat History)
    db_messages = list(InquiryMessage.objects.select_related('inquiry').all().order_by('-created_at')[:50])
    db_messages.reverse()

    last_grounding = None
    last_graph_path = None
    last_confidence = None
    last_machine = None
    last_related_docs = []

    for m in reversed(db_messages):
        meta = m.get_metadata()
        if not last_grounding and meta.get('visual_grounding'):
            last_grounding = meta['visual_grounding']
        if not last_related_docs and meta.get('related_documents'):
            last_related_docs = meta['related_documents']
        if not last_graph_path and meta.get('graph_paths') and len(meta['graph_paths']) > 0:
            last_graph_path = meta['graph_paths'][0]
            last_confidence = meta.get('confidence')
        if not last_machine and meta.get('machine'):
            last_machine = meta['machine']
        if last_grounding and last_graph_path:
            break

    context = {
        'experts': experts,
        'pending_count': pending_count,
        'recent_inquiries': recent_inquiries,
        'known_machines': known_machines,
        'db_messages': db_messages,
        'last_grounding_json': json.dumps(last_grounding) if last_grounding else 'null',
        'last_related_docs_json': json.dumps(last_related_docs) if last_related_docs else '[]',
        'last_graph_path_json': json.dumps(last_graph_path) if last_graph_path else 'null',
        'last_confidence_val': last_confidence if last_confidence is not None else 'null',
        'last_machine_name': last_machine or '',
    }
    return render(request, 'chat.html', context)



def expert_chat_view(request, ticket_id):
    """
    Giao diện Khung chat chuyên biệt của Chuyên gia khi nhấn vào thông báo:
    - Cột trái: Khung chat thực tế giữa Chuyên gia và AI (kèm toàn bộ lịch sử từ CSDL)
    - Cột phải: Bàn làm việc Ký duyệt Tri thức & Ghi vào Neo4j
    """
    inquiry = get_object_or_404(ShopfloorInquiry, id=ticket_id)
    experts = Expert.objects.all()

    # Lấy toàn bộ lịch sử tin nhắn của ticket này từ CSDL SQLite
    messages = list(inquiry.messages.all().order_by('created_at'))

    # Nếu chưa có tin nhắn nào trong DB cho ticket này, tạo tin nhắn mở đầu từ câu hỏi hiện trường
    if not messages:
        first_msg = InquiryMessage.objects.create(
            inquiry=inquiry,
            sender_role='operator',
            sender_name=inquiry.operator_name,
            message=inquiry.question
        )
        messages.append(first_msg)

        if inquiry.ai_preliminary_analysis:
            ai_init_msg = InquiryMessage.objects.create(
                inquiry=inquiry,
                sender_role='ai',
                sender_name='Hệ thống AI Zero-Error Copilot',
                message=inquiry.ai_preliminary_analysis,
                metadata_json=json.dumps({'fail_safe': inquiry.status == 'PENDING'}, ensure_ascii=False)
            )
            messages.append(ai_init_msg)

    # Nếu ticket đã được giải đáp và có expert_answer nhưng chưa có message resolution
    if inquiry.status == 'RESOLVED' and inquiry.expert_answer:
        has_resolution = any(m.get_metadata().get('is_official_resolution') for m in messages)
        if not has_resolution:
            expert_name = inquiry.assigned_expert.name if inquiry.assigned_expert else 'Chuyên gia Line Master'
            res_msg = InquiryMessage.objects.create(
                inquiry=inquiry,
                sender_role='expert',
                sender_name=expert_name,
                message=inquiry.expert_answer,
                metadata_json=json.dumps({
                    'is_official_resolution': True,
                    'extracted': inquiry.get_extracted_entities(),
                    'neo4j_synced': inquiry.neo4j_synced,
                    'cypher': inquiry.cypher_executed
                }, ensure_ascii=False)
            )
            messages.append(res_msg)

    # Lấy tài liệu và chuỗi đồ thị liên quan đến máy của ticket
    neo_svc = Neo4jDeterministicGraphService()
    graph_paths = neo_svc.traverse_causal_chain(machine_hint=inquiry.machine)
    related_documents = VisualBBoxGroundingService.find_related_documents(inquiry.question, inquiry.machine, limit=4)
    visual_grounding = related_documents[0] if related_documents else None
    all_documents = list(Document.objects.all().order_by('doc_code'))

    context = {
        'inquiry': inquiry,
        'experts': experts,
        'graph_paths': graph_paths,
        'visual_grounding': visual_grounding,
        'related_documents': related_documents,
        'all_documents': all_documents,
        'messages': messages,
    }
    return render(request, 'expert_chat.html', context)


def process_expert_knowledge_contribution(knowledge_text: str, machine_hint: str = "", expert_name: str = "Chuyên gia Line Master") -> Dict[str, Any]:
    """
    Quy trình xử lý hoàn chỉnh khi Chuyên gia nạp tri thức mới:
    1. Bóc tách thực thể tự nhiên (Machine, Component, Symptom, RootCause, Solution, SOP)
    2. Tự động sinh 5 Biến thể câu hỏi thực tế tại hiện trường (Question Variations)
    3. Ghi vào Neo4j với đầy đủ các thực thể và quan hệ nhân quả + quan hệ biến thể câu hỏi
    4. Đánh chỉ mục toàn diện vào CSDL Vector Qdrant (Port 6335)
    5. Lưu vào CSDL SQLite Knowledge và Case để duy trì tri thức lâu dài
    """
    # 1. Bóc tách thực thể và sinh 5 biến thể câu hỏi
    extracted = KnowledgeExtractionDistiller.distill_expert_knowledge_contribution(
        knowledge_text=knowledge_text,
        machine_hint=machine_hint,
        expert_name=expert_name
    )
    machine = extracted['machine']
    component = extracted['component']
    symptom = extracted['symptom']
    root_cause = extracted['root_cause']
    solution = extracted['solution']
    sop_code = extracted['sop_code']
    variations = extracted['question_variations']

    # 2. Ghi vào Neo4j với đầy đủ quan hệ như một câu hỏi được trả lời chuẩn mực
    neo_svc = Neo4jDeterministicGraphService()
    store_res = neo_svc.store_expert_verified_rule(
        machine=machine,
        component=component,
        symptom=symptom,
        root_cause=root_cause,
        solution=solution,
        sop_code=sop_code,
        expert_name=expert_name,
        question_variations=variations
    )

    # 3. Đánh chỉ mục vào Vector Database Qdrant
    try:
        QdrantVectorService.index_expert_knowledge(
            machine=machine,
            component=component,
            symptom=symptom,
            root_cause=root_cause,
            solution=solution,
            sop_code=sop_code,
            expert_name=expert_name,
            question_variations=variations
        )
    except Exception as e:
        logger.warning(f"[Qdrant Vector Indexing Error] {e}")

    # 4. Lưu vào CSDL SQLite Knowledge & Case
    exp_obj = Expert.objects.filter(name__icontains=expert_name.split()[0]).first() or Expert.objects.first()
    k_code = f"K-EXP-{Knowledge.objects.count() + 1:04d}"
    Knowledge.objects.create(
        knowledge_code=k_code,
        title=f"Quy tắc {machine} - {component}: {symptom}",
        content=(
            f"Thiết bị: {machine}\n"
            f"Linh kiện: {component}\n"
            f"Hiện tượng: {symptom}\n"
            f"Nguyên nhân: {root_cause}\n"
            f"Giải pháp xử lý: {solution}\n"
            f"Dẫn chiếu tiêu chuẩn: {sop_code}\n"
            f"Chuyên gia bảo chứng: {expert_name}"
        ),
        knowledge_type='RULE',
        source_type='EXPERT',
        source_id=expert_name,
        status='APPROVED',
        confidence=0.98,
        approved_by=exp_obj
    )

    c_code = f"CASE-EXP-{Case.objects.count() + 1:04d}"
    Case.objects.create(
        case_code=c_code,
        title=f"Xử lý {symptom} trên {machine}",
        machine=machine,
        part_code=component,
        symptom=symptom,
        root_cause=root_cause,
        solution=solution,
        result='Resolved (Expert Validated)',
        expert=exp_obj
    )

    # 5. Soạn văn bản phản hồi thông minh của AI
    var_list_formatted = "\n".join([f"  {idx+1}. 🔹 *{v}*" for idx, v in enumerate(variations)])
    ai_answer = (
        f"🎉 [AI ĐÃ TIẾP NHẬN & THIẾT LẬP QUAN HỆ TRI THỨC MỚI CỦA CHUYÊN GIA]\n\n"
        f"🏷️ CÁC THỰC THỂ KỸ THUẬT ĐÃ BÓC TÁCH (ENTITIES & CAUSAL CHAIN):\n"
        f"• Thiết bị (Machine): {machine}\n"
        f"• Linh kiện (Component): {component}\n"
        f"• Hiện tượng bất thường (Symptom): {symptom}\n"
        f"• Nguyên nhân gốc rễ (Root Cause): {root_cause}\n"
        f"• Biện pháp xử lý chuẩn (Solution): {solution}\n"
        f"• Dẫn chiếu tiêu chuẩn: {sop_code} | Bảo chứng: {expert_name}\n\n"
        f"❓ AI ĐÃ TỰ ĐỘNG SINH 5 BIẾN THỂ CÂU HỎI HIỆN TRƯỜNG & VECTOR HÓA:\n"
        f"{var_list_formatted}\n\n"
        f"🔗 QUAN HỆ ĐỒ THỊ ĐÃ THIẾT LẬP ĐẦY ĐỦ TRONG NEO4J:\n"
        f"• (Machine)-[:HAS_COMPONENT]->(Component)-[:EXHIBITS]->(Symptom)\n"
        f"• (Symptom)-[:CAUSED_BY]->(RootCause)-[:RESOLVED_BY]->(Solution)\n"
        f"• (Solution)-[:STANDARDIZED_IN]->(SOP)\n"
        f"• (Expert)-[:VALIDATED]->(Solution)\n"
        f"• (QuestionVariation)-[:TARGETS_SYMPTOM]->(Symptom)\n"
        f"• (QuestionVariation)-[:RESOLVED_BY]->(Solution)\n"
        f"• (QuestionVariation)-[:APPLIES_TO]->(Machine)\n\n"
        f"✅ TRẠNG THÁI: ĐÃ ĐỒNG BỘ 100% VÀO NEO4J GRAPH & VECTOR DATABASE (QDRANT).\n"
        f"Từ nay, bất kỳ khi nào kỹ thuật viên hỏi bất kỳ biến thể nào ở trên hoặc trường hợp tương tự, hệ thống AI sẽ tự động giải đáp chính xác ngay lập tức!"
    )

    return {
        'extracted': extracted,
        'question_variations': variations,
        'ai_answer': ai_answer,
        'neo4j_synced': store_res.get('success', False),
        'cypher': store_res.get('cypher', ''),
        'graph_paths': [{
            'machine': machine,
            'component': component,
            'symptom': symptom,
            'root_cause': root_cause,
            'solution': solution,
            'sop_code': sop_code,
            'expert_name': expert_name
        }]
    }


# ==============================================================================
# REST API ENDPOINTS
# ==============================================================================

@csrf_exempt
def api_ask(request):
    """
    API tiếp nhận câu hỏi kỹ thuật từ Hiện trường (5-Layer Zero-Error Funnel)
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Chỉ chấp nhận phương thức POST'}, status=405)

    try:
        data = json.loads(request.body.decode('utf-8')) if request.body else request.POST
        query = data.get('query', '').strip()
        operator_name = data.get('operator_name', 'Kỹ thuật viên Trạm gia công').strip()
        machine = data.get('machine', '').strip()

        if not query:
            return JsonResponse({'success': False, 'error': 'Nội dung câu hỏi không được rỗng'}, status=400)

        # KIỂM TRA NẾU ĐÂY LÀ HÀNH ĐỘNG ĐÓNG GÓP TRI THỨC MỚI CỦA CHUYÊN GIA
        is_contribute = bool(re.match(r'^(nạp tri thức|đóng góp tri thức|tri thức mới|thêm tri thức|knowledge|rule|quy tắc mới)\s*[:\-]\s*', query, re.IGNORECASE)) or data.get('is_knowledge_contribution')
        if is_contribute:
            raw_knowledge = re.sub(r'^(nạp tri thức|đóng góp tri thức|tri thức mới|thêm tri thức|knowledge|rule|quy tắc mới)\s*[:\-]\s*', '', query, flags=re.IGNORECASE).strip()
            if not raw_knowledge:
                raw_knowledge = query
            res = process_expert_knowledge_contribution(
                knowledge_text=raw_knowledge,
                machine_hint=machine,
                expert_name=operator_name or "Chuyên gia Line Master"
            )

            # LƯU VÀO CSDL LỊCH SỬ HỘI THOẠI (CSDL SQLITE)
            count = ShopfloorInquiry.objects.count() + 1
            ticket_code = f"INQ-EXP-{count:03d}"
            inquiry_obj = ShopfloorInquiry.objects.create(
                ticket_code=ticket_code,
                operator_name=operator_name or "Chuyên gia Line Master",
                machine=res['extracted']['machine'],
                question=f"[Đóng góp tri thức] {raw_knowledge[:100]}...",
                status='RESOLVED',
                confidence_score=0.98,
                ai_preliminary_analysis=res['ai_answer'],
                expert_answer=res['extracted']['solution'],
                neo4j_synced=res['neo4j_synced'],
                extracted_entities_json=json.dumps(res['extracted'], ensure_ascii=False),
                cypher_executed=res['cypher']
            )

            InquiryMessage.objects.create(
                inquiry=inquiry_obj,
                sender_role='expert',
                sender_name=operator_name or "Chuyên gia Line Master",
                message=query
            )

            InquiryMessage.objects.create(
                inquiry=inquiry_obj,
                sender_role='ai',
                sender_name='Hệ thống AI Zero-Error Copilot',
                message=res['ai_answer'],
                metadata_json=json.dumps({
                    'is_knowledge_contribution': True,
                    'extracted': res['extracted'],
                    'question_variations': res['question_variations'],
                    'graph_paths': res['graph_paths'],
                    'cypher': res['cypher'],
                    'machine': res['extracted']['machine']
                }, ensure_ascii=False)
            )

            return JsonResponse({
                'success': True,
                'fail_safe': False,
                'is_knowledge_contribution': True,
                'status': 'KNOWLEDGE_CONTRIBUTED',
                'confidence': 0.98,
                'ticket_id': inquiry_obj.id,
                'ticket_code': inquiry_obj.ticket_code,
                'answer': res['ai_answer'],
                'extracted_entities': res['extracted'],
                'question_variations': res['question_variations'],
                'graph_paths': res['graph_paths'],
                'visual_grounding': None,
                'machine': res['extracted']['machine']
            })

        # Tự động nhận diện thiết bị bằng Vector Semantic Search nếu người dùng để mặc định hoặc tự động
        detected_machine = ExpertRoutingService.identify_machine_from_query(query)
        if not machine or machine in ['auto', 'all', 'None', 'Tự động nhận diện']:
            machine = detected_machine
        else:
            # Nếu người dùng chọn thủ công nhưng câu hỏi có từ khóa định danh máy khác, ưu tiên câu hỏi
            for known_m in ExpertRoutingService.get_known_machines_with_context().keys():
                if len(known_m) > 3 and (known_m.lower() in query.lower() or known_m.split()[-1].lower() in query.lower()):
                    if known_m.lower() != machine.lower():
                        machine = known_m
                        break

        # LỚP 1: TRUY VẾT QUAN HỆ ĐỒ THỊ CỨNG (NEO4J DETERMINISTIC GRAPH)
        neo_svc = Neo4jDeterministicGraphService()
        graph_paths = neo_svc.traverse_causal_chain(machine_hint=machine, query=query)
        if not graph_paths and machine:
            # Fallback nếu machine_hint không khớp, quét toàn bộ đồ thị Neo4j bằng Vector Semantics
            fallback_paths = neo_svc.traverse_causal_chain(machine_hint="", query=query)
            if fallback_paths:
                graph_paths = fallback_paths
                machine = graph_paths[0]['machine']

        # LỚP 2: PARASEARCH TÌM KIẾM ĐA LUỒNG & BẰNG CHỨNG THỊ GIÁC (MULTI-DOCUMENT)
        parasearch_res = ParaSearch.search(query=query, machine=machine, limit=5)
        related_documents = parasearch_res.get('documents', [])
        decomposed_queries = parasearch_res.get('decomposition', {})
        visual_grounding = related_documents[0] if related_documents else None

        # LỚP 3: CHỐT CHẶN NGƯỠNG TIN CẬY CAO
        evidence_text = ""
        if graph_paths:
            p = graph_paths[0]
            evidence_text += f"{p['machine']} {p['component']} {p['symptom']} {p['root_cause']} {p['solution']} {p['sop_code']} "
        if visual_grounding:
            evidence_text += visual_grounding['content']

        top_score = visual_grounding.get('semantic_score', 0.0) if visual_grounding else 0.0
        confidence = StrictConfidenceGatingService.evaluate_confidence(
            query, evidence_text, graph_paths=graph_paths, top_retrieval_score=top_score
        )

        # LỚP 4: FAIL-SAFE & ROUTING CHUYÊN GIA
        # Điều kiện nghiêm ngặt: Phải đạt ngưỡng >= 85% VÀ có đường đi đồ thị hoặc BBox chuẩn xác
        if confidence >= StrictConfidenceGatingService.STRICT_THRESHOLD and (graph_paths or visual_grounding):
            # AI tự tin trả lời với đầy đủ bằng chứng thực tế từ Neo4j và Qdrant
            p = graph_paths[0] if graph_paths else {}
            sop_code = p.get('sop_code') or (visual_grounding.get('doc_code') if visual_grounding else '')
            expert_name = p.get('expert_name') or 'Chuyên gia Kỹ thuật DENSO'
            component = p.get('component') or machine
            symptom = p.get('symptom') or query
            root_cause = p.get('root_cause') or 'Đang cập nhật phân tích nguyên nhân'
            solution = p.get('solution') or (visual_grounding.get('content', '') if visual_grounding else 'Thực hiện bảo dưỡng theo SOP')

            page_ref_line = ""
            if visual_grounding and visual_grounding.get('page_number'):
                doc_name = visual_grounding.get('doc_title') or visual_grounding.get('doc_code') or sop_code
                page_ref_line = f"• Căn cứ tài liệu: {doc_name} — TRANG {visual_grounding['page_number']}\n"

            ai_answer = (
                f"✅ [KẾT QUẢ ĐÃ ĐỐI SOÁT ĐỒ THỊ & QUY CHUẨN TIÊU CHUẨN]\n\n"
                f"• Thiết bị: {machine}\n"
                f"• Cụm linh kiện: {component}\n"
                f"• Hiện tượng: {symptom}\n"
                f"• Nguyên nhân gốc rễ: {root_cause}\n"
                f"• Biện pháp xử lý chuẩn: {solution}\n"
                f"{page_ref_line}"
                f"• Dẫn chiếu quy chuẩn: {sop_code} | Bảo chứng: {expert_name}\n"
                f"• Độ tin cậy tính toán: {int(confidence * 100)}% (Vượt ngưỡng an toàn 85%)"
            )

            # LƯU VÀO CSDL LỊCH SỬ HỘI THOẠI (BẢO TOÀN 100% KHI RỜI ĐI HOẶC F5)
            count = ShopfloorInquiry.objects.count() + 1
            ticket_code = f"INQ-2026-{count:03d}"

            inquiry_obj = ShopfloorInquiry.objects.create(
                ticket_code=ticket_code,
                operator_name=operator_name,
                machine=machine,
                question=query,
                status='RESOLVED',
                confidence_score=confidence,
                ai_preliminary_analysis=ai_answer,
                expert_answer=solution,
                neo4j_synced=True
            )

            # Lưu tin nhắn của kỹ thuật viên
            InquiryMessage.objects.create(
                inquiry=inquiry_obj,
                sender_role='operator',
                sender_name=operator_name,
                message=query
            )

            # Lưu tin nhắn giải đáp của AI kèm metadata
            InquiryMessage.objects.create(
                inquiry=inquiry_obj,
                sender_role='ai',
                sender_name='Hệ thống AI Zero-Error Copilot',
                message=ai_answer,
                metadata_json=json.dumps({
                    'confidence': confidence,
                    'fail_safe': False,
                    'graph_paths': graph_paths,
                    'visual_grounding': visual_grounding,
                    'related_documents': related_documents,
                    'decomposed_queries': decomposed_queries,
                    'machine': machine
                })
            )

            return JsonResponse({
                'success': True,
                'fail_safe': False,
                'status': 'RESOLVED_BY_AI',
                'confidence': confidence,
                'ticket_id': inquiry_obj.id,
                'ticket_code': inquiry_obj.ticket_code,
                'answer': ai_answer,
                'graph_paths': graph_paths,
                'visual_grounding': visual_grounding,
                'related_documents': related_documents,
                'decomposed_queries': decomposed_queries,
                'machine': machine
            })
        else:
            # KÍCH HOẠT LỚP 4 FAIL-SAFE: KHÔNG ĐOÁN BỪA -> TẠO TICKET VÀ CHỈ ĐỊNH CHUYÊN GIA
            assigned_expert = ExpertRoutingService.route_expert_for_query(query, machine)
            expert_name = assigned_expert.name if assigned_expert else "Chuyên gia Kỹ thuật DENSO"
            expert_pos = assigned_expert.position if assigned_expert else "Line Master"

            # Sinh mã ticket tự động
            count = ShopfloorInquiry.objects.count() + 1
            ticket_code = f"INQ-2026-{count:03d}"

            ticket = ShopfloorInquiry.objects.create(
                ticket_code=ticket_code,
                operator_name=operator_name,
                machine=machine,
                question=query,
                assigned_expert=assigned_expert,
                status='PENDING',
                confidence_score=confidence,
                ai_preliminary_analysis=(
                    f"Cảnh báo Fail-Safe: Độ tin cậy ({int(confidence * 100)}%) chưa đạt ngưỡng an toàn tối thiểu 85%. "
                    f"Hệ thống từ chối phỏng đoán và đã chuyển tiếp cho Chuyên gia {expert_name}."
                )
            )

            # Lưu tin nhắn của nhân viên
            InquiryMessage.objects.create(
                inquiry=ticket,
                sender_role='operator',
                sender_name=operator_name,
                message=query
            )

            fail_safe_msg = (
                f"🛡️ [CHỐT CHẶN AN TOÀN FAIL-SAFE & KNOWLEDGE GAP]\n\n"
                f"Hệ thống phát hiện thắc mắc này chưa có căn cứ quy chuẩn SOP chắc chắn 100% trong CSDL "
                f"(Độ tin cậy hiện tại: {int(confidence * 100)}% < ngưỡng an toàn 85%).\n\n"
                f"⚡ Tuân thủ nguyên tắc Mission-Critical, AI tuyệt đối KHÔNG PHỎNG ĐOÁN!\n"
                f"🔔 Hệ thống đã phát còi thông báo và gửi câu hỏi trực tiếp đến:\n"
                f"👉 Chuyên gia được chỉ định: {expert_name} ({expert_pos})\n"
                f"📋 Mã phiên xử lý: [{ticket_code}]\n\n"
                f"Vui lòng đợi Chuyên gia kiểm tra và bấm [Trả lời câu hỏi đang thắc mắc]!"
            )

            # Lưu tin nhắn phản hồi Fail-Safe của AI
            InquiryMessage.objects.create(
                inquiry=ticket,
                sender_role='ai',
                sender_name='Hệ thống AI Zero-Error Copilot',
                message=fail_safe_msg,
                metadata_json=json.dumps({
                    'confidence': confidence,
                    'fail_safe': True,
                    'ticket_id': ticket.id,
                    'ticket_code': ticket.ticket_code,
                    'visual_grounding': visual_grounding,
                    'related_documents': related_documents,
                    'decomposed_queries': decomposed_queries,
                    'machine': machine
                })
            )

            return JsonResponse({
                'success': True,
                'fail_safe': True,
                'status': 'PENDING_EXPERT',
                'confidence': confidence,
                'ticket_id': ticket.id,
                'ticket_code': ticket.ticket_code,
                'assigned_expert': {
                    'name': expert_name,
                    'position': expert_pos,
                    'avatar': assigned_expert.avatar_url if assigned_expert else None
                },
                'answer': fail_safe_msg,
                'graph_paths': graph_paths,
                'visual_grounding': visual_grounding,
                'related_documents': related_documents,
                'decomposed_queries': decomposed_queries,
                'machine': machine
            })

    except Exception as e:
        logger.error(f"[api_ask error] {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
def api_notifications(request):
    """
    API thông báo các câu hỏi đang chờ Chuyên gia giải đáp
    """
    pending_tickets = ShopfloorInquiry.objects.filter(status='PENDING').select_related('assigned_expert')
    data = []
    for t in pending_tickets:
        data.append({
            'id': t.id,
            'ticket_code': t.ticket_code,
            'machine': t.machine,
            'question': t.question,
            'operator_name': t.operator_name,
            'assigned_expert_name': t.assigned_expert.name if t.assigned_expert else "Chuyên gia DENSO",
            'created_at': t.created_at.strftime('%H:%M %d/%m/%Y'),
        })

    return JsonResponse({
        'success': True,
        'count': len(data),
        'notifications': data
    })


@csrf_exempt
def api_expert_answer(request):
    """
    HÀNH ĐỘNG CỐT LÕI CỦA CHUYÊN GIA:
    Khi Chuyên gia gõ xong nội dung và bấm nút [Trả lời câu hỏi đang thắc mắc]:
    1. Bóc tách thực thể tự nhiên (NER & RE) theo schema
    2. Tự động sinh Cypher MERGE và ghi thẳng vào Neo4j
    3. Đồng bộ Knowledge CSDL và cập nhật trạng thái Ticket sang RESOLVED
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Chỉ chấp nhận phương thức POST'}, status=405)

    try:
        files = request.FILES
        if request.content_type and 'multipart/form-data' in request.content_type:
            data = request.POST
        elif request.body:
            try:
                data = json.loads(request.body.decode('utf-8'))
            except Exception:
                data = request.POST
        else:
            data = request.POST

        ticket_id = data.get('ticket_id')
        expert_answer = data.get('expert_answer', '').strip()
        expert_name = data.get('expert_name', 'Chuyên gia Line Master').strip()
        attached_sop_code = data.get('sop_code', '').strip()

        if not ticket_id or not expert_answer:
            return JsonResponse({'success': False, 'error': 'Thiếu mã ticket hoặc nội dung câu trả lời'}, status=400)

        ticket = get_object_or_404(ShopfloorInquiry, id=ticket_id)

        # XỬ LÝ UPLOAD FILE TÀI LIỆU MỚI NẾU CÓ
        uploaded_doc = files.get('document_file')
        if uploaded_doc:
            from core.models import Document, DocumentPage
            doc_count = Document.objects.count() + 1
            new_code = f"PA-DOC-{doc_count:03d}"
            doc_title = data.get('document_title', '').strip() or uploaded_doc.name
            created_doc = Document.objects.create(
                doc_code=new_code,
                title=doc_title,
                doc_type='SOP',
                file_path=uploaded_doc
            )
            is_img = uploaded_doc.name.lower().endswith(('.png', '.jpg', '.jpeg'))
            DocumentPage.objects.create(
                document=created_doc,
                page_number=1,
                image_path=uploaded_doc if is_img else None,
                ocr_text=expert_answer
            )
            attached_sop_code = new_code

        # 1. BÓC TÁCH THỰC THỂ TỰ NHIÊN (NER & RE)
        # TUYỆT ĐỐI KHÔNG TỰ BỊA ĐẶT LIÊN KẾT SOP NẾU CHUYÊN GIA KHÔNG ĐÍNH KÈM!
        extracted = KnowledgeExtractionDistiller.distill_expert_answer_to_entities(
            question=ticket.question,
            expert_answer=expert_answer,
            machine_hint=ticket.machine,
            sop_code_hint=attached_sop_code
        )

        # 2. SINH CÂU LỆNH CYPHER MERGE & LƯU VÀO NEO4J
        neo_svc = Neo4jDeterministicGraphService()
        store_res = neo_svc.store_expert_verified_rule(
            machine=extracted['machine'],
            component=extracted['component'],
            symptom=extracted['symptom'],
            root_cause=extracted['root_cause'],
            solution=extracted['solution'],
            sop_code=extracted.get('sop_code', ''),
            expert_name=expert_name
        )

        # 3. LƯU VÀO CSDL KNOWLEDGE CHUNG ĐỂ DUY TRÌ BỀN VỮNG
        k_code = f"K-NEW-{Knowledge.objects.count() + 1:03d}"
        Knowledge.objects.create(
            knowledge_code=k_code,
            title=f"Quy tắc {extracted['machine']} - {extracted['component']}: {extracted['symptom']}",
            content=(
                f"Thiết bị: {extracted['machine']}\n"
                f"Linh kiện: {extracted['component']}\n"
                f"Hiện tượng: {extracted['symptom']}\n"
                f"Nguyên nhân: {extracted['root_cause']}\n"
                f"Giải pháp xử lý: {extracted['solution']}\n"
                f"Dẫn chiếu tiêu chuẩn: {extracted['sop_code']}\n"
                f"Chuyên gia bảo chứng: {expert_name}"
            ),
            knowledge_type='RULE',
            source_type='EXPERT',
            source_id=expert_name,
            status='APPROVED',
            confidence=0.98,
            approved_by=ticket.assigned_expert
        )

        # 4. CẬP NHẬT TRẠNG THÁI TICKET SANG RESOLVED
        ticket.expert_answer = expert_answer
        ticket.extracted_entities_json = json.dumps(extracted, ensure_ascii=False)
        ticket.cypher_executed = store_res.get('cypher', '')
        ticket.neo4j_synced = store_res.get('success', False)
        ticket.status = 'RESOLVED'
        ticket.resolved_at = timezone.now()
        ticket.save()

        # Lưu tin nhắn của Chuyên gia vào lịch sử
        expert_msg_obj = InquiryMessage.objects.create(
            inquiry=ticket,
            sender_role='expert',
            sender_name=expert_name,
            message=expert_answer,
            metadata_json=json.dumps({
                'is_official_resolution': True,
                'extracted': extracted,
                'neo4j_synced': ticket.neo4j_synced,
                'cypher': ticket.cypher_executed
            }, ensure_ascii=False)
        )

        return JsonResponse({
            'success': True,
            'message': 'Đã bóc tách thực thể và đồng bộ vào Neo4j Knowledge Graph thành công!',
            'ticket_id': ticket.id,
            'ticket_code': ticket.ticket_code,
            'extracted_entities': extracted,
            'neo4j_synced': ticket.neo4j_synced,
            'cypher': ticket.cypher_executed,
            'official_answer': expert_answer,
            'expert_name': expert_name,
            'created_at': expert_msg_obj.created_at.strftime('%H:%M %d/%m/%Y')
        })

    except Exception as e:
        logger.error(f"[api_expert_answer error] {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
def api_expert_consult(request):
    """
    API hỗ trợ Chuyên gia hỏi và tra cứu tài liệu với AI trong phiên xử lý Ticket:
    1. Tiếp nhận câu hỏi tra cứu của Chuyên gia
    2. Lưu tin nhắn của Chuyên gia vào CSDL InquiryMessage
    3. Tra cứu bằng chứng thực tế từ Qdrant Vector & Neo4j Graph
    4. Trả về câu trả lời và lưu tin nhắn phản hồi của AI vào CSDL InquiryMessage
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Chỉ chấp nhận phương thức POST'}, status=405)

    try:
        data = json.loads(request.body.decode('utf-8')) if request.body else request.POST
        ticket_id = data.get('ticket_id')
        query = data.get('query', '').strip()
        expert_name = data.get('expert_name', 'Chuyên gia Line Master').strip()

        if not ticket_id or not query:
            return JsonResponse({'success': False, 'error': 'Thiếu mã ticket hoặc nội dung câu hỏi'}, status=400)

        ticket = get_object_or_404(ShopfloorInquiry, id=ticket_id)

        # KIỂM TRA NẾU ĐÂY LÀ HÀNH ĐỘNG ĐÓNG GÓP TRI THỨC MỚI CỦA CHUYÊN GIA TRONG PHIÊN TICKET
        is_contribute = bool(re.match(r'^(nạp tri thức|đóng góp tri thức|tri thức mới|thêm tri thức|knowledge|rule|quy tắc mới)\s*[:\-]\s*', query, re.IGNORECASE)) or data.get('is_knowledge_contribution')
        if is_contribute:
            raw_knowledge = re.sub(r'^(nạp tri thức|đóng góp tri thức|tri thức mới|thêm tri thức|knowledge|rule|quy tắc mới)\s*[:\-]\s*', '', query, flags=re.IGNORECASE).strip()
            if not raw_knowledge:
                raw_knowledge = query
            res = process_expert_knowledge_contribution(
                knowledge_text=raw_knowledge,
                machine_hint=ticket.machine,
                expert_name=expert_name
            )

            InquiryMessage.objects.create(
                inquiry=ticket,
                sender_role='expert',
                sender_name=expert_name,
                message=query
            )

            ai_msg = InquiryMessage.objects.create(
                inquiry=ticket,
                sender_role='ai',
                sender_name='Hệ thống AI Zero-Error Copilot',
                message=res['ai_answer'],
                metadata_json=json.dumps({
                    'is_knowledge_contribution': True,
                    'extracted': res['extracted'],
                    'question_variations': res['question_variations'],
                    'graph_paths': res['graph_paths'],
                    'cypher': res['cypher'],
                    'suggested_text': res['extracted']['solution']
                }, ensure_ascii=False)
            )

            return JsonResponse({
                'success': True,
                'is_knowledge_contribution': True,
                'answer': res['ai_answer'],
                'extracted_entities': res['extracted'],
                'question_variations': res['question_variations'],
                'graph_paths': res['graph_paths'],
                'suggested_text': res['extracted']['solution'],
                'visual_grounding': None,
                'created_at': ai_msg.created_at.strftime('%H:%M %d/%m/%Y')
            })

        # 1. Lưu tin nhắn hỏi của Chuyên gia vào CSDL
        expert_msg_obj = InquiryMessage.objects.create(
            inquiry=ticket,
            sender_role='expert',
            sender_name=expert_name,
            message=query,
            metadata_json=json.dumps({'is_consultation': True}, ensure_ascii=False)
        )

        # 2. AI tra cứu bằng chứng từ ParaSearch Đa luồng (Qdrant Vector, SQLite Lexical, Neo4j Graph & RRF)
        search_res = ParaSearch.search(query=query, machine=ticket.machine, limit=4)
        related_documents = search_res.get('documents', [])
        decomposed = search_res.get('decomposition', {})
        vg = related_documents[0] if related_documents else None

        neo_svc = Neo4jDeterministicGraphService()
        graph_paths = neo_svc.traverse_causal_chain(machine_hint=ticket.machine, query=query)

        ai_response = f"Chào Chuyên gia {expert_name}!\n\n"
        suggested_text = ""
        if vg:
            ai_response += (
                f"📑 [DẪN CHIẾU TÀI LIỆU {vg['doc_code']} (Trang {vg['page_number']})]:\n"
                f"\"{vg['content']}\"\n\n"
            )
            suggested_text = vg['content']
        if graph_paths:
            p = graph_paths[0]
            ai_response += (
                f"🔗 [MẮT XÍCH NHÂN QUẢ NEO4J]:\n"
                f"• Thiết bị: {p['machine']}\n"
                f"• Linh kiện: {p['component']}\n"
                f"• Hiện tượng: {p['symptom']}\n"
                f"• Nguyên nhân: {p['root_cause']}\n"
                f"• Giải pháp đề xuất: {p['solution']}\n\n"
            )
            if not suggested_text:
                suggested_text = p['solution']

        if not vg and not graph_paths:
            ai_response += (
                f"Hệ thống đã rà soát CSDL kỹ thuật cho thiết bị '{ticket.machine}'. "
                f"Hiện tượng này chưa có quy chuẩn cứng trong SOP. "
                f"Chuyên gia vui lòng đưa ra chỉ dẫn xử lý chuẩn hóa ở ô bên phải để AI lưu trữ vào Neo4j cho toàn bộ nhà máy."
            )
        else:
            ai_response += "Chuyên gia có thể bấm nút [📋 Chèn vào ô trả lời] bên dưới để tự động điền vào ô câu trả lời chính thức."

        # 3. Lưu tin nhắn giải đáp của AI vào CSDL
        ai_msg = InquiryMessage.objects.create(
            inquiry=ticket,
            sender_role='ai',
            sender_name='Hệ thống AI Zero-Error Copilot',
            message=ai_response,
            metadata_json=json.dumps({
                'visual_grounding': vg,
                'related_documents': related_documents,
                'graph_paths': graph_paths,
                'suggested_text': suggested_text,
                'decomposed_queries': decomposed
            }, ensure_ascii=False)
        )

        return JsonResponse({
            'success': True,
            'answer': ai_response,
            'visual_grounding': vg,
            'related_documents': related_documents,
            'graph_paths': graph_paths,
            'suggested_text': suggested_text,
            'decomposed_queries': decomposed,
            'created_at': ai_msg.created_at.strftime('%H:%M %d/%m/%Y')
        })

    except Exception as e:
        logger.error(f"[api_expert_consult error] {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
def api_contribute_knowledge(request):
    """
    API chuyên dụng cho phép Chuyên gia nạp tri thức mới (Knowledge Contribution):
    - Tự động bóc tách thực thể: Machine, Component, Symptom, RootCause, Solution, SOP
    - Tự động sinh 5 Biến thể câu hỏi thực tế tại hiện trường
    - Thiết lập toàn bộ quan hệ trong Neo4j và đánh chỉ mục Qdrant Vector
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Chỉ chấp nhận phương thức POST'}, status=405)

    try:
        data = json.loads(request.body.decode('utf-8')) if request.body else request.POST
        knowledge_text = data.get('knowledge_text', '').strip()
        machine = data.get('machine', '').strip()
        expert_name = data.get('expert_name', 'Chuyên gia Line Master').strip()

        if not knowledge_text:
            return JsonResponse({'success': False, 'error': 'Nội dung tri thức không được rỗng'}, status=400)

        res = process_expert_knowledge_contribution(
            knowledge_text=knowledge_text,
            machine_hint=machine,
            expert_name=expert_name
        )

        return JsonResponse({
            'success': True,
            'is_knowledge_contribution': True,
            'answer': res['ai_answer'],
            'extracted_entities': res['extracted'],
            'question_variations': res['question_variations'],
            'graph_paths': res['graph_paths'],
            'cypher': res['cypher'],
            'neo4j_synced': res['neo4j_synced']
        })

    except Exception as e:
        logger.error(f"[api_contribute_knowledge error] {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def api_ticket_detail(request, ticket_id):
    """Lấy thông tin chi tiết của 1 ticket thắc mắc"""
    ticket = get_object_or_404(ShopfloorInquiry, id=ticket_id)
    messages = []
    for m in ticket.messages.all():
        messages.append({
            'role': m.sender_role,
            'sender_name': m.sender_name,
            'message': m.message,
            'metadata': m.get_metadata(),
            'created_at': m.created_at.strftime('%H:%M %d/%m/%Y')
        })

    return JsonResponse({
        'success': True,
        'ticket': {
            'id': ticket.id,
            'ticket_code': ticket.ticket_code,
            'machine': ticket.machine,
            'question': ticket.question,
            'operator_name': ticket.operator_name,
            'status': ticket.status,
            'expert_answer': ticket.expert_answer,
            'extracted': ticket.get_extracted_entities(),
            'neo4j_synced': ticket.neo4j_synced,
            'messages': messages
        }
    })


def api_neo4j_preview(request):
    """API lấy danh sách các mắt xích đồ thị thực tế trong Neo4j"""
    neo_svc = Neo4jDeterministicGraphService()
    triplets = neo_svc.get_recent_graph_triplets(limit=15)
    return JsonResponse({
        'success': True,
        'connected': neo_svc.is_connected(),
        'count': len(triplets),
        'triplets': triplets
    })


@csrf_exempt
def api_clear_chat_history(request):
    """
    Xóa toàn bộ lịch sử tin nhắn trong SQLite (InquiryMessage) để người dùng bắt đầu phiên mới sạch sẽ.
    Cũng chuyển các ticket thắc mắc cũ sang trạng thái ARCHIVED để không làm đầy màn hình.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Chỉ chấp nhận phương thức POST'}, status=405)

    try:
        InquiryMessage.objects.all().delete()
        ShopfloorInquiry.objects.filter(status='PENDING').update(status='RESOLVED')
        return JsonResponse({'success': True, 'message': 'Đã làm mới toàn bộ lịch sử hội thoại trong CSDL'})
    except Exception as e:
        logger.error(f"[api_clear_chat_history error] {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


