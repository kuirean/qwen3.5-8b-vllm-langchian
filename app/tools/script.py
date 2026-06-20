"""
Python 脚本执行工具 —— 在沙箱环境中运行用户脚本
"""
import subprocess
import tempfile
import os
from langchain.tools import tool
from app.config import SCRIPT_TIMEOUT, PYTHON_BIN, PROJECT_ROOT


@tool
def run_script(code: str) -> str:
    """
    在隔离的临时环境中执行一段 Python 代码并返回输出。
    适用场景：数据处理、文件操作、计算、自动化任务。

    参数 code: 要执行的 Python 代码
    返回: 代码的标准输出
    """
    try:
        # 写入临时文件执行
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp_path = f.name

        result = subprocess.run(
            [PYTHON_BIN, tmp_path],
            capture_output=True, text=True,
            timeout=SCRIPT_TIMEOUT,
            cwd=PROJECT_ROOT,
        )
        os.unlink(tmp_path)  # 清理临时文件

        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        output = output.strip()
        if not output:
            return f"📜 脚本执行完毕，退出码: {result.returncode}"
        if len(output) > 8000:
            output = output[:8000] + "\n... (输出已截断)"
        return f"📜 脚本输出:\n```python\n{output}\n```"
    except subprocess.TimeoutExpired:
        return f"⏱️ 脚本超时 ({SCRIPT_TIMEOUT}秒)"
    except Exception as e:
        return f"脚本执行失败: {e}"


script_tool = run_script
