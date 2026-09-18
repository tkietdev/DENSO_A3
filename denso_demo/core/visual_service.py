import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from PIL import Image, ImageDraw, ImageFont
from django.conf import settings

class VisualService:
    """
    Dịch vụ thị giác công nghiệp (Eye of PlanA):
    - Quản lý và sinh ảnh trang bản vẽ CAD / SOP chuẩn độ phân giải cao.
    - Vẽ Bounding Box viền đỏ rực (Grounded Bounding Box) ôm sát vị trí linh kiện/thông số.
    - Hỗ trợ cắt vùng trọng điểm (Cropped Region) phục vụ trích dẫn visual.
    """
    MEDIA_DIR = Path(settings.MEDIA_ROOT) if hasattr(settings, 'MEDIA_ROOT') and settings.MEDIA_ROOT else Path(settings.BASE_DIR) / 'media'
    IMAGES_DIR = MEDIA_DIR / 'visual_pages'

    @classmethod
    def ensure_storage(cls):
        cls.IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_or_create_page_image(cls, doc_code: str, page_number: int = 1) -> Dict[str, Any]:
        """Lấy hoặc tự động tạo ảnh mô phỏng bản vẽ CAD / SOP gốc và bản vẽ đã khoanh đỏ Bounding Box"""
        cls.ensure_storage()
        doc_code_clean = doc_code.replace('/', '_').replace('\\', '_')
        raw_filename = f"{doc_code_clean}_p{page_number}_raw.png"
        annotated_filename = f"{doc_code_clean}_p{page_number}_annotated.png"

        raw_path = cls.IMAGES_DIR / raw_filename
        annotated_path = cls.IMAGES_DIR / annotated_filename

        # Nếu chưa tồn tại ảnh mô phỏng cho doc_code này, tự động sinh bản vẽ kỹ thuật chi tiết
        if not raw_path.exists() or not annotated_path.exists():
            cls._generate_sample_technical_drawing(doc_code, page_number, raw_path, annotated_path)

        media_url = getattr(settings, 'MEDIA_URL', '/media/')
        return {
            'doc_code': doc_code,
            'page_number': page_number,
            'raw_image_url': f"{media_url}visual_pages/{raw_filename}",
            'annotated_image_url': f"{media_url}visual_pages/{annotated_filename}",
            'exists': True
        }

    @classmethod
    def _generate_sample_technical_drawing(cls, doc_code: str, page_number: int, raw_path: Path, annotated_path: Path):
        """Sinh ảnh bản vẽ kỹ thuật CAD 2D hoặc SOP thao tác chuẩn công nghiệp bằng Pillow"""
        width, height = 1200, 850
        is_drawing = 'dwg' in doc_code.lower() or 'cad' in doc_code.lower()

        # Màu nền: Bản vẽ CAD dùng màu tối kỹ thuật hoặc xanh blueprint xám; SOP dùng nền trắng ngà
        bg_color = (18, 26, 43) if is_drawing else (248, 250, 252)
        text_color = (226, 232, 240) if is_drawing else (15, 23, 42)
        line_color = (51, 65, 85) if is_drawing else (203, 213, 225)
        accent_color = (59, 130, 246) if is_drawing else (220, 38, 38)

        img = Image.new('RGB', (width, height), color=bg_color)
        draw = ImageDraw.Draw(img)

        # 1. Vẽ khung viền kỹ thuật (Engineering Border)
        draw.rectangle([20, 20, width - 20, height - 20], outline=line_color, width=2)
        draw.rectangle([24, 24, width - 24, height - 24], outline=line_color, width=1)

        # 2. Vẽ Title Block (Khung tên bản vẽ tiêu chuẩn DENSO)
        tb_x0, tb_y0, tb_x1, tb_y1 = width - 420, height - 120, width - 24, height - 24
        draw.rectangle([tb_x0, tb_y0, tb_x1, tb_y1], outline=accent_color, width=2)
        draw.text((tb_x0 + 10, tb_y0 + 10), "DENSO CORPORATION — FACTORY ENGINEERING", fill=accent_color)
        draw.text((tb_x0 + 10, tb_y0 + 35), f"DOC: {doc_code} | PAGE: {page_number}", fill=text_color)
        rev_text = "REV: C (APPROVED 2026/08)" if is_drawing else "REV: B (STATION SOP 2025/11)"
        draw.text((tb_x0 + 10, tb_y0 + 60), rev_text, fill=(52, 211, 153) if is_drawing else (248, 113, 113))

        # 3. Vẽ sơ đồ kỹ thuật chi tiết
        if is_drawing:
            # Bản vẽ cụm Stator & Thân bơm HP4
            draw.text((40, 40), "DENSO HP4 COMMON RAIL HIGH PRESSURE PUMP — STATOR ASSEMBLY", fill=text_color)
            draw.line([(40, 65), (650, 65)], fill=accent_color, width=2)

            # Vẽ trục và thân bơm
            cx, cy = 400, 380
            draw.ellipse([cx - 160, cy - 160, cx + 160, cy + 160], outline=(100, 116, 139), width=3)
            draw.ellipse([cx - 100, cy - 100, cx + 100, cy + 100], outline=(148, 163, 184), width=2)
            draw.ellipse([cx - 35, cy - 35, cx + 35, cy + 35], outline=accent_color, width=2)

            # Vẽ 4 vị trí bu lông M6
            for angle_offset, bx, by in [
                ("M6-#1", cx - 120, cy - 120),
                ("M6-#2", cx + 120, cy - 120),
                ("M6-#3", cx - 120, cy + 120),
                ("M6-#4", cx + 120, cy + 120),
            ]:
                draw.rectangle([bx - 12, by - 12, bx + 12, by + 12], outline=(239, 68, 68), width=2)
                draw.text((bx + 16, by - 8), angle_offset, fill=(203, 213, 225))

            # Bảng thông số kỹ thuật bên phải (Spec Table)
            table_x, table_y = 660, 140
            draw.rectangle([table_x, table_y, width - 40, table_y + 300], outline=line_color, width=2)
            draw.text((table_x + 15, table_y + 15), "TECHNICAL SPECIFICATIONS (CANONICAL REV.C)", fill=(52, 211, 153))
            specs = [
                ("Part Number", "DENSO-HP4-STATOR"),
                ("Fastener Spec", "4x M6 x 20mm (Grade 8.8)"),
                ("Torque Requirement", "12.5 N.m ± 0.5 N.m (CRITICAL)"),
                ("Tightening Sequence", "Cross Pattern (1 -> 4 -> 2 -> 3)"),
                ("Tool / Jig ID", "DENSO-JIG-4402"),
                ("Working Pressure", "0.5 MPa (5.0 bar) Pneumatic"),
                ("Seal / O-Ring Spec", "NBR-70 Shore-A (Greased #4)")
            ]
            for idx, (label, val) in enumerate(specs):
                yy = table_y + 55 + (idx * 32)
                draw.text((table_x + 15, yy), f"• {label}:", fill=(148, 163, 184))
                draw.text((table_x + 220, yy), val, fill=(241, 245, 249))

        else:
            # Tài liệu SOP Trạm 3 (Rev.B)
            draw.text((40, 40), "SOP-ST03: QUY TRÌNH THAO TÁC CHUẨN — TRẠM LẮP RÁP STATOR LINE 3", fill=text_color)
            draw.line([(40, 65), (750, 65)], fill=accent_color, width=2)

            draw.text((40, 90), "MỤC 4.2: QUY TRÌNH SIẾT BU LÔNG VÀ ĐỊNH VỊ ĐỒ GÁ", fill=(37, 99, 235))
            sop_steps = [
                "Bước 1: Operator lấy cụm thân bơm HP4 từ khay trung chuyển, đặt lên Jig DENSO-JIG-4402.",
                "Bước 2: Lắp gioăng cao su O-ring vào rãnh định vị, kiểm tra không bị xoắn gập.",
                "Bước 3: Đặt cụm cuộn dây Stator vào thân bơm, căn chỉnh 4 lỗ bu lông trùng khớp cữ định vị.",
                "Bước 4: Sử dụng súng siết lực điện tử Desoutter, chỉnh lực 10.0 N.m, siết chéo 4 bu lông M6.",
                "Bước 5: Dùng bút sơn vàng đánh dấu xác nhận (Paint Marking) lên từng đầu bu lông sau khi siết đạt lực.",
                "Bước 6: Nhấn nút Cycle Complete màu xanh để chuyển bán thành phẩm sang Station 4."
            ]
            for idx, step in enumerate(sop_steps):
                sy = 130 + (idx * 45)
                box_color = (254, 226, 226) if idx == 3 else (241, 245, 249)
                draw.rectangle([40, sy - 8, width - 40, sy + 30], fill=box_color, outline=(226, 232, 240))
                draw.text((55, sy), step, fill=(220, 38, 38) if idx == 3 else text_color)

            # Bảng cảnh báo an toàn SOP
            draw.rectangle([40, 440, width - 40, 580], outline=(239, 68, 68), width=2, fill=(254, 242, 242))
            draw.text((60, 455), "⚠️ LƯU Ý AN TOÀN VÀ KIỂM SOÁT CHẤT LƯỢNG:", fill=(185, 28, 28))
            draw.text((60, 485), "- Tuyệt đối không siết quá lực gây biến dạng ren nhôm thân bơm.", fill=(127, 29, 29))
            draw.text((60, 510), "- Giá trị cài đặt súng lực hiện hành tại trạm: 10.0 N.m (Theo quy chuẩn cũ 2025).", fill=(185, 28, 28))
            draw.text((60, 535), "- Tần số hiệu chuẩn súng lực: 01 lần/tuần bởi Kỹ sư Bảo trì.", fill=(127, 29, 29))

        # Lưu ảnh gốc sạch (Raw Image)
        img.save(raw_path, 'PNG')

        # 4. Tạo phiên bản có Bounding Box màu đỏ rực (Annotated Image)
        annotated_img = img.copy()
        ann_draw = ImageDraw.Draw(annotated_img)

        # Tọa độ bbox tương ứng với doc_code
        if is_drawing:
            # Khoanh vùng bảng Spec chứa giá trị Torque 12.5 Nm
            bx0, by0, bx1, by1 = 650, 195, width - 35, 245
            label = "BBOX #01: TORQUE SPEC 12.5 N.m [REV.C]"
        else:
            # Khoanh vùng Bước 4 chứa giá trị 10.0 N.m
            bx0, by0, bx1, by1 = 35, 255, width - 35, 305
            label = "BBOX #02: SOP TORQUE 10.0 N.m [OUTDATED REV.B]"

        # Vẽ viền đỏ dày
        ann_draw.rectangle([bx0, by0, bx1, by1], outline=(239, 68, 68), width=5)
        # Vẽ thẻ nhãn màu đỏ
        ann_draw.rectangle([bx0, max(0, by0 - 24), bx0 + len(label) * 9, by0], fill=(239, 68, 68))
        ann_draw.text((bx0 + 6, max(0, by0 - 20)), label, fill=(255, 255, 255))

        annotated_img.save(annotated_path, 'PNG')

    @classmethod
    def crop_bounding_box(cls, doc_code: str, page_number: int, bbox: List[int]) -> Optional[str]:
        """Cắt một vùng Bounding Box cụ thể [ymin, xmin, ymax, xmax] theo tỷ lệ 1000 để làm visual quote"""
        cls.ensure_storage()
        page_info = cls.get_or_create_page_image(doc_code, page_number)
        raw_filename = f"{doc_code.replace('/', '_')}_p{page_number}_raw.png"
        raw_path = cls.IMAGES_DIR / raw_filename

        if not raw_path.exists():
            return None

        try:
            with Image.open(raw_path) as img:
                w, h = img.size
                ymin, xmin, ymax, xmax = bbox
                x0 = max(0, int((xmin / 1000.0) * w))
                y0 = max(0, int((ymin / 1000.0) * h))
                x1 = min(w, int((xmax / 1000.0) * w))
                y1 = min(h, int((ymax / 1000.0) * h))

                cropped = img.crop((x0, y0, x1, y1))
                crop_filename = f"crop_{doc_code.replace('/', '_')}_p{page_number}_{ymin}_{xmin}.png"
                crop_path = cls.IMAGES_DIR / crop_filename
                cropped.save(crop_path, 'PNG')
                media_url = getattr(settings, 'MEDIA_URL', '/media/')
                return f"{media_url}visual_pages/{crop_filename}"
        except Exception as e:
            print(f"[VisualService Crop Error] {e}")
            return None
