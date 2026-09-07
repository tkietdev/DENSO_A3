import os
import sys
import re
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Bảng màu phân loại Layout trực quan chuẩn:
COLOR_SCHEME = {
    "TEXT": {
        "border": (229, 57, 53),       # Đỏ (#E53935)
        "badge_bg": (229, 57, 53),     # Đỏ
        "badge_text": (255, 255, 255), # Trắng
        "label": "TEXT"
    },
    "TITLE": {
        "border": (216, 27, 96),       # Hồng đậm (#D81B60)
        "badge_bg": (216, 27, 96),
        "badge_text": (255, 255, 255),
        "label": "TITLE"
    },
    "PICTURE": {
        "border": (0, 172, 193),       # Cyan sáng (#00ACC1)
        "badge_bg": (0, 172, 193),
        "badge_text": (255, 255, 255),
        "label": "PICTURE"
    },
    "TABLE": {
        "border": (67, 160, 71),       # Xanh lá cây (#43A047)
        "badge_bg": (67, 160, 71),
        "badge_text": (255, 255, 255),
        "label": "TABLE"
    },
    "LIST": {
        "border": (142, 36, 170),      # Tím (#8E24AA)
        "badge_bg": (142, 36, 170),
        "badge_text": (255, 255, 255),
        "label": "LIST"
    }
}

