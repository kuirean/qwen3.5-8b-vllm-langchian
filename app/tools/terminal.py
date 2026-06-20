"""
终端命令执行工具
"""
import subprocess
from langchain.tools import tool
from app.config import COMMAND_TIMEOUT, PROJECT_ROOT

# 安全白名单：禁止的危险命令前缀
BLOCKED_PREFIXES = ["rm -rf /", "mkfs.", "dd if=", ":(){ :|:& };:", "> /dev/sda", "del /f /s C:\\", "format C:"]


@tool
def run_terminal(command: str) -> str:
    """
    在终端中执行一条命令并返回输出。
    适用场景：查看文件、系统信息、进程管理、网络诊断等。
    ⚠️ 危险命令会被自动拦截。

    参数 command: 要执行的 shell 命令
    返回: 命令的标准输出和错误输出（如有）
    """
    # 安全检查
    for prefix in BLOCKED_PREFIXES:
        if command.strip().startswith(prefix):
            return f"⚠️ 安全拦截：禁止执行危险命令 '{prefix}...'"

    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True,
            timeout=COMMAND_TIMEOUT, cwd=PROJECT_ROOT,
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        output = output.strip()
        if not output:
            return f"💻 命令执行完毕，退出码: {result.returncode}（无输出）"
        # 截断过长输出
        if len(output) > 8000:
            output = output[:8000] + "\n... (输出已截断)"
        return f"💻 命令输出:\n```\n{output}\n```"
    except subprocess.TimeoutExpired:
        return f"⏱️ 命令超时 ({COMMAND_TIMEOUT}秒)"
    except Exception as e:
        return f"执行失败: {e}"


terminal_tool = run_terminal
