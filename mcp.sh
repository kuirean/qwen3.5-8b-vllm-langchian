#!/bin/bash
# ============================================
# MCP SSE Server 启动脚本
# 为 vLLM 提供文件系统和命令执行工具
# ============================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 激活 conda 环境
source ~/anaconda3/etc/profile.d/conda.sh
conda activate llm

# 安全目录（工具只能操作此目录下的文件）
export MCP_SAFE_ROOT="$PWD"
# 是否允许命令执行（1=允许, 0=禁止）
export MCP_ALLOW_COMMAND=1

echo "========================================"
echo "  MCP Tool Server 启动"
echo "========================================"
echo "  地址: http://0.0.0.0:8001/sse"
echo "  安全目录: $MCP_SAFE_ROOT"
echo "  命令执行: $([ "$MCP_ALLOW_COMMAND" = "1" ] && echo '启用' || echo '禁用')"
echo ""
echo "  可用工具:"
echo "    - list_directory  列出目录"
echo "    - read_file       读取文件"
echo "    - write_file      写入文件"
echo "    - search_files    搜索文件"
echo "    - run_command     执行命令"
echo "========================================"
echo ""

python3 "$SCRIPT_DIR/mcp_server.py"