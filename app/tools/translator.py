"""
文本翻译工具 —— 调用 vLLM 模型进行翻译
"""
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from app.config import VLLM_BASE_URL, VLLM_ENABLE_THINKING, VLLM_MODEL, VLLM_TRANSLATE_MAX_TOKENS


@tool
def translate_text(text: str, target_language: str = "中文") -> str:
    """
    将文本翻译成目标语言。
    参数 text: 需要翻译的原文
    参数 target_language: 目标语言，如 '英文'、'日文'、'法文'、'中文'
    返回: 翻译结果
    """
    try:
        llm = ChatOpenAI(
            base_url=VLLM_BASE_URL,
            api_key="not-needed",
            model=VLLM_MODEL,
            temperature=0.1,
            max_tokens=VLLM_TRANSLATE_MAX_TOKENS,
            extra_body={
                "top_k": 20,
                "chat_template_kwargs": {"enable_thinking": VLLM_ENABLE_THINKING},
            },
        )
        prompt = f"请将以下文本翻译成{target_language}，只输出翻译结果，不要加任何解释：\n\n{text}"
        result = llm.invoke(prompt)
        return f"🌐 翻译结果 ({target_language}):\n{result.content}"
    except Exception as e:
        return f"翻译失败: {e}"


translator_tool = translate_text