class PDFLayoutExtractor:
    """
    Module phân tích Layout và Tách Độc lập 3 thành phần chính từ file PDF:
    - TEXT: Đoạn văn, Tiêu đề, Ghi chú, Danh sách (Khung viền Đỏ + Badge #ID TEXT)
    - PICTURE: Hình ảnh, Sơ đồ mạch, Bản vẽ CAD (Khung viền Cyan + Badge #ID PICTURE)
    - TABLE: Bảng biểu, Bảng thông số (Khung viền Xanh lá + Badge #ID TABLE)
    Tự động vẽ Bounding Box + Badge Tag trực tiếp lên hình ảnh trang PDF!
    """

    def __init__(self, output_dir: str = "extracted_content"):
        self.output_dir = Path(output_dir)
        self.images_dir = self.output_dir / "images"
        self.tables_dir = self.output_dir / "tables"
        self.pages_dir = self.output_dir / "pages"
        self.annotated_dir = self.output_dir / "annotated_pages"
        
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.tables_dir.mkdir(parents=True, exist_ok=True)
        self.pages_dir.mkdir(parents=True, exist_ok=True)
        self.annotated_dir.mkdir(parents=True, exist_ok=True)

    def _merge_overlapping_boxes(self, boxes: List[List[int]]) -> List[List[int]]:
        """
        Gộp các bounding box chồng lấn hoặc lồng nhau thành một hộp bao lớn nhất.
        """
        if not boxes:
            return []
        merged = []
        used = [False] * len(boxes)
        for i in range(len(boxes)):
            if used[i]:
                continue
            curr = list(boxes[i])
            used[i] = True
            changed = True
            while changed:
                changed = False
                for j in range(len(boxes)):
                    if used[j]:
                        continue
                    other = boxes[j]
                    x_overlap = max(0, min(curr[2], other[2]) - max(curr[0], other[0]))
                    y_overlap = max(0, min(curr[3], other[3]) - max(curr[1], other[1]))
                    overlap_area = x_overlap * y_overlap
                    area_other = (other[2] - other[0]) * (other[3] - other[1])
                    area_curr = (curr[2] - curr[0]) * (curr[3] - curr[1])
                    if overlap_area > 0.25 * min(area_curr, area_other):
                        curr[0] = min(curr[0], other[0])
                        curr[1] = min(curr[1], other[1])
                        curr[2] = max(curr[2], other[2])
                        curr[3] = max(curr[3], other[3])
                        used[j] = True
                        changed = True
            merged.append(curr)
        return merged

    def extract_pdf(self, pdf_path: str, zoom: float = 2.0) -> Dict[str, Any]:
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Không tìm thấy file PDF: {pdf_path}")

        doc_name = os.path.basename(pdf_path)
        print("=" * 80)
        print(f"📑 ĐANG BÓC TÁCH & ĐÁNH DẤU LAYOUT VISUAL TRỰC TIẾP TRÊN ẢNH PDF: {doc_name}")
        print("=" * 80)

        import fitz  # PyMuPDF
        doc = fitz.open(pdf_path)
        total_pages = len(doc)

        global_block_counter = 1
        all_text_blocks = []
        all_tables = []
        all_images = []
        annotated_page_paths = []

        import io
        for page_idx in range(total_pages):
            page_num = page_idx + 1
            page = doc[page_idx]
            
            # Render trang thành ảnh RGB chất lượng cao
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            page_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            annotated_img = page_img.copy()
            draw = ImageDraw.Draw(annotated_img)

            blocks = page.get_text("blocks")
            drawings = page.get_drawings()
            txt_blocks = [b for b in blocks if b[6] == 0 and b[4].strip()]

            # -------------------------------------------------------------
            # BƯỚC 1: NHẬN DIỆN VÀ TÁCH CÁC VÙNG BẢNG BIỂU (TABLES)
            # -------------------------------------------------------------
            raw_table_boxes = []

            # 1.1 Tìm qua nét vẽ lưới (Drawings) dạng các hàng hoặc khung bảng
            h_boxes = []
            for d in drawings:
                r = d["rect"]
                w = r.x1 - r.x0
                h = r.y1 - r.y0
                if w > 180 and 14 <= h <= 190 and r.y0 > 50 and r.x0 < 120:
                    h_boxes.append(r)

            if h_boxes:
                h_boxes.sort(key=lambda r: r.y0)
                clusters = []
                curr = [h_boxes[0]]
                for i in range(1, len(h_boxes)):
                    prev = curr[-1]
                    c = h_boxes[i]
                    if abs(c.x0 - prev.x0) < 25 and abs(c.x1 - prev.x1) < 25 and (c.y0 - prev.y1) < 18:
                        curr.append(c)
                    else:
                        clusters.append(curr)
                        curr = [c]
                clusters.append(curr)

                for cl in clusters:
                    if len(cl) >= 2 or (len(cl) == 1 and (cl[0].y1 - cl[0].y0) > 40):
                        min_x = min(r.x0 for r in cl)
                        min_y = min(r.y0 for r in cl)
                        max_x = max(r.x1 for r in cl)
                        max_y = max(r.y1 for r in cl)
                        raw_table_boxes.append([int(min_x), int(min_y), int(max_x), int(max_y)])

            # 1.2 Nhóm các khối text liên tiếp có dạng hàng cột (đều nhau về x0, x1)
            grouped_indices = set()
            for i in range(len(txt_blocks) - 1):
                if i in grouped_indices:
                    continue
                b1 = txt_blocks[i]
                lines1 = [l.strip() for l in b1[4].split("\n") if l.strip()]
                group = [i]
                for j in range(i + 1, len(txt_blocks)):
                    b2 = txt_blocks[j]
                    lines2 = [l.strip() for l in b2[4].split("\n") if l.strip()]
                    if abs(b1[0] - b2[0]) < 25 and abs(b1[2] - b2[2]) < 40 and (b2[1] - txt_blocks[group[-1]][3]) < 25:
                        if len(lines1) >= 2 and len(lines2) >= 2:
                            group.append(j)
                    else:
                        break
                if len(group) >= 2:
                    for idx in group:
                        grouped_indices.add(idx)
                    min_x = min(txt_blocks[idx][0] for idx in group)
                    min_y = min(txt_blocks[idx][1] for idx in group)
                    max_x = max(txt_blocks[idx][2] for idx in group)
                    max_y = max(txt_blocks[idx][3] for idx in group)
                    raw_table_boxes.append([int(min_x), int(min_y), int(max_x), int(max_y)])

            # 1.3 Đơn khối chứa dấu | hoặc ma trận log
            for i, b in enumerate(txt_blocks):
                if i in grouped_indices:
                    continue
                text = b[4].strip()
                lines = [l.strip() for l in text.split("\n") if l.strip()]
                if len(lines) >= 3 and (any("|" in l for l in lines) or all(re.match(r"^\[\d{4}-\d{2}-\d{2}", l) for l in lines)):
                    raw_table_boxes.append([int(b[0]), int(b[1]), int(b[2]), int(b[3])])
                    grouped_indices.add(i)

            detected_table_boxes = self._merge_overlapping_boxes(raw_table_boxes)

            # -------------------------------------------------------------
            # BƯỚC 2: NHẬN DIỆN VÀ TÁCH CÁC VÙNG HÌNH ẢNH (PICTURES)
            # -------------------------------------------------------------
            raw_pic_boxes = []

            # 2.1 Raster images nhúng trong PDF
            for img in page.get_images():
                for r in page.get_image_rects(img[0]):
                    r_box = [int(r.x0), int(r.y0), int(r.x1), int(r.y1)]
                    # Kiểm tra xem có khung drawing bao ngoài ảnh không
                    for d in drawings:
                        dr = d["rect"]
                        if dr.x0 <= r.x0 + 10 and dr.y0 <= r.y0 + 10 and dr.x1 >= r.x1 - 10 and dr.y1 >= r.y1 - 10:
                            if (dr.x1 - dr.x0) < 580 and (dr.y1 - dr.y0) < 700:
                                r_box = [int(dr.x0), int(dr.y0), int(dr.x1), int(dr.y1)]
                                break
                    raw_pic_boxes.append(r_box)

            for b in blocks:
                if b[6] == 1:
                    r_box = [int(b[0]), int(b[1]), int(b[2]), int(b[3])]
                    raw_pic_boxes.append(r_box)

            # 2.2 Sơ đồ kỹ thuật dạng vector (CAD, Schematic)
            for d in drawings:
                dr = d["rect"]
                w = dr.x1 - dr.x0
                h = dr.y1 - dr.y0
                if w >= 80 and h >= 55 and dr.y0 > 50 and w < 570:
                    in_table = any(t[0] <= dr.x0 + 15 and t[1] <= dr.y0 + 15 and t[2] >= dr.x1 - 15 and t[3] >= dr.y1 - 15 for t in detected_table_boxes)
                    if not in_table:
                        raw_pic_boxes.append([int(dr.x0), int(dr.y0), int(dr.x1), int(dr.y1)])

            detected_pic_boxes = self._merge_overlapping_boxes(raw_pic_boxes)

            # Hàm kiểm tra toạ độ trung tâm nằm trong vùng
            def is_inside_box(b_box, region_boxes):
                cx = (b_box[0] + b_box[2]) / 2
                cy = (b_box[1] + b_box[3]) / 2
                for r in region_boxes:
                    if r[0] - 8 <= cx <= r[2] + 8 and r[1] - 8 <= cy <= r[3] + 8:
                        return True
                return False

            page_elements = []

            # -------------------------------------------------------------
            # BƯỚC 3: TỔ HỢP CÁC PHẦN TỬ (TABLE, PICTURE, TEXT)
            # -------------------------------------------------------------
            # 3.1 Tạo các đối tượng TABLE
            for t_idx, t_box in enumerate(detected_table_boxes):
                # Gom nội dung văn bản bên trong bảng
                table_texts = []
                for b in txt_blocks:
                    if is_inside_box(b[:4], [t_box]):
                        table_texts.append(b[4].strip())
                
                raw_content = "\n".join(table_texts) if table_texts else "[Bảng biểu thông số kỹ thuật]"
                crop_bbox = [int(t_box[0] * zoom), int(t_box[1] * zoom), int(t_box[2] * zoom), int(t_box[3] * zoom)]
                crop_bbox = [max(0, crop_bbox[0]), max(0, crop_bbox[1]), min(page_img.width, crop_bbox[2]), min(page_img.height, crop_bbox[3])]
                
                crop_name = f"table_p{page_num}_{t_idx + 1}.png"
                crop_path = self.tables_dir / crop_name
                if crop_bbox[2] > crop_bbox[0] and crop_bbox[3] > crop_bbox[1]:
                    page_img.crop(crop_bbox).save(str(crop_path))

                elem = {
                    "id": global_block_counter,
                    "category": "TABLE",
                    "page_number": page_num,
                    "bbox": t_box,
                    "bbox_scaled": crop_bbox,
                    "crop_image_path": crop_path.as_posix(),
                    "raw_text": raw_content
                }
                global_block_counter += 1
                page_elements.append(elem)
                all_tables.append(elem)

            # 3.2 Tạo các đối tượng PICTURE
            for p_idx, p_box in enumerate(detected_pic_boxes):
                crop_bbox = [int(p_box[0] * zoom), int(p_box[1] * zoom), int(p_box[2] * zoom), int(p_box[3] * zoom)]
                crop_bbox = [max(0, crop_bbox[0]), max(0, crop_bbox[1]), min(page_img.width, crop_bbox[2]), min(page_img.height, crop_bbox[3])]
                
                crop_name = f"picture_p{page_num}_{p_idx + 1}.png"
                crop_path = self.images_dir / crop_name
                if crop_bbox[2] > crop_bbox[0] and crop_bbox[3] > crop_bbox[1]:
                    page_img.crop(crop_bbox).save(str(crop_path))

                elem = {
                    "id": global_block_counter,
                    "category": "PICTURE",
                    "page_number": page_num,
                    "bbox": p_box,
                    "bbox_scaled": crop_bbox,
                    "crop_image_path": crop_path.as_posix()
                }
                global_block_counter += 1
                page_elements.append(elem)
                all_images.append(elem)

            # 3.3 Tạo các đối tượng TEXT (loại trừ những phần đã thuộc TABLE hoặc PICTURE)
            for b in txt_blocks:
                b_box = [int(b[0]), int(b[1]), int(b[2]), int(b[3])]
                if is_inside_box(b_box, detected_table_boxes):
                    continue
                if is_inside_box(b_box, detected_pic_boxes):
                    continue

                text_content = b[4].strip()
                cat = "TEXT"
                if len(text_content) < 90 and (text_content.isupper() or text_content.endswith(":") or re.match(r"^\d+\.\s", text_content)):
                    cat = "TITLE"
                elif text_content.startswith("•") or text_content.startswith("-") or re.match(r"^\s*-\s*Buoc\s*\d+", text_content) or re.match(r"^\d+[\.\)]\s+", text_content):
                    cat = "LIST"

                crop_bbox = [int(b_box[0] * zoom), int(b_box[1] * zoom), int(b_box[2] * zoom), int(b_box[3] * zoom)]
                elem = {
                    "id": global_block_counter,
                    "category": cat,
                    "page_number": page_num,
                    "bbox": b_box,
                    "bbox_scaled": crop_bbox,
                    "text": text_content
                }
                global_block_counter += 1
                page_elements.append(elem)
                all_text_blocks.append(elem)

            # Sắp xếp các phần tử từ trên xuống dưới theo vị trí đọc
            page_elements.sort(key=lambda x: (x["bbox_scaled"][1], x["bbox_scaled"][0]))

            # Gán lại ID tuần tự tăng dần từ 1..N cho trang
            for idx, elem in enumerate(page_elements, 1):
                elem["id"] = idx

            # Vẽ Bounding Box + Badge Tag chuẩn lên ảnh trang
            for elem in page_elements:
                self._draw_layout_badge_box(
                    draw=draw,
                    bbox=elem["bbox_scaled"],
                    block_id=elem["id"],
                    category=elem["category"],
                    img_width=annotated_img.width
                )

            annotated_save_path = self.annotated_dir / f"page_{page_num}_annotated.png"
            annotated_img.save(str(annotated_save_path))
            annotated_page_paths.append(annotated_save_path.as_posix())

            txt_count = sum(1 for e in page_elements if e["category"] in ["TEXT", "TITLE", "LIST"])
            pic_count = sum(1 for e in page_elements if e["category"] == "PICTURE")
            tab_count = sum(1 for e in page_elements if e["category"] == "TABLE")

            print(f"  • Trang {page_num}/{total_pages}: "
                  f"{txt_count} Văn bản, "
                  f"{pic_count} Hình ảnh, "
                  f"{tab_count} Bảng biểu -> Ảnh đã xuất: '{annotated_save_path.name}'")

        doc.close()

        manifest = {
            "document_name": doc_name,
            "total_pages": total_pages,
            "statistics": {
                "total_text_blocks": len(all_text_blocks),
                "total_pictures": len(all_images),
                "total_tables": len(all_tables)
            },
            "annotated_pages": annotated_page_paths,
            "tables": all_tables,
            "pictures": all_images,
            "text_blocks": all_text_blocks
        }

        manifest_path = self.output_dir / f"{Path(pdf_path).stem}_layout_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

        print("=" * 80)
        print(f"🏆 ĐÃ TẠO TOÀN BỘ ẢNH ĐÁNH DẤU TẠI: '{self.annotated_dir}'")
        print("=" * 80)

        return manifest

    def _draw_layout_badge_box(self, draw: ImageDraw.ImageDraw, bbox: List[int], block_id: int, category: str, img_width: int):
        """
        Vẽ Bounding Box chữ nhật + Badge Tab nằm phía trên góc trái đúng chuẩn
        """
        x0, y0, x1, y1 = bbox
        if x1 <= x0 or y1 <= y0:
            return

        scheme = COLOR_SCHEME.get(category, COLOR_SCHEME["TEXT"])
        border_color = scheme["border"]
        badge_bg = scheme["badge_bg"]
        badge_text_color = scheme["badge_text"]
        label_name = scheme["label"]

        # 1. Khung chữ nhật viền dày 3px
        border_width = 3
        draw.rectangle([x0, y0, x1, y1], outline=border_color, width=border_width)

        # 2. Badge Tag trên góc trái
        badge_text = f"#{block_id} {label_name}"
        font = None
        try:
            font = ImageFont.truetype("arial.ttf", 14)
        except Exception:
            font = ImageFont.load_default()

        try:
            text_bbox = draw.textbbox((0, 0), badge_text, font=font)
            text_w = text_bbox[2] - text_bbox[0]
            text_h = text_bbox[3] - text_bbox[1]
        except Exception:
            text_w = len(badge_text) * 8
            text_h = 14

        badge_w = text_w + 14
        badge_h = max(20, text_h + 8)

        badge_y0 = y0 - badge_h if (y0 - badge_h) >= 0 else y0
        badge_y1 = badge_y0 + badge_h
        badge_x0 = x0
        badge_x1 = min(img_width, x0 + badge_w)

        # Tab nền màu
        draw.rectangle([badge_x0, badge_y0, badge_x1, badge_y1], fill=badge_bg)

        # Chữ Badge
        text_x = badge_x0 + 6
        text_y = badge_y0 + (badge_h - text_h) // 2 - 1
        draw.text((text_x, text_y), badge_text, fill=badge_text_color, font=font)

if __name__ == "__main__":
    extractor = PDFLayoutExtractor(output_dir="extracted_content")
    
    sample_pdf = "PlanAProject/sample_documents/Industrial_Research_Paper.pdf"
    if not os.path.exists(sample_pdf):
        sample_pdf = "PlanAProject/sample_documents/DENSO_VisionMind_Comprehensive_Factory_Manual_2026.pdf"
    
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        sample_pdf = sys.argv[1]

    extractor.extract_pdf(sample_pdf)
