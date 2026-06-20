"""
Document reading tool for local project documents.
"""
from langchain.tools import tool

from app.config import PROJECT_ROOT
from app.utils.document_reader import read_document_path, supported_document_types


@tool
def read_document(path: str) -> str:
    """
    读取项目目录内的文档内容，适合分析 Markdown、文本、代码、JSON、CSV、PDF、DOCX。

    参数 path: 相对于项目根目录的文档路径，例如 README_PROJECT.md
    返回: 文档文本内容；超长文档会自动截断
    """
    return read_document_path(path, max_chars=30000, safe_root=PROJECT_ROOT)


@tool
def list_supported_document_types(_: str = "") -> str:
    """
    查看当前文档读取工具支持的文件类型。
    """
    return "支持的文档类型: " + supported_document_types()


document_tools = [read_document, list_supported_document_types]
