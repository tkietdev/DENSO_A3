import os
import sys
import fitz
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def create_robot_diagram(out_path="robot_arm_diagram.png"):
    # Tạo ảnh sơ đồ kỹ thuật Robot DENSO bằng PIL
    w, h = 800, 420
    img = Image.new("RGB", (w, h), color=(15, 23, 42)) # Dark slate navy
    draw = ImageDraw.Draw(img)
    
    # Grid lines nền kỹ thuật
    for x in range(0, w, 40):
        draw.line([(x, 0), (x, h)], fill=(30, 41, 59), width=1)
    for y in range(0, h, 40):
        draw.line([(0, y), (w, y)], fill=(30, 41, 59), width=1)
        
    # Khung viền sơ đồ
    draw.rectangle([10, 10, w-10, h-10], outline=(0, 172, 193), width=2)
    
    # Tiêu đề sơ đồ
    draw.text((25, 20), "DENSO ROBOTICS — 6-AXIS ARTICULATED ROBOT SYSTEM SCHEMATIC", fill=(0, 229, 255))
    draw.text((25, 45), "Model: DENSO RC8 Controller & VS-068 Manipulator | Voltage: 24V DC", fill=(148, 163, 184))
    
    # Vẽ Robot Arm
    # Base
    draw.rectangle([100, 320, 240, 370], fill=(51, 65, 85), outline=(100, 116, 139), width=2)
    draw.text((120, 335), "ROBOT BASE (J1)", fill=(241, 245, 249))
    
    # Link 1 (Shoulder)
    draw.line([(170, 320), (220, 210)], fill=(229, 57, 53), width=18)
    draw.ellipse([210, 200, 230, 220], fill=(255, 255, 255), outline=(229, 57, 53), width=3)
    draw.text((240, 205), "Axis 2: Shoulder (J2)", fill=(254, 202, 202))
    
    # Link 2 (Arm)
    draw.line([(220, 210), (380, 150)], fill=(0, 172, 193), width=14)
    draw.ellipse([370, 140, 390, 160], fill=(255, 255, 255), outline=(0, 172, 193), width=3)
    draw.text((360, 115), "Axis 3: Elbow (TH1 Sensor 85 C)", fill=(103, 232, 249))
    
    # Link 3 (Wrist)
    draw.line([(380, 150), (490, 210)], fill=(67, 160, 71), width=10)
    draw.ellipse([480, 200, 500, 220], fill=(255, 255, 255), outline=(67, 160, 71), width=3)
    draw.text((505, 205), "Axis 4 & 5: Wrist Pitch/Yaw", fill=(187, 247, 208))
    
    # End Effector Tool
    draw.line([(490, 210), (540, 240)], fill=(245, 158, 11), width=6)
    draw.rectangle([540, 230, 570, 270], fill=(245, 158, 11))
    draw.text((580, 245), "Axis 6: Gripper Flange", fill=(253, 230, 138))
    
    # ECU Controller Box bên phải
    draw.rectangle([620, 280, 770, 370], fill=(30, 41, 59), outline=(99, 102, 241), width=2)
    draw.text((630, 290), "DENSO ECU RC8", fill=(165, 180, 252))
    draw.text((630, 312), "- Supply: 24.0V DC", fill=(203, 213, 225))
    draw.text((630, 330), "- Comm: RS485 Port", fill=(203, 213, 225))
    draw.text((630, 348), "- Safety Relay: K1", fill=(74, 222, 128))
    
    # Dây cáp kết nối ECU -> Base
    draw.line([(240, 345), (620, 345)], fill=(99, 102, 241), width=4)
    draw.text((360, 352), "[Cap dieu khien Motor & Sensor TH1]", fill=(148, 163, 184))
    
    img.save(out_path)
    print(f"Created diagram image at: {out_path}")
    return out_path

