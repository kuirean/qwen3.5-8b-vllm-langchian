"""
Document reading helpers shared by the Web UI, LangChain tools, and MCP tools.
"""
from __future__ import annotations

import os
from pathlib import Path


TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".json",
    ".csv",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".log",
    ".bat",
    ".sh",
    ".ps1",
    ".html",
    ".css",
    ".xml",
}

SUPPORTED_EXTENSIONS = sorted(TEXT_EXTENSIONS | {".pdf", ".docx"})


def _safe_join(root: str | os.PathLike[str], path: str | os.PathLike[str]) -> Path:
    root_path = Path(root).resolve()
    full_path = (root_path / path).resolve()
    if not str(full_path).lower().startswith(str(root_path).lower()):
        raise ValueError(f"无权访问安全目录之外的路径: {path}")
    return full_path


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n... (文档过长，已截断；原始长度 {len(text)} 字符)"


def supported_document_types() -> str:
    return ", ".join(SUPPORTED_EXTENSIONS)


def read_document_path(
    path: str | os.PathLike[str],
    *,
    max_chars: int = 20000,
    safe_root: str | os.PathLike[str] | None = None,
) -> str:
    """
    Read a local document and return text content.

    When safe_root is provided, path is resolved relative to that root and cannot
    escape it. When safe_root is None, path is treated as an already trusted path
    such as a Gradio upload temp path.
    """
    file_path = _safe_join(safe_root, path) if safe_root else Path(path).resolve()
    if not file_path.exists():
        return f"错误：文档不存在: {path}"
    if not file_path.is_file():
        return f"错误：不是文件: {path}"

    suffix = file_path.suffix.lower()
    try:
        if suffix in TEXT_EXTENSIONS or suffix == "":
            content = file_path.read_text(encoding="utf-8", errors="replace")
        elif suffix == ".pdf":
            content = _read_pdf(file_path)
        elif suffix == ".docx":
            content = _read_docx(file_path)
        else:
            return (
                f"错误：暂不支持 {suffix or '无扩展名'} 文档。"
                f"支持类型: {supported_document_types()}"
            )
    except Exception as exc:
        return f"读取文档失败: {exc}"

    header = f"[文档] {file_path.name}\n[路径] {file_path}\n[字符数] {len(content)}\n\n"
    return header + _truncate(content, max_chars)


def read_uploaded_documents(files: list | None, *, max_chars_per_file: int = 12000) -> str:
    if not files:
        return ""

    chunks: list[str] = []
    for file_obj in files:
        path = _extract_upload_path(file_obj)
        if not path:
            continue
        chunks.append(read_document_path(path, max_chars=max_chars_per_file, safe_root=None))

    return "\n\n---\n\n".join(chunks)


def _extract_upload_path(file_obj) -> str | None:
    if isinstance(file_obj, str):
        return file_obj
    if isinstance(file_obj, dict):
        return file_obj.get("path") or file_obj.get("name")
    return getattr(file_obj, "path", None) or getattr(file_obj, "name", None)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "错误：读取 PDF 需要安装 pypdf：pip install pypdf"

    reader = PdfReader(str(path))
    pages = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append(f"## Page {index}\n{text.strip()}")
    return "\n\n".join(pages).strip()


def _read_docx(path: Path) -> str:
    try:
        from docx import Document
    except ImportError:
        return "错误：读取 DOCX 需要安装 python-docx：pip install python-docx"

    document = Document(str(path))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    tables = []
    for table in document.tables:
        rows = []
        for row in table.rows:
            rows.append(" | ".join(cell.text.strip() for cell in row.cells))
        if rows:
            tables.append("\n".join(rows))
    return "\n\n".join(paragraphs + tables).strip()
