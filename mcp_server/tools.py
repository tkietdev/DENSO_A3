"""
mcp_server/tools.py
Tập hợp các công cụ (Tools) nghiệp vụ công nghiệp cho nhà máy DENSO:
- 100% kết nối vào CSDL thực tế (PostgreSQL / SQLite Django ORM)
- 100% kết nối vào Qdrant HNSW Vector DB (1024-dim BAAI/bge-m3)
- 100% kết nối vào ColPali Multi-Vector MaxSim 128-dim Engine
- TUYỆT ĐỐI KHÔNG SỬ DỤNG MOCK HOẶC DỮ LIỆU GIẢ LẬP.
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List, Any, Optional

# Thiết lập môi trường Django nếu chạy độc lập
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))
sys.path.append(str(BASE_DIR / 'denso_demo'))
sys.path.append(str(BASE_DIR / 'PlanAProject'))

if not os.environ.get('DJANGO_SETTINGS_MODULE'):
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    import django
    django.setup()

from django.db.models import Q
from core.models import Document, DocumentPage, Chunk, Knowledge, Case, DeviationAlert, SpecCategory, Expert
from core.services import QdrantVectorService, EmbeddingService


def tool_search_cad_schematic_colpali(visual_query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Tìm kiếm trực quan bản vẽ kỹ thuật CAD, sơ đồ điện, mạch điều khiển robot DENSO
    sử dụng ColPali No-OCR Multi-Vector MaxSim Engine (128 chiều).
    
    Args:
        visual_query: Tên thiết bị, cụm mạch điện hoặc sơ đồ cần tìm kiếm hình ảnh.
        top_k: Số lượng trang bản vẽ trả về (mặc định 3).
    """
    try:
        from documents.services.colpali_service import ColPaliVisualIndexer
        colpali = ColPaliVisualIndexer()
        if not colpali.colpali_base_url:
            return {
                "success": False,
                "error": "Chưa cấu hình COLPALI_BASE_URL trong .env!",
                "hits": []
            }
        
        hits = colpali.colpali_maxsim_search(visual_query, top_k=top_k)
        formatted_hits = []
        for h in hits:
            formatted_hits.append({
                "document_id": h.get("document_id"),
                "doc_name": h.get("original_name") or h.get("title", ""),
                "page_number": h.get("page_number", 1),
                "maxsim_score": round(float(h.get("score", 0)), 4),
                "image_url": h.get("image_url", ""),
                "full_page_url": h.get("full_page_url", "")
            })
        return {
            "success": True,
            "engine": "ColPali-v1.2-MaxSim-128D",
            "query": visual_query,
            "total_matches": len(formatted_hits),
            "hits": formatted_hits
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Lỗi truy vấn ColPali: {str(e)}",
            "hits": []
        }


def tool_query_factory_knowledge(query: str, limit: int = 4) -> Dict[str, Any]:
    """
    Tra cứu ngữ cảnh tri thức SOP kỹ thuật, cẩm nang thao tác và quy tắc chuyên gia
    bằng cách truy vấn trực tiếp vào Qdrant Vector HNSW (1024-dim BAAI/bge-m3)
    và bảng Tri thức chuyên gia đã duyệt (KnowledgeRule).
    
    Args:
        query: Câu hỏi kỹ thuật, tên thiết bị, mã lỗi hoặc quy trình cần tra cứu.
        limit: Số lượng đoạn văn bản/quy tắc tối đa.
    """
    results = {
        "success": True,
        "query": query,
        "vector_chunks": [],
        "expert_rules": [],
        "cbr_cases": []
    }
    
    # 1. Truy vấn Vector Chunks từ Qdrant HNSW
    try:
        qdrant = QdrantVectorService()
        vec = EmbeddingService.embed_text(query)
        if vec:
            chunks = qdrant.search_chunks(vec, limit=limit)
            for ch in chunks:
                results["vector_chunks"].append({
                    "chunk_id": ch.get("chunk_id"),
                    "doc_code": ch.get("doc_code"),
                    "title": ch.get("document_title"),
                    "page": ch.get("page_number"),
                    "type": ch.get("chunk_type"),
                    "content": ch.get("content", "").strip(),
                    "score": round(float(ch.get("score", 0)), 4),
                    "bbox": ch.get("bbox")
                })
    except Exception as q_err:
        results["vector_chunks_error"] = str(q_err)

    # 2. Truy vấn Quy tắc tri thức chuyên gia (Knowledge)
    k_qs = Knowledge.objects.filter(
        Q(title__icontains=query) | Q(content__icontains=query)
    )[:limit]
    for k in k_qs:
        results["expert_rules"].append({
            "code": k.knowledge_code,
            "title": k.title,
            "category": k.category.name if k.category else "General",
            "content": k.content,
            "status": k.status,
            "confidence": f"{int(k.confidence * 100)}%"
        })

    # 3. Truy vấn Ký ức ca sự cố (Case)
    cases = Case.objects.filter(
        Q(title__icontains=query) | Q(symptom__icontains=query) | Q(solution__icontains=query)
    )[:limit]
    for c in cases:
        results["cbr_cases"].append({
            "case_code": c.case_code,
            "title": c.title,
            "machine": c.machine,
            "symptom": c.symptom,
            "solution": c.solution,
            "result": c.result
        })

    return results


