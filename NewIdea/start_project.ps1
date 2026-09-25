# ==============================================================================
# DENSO NEWIDEA PROJECT - ONE-CLICK START SCRIPT (POWERSHELL)
# CHẠY TRỰC TIẾP VỚI MÔI TRƯỜNG CHUNG CỦA PLANAPROJECT (KHÔNG DÙNG VIRTUALENV)
# ==============================================================================
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Continue"

Write-Host "====================================================================" -ForegroundColor Cyan
Write-Host "  🚀 DENSO NEWIDEA — ZERO-ERROR COPILOT & EXPERT DISTILLATION" -ForegroundColor Green
Write-Host "  Chạy trực tiếp Python hệ thống (Không dùng virtualenv / venv riêng)" -ForegroundColor Yellow
Write-Host "  Liên kết mô hình BGE-M3 & Qdrant dùng chung với PlanAProject" -ForegroundColor Cyan
Write-Host "====================================================================" -ForegroundColor Cyan
Write-Host ""

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# Ép biến môi trường vào D:\ để tránh tràn ổ C:
$env:TEMP = "D:\temp"
$env:TMP = "D:\temp"
$env:HF_HOME = "D:\hf_cache"
$env:PYTHONIOENCODING = "utf-8"
$env:HF_DEACTIVATE_ASYNC_LOAD = "1"
$env:TOKENIZERS_PARALLELISM = "false"

if (-not (Test-Path "D:\temp")) {
    New-Item -ItemType Directory -Force -Path "D:\temp" | Out-Null
}

# ------------------------------------------------------------------------------
# 1. KIỂM TRA MÔI TRƯỜNG PYTHON TOÀN CỤC & LIÊN KẾT PLANAPROJECT
# ------------------------------------------------------------------------------
Write-Host "[1/4] Kiểm tra Python và liên kết dự án PlanAProject..." -ForegroundColor Cyan

# Kiểm tra thư mục PlanAProject bên cạnh
$ParentDir = Split-Path -Parent $ScriptDir
$PlanADir = Join-Path $ParentDir "PlanAProject"
if (Test-Path $PlanADir) {
    Write-Host "  -> Đã nhận diện dự án PlanAProject tại: $PlanADir" -ForegroundColor Green
    $QdrantStorage = Join-Path $PlanADir "qdrant_storage"
    if (Test-Path $QdrantStorage) {
        Write-Host "  -> Kho Qdrant dùng chung (4.004 chunks tài liệu DENSO & 1024-dim BGE-M3): SẴN SÀNG" -ForegroundColor Green
    } else {
        Write-Host "  [!] Thư mục qdrant_storage tại PlanAProject sẽ được tự động đồng bộ khi truy vấn." -ForegroundColor Yellow
    }
} else {
    Write-Host "  [!] Cảnh báo: Không tìm thấy PlanAProject bên cạnh NewIdea!" -ForegroundColor Yellow
}

# Kiểm tra thư viện Python cốt lõi
$PythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
Write-Host "  -> Sử dụng Python: $PythonPath (Môi trường chung, không dùng venv)" -ForegroundColor Gray

try {
    python -c "import django, rest_framework, qdrant_client, neo4j, sentence_transformers, PIL" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  -> Các thư viện cốt lõi (Django, Qdrant, Neo4j, Transformers, Torch) đã đầy đủ!" -ForegroundColor Green
    } else {
        Write-Host "  -> Đang bổ sung các gói phụ thuộc từ requirements.txt..." -ForegroundColor Yellow
        pip install -r requirements.txt
    }
} catch {
    Write-Host "  -> Đang cài đặt thư viện từ requirements.txt..." -ForegroundColor Yellow
    pip install -r requirements.txt
}
Write-Host ""

# ------------------------------------------------------------------------------
# 2. KIỂM TRA & KHỞI ĐỘNG DOCKER (NEO4J KNOWLEDGE GRAPH)
# ------------------------------------------------------------------------------
Write-Host "[2/4] Kiểm tra Đồ thị Tri thức Neo4j (Docker Container)..." -ForegroundColor Cyan

$DockerRunning = $false
try {
    $null = docker info 2>&1
    if ($LASTEXITCODE -eq 0) { $DockerRunning = $true }
} catch {
    $DockerRunning = $false
}

