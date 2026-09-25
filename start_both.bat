@echo off
chcp 65001 >nul
title DENSO FACTORY 2026 — START ALL (PlanAProject + NewIdea)
cd /d "%~dp0"

set TEMP=D:\temp
set TMP=D:\temp
set HF_HOME=D:\hf_cache
set PYTHONIOENCODING=utf-8
set HF_DEACTIVATE_ASYNC_LOAD=1
set TOKENIZERS_PARALLELISM=false

echo ====================================================================
echo   🚀 DENSO FACTORY INTELLIGENCE 2026 — KHỞI CHẠY ĐỒNG THỜI
echo   1. PlanAProject: Trích xuất Tài liệu Thông minh (Port 8000)
echo   2. NewIdea:      Zero-Error Copilot & Ký duyệt Chuyên gia (Port 8002)
echo   Dùng chung:      Môi trường Python toàn cục & Kho Vector Qdrant
echo ====================================================================
echo.

echo [1/2] Đang mở PlanAProject tại http://127.0.0.1:8000 ...
start "DENSO PlanAProject (Port 8000)" cmd /k "cd /d %~dp0PlanAProject && call start_project.bat"

timeout /t 3 >nul

echo [2/2] Đang mở NewIdea tại http://127.0.0.1:8002/chat/ ...
start "DENSO NewIdea (Port 8002)" cmd /k "cd /d %~dp0NewIdea && call start_project.bat"

echo.
echo ====================================================================
echo   ✅ Cả 2 hệ thống đã được khởi chạy trong các cửa sổ riêng biệt!
echo   - Plan A: http://127.0.0.1:8000/
echo   - NewIdea: http://127.0.0.1:8002/chat/
echo ====================================================================