def tool_get_safety_alerts(equipment_or_keyword: str) -> Dict[str, Any]:
    """
    Tra cứu chuyên biệt các cảnh báo an toàn kỹ thuật (Safety Alerts), nút dừng khẩn cấp (E-Stop),
    nguy cơ kẹp tay, điện giật, quá nhiệt cho thiết bị hoặc đồ gá nhà máy DENSO.
    
    Args:
        equipment_or_keyword: Tên thiết bị, đồ gá hoặc từ khóa an toàn (ví dụ: 'Robot', 'E-Stop', 'Jig').
    """
    safety_keywords = ['cảnh báo', 'nguy hiểm', 'danger', 'warning', 'caution', 'chú ý', 'e-stop', 'dừng khẩn cấp', 'bảo hộ']
    
    # 1. Tìm trong Knowledge có chứa từ khóa an toàn
    rules = []
    q_filter = Q()
    for kw in safety_keywords:
        q_filter |= Q(content__icontains=kw) | Q(title__icontains=kw)
        
    if equipment_or_keyword:
        q_filter &= (Q(title__icontains=equipment_or_keyword) | Q(content__icontains=equipment_or_keyword))

    for kr in Knowledge.objects.filter(q_filter)[:5]:
        rules.append({
            "rule_code": kr.knowledge_code,
            "title": kr.title,
            "content": kr.content,
            "category": kr.category.name if kr.category else ""
        })

    # 2. Tìm trong các Chunks tài liệu có chứa từ khóa an toàn
    doc_chunks = []
    chunk_filter = Q()
    for kw in safety_keywords:
        chunk_filter |= Q(content__icontains=kw)
    if equipment_or_keyword:
        chunk_filter &= Q(content__icontains=equipment_or_keyword)

    chunk_qs = Chunk.objects.filter(chunk_filter)[:5]
    for c in chunk_qs:
        doc_chunks.append({
            "doc_code": c.page.document.doc_code if c.page and c.page.document else "",
            "page": c.page.page_number if c.page else 1,
            "content": c.content[:300] + "..." if len(c.content) > 300 else c.content,
            "bbox": c.get_bbox()
        })

    return {
        "success": True,
        "query": equipment_or_keyword,
        "total_safety_rules": len(rules),
        "total_doc_warnings": len(doc_chunks),
        "safety_rules": rules,
        "document_warnings": doc_chunks
    }


def tool_query_line_deviations(part_or_tool_code: str) -> Dict[str, Any]:
    """
    Kiểm tra độ lệch thông số kỹ thuật (Spec Drift / Deviations) trên dây chuyền sản xuất:
    Momen lực siết (N.m), áp suất (MPa), dòng điện, hành trình, dung sai lắp ráp.
    
    Args:
        part_or_tool_code: Tên thông số, tiêu đề hoặc công đoạn cần kiểm tra độ lệch.
    """
    devs = []
    qs = DeviationAlert.objects.all()
    if part_or_tool_code:
        qs = qs.filter(
            Q(param_name__icontains=part_or_tool_code) | 
            Q(title__icontains=part_or_tool_code) |
            Q(process_station__icontains=part_or_tool_code)
        )
    
    for d in qs[:10]:
        devs.append({
            "alert_code": d.alert_code,
            "title": d.title,
            "param_name": d.param_name,
            "station": d.process_station,
            "source_val": d.source_val,
            "target_val": d.target_val,
            "delta": d.deviation_delta,
            "severity": d.severity,
            "recommended_action": d.recommended_action,
            "is_resolved": d.is_resolved,
            "created_at": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else ""
        })

    return {
        "success": True,
        "query": part_or_tool_code,
        "total_deviations": len(devs),
        "deviations": devs
    }