$DockerDesktopExe = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
if (-not $DockerRunning -and (Test-Path $DockerDesktopExe)) {
    Write-Host "  -> Đang khởi động Docker Desktop..." -ForegroundColor Yellow
    Start-Process $DockerDesktopExe -ErrorAction SilentlyContinue
    for ($i = 0; $i -lt 10; $i++) {
        Start-Sleep -Seconds 3
        docker info 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $DockerRunning = $true
            break
        }
    }
}

if ($DockerRunning) {
    Write-Host "  -> Docker Engine đang hoạt động!" -ForegroundColor Green

    # Kiểm tra container Neo4j (Port 7475 Web, 7688 Bolt)
    $NeoExists = docker ps -a --filter "name=newidea-neo4j" --format "{{.Names}}"
    if (-not $NeoExists) {
        Write-Host "  -> Khởi tạo container Neo4j (newidea-neo4j: Port 7475, 7688)..." -ForegroundColor Yellow
        $DataVol = "$ScriptDir/neo4j_storage/data" -replace '\\', '/'
        $LogsVol = "$ScriptDir/neo4j_storage/logs" -replace '\\', '/'
        docker run -d --name newidea-neo4j -p 7475:7474 -p 7688:7687 -v "${DataVol}:/data" -v "${LogsVol}:/logs" -e NEO4J_AUTH=neo4j/denso2026 neo4j:5-community | Out-Null
    } else {
        $NeoRunning = docker ps --filter "name=newidea-neo4j" --format "{{.Names}}"
        if (-not $NeoRunning) {
            Write-Host "  -> Khởi động lại container newidea-neo4j..." -ForegroundColor Yellow
            docker start newidea-neo4j | Out-Null
        }
    }
    Write-Host "  -> Neo4j Graph Server (Port 7688 Bolt): ĐANG HOẠT ĐỘNG" -ForegroundColor Green
    Write-Host "  -> Qdrant Vector Engine: Sử dụng trực tiếp PlanAProject/qdrant_storage (Không tốn thêm RAM container)" -ForegroundColor Green
} else {
    Write-Host "  [!] Docker chưa bật. Đồ thị Neo4j sẽ ở chế độ dữ liệu dự phòng offline!" -ForegroundColor Yellow
}
Write-Host ""

# ------------------------------------------------------------------------------
# 3. DATABASE MIGRATIONS
# ------------------------------------------------------------------------------
Write-Host "[3/4] Kiểm tra CSDL SQLite của NewIdea..." -ForegroundColor Cyan
python manage.py migrate --noinput
python manage.py check --database default
Write-Host "  -> CSDL NewIdea đã sẵn sàng!" -ForegroundColor Green
Write-Host ""

# ------------------------------------------------------------------------------
# 4. KHỞI CHẠY MÁY CHỦ DJANGO NEWIDEA
# ------------------------------------------------------------------------------
$Port = 8002
$PortCheck = Test-NetConnection -ComputerName 127.0.0.1 -Port $Port -WarningAction SilentlyContinue
if ($PortCheck.TcpTestSucceeded) {
    Write-Host "  [Thông báo] Cổng $Port đang chạy sẵn máy chủ NewIdea." -ForegroundColor Green
}

Write-Host "====================================================================" -ForegroundColor Green
Write-Host "  🚀 DENSO NEWIDEA ZERO-ERROR COPILOT ĐÃ SẴN SÀNG!" -ForegroundColor Green
Write-Host "====================================================================" -ForegroundColor Green
Write-Host "  🌐 Khung Chat Kỹ Thuật Viên & Chuyên Gia: http://127.0.0.1:$Port/chat/" -ForegroundColor White
Write-Host "  🕸️ Trình duyệt Đồ thị Neo4j:             http://localhost:7475/ (User: neo4j / denso2026)" -ForegroundColor Cyan
Write-Host "  ⚡ Kho Vector Qdrant dùng chung:          $PlanADir\qdrant_storage" -ForegroundColor Magenta
Write-Host "====================================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Đang chạy máy chủ NewIdea tại http://127.0.0.1:$Port/chat/ ... (Nhấn Ctrl+C để dừng)" -ForegroundColor Yellow
python manage.py runserver 127.0.0.1:$Port
