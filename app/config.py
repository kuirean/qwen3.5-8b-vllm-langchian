# 全局配置
import os

# vLLM 服务地址
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1")
VLLM_MODEL = os.getenv("VLLM_MODEL", "/mnt/16T/DATA/AI/Qwen3_chat/Qwen3___5-4B")

# Gradio 前端端口
GRADIO_PORT = int(os.getenv("GRADIO_PORT", "7860"))

# 工具配置
MAX_SEARCH_RESULTS = 5          # 联网搜索最大结果数
COMMAND_TIMEOUT = 30            # 终端命令超时秒数
SCRIPT_TIMEOUT = 60             # 脚本执行超时秒数

# Skill 目录
SKILL_DIR = os.path.join(os.path.dirname(__file__), "skills", "builtin")
