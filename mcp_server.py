#!/usr/bin/env python3
"""
MCP SSE Server —— 为 vLLM 提供文件系统和命令执行工具
启动后 vLLM 通过 --tool-server localhost:8001 连接
"""

import os
import subprocess
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from app.utils.document_reader import read_document_path, supported_document_types

# 创建 FastMCP 服务器实例
mcp = FastMCP(
    name="vllm-tools",
    instructions="提供文件系统操作和命令执行工具",
    host="0.0.0.0",
    port=8001,
)

# 工具的安全白名单目录（不允许操作此目录之外的文件）
SAFE_ROOT = os.environ.get("MCP_SAFE_ROOT", os.path.dirname(os.path.abspath(__file__)))
# 是否允许执行命令（0=禁用, 1=启用）
ALLOW_COMMAND = os.environ.get("MCP_ALLOW_COMMAND", "1") == "1"


# ============================================================
# 文件系统工具
# ============================================================

@mcp.tool()
def list_directory(path: str = ".") -> str:
    """
    列出指定目录中的所有文件和文件夹。

    Args:
        path: 要列出的目录路径，默认为当前目录
    """
    full_path = os.path.normpath(os.path.join(SAFE_ROOT, path))
    if not full_path.startswith(os.path.normpath(SAFE_ROOT)):
        return f"错误：无权访问 {path}"

    try:
        items = os.listdir(full_path)
        result = []
        for item in sorted(items):
            item_path = os.path.join(full_path, item)
            tag = "[目录]" if os.path.isdir(item_path) else "[文件]"
            size = ""
            if os.path.isfile(item_path):
                size = f" ({os.path.getsize(item_path):,} bytes)"
            result.append(f"  {tag} {item}{size}")
        header = f"目录: {full_path}  (共 {len(result)} 项)"
        return header + "\n" + "\n".join(result) if result else header + "\n  (空目录)"
    except Exception as e:
        return f"错误：{e}"


@mcp.tool()
def read_file(path: str) -> str:
    """
    读取指定文件的内容。

    Args:
        path: 相对于安全根目录的文件路径
    """
    full_path = os.path.normpath(os.path.join(SAFE_ROOT, path))
    if not full_path.startswith(os.path.normpath(SAFE_ROOT)):
        return f"错误：无权访问 {path}"

    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        # 限制返回大小，防止 token 溢出
        max_chars = 50000
        if len(content) > max_chars:
            content = content[:max_chars] + f"\n\n... (文件过大，已截断，共 {len(content)} 字符)"
        return content
    except Exception as e:
        return f"错误：{e}"


@mcp.tool()
def read_document(path: str, max_chars: int = 50000) -> str:
    """
    读取常见文档内容，支持 txt/md/json/csv/代码/PDF/DOCX 等格式。

    Args:
        path: 相对于安全根目录的文档路径
        max_chars: 最大返回字符数，默认 50000
    """
    return read_document_path(path, max_chars=max_chars, safe_root=SAFE_ROOT)


@mcp.tool()
def list_supported_document_types() -> str:
    """
    查看 read_document 支持的文档类型。
    """
    return "支持的文档类型: " + supported_document_types()


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """
    将内容写入指定文件。如果文件已存在则覆盖。

    Args:
        path: 相对于安全根目录的文件路径
        content: 要写入的内容
    """
    full_path = os.path.normpath(os.path.join(SAFE_ROOT, path))
    if not full_path.startswith(os.path.normpath(SAFE_ROOT)):
        return f"错误：无权访问 {path}"

    try:
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"已写入 {full_path} ({len(content)} 字符)"
    except Exception as e:
        return f"错误：{e}"


@mcp.tool()
def search_files(pattern: str, path: str = ".") -> str:
    """
    在指定目录中搜索匹配的文件名（支持通配符，如 *.py）。

    Args:
        pattern: 文件名匹配模式，如 "*.sh" 或 "start*"
        path: 搜索的起始目录
    """
    import fnmatch
    full_path = os.path.normpath(os.path.join(SAFE_ROOT, path))
    if not full_path.startswith(os.path.normpath(SAFE_ROOT)):
        return f"错误：无权访问 {path}"

    try:
        matches = []
        for root, dirs, files in os.walk(full_path):
            for name in files + dirs:
                if fnmatch.fnmatch(name, pattern):
                    rel = os.path.relpath(os.path.join(root, name), full_path)
                    matches.append(rel)
        if not matches:
            return f"未找到匹配 '{pattern}' 的文件"
        return f"找到 {len(matches)} 个匹配 '{pattern}' 的文件:\n" + "\n".join(f"  {m}" for m in sorted(matches)[:100])
    except Exception as e:
        return f"错误：{e}"


# ============================================================
# 命令执行工具（谨慎启用）
# ============================================================

@mcp.tool()
def run_command(command: str) -> str:
    """
    在终端中执行一条 shell 命令并返回输出。
    超时 30 秒，输出限制 10000 字符。

    Args:
        command: 要执行的 shell 命令
    """
    if not ALLOW_COMMAND:
        return "错误：命令执行功能已禁用（设置 MCP_ALLOW_COMMAND=0 可关闭）"

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=SAFE_ROOT,
        )
        output = result.stdout
        if result.stderr:
            output += "\n[stderr]\n" + result.stderr
        if len(output) > 10000:
            output = output[:10000] + "\n... (输出已截断)"
        return output or "(命令执行完毕，无输出)"
    except subprocess.TimeoutExpired:
        return "错误：命令执行超时（30秒）"
    except Exception as e:
        return f"错误：{e}"


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":
    print(f"MCP Server 启动:")
    print(f"  地址: http://0.0.0.0:8001/sse")
    print(f"  安全目录: {SAFE_ROOT}")
    print(f"  命令执行: {'启用' if ALLOW_COMMAND else '禁用'}")
    mcp.run(transport="sse")
