#!/usr/bin/env bash
set -euo pipefail

VLLM_VENV="${VLLM_VENV:-/home/mech/venvs/vllm}"
if [ ! -f "$VLLM_VENV/bin/activate" ]; then
    echo "[ERROR] vLLM virtualenv not found: $VLLM_VENV"
    exit 1
fi

echo "========================================"
echo "  Checking NVIDIA driver from WSL"
echo "========================================"
nvidia-smi

CUDA_VERSION="$(nvidia-smi | sed -n 's/.*CUDA \(UMD \)\?Version: \([0-9][0-9]*\.[0-9][0-9]*\).*/\2/p' | head -n 1)"
if [ -z "$CUDA_VERSION" ]; then
    echo "[ERROR] Could not detect CUDA Version from nvidia-smi."
    exit 1
fi

python3 - "$CUDA_VERSION" <<'PY'
import sys
version = tuple(int(part) for part in sys.argv[1].split(".")[:2])
if version < (12, 9):
    raise SystemExit(
        "[ERROR] Windows NVIDIA driver exposes CUDA %s. "
        "Upgrade the Windows NVIDIA driver first so nvidia-smi shows CUDA 12.9 or newer."
        % sys.argv[1]
    )
print("Driver CUDA version OK:", sys.argv[1])
PY

source "$VLLM_VENV/bin/activate"
python -m pip install --upgrade pip

echo "========================================"
echo "  Installing PyTorch cu129 stack"
echo "========================================"
python -m pip install --force-reinstall \
    --no-deps \
    torch==2.11.0+cu129 \
    torchvision==0.26.0+cu129 \
    torchaudio==2.11.0+cu129 \
    --index-url https://mirrors.nju.edu.cn/pytorch/whl/cu129

echo "========================================"
echo "  Verifying"
echo "========================================"
python - <<'PY'
import torch
import vllm

print("torch", torch.__version__)
print("torch cuda", torch.version.cuda)
print("cuda available", torch.cuda.is_available())
if torch.cuda.is_available():
    print("gpu", torch.cuda.get_device_name(0))
    print("capability", torch.cuda.get_device_capability(0))
print("vllm", vllm.__version__)

if torch.version.cuda != "12.9":
    raise SystemExit("[ERROR] Expected torch CUDA 12.9")
if not torch.cuda.is_available():
    raise SystemExit("[ERROR] torch.cuda is not available")
PY

echo "Upgrade complete."
