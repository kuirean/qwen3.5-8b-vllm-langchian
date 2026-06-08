#!/bin/bash
# ============================================
# Qwen3.5-4B vLLM 本地启动脚本
# ============================================

# 遇到任何错误立即退出
set -e

# 切换到脚本所在目录
cd "$(dirname "$0")"

# ---------- 激活 conda 环境 ----------
# vLLM 已安装在 llm 环境中
source ~/anaconda3/etc/profile.d/conda.sh
conda activate llm

# FlashInfer JIT 编译需要 CUDA 路径（conda 中 CUDA 通过 pip 包安装）
export CUDA_HOME="$CONDA_PREFIX/lib/python3.11/site-packages/nvidia/cu13"

# FlashInfer 0.6.11 的 CCCL 头文件与 CUDA 13 不兼容，禁用 FlashInfer 采样器回退到 PyTorch 原生采样
export VLLM_USE_FLASHINFER_SAMPLER=0
# 清理之前失败的 FlashInfer JIT 缓存
rm -rf ~/.cache/flashinfer/

# ---------- 加载 .env ----------
if [ -f .env ]; then set -a; source .env; set +a; fi

# 模型在宿主机上的实际路径
MODEL_PATH="${MODEL_PATH:-$PWD/Qwen3___5-4B}"
# 服务端口
PORT="${PORT:-8000}"

echo "========================================"
echo "  Qwen3.5-4B vLLM 本地部署"
echo "========================================"

# ---------- 启动 vLLM ----------
vllm serve "$MODEL_PATH" \
    `# --host 0.0.0.0: 监听所有网络接口，允许外部访问` \
    --host 0.0.0.0 \
    `# --port: 服务监听端口` \
    --port "$PORT" \
    `# --max-model-len: 最大上下文长度（token 数），受 GPU 显存限制` \
    --max-model-len "${MAX_MODEL_LEN:-32768}" \
    `# --gpu-memory-utilization: GPU 显存利用率上限，0.80 即最多使用 80%` \
    --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION:-0.80}" \
    `# --dtype bfloat16: 推理数据类型，与模型训练格式一致，节省显存` \
    --dtype "${DTYPE:-bfloat16}" \
    `# --trust-remote-code: 信任模型仓库中的自定义代码（Qwen3.5 需要）` \
    --trust-remote-code \
    `# --enable-prefix-caching: 开启前缀缓存，多轮对话复用相同前缀的 KV Cache` \
    --enable-prefix-caching \
    `# --max-num-seqs: 最大并发请求数，越大吞吐越高但显存占用越多` \
    --max-num-seqs 256 \
    `# --enable-auto-tool-choice: 允许 API 请求中 tool_choice="auto"（LangChain 需要）` \
    --enable-auto-tool-choice \
    `# --tool-call-parser: 工具调用格式解析器，hermes 兼容 Qwen 系列模型` \
    --tool-call-parser hermes