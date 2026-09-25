Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "   DENSO ZERO-ERROR FACTORY COPILOT (NEWIDEA APPLICATION)       " -ForegroundColor Yellow
Write-Host "   5-Layer Mission-Critical Engine & Expert Neo4j Distillation  " -ForegroundColor Green
Write-Host "=================================================================" -ForegroundColor Cyan

$PORT = 8002
Write-Host "[INFO] Starting NewIdea Server on http://127.0.0.1:$PORT/chat/ ..." -ForegroundColor Cyan
python manage.py runserver 127.0.0.1:$PORT
