"""
mcp_server/server.py
MCP Server chuẩn hóa cho hệ sinh thái nhà máy DENSO.
Hỗ trợ cả chuẩn MCP 2.x (MCPServer) và MCP 1.x (FastMCP).
Cung cấp giao diện Tool Calling chuẩn cho Claude Desktop, Cursor, Antigravity IDE
hoặc AI Agent nội bộ.
"""

import os
import sys
from pathlib import Path

# Đảm bảo import được Django và các module của dự án
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))
sys.path.append(str(BASE_DIR / 'denso_demo'))
sys.path.append(str(BASE_DIR / 'PlanAProject'))

if not os.environ.get('DJANGO_SETTINGS_MODULE'):
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    import django
    django.setup()

# Hỗ trợ cả 2 phiên bản mcp: v2.x (MCPServer) và v1.x (FastMCP)
try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

from mcp_server.tools import (
    tool_search_cad_schematic_colpali,
    tool_query_factory_knowledge,
    tool_get_safety_alerts,
    tool_query_line_deviations
)

# Khởi tạo MCP Server cho nhà máy DENSO
mcp = FastMCP("DENSO Factory Intelligence Mind")


@mcp.tool()
def search_cad_schematic_colpali(visual_query: str, top_k: int = 3) -> str:
    """
    Tìm kiếm trực quan bản vẽ kỹ thuật CAD, sơ đồ điện, mạch điều khiển robot DENSO
    sử dụng ColPali No-OCR Multi-Vector MaxSim Engine (128 chiều).
    
    Args:
        visual_query: Tên thiết bị, cụm mạch điện hoặc sơ đồ cần tìm kiếm hình ảnh.
        top_k: Số lượng trang bản vẽ trả về (mặc định 3).
    """
    import json
    res = tool_search_cad_schematic_colpali(visual_query, top_k=top_k)
    return json.dumps(res, ensure_ascii=False, indent=2)


@mcp.tool()
def query_factory_knowledge(query: str, limit: int = 4) -> str:
    """
    Tra cứu ngữ cảnh tri thức SOP kỹ thuật, cẩm nang thao tác và quy tắc chuyên gia
    bằng cách truy vấn trực tiếp vào Qdrant Vector HNSW (1024-dim BAAI/bge-m3)
    và bảng Tri thức chuyên gia đã duyệt (KnowledgeRule).
    
    Args:
        query: Câu hỏi kỹ thuật, tên thiết bị, mã lỗi hoặc quy trình cần tra cứu.
        limit: Số lượng đoạn văn bản/quy tắc tối đa.
    """
    import json
    res = tool_query_factory_knowledge(query, limit=limit)
    return json.dumps(res, ensure_ascii=False, indent=2)


@mcp.tool()
def get_safety_alerts(equipment_or_keyword: str) -> str:
    """
    Tra cứu chuyên biệt các cảnh báo an toàn kỹ thuật (Safety Alerts), nút dừng khẩn cấp (E-Stop),
    nguy cơ kẹp tay, điện giật, quá nhiệt cho thiết bị hoặc đồ gá nhà máy DENSO.
    
    Args:
        equipment_or_keyword: Tên thiết bị, đồ gá hoặc từ khóa an toàn (ví dụ: 'Robot', 'E-Stop', 'Jig').
    """
    import json
    res = tool_get_safety_alerts(equipment_or_keyword)
    return json.dumps(res, ensure_ascii=False, indent=2)


@mcp.tool()
def query_line_deviations(part_or_tool_code: str) -> str:
    """
    Kiểm tra độ lệch thông số kỹ thuật (Spec Drift / Deviations) trên dây chuyền sản xuất:
    Momen lực siết (N.m), áp suất (MPa), dòng điện, hành trình, dung sai lắp ráp.
    
    Args:
        part_or_tool_code: Mã chi tiết sản phẩm, mã đồ gá (Jig) hoặc mã tài liệu SOP cần kiểm tra.
    """
    import json
    res = tool_query_line_deviations(part_or_tool_code)
    return json.dumps(res, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print("[DENSO MCP Server] Đang khởi chạy giao thức Model Context Protocol...")
    mcp.run()
