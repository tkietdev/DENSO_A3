@echo off
chcp 65001 >nul
title DENSO NEWIDEA (Chạy trực tiếp môi trường chung với PlanAProject)
cd /d "%~dp0"

:: Thiết lập biến môi trường quan trọng (Ép cache và temp về D:\ để bảo vệ ổ C: không bị đầy)
set TEMP=D:\temp
set TMP=D:\temp
set HF_HOME=D:\hf_cache
set PYTHONIOENCODING=utf-8
set HF_DEACTIVATE_ASYNC_LOAD=1
set TOKENIZERS_PARALLELISM=false

echo ====================================================================
echo   🚀 DENSO NEWIDEA — ZERO-ERROR COPILOT & EXPERT DISTILLATION
echo   Chạy trực tiếp Python hệ thống (Không dùng virtualenv riêng)
echo   Liên kết kho dữ liệu dùng chung: PlanAProject/qdrant_storage
echo ====================================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_project.ps1"

pause
