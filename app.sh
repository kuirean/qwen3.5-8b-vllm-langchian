#!/bin/bash
# ============================================
# Qwen3.5-4B 全栈应用一键启动
# 1. 检查 vLLM 是否运行
# 2. 启动 Gradio Web UI
# ============================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 激活 conda 环境（先退出所有虚拟环境，确保使用正确的 Python）
conda deactivate 2>/dev/null || true
source ~/anaconda3/etc/profile.d/conda.sh
conda activate llm
# 强制使用 conda llm 环境中的 python3
PYTHON_BIN="$CONDA_PREFIX/bin/python3"
echo "   Python: $PYTHON_BIN"

# 检查 vLLM 是否在运行
echo "========================================"
echo "  Qwen3.5-4B 全栈应用启动"
echo "========================================"
echo ""

if curl -sf http://localhost:8000/health >/dev/null 2>&1; then
    echo "✅ vLLM 服务已运行 (http://localhost:8000)"
else
    echo "⚠️  vLLM 服务未启动！请先在另一个终端运行:"
    echo "   ./start.sh"
    echo ""
    echo "   等待 vLLM 就绪后，再运行本脚本。"
    echo ""
    read -p "   按 Enter 继续尝试启动前端（可能无法正常对话）..."
fi

echo ""
echo "🚀 启动 Web UI (http://localhost:7860)..."
echo ""

# 启动 Gradio 应用（强制使用 llm 环境中的 Python）
"$PYTHON_BIN" -m app.main
