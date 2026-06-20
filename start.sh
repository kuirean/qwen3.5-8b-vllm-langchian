#!/bin/bash
# ============================================
# Qwen3.5-4B vLLM 本地启动脚本 (WSL2/Linux)
# ============================================

# 遇到任何错误立即退出
set -e

# 切换到脚本所在目录
cd "$(dirname "$0")"

# ---------- Activate WSL2 vLLM virtualenv ----------
VLLM_VENV="${VLLM_VENV:-/home/mech/venvs/vllm}"
if [ ! -f "$VLLM_VENV/bin/activate" ]; then
    echo "[ERROR] vLLM virtualenv not found: $VLLM_VENV"
    echo "        Create the WSL2 vLLM environment first."
    exit 1
fi
source "$VLLM_VENV/bin/activate"

# vLLM 0.23.0 needs these CUDA 13 runtime libs in this environment.
CUDA_PIP_HOME="$VLLM_VENV/lib/python3.12/site-packages/nvidia/cu13"
export CUDA_HOME="$CUDA_PIP_HOME"
export PATH="$CUDA_PIP_HOME/bin:${PATH:-}"
export LD_LIBRARY_PATH="$CUDA_PIP_HOME/lib:${LD_LIBRARY_PATH:-}"

# FlashInfer sampler JIT needs extra CUDA headers and currently fails on this WSL setup.
# Keep vLLM/FlashAttention enabled, but use the stable PyTorch/vLLM sampler path.
export VLLM_USE_FLASHINFER_SAMPLER=0

# ---------- Load .env ----------
if [ -f .env ]; then set -a; source .env; set +a; fi

# Model path and OpenAI-compatible model name.
MODEL_PATH="${MODEL_PATH:-/home/mech/models/Qwen3___5-4B}"
PORT="${PORT:-8000}"
VLLM_MODEL="${VLLM_MODEL:-Qwen3.5-4B}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-4096}"
GPU_MEMORY_UTILIZATION="${GPU_MEMORY_UTILIZATION:-0.90}"
DTYPE="${DTYPE:-bfloat16}"
SERVED_MODEL_NAME="$VLLM_MODEL"
unset VLLM_BASE_URL
unset VLLM_MODEL

echo "========================================"
echo "  Qwen3.5-4B vLLM Server (WSL2)"
echo "  Model path: $MODEL_PATH"
echo "  Served model: $SERVED_MODEL_NAME"
echo "  Port: $PORT"
echo "  Max model len: $MAX_MODEL_LEN"
echo "  GPU memory utilization: $GPU_MEMORY_UTILIZATION"
echo "  Max num seqs: ${MAX_NUM_SEQS:-4}"
echo "========================================"

# ---------- Start vLLM ----------
vllm serve "$MODEL_PATH" \
    --host 0.0.0.0 \
    --port "$PORT" \
    --served-model-name "$SERVED_MODEL_NAME" \
    --max-model-len "$MAX_MODEL_LEN" \
    --gpu-memory-utilization "$GPU_MEMORY_UTILIZATION" \
    --dtype "$DTYPE" \
    --trust-remote-code \
    --enable-prefix-caching \
    --max-num-seqs "${MAX_NUM_SEQS:-4}"