def generate_showcase_pdf(pdf_path="PlanAProject/sample_documents/DENSO_Robot_MultiModal_Demo.pdf"):
    diagram_path = create_robot_diagram("robot_arm_diagram.png")
    
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842) # A4
    
    # 1. Header Banner
    page.draw_rect(fitz.Rect(0, 0, 595, 60), color=None, fill=(0.04, 0.06, 0.1)) # Dark navy
    page.insert_text((40, 38), "DENSO FACTORY AUTOMATION — ROBOTICS DIVISION 2026", fontsize=15, color=(1, 1, 1))
    
    # 2. Section 1: TEXT & SOP
    y = 80
    page.insert_text((40, y), "1. HUONG DAN VAN HANH & TIEU CHUAN AN TOAN (TEXT SOP)", fontsize=13, color=(0.85, 0.1, 0.1))
    
    y += 22
    sop_text = (
        "Tai lieu nay quy dinh tieu chuan ky thuat cho he thong Robot cong nghiep DENSO RC8 tai day chuyen san xuat.\n"
        "Toan bo he thong van hanh voi nguon cap 24.0V DC va duoc giam sat lien tuc boi cam bien nhiet do TH1 tai truc Axis 3.\n"
        "Khi phat hien bat thuong ve dien ap hoac nhiet do vuot nguong 85°C, he thong phai lap tuc kich hoat dung khan cap."
    )
    page.insert_textbox(fitz.Rect(40, y, 555, y + 55), sop_text, fontsize=9.5, color=(0.1, 0.1, 0.1), lineheight=1.3)
    
    # 3. LIST: Safety Checklist
    y += 62
    page.insert_text((40, y), "DANH MUC KIEM TRA AN TOAN TRUOC KHI KHOI DONG (CHECKLIST):", fontsize=10.5, color=(0.55, 0.14, 0.67))
    
    y += 18
    checklist = (
        "- Buoc 1: Kiem tra dien ap cap dau vao tai Pin 1-2 Jack J3 dat dung 24.0V DC (±5%).\n"
        "- Buoc 2: Kiem tra tro khang duong truyen RS485 giua ECU va Teach Pendant dat 120 Ohm.\n"
        "- Buoc 3: Xac nhan cam bien nhiet do truc Axis 3 duoi 50°C truoc khi cho phep khoi dong.\n"
        "- Buoc 4: Kiem tra nut ngat khan cap Emergency Stop (S1) va ro-le bao ve K1 san sang."
    )
    page.insert_textbox(fitz.Rect(40, y, 555, y + 70), checklist, fontsize=9, color=(0.2, 0.2, 0.2), lineheight=1.3)
    
    # 4. Section 2: PICTURE (HÌNH ẢNH / SƠ ĐỒ KỸ THUẬT)
    y += 75
    page.insert_text((40, y), "2. SO DO KHONG GIAN VA CO CAU CANH TAY ROBOT (PICTURE)", fontsize=13, color=(0.0, 0.67, 0.76))
    
    y += 16
    img_rect = fitz.Rect(40, y, 555, y + 210)
    page.insert_image(img_rect, filename=diagram_path)
    # Khung viền ảnh
    page.draw_rect(img_rect, color=(0.0, 0.67, 0.76), width=1.5)
    
    # Caption cho ảnh
    y += 216
    page.insert_text((40, y), "Hinh 1.1: So do cau truc dong hoc 6 truc va bo dieu khien ECU Robot DENSO RC8", fontsize=8.5, color=(0.4, 0.4, 0.4))
    
    # 5. Section 3: TABLE (BẢNG BIỂU THÔNG SỐ)
    y += 20
    page.insert_text((40, y), "3. BANG THONG SO DINH MUC LINH KIEN THIET BI (TABLE SPECIFICATIONS)", fontsize=13, color=(0.26, 0.63, 0.28))
    
    y += 15
    table_top = y
    table_left = 40
    table_right = 555
    col_x = [40, 75, 230, 335, 465, 555]
    row_height = 22
    
    # Header row
    page.draw_rect(fitz.Rect(table_left, y, table_right, y + row_height), fill=(0.12, 0.18, 0.24))
    headers = ["STT", "Ten Linh Kien (Component)", "Dien Ap / Muc", "Sai So Cho Phep", "Trang Thai"]
    for i, h in enumerate(headers):
        page.insert_text((col_x[i] + 4, y + 15), h, fontsize=8.5, color=(1, 1, 1))
        
    table_data = [
        ["1", "Bo Dieu Khien ECU RC8", "24.0V DC", "+/- 5% (22.8 - 25.2V)", "HOAT DONG"],
        ["2", "Cam Bien Nhiet TH1 Axis 3", "Max 85.0 C", "+/- 2.0 C", "BINH THUONG"],
        ["3", "Dong Co Servo Manipulator", "3000 RPM", "Max 3600 RPM", "DAT CHUAN"],
        ["4", "Cong Truyen Thong RS485", "115200 bps", "9600 - 115200 bps", "KET NOI"],
        ["5", "Ro-le Ngat Khan Cap K1", "24V DC / 10A", "Tac dong < 20ms", "SAN SANG"]
    ]
    
    for row_idx, row in enumerate(table_data):
        y += row_height
        bg = (0.96, 0.97, 0.98) if row_idx % 2 == 0 else (1.0, 1.0, 1.0)
        page.draw_rect(fitz.Rect(table_left, y, table_right, y + row_height), fill=bg)
        for i, val in enumerate(row):
            page.insert_text((col_x[i] + 4, y + 15), val, fontsize=8.5, color=(0.1, 0.1, 0.1))
            
    # Vẽ các đường kẻ lưới của bảng
    table_bottom = y + row_height
    # Viền ngoài
    page.draw_rect(fitz.Rect(table_left, table_top, table_right, table_bottom), color=(0.2, 0.3, 0.4), width=1.5)
    # Đường kẻ dọc
    for cx in col_x[1:-1]:
        page.draw_line(fitz.Point(cx, table_top), fitz.Point(cx, table_bottom), color=(0.7, 0.75, 0.8), width=1)
    # Đường kẻ ngang
    for ry in range(table_top + row_height, table_bottom, row_height):
        page.draw_line(fitz.Point(table_left, ry), fitz.Point(table_right, ry), color=(0.7, 0.75, 0.8), width=1)
        
    doc.save(pdf_path)
    doc.close()
    print(f"✅ Generated showcase PDF successfully at: {pdf_path}")
    
    # Copy to temp_uploads as well
    os.makedirs("temp_uploads", exist_ok=True)
    temp_copy = os.path.join("temp_uploads", os.path.basename(pdf_path))
    import shutil
    shutil.copy2(pdf_path, temp_copy)
    print(f"✅ Copied to temp_uploads at: {temp_copy}")

if __name__ == "__main__":
    generate_showcase_pdf()
