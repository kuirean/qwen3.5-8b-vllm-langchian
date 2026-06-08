"""
主入口 —— Gradio Web UI
启动: python3 -m app.main
"""
import gradio as gr
from app.agent import agent
from app.skills.manager import skill_manager
from app.config import GRADIO_PORT, VLLM_BASE_URL

# ============================================================
# CSS 样式
# ============================================================
CUSTOM_CSS = """
:root {
    --primary: #6366f1;
    --primary-dark: #4f46e5;
    --bg: #0f172a;
    --bg-card: #1e293b;
    --text: #e2e8f0;
    --text-dim: #94a3b8;
    --success: #22c55e;
    --warning: #f59e0b;
}
body { background: var(--bg) !important; }
.gradio-container { max-width: 1200px !important; margin: 0 auto !important; }
.chatbot { border-radius: 12px !important; }
.chatbot .bubble-wrap { padding: 0 12px !important; }
.chatbot .user { background: var(--primary) !important; }
.chatbot .bot { background: var(--bg-card) !important; }
.footer { text-align: center; color: var(--text-dim); padding: 12px; font-size: 13px; }
.status-ok { color: var(--success); font-weight: bold; }
"""

# 加载 Skill 列表
def refresh_skills():
    skill_manager.reload()
    skills = skill_manager.list_skills()
    return [f"{'✅' if s['enabled'] else '⬜'} {s['name']}: {s['description']}" for s in skills]

# 对话回调
async def chat_fn(message, history, skill_checkbox):
    if not message.strip():
        return "", history, refresh_skills()

    # 提取选中的 skill 名称
    active = []
    if skill_checkbox:
        for item in skill_checkbox:
            # 格式: "✅ code_expert: 描述" -> 提取 code_expert
            name = item.split(":")[0].replace("✅", "").replace("⬜", "").strip()
            active.append(name)

    # 调用 Agent
    reply = agent.chat(message, active)

    # 更新历史
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})
    return "", history, refresh_skills()

# 清除对话
def clear_fn():
    agent.clear_memory()
    return [], refresh_skills()

# ============================================================
# 构建 UI
# ============================================================
def build_ui():
    with gr.Blocks(
        css=CUSTOM_CSS,
        title="Qwen3.5-4B 本地助手",
        theme=gr.themes.Soft(primary_hue="indigo"),
    ) as demo:

        # 标题栏
        gr.HTML("""
        <div style="text-align:center; padding:20px 0 10px;">
            <h1 style="color:#6366f1; margin:0;">🤖 Qwen3.5-4B 本地智能助手</h1>
            <p style="color:#94a3b8; margin:4px 0 0;">
                基于 vLLM + LangChain | 支持联网搜索 · 翻译 · 终端 · 脚本 · Skill
            </p>
        </div>
        """)

        with gr.Row():
            # 左侧：Skill 面板
            with gr.Column(scale=1, min_width=220):
                gr.Markdown("### ⚡ Skills")
                skill_list = gr.CheckboxGroup(
                    choices=refresh_skills(),
                    label="选择要启用的技能",
                    interactive=True,
                    elem_id="skill-list",
                )
                refresh_btn = gr.Button("🔄 刷新 Skills", size="sm", variant="secondary")
                refresh_btn.click(fn=lambda: refresh_skills(), outputs=skill_list)

                gr.Markdown("---")
                gr.Markdown("### 🛠️ 可用工具")
                gr.Markdown("""
                � **系统时间** — 获取当前日期时间  
                �🔍 **联网搜索** — 搜索最新信息  
                🌐 **文本翻译** — 多语言翻译  
                💻 **终端命令** — 执行Shell命令  
                📜 **脚本执行** — 运行Python代码  
                """)

                gr.Markdown("---")
                gr.Markdown("### 💡 示例")
                gr.Examples(
                    examples=[
                        "搜索今天的最新科技新闻",
                        "把 'Hello, how are you?' 翻译成中文",
                        "帮我查看当前目录下有哪些文件",
                        "用 Python 计算 1 到 100 的质数并保存到 primes.txt",
                        "用中文解释什么是 LangChain",
                    ],
                    inputs=[gr.Textbox(label="", visible=False)],  # dummy
                    label="点击加载示例",
                )

            # 右侧：对话区
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    label="对话",
                    type="messages",
                    height=550,
                    avatar_images=(None, "🤖"),
                    elem_id="chatbot",
                )

                with gr.Row():
                    msg_box = gr.Textbox(
                        placeholder="输入消息，按 Enter 发送...",
                        label="",
                        scale=8,
                        container=False,
                    )
                    send_btn = gr.Button("发送", variant="primary", scale=1)

                with gr.Row():
                    clear_btn = gr.Button("🗑️ 清除对话", size="sm", variant="secondary")
                    gr.HTML("<span class='footer'>vLLM: " + VLLM_BASE_URL + "</span>")

        # 事件绑定
        msg_box.submit(
            fn=chat_fn,
            inputs=[msg_box, chatbot, skill_list],
            outputs=[msg_box, chatbot, skill_list],
        )
        send_btn.click(
            fn=chat_fn,
            inputs=[msg_box, chatbot, skill_list],
            outputs=[msg_box, chatbot, skill_list],
        )
        clear_btn.click(fn=clear_fn, outputs=[chatbot, skill_list])

    return demo


if __name__ == "__main__":
    demo = build_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=GRADIO_PORT,
        share=False,
        show_api=False,
    )
