"""
Chat Agent —— 手动 ReAct 循环 + 多策略工具解析
支持：XML格式 / 代码块 / 裸工具名 三种解析策略
"""
import re, json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from app.config import VLLM_BASE_URL, VLLM_ENABLE_THINKING, VLLM_MAX_TOKENS, VLLM_MODEL
from app.tools import ALL_TOOLS
from app.skills.manager import skill_manager

TOOL_DESC = "\n".join(f"- {t.name}: {t.description}" for t in ALL_TOOLS)
TOOL_NAMES = [t.name for t in ALL_TOOLS]

SYSTEM_PROMPT = f"""你是 Qwen 智能助手，具备工具调用能力。你运行在 Windows 系统上。

## 工具
{TOOL_DESC}

## 工具调用（最严格规则！！！）
需要工具时，你的整个回复必须是以下 XML，不能有任何其他文字（包括解释、问候语、换行）：

<tool>
<name>工具名</name>
<arg>参数</arg>
</tool>

正确示例（整个回复只有这个）：
<tool>
<name>web_search</name>
<arg>DeepSeek V4 论文</arg>
</tool>

错误示例（包含了额外文字）：
我需要先搜索一下。
<tool>
<name>web_search</name>
<arg>DeepSeek V4 论文</arg>
</tool>

## 规则
- ⚠️ 你运行在 Windows 系统！终端命令必须使用 Windows 命令（如 ipconfig 而非 ifconfig, dir 而非 ls, python 而非 python3）
- ⚠️ 遇到"今天""最近""现在""当前"等时间词，第一步必须调用 get_current_datetime（无参数）
- 翻译用 translate_text，参数格式: "文本|目标语言"
- 读取项目文档用 read_document，参数是相对项目根目录的路径；查询支持类型用 list_supported_document_types
- 系统操作用 run_terminal
- 脚本用 run_script
- 简单问答直接回复，不调用工具"""


class ChatAgent:

    def __init__(self):
        self.llm = ChatOpenAI(
            base_url=VLLM_BASE_URL, api_key="not-needed",
            model=VLLM_MODEL, temperature=0.7, max_tokens=VLLM_MAX_TOKENS,
            extra_body={
                "top_k": 20,
                "chat_template_kwargs": {"enable_thinking": VLLM_ENABLE_THINKING},
            },
        )
        self.history: list = []

    def _call(self, msgs: list, system: str) -> str:
        full = [SystemMessage(content=system)]
        for h in self.history[-12:]:
            full.append(h)
        full.extend(msgs)
        r = self.llm.invoke(full)
        return r.content if hasattr(r, "content") else str(r)

    def _parse(self, text: str):
        # 策略1: <tool> XML（允许前后有干扰文字）
        m = re.search(r"<tool>\s*<name>(.*?)</name>\s*<arg>(.*?)</arg>\s*</tool>", text, re.DOTALL)
        if m:
            return m.group(1).strip(), m.group(2).strip()

        # 策略2: ```tool 代码块
        m = re.search(r"```tool\s*\n(\S+)\s*\n(.*?)\n```", text, re.DOTALL)
        if m:
            return m.group(1).strip(), m.group(2).strip()

        # 策略3: 行首裸工具名+参数
        for name in TOOL_NAMES:
            p = rf"^{re.escape(name)}\s+(.+)$"
            for line in text.strip().split("\n"):
                m = re.match(p, line.strip())
                if m:
                    return name, m.group(1).strip()

        # 策略4: 只有工具名（无参数工具如 get_current_datetime）
        for name in TOOL_NAMES:
            if re.search(rf"\b{re.escape(name)}\b", text):
                # 查找该工具是否需要参数
                for t in ALL_TOOLS:
                    if t.name == name and t.name == "get_current_datetime":
                        return name, ""
        return None, None

    def _exec(self, name: str, arg: str) -> str:
        for t in ALL_TOOLS:
            if t.name == name:
                try:
                    try:
                        d = json.loads(arg)
                        if isinstance(d, dict):
                            return t.invoke(d)
                    except (json.JSONDecodeError, TypeError):
                        pass
                    return t.invoke(arg)
                except Exception as e:
                    return f"工具错误: {e}"
        return f"未知工具: {name}"

    def chat(self, msg: str, skills: list[str] | None = None) -> str:
        sp = skill_manager.get_system_prompt(skills or [])
        if not sp:
            sp = skill_manager.get_system_prompt(["通用助手"])
        system = SYSTEM_PROMPT + "\n\n" + sp
        msgs = [HumanMessage(content=msg)]

        for _ in range(5):
            text = self._call(msgs, system)
            name, arg = self._parse(text)

            if name and name in TOOL_NAMES:
                result = self._exec(name, arg)
                msgs = [
                    HumanMessage(content=msg),
                    AIMessage(content=text),
                    HumanMessage(content=f"[{name} 结果]\n{result}\n\n请基于以上结果用中文回答用户。"),
                ]
                continue

            self.history.append(HumanMessage(content=msg))
            self.history.append(AIMessage(content=text))
            return text

        return "已达到最大工具调用次数。"

    def clear_memory(self):
        self.history.clear()

    def get_history(self) -> list[dict]:
        return [{"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content} for m in self.history]


agent = ChatAgent()
