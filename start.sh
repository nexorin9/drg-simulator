#!/bin/bash
# DRG Simulator Web API 启动脚本

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 设置 Python 模块路径
export PYTHONPATH="$SCRIPT_DIR/src:$PYTHONPATH"

# 默认配置
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-1}"

echo "=========================================="
echo "DRG 诊断选择实时分组模拟器 - Web API"
echo "=========================================="
echo "启动服务..."
echo "API 文档: http://$HOST:$PORT/docs"
echo "健康检查: http://$HOST:$PORT/health"
echo "=========================================="

# 使用 uvicorn 启动服务
uvicorn src.web:app --host "$HOST" --port "$PORT" --workers "$WORKERS" --reload
