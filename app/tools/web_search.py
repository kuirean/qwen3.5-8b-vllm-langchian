"""
联网搜索工具 —— 基于 DuckDuckGo（免费，无需 API Key）
"""
from langchain.tools import tool
from ddgs import DDGS
from app.config import MAX_SEARCH_RESULTS


@tool
def web_search(query: str) -> str:
    """
    在互联网上搜索最新信息。当需要实时数据、新闻、或模型训练截止后的信息时使用。
    参数 query: 搜索关键词（中文或英文）
    返回: 搜索结果摘要，包含标题、URL 和内容片段
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=MAX_SEARCH_RESULTS))
        if not results:
            return f"未找到关于 '{query}' 的搜索结果。请尝试更简洁的关键词。"

        lines = [f"🔍 搜索 '{query}' 的结果 ({len(results)} 条):\n"]
        for i, r in enumerate(results, 1):
            body = r.get("body", "")[:300]
            lines.append(f"{i}. {r.get('title', '无标题')}")
            lines.append(f"   URL: {r.get('href', 'N/A')}")
            lines.append(f"   摘要: {body}...\n")
        return "\n".join(lines)
    except Exception as e:
        return f"搜索失败: {e}"


web_search_tool = web_search
