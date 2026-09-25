#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Khởi tạo và nạp Đồ thị Tri thức Nhà máy (Knowledge Graph) vào Neo4j cho NewIdea:
- Tự động kiểm tra & khởi động Docker Desktop nếu chưa bật
- Tự động kiểm tra & khởi động container 'newidea-neo4j' (cổng 7688)
- Nạp đầy đủ các thực thể: Experts, Skills, SOPs, Knowledge Rules, Cases, Causal Chains
"""
import os
import sys
import time
import subprocess
import django

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def ensure_docker_and_neo4j():
    """Tự động kiểm tra và khởi động Docker Desktop & container newidea-neo4j"""
    print("[1/2] Đang kiểm tra trạng thái Docker & Container Neo4j...")
    docker_ready = False
    try:
        res = subprocess.run(['docker', 'info'], capture_output=True, text=True, timeout=5)
        docker_ready = (res.returncode == 0)
    except Exception:
        docker_ready = False

    if not docker_ready:
        print("  -> Docker Desktop chưa bật. Đang tự động kích hoạt Docker Desktop...")
        docker_exe = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
        if os.path.exists(docker_exe):
            subprocess.Popen([docker_exe], shell=True)
            for i in range(15):
                time.sleep(3)
                try:
                    res = subprocess.run(['docker', 'info'], capture_output=True, text=True, timeout=5)
                    if res.returncode == 0:
                        docker_ready = True
                        print("  -> Docker Engine đã sẵn sàng hoạt động!")
                        break
                except Exception:
                    pass
                print(f"     Chờ Docker khởi động... ({i+1}/15)")

    if docker_ready:
        # Kiểm tra container newidea-neo4j
        try:
            ps_res = subprocess.run(['docker', 'ps', '-a', '--filter', 'name=newidea-neo4j', '--format', '{{.Names}}'],
                                    capture_output=True, text=True)
            if 'newidea-neo4j' not in ps_res.stdout:
                print("  -> Đang tạo mới container chuyên biệt 'newidea-neo4j' (Port 7475, 7688, Volume NewIdea/neo4j_storage)...")
                data_vol = os.path.join(BASE_DIR, 'neo4j_storage', 'data').replace('\\', '/')
                logs_vol = os.path.join(BASE_DIR, 'neo4j_storage', 'logs').replace('\\', '/')
                subprocess.run([
                    'docker', 'run', '-d', '--name', 'newidea-neo4j',
                    '-p', '7475:7474', '-p', '7688:7687',
                    '-v', f'{data_vol}:/data',
                    '-v', f'{logs_vol}:/logs',
                    '-e', 'NEO4J_AUTH=neo4j/denso2026', 'neo4j:5-community'
                ], capture_output=True)
                time.sleep(6)
            else:
                running = subprocess.run(['docker', 'ps', '--filter', 'name=newidea-neo4j', '--format', '{{.Names}}'],
                                         capture_output=True, text=True)
                if 'newidea-neo4j' not in running.stdout:
                    print("  -> Đang tự động khởi động container 'newidea-neo4j'...")
                    subprocess.run(['docker', 'start', 'newidea-neo4j'], capture_output=True)
                    time.sleep(4)
            print("  -> Container 'newidea-neo4j' (Port 7688): ĐANG CHẠY")
        except Exception as e:
            print(f"  [Chú ý Docker]: {e}")
    else:
        print("  [!] Không thể tự động bật Docker. Bạn có thể mở Docker Desktop thủ công.")

def main():
    print("=" * 65)
    print(" 🕸️ KHỞI TẠO ĐỒ THỊ TRI THỨC NHÀ MÁY NEO4J (NEWIDEA)")
    print("=" * 65)

    # Tự động bật Docker và container
    ensure_docker_and_neo4j()

    from core.services import Neo4jDeterministicGraphService
    svc = Neo4jDeterministicGraphService()
    print(f"\n[2/2] Kết nối tới Neo4j Instance: {svc.uri} | User: {svc.user}")

    # Chờ neo4j chấp nhận kết nối tối đa 10s
    connected = False
    for attempt in range(5):
        if svc.is_connected():
            connected = True
            break
        print(f"  Chờ Neo4j sẵn sàng kết nối... ({attempt+1}/5)")
        time.sleep(2)

    if not connected:
        print("❌ Không thể kết nối tới Neo4j (Port 7688)!")
        print("   Vui lòng kiểm tra lệnh: docker logs newidea-neo4j")
        sys.exit(1)

    print("✅ Đã kết nối thành công tới Neo4j Graph Database (NewIdea Container)!")
    print("⏳ Đang nạp toàn bộ thực thể & chuỗi quan hệ nhân quả đa tầng...")

    ok = svc.seed_factory_knowledge_graph()
    if ok:
        print("\n🎉 NẠP THÀNH CÔNG ĐỒ THỊ TRI THỨC VÀO NEO4J CHO NEWIDEA!")
        triplets = svc.get_recent_graph_triplets(limit=5)
        print(f"\n[Một số mắt xích mẫu vừa khởi tạo ({len(triplets)})]:")
        for idx, t in enumerate(triplets, 1):
            print(f"  {idx}. {t['machine']} ➔ {t['component']} ➔ {t['symptom']} ➔ {t['solution']} ({t['sop_code']})")
        print("\n🌐 Xem trực quan đồ thị tại trình duyệt: http://localhost:7475/ (neo4j/denso2026)")
    else:
        print("❌ Nạp đồ thị thất bại. Vui lòng kiểm tra log lỗi.")

if __name__ == '__main__':
    main()
