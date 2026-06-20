# 全局配置
import os
import sys

# 项目根目录（自动检测）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# vLLM 服务地址
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "Qwen3.5-4B")
VLLM_MAX_TOKENS = int(os.getenv("VLLM_MAX_TOKENS", "1024"))
VLLM_TRANSLATE_MAX_TOKENS = int(os.getenv("VLLM_TRANSLATE_MAX_TOKENS", "1024"))
VLLM_ENABLE_THINKING = os.getenv("VLLM_ENABLE_THINKING", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}

# Gradio 前端端口
GRADIO_PORT = int(os.getenv("GRADIO_PORT", "7860"))

# 工具配置
MAX_SEARCH_RESULTS = 5          # 联网搜索最大结果数
COMMAND_TIMEOUT = 30            # 终端命令超时秒数
SCRIPT_TIMEOUT = 60             # 脚本执行超时秒数

# Python 解释器路径
PYTHON_BIN = os.getenv("PYTHON_BIN", sys.executable)

# Skill 目录
SKILL_DIR = os.path.join(os.path.dirname(__file__), "skills", "builtin")
