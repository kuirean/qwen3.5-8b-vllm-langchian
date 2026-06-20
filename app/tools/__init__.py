# 工具集合
from .web_search import web_search_tool
from .translator import translator_tool
from .terminal import terminal_tool
from .script import script_tool
from .datetime_tool import datetime_tool
from .document import document_tools

ALL_TOOLS = [
    web_search_tool,
    translator_tool,
    terminal_tool,
    script_tool,
    datetime_tool,
    *document_tools,
]

