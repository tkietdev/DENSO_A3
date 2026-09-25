# 🏭 DENSO Factory Mind - Model Context Protocol (MCP) Server

Giao diện chuẩn hóa công nghiệp mở **Model Context Protocol (MCP)** kết nối trực tiếp với toàn bộ Kho tri thức, Bản vẽ ColPali và Dữ liệu cảm biến dây chuyền của nhà máy DENSO.

---

## 🧠 Kiến trúc vận hành chính: Qwen 7B & Web Copilot

Hệ thống web nội bộ của nhà máy DENSO (`http://127.0.0.1:8000/chat/`) sử dụng mô hình **Qwen 7B** đóng vai trò là **AI Điều tra viên độc lập (Agentic Tool Calling)**:
1. Kỹ sư đặt câu hỏi về sự cố dây chuyền trên Web.
2. **Qwen 7B** tự động phân tích và kích hoạt các công cụ tương ứng trong `mcp_server/tools.py`.
3. Toàn bộ tiến trình điều tra (`thought_steps`) và bằng chứng Bounding Box được hiển thị trực tiếp trên giao diện Web.

---

## 🌟 Các công cụ (Tools) được cung cấp

1. **`search_cad_schematic_colpali(visual_query, top_k)`**:
   - Tìm kiếm trực quan sơ đồ mạch điện, bản vẽ kỹ thuật CAD từ pixel nguyên bản bằng mô hình **ColPali No-OCR Multi-Vector MaxSim 128-dim**.
2. **`query_factory_knowledge(query, limit)`**:
   - Tra cứu quy trình SOP, cẩm nang thao tác và quy tắc chuyên gia từ **Qdrant HNSW Vector DB** (sử dụng embedding đa ngôn ngữ SOTA BAAI/bge-m3 1024 chiều) kết hợp CSDL Tri thức chuyên gia.
3. **`get_safety_alerts(equipment_or_keyword)`**:
   - Tra cứu chuyên biệt các cảnh báo an toàn kỹ thuật (Safety Alerts), nút dừng khẩn cấp E-Stop, nguy cơ kẹp tay, điện giật cho thiết bị/đồ gá nhà máy.
4. **`query_line_deviations(part_or_tool_code)`**:
   - Kiểm tra độ lệch thông số kỹ thuật (Spec Drift / Deviations) trên dây chuyền: Lực siết Momen (N.m), áp suất (MPa), dòng điện, dung sai lắp ráp.

---

## 🌐 Khả năng tương thích mở rộng (Bonus Enterprise Feature)

Vì được xây dựng theo chuẩn mở quốc tế **MCP (Model Context Protocol)**, ngoài việc phục vụ cho Web App nội bộ chạy Qwen 7B, hệ thống này còn cho phép các ứng dụng/công cụ của kỹ sư bên ngoài (như Claude Desktop, Cursor, hoặc Antigravity IDE) kết nối trực tiếp vào CSDL nhà máy khi cần:

```json
{
  "mcpServers": {
    "denso-factory-mind": {
      "command": "python",
      "args": [
        "d:/Django_project/DensoFactoryHack2026/mcp_server/server.py"
      ],
      "env": {
        "DJANGO_SETTINGS_MODULE": "config.settings"
      }
    }
  }
}
```

---
*Dự án phát triển cho cuộc thi Denso Factory Hackathon 2026 — 100% Dữ liệu thực tế, Zero Mock.*
