@echo off
REM DRG Simulator Web API 启动脚本 (Windows)

cd /d "%~dp0"

echo ==========================================
echo DRG 诊断选择实时分组模拟器 - Web API
echo ==========================================
echo 启动服务...
echo API 文档: http://localhost:8000/docs
echo 健康检查: http://localhost:8000/health
echo ==========================================

set PYTHONPATH=%cd%\src;%PYTHONPATH%

uvicorn src.web:app --host 0.0.0.0 --port 8000 --reload
