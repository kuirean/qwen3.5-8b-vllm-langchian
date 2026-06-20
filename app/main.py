"""
主入口 —— Gradio Web UI
启动: python3 -m app.main
"""
import gradio as gr
from app.agent import agent
from app.skills.manager import skill_manager
from app.config import GRADIO_PORT, VLLM_BASE_URL
from app.utils.document_reader import read_uploaded_documents
from imgcreation.seedance.image_pipeline import (
    BASEMENT_DIR,
    asset_abs_path,
    delete_asset,
    generate_image_from_user_query,
    is_image_generation_request,
    list_assets,
    save_uploaded_assets,
)

ICON_DIR = BASEMENT_DIR / "assets" / "ui-icons"
DOWNLOAD_ICON = str(ICON_DIR / "download.png")
REFRESH_ICON = str(ICON_DIR / "refresh.png")
TRASH_ICON = str(ICON_DIR / "trash.png")

# ============================================================
# CSS 样式
# ============================================================
CUSTOM_CSS = """
:root {
    --page-bg: #f7f7f8;
    --panel-bg: #ffffff;
    --sidebar-bg: #f1f2f4;
    --border: #d9dce1;
    --text: #202123;
    --muted: #6b7280;
    --primary: #10a37f;
    --primary-dark: #0d8f70;
}
body { background: var(--page-bg) !important; color: var(--text) !important; }
.gradio-container {
    max-width: none !important;
    width: 100vw !important;
    min-height: 100vh !important;
    padding: 0 !important;
    margin: 0 !important;
    font-family: Inter, "Segoe UI", "Microsoft YaHei UI", "PingFang SC", Arial, sans-serif !important;
}
#app-shell { min-height: 100vh; gap: 0 !important; }
#sidebar {
    background: var(--sidebar-bg);
    border-right: 1px solid var(--border);
    min-height: 100vh;
    padding: 16px 14px;
}
#assetbar {
    background: #fafafa;
    border-left: 1px solid var(--border);
    min-height: 100vh;
    padding: 16px 14px;
}
#chat-panel {
    background: var(--panel-bg);
    min-height: 100vh;
    padding: 0 28px 20px;
}
#topbar {
    border-bottom: 1px solid var(--border);
    padding: 16px 0 12px;
    margin-bottom: 16px;
}
#topbar h1 {
    font-size: 20px;
    line-height: 1.25;
    margin: 0;
    font-weight: 650;
    color: var(--text);
}
#topbar p {
    margin: 4px 0 0;
    color: var(--muted);
    font-size: 13px;
}
#chatbot {
    height: 70vh !important;
    border: 0 !important;
    background: var(--panel-bg) !important;
}
#chatbot .message {
    font-size: 16px !important;
    line-height: 1.75 !important;
}
#chatbot .user, #chatbot .bot {
    border-radius: 8px !important;
    box-shadow: none !important;
}
#composer-row {
    max-width: 920px;
    margin: 14px auto 0;
    align-items: end;
}
#message-box textarea {
    font-size: 16px !important;
    line-height: 1.6 !important;
    min-height: 56px !important;
}
#send-btn, #clear-btn, #refresh-btn, #attach-btn {
    min-height: 42px !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
#attach-btn {
    font-size: 20px !important;
    padding: 0 !important;
}
#asset-actions {
    gap: 6px !important;
    margin-bottom: 10px;
}
#asset-actions button,
#asset-actions a {
    min-width: 34px !important;
    width: 34px !important;
    height: 34px !important;
    padding: 4px !important;
    border-radius: 8px !important;
}
#asset-actions img {
    width: 18px !important;
    height: 18px !important;
    object-fit: contain !important;
}
#send-btn {
    background: var(--primary) !important;
    border-color: var(--primary) !important;
}
#send-btn:hover {
    background: var(--primary-dark) !important;
    border-color: var(--primary-dark) !important;
}
.sidebar-title {
    font-size: 14px;
    font-weight: 650;
    color: var(--text);
    margin: 14px 0 8px;
}
.sidebar-note, .footer {
    color: var(--muted);
    font-size: 12px;
    line-height: 1.5;
}
.footer { text-align: center; padding: 10px; }
#asset-preview img {
    max-height: 220px !important;
    object-fit: contain !important;
}
"""

# 加载 Skill 列表
def refresh_skills():
    skill_manager.reload()
    skills = skill_manager.list_skills()
    return [f"{'✅' if s['enabled'] else '⬜'} {s['name']}: {s['description']}" for s in skills]


def append_text_message(history, role: str, content: str):
    history.append({"role": role, "content": content})


def append_file_message(history, path):
    suffix = path.suffix.lower()
    mime_type = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(suffix, "application/octet-stream")
    history.append(
        {
            "role": "assistant",
            "content": {
                "path": str(path),
                "orig_name": path.name,
                "mime_type": mime_type,
                "meta": {"_type": "gradio.FileData"},
            },
        }
    )


def refresh_asset_dropdown(value=None):
    assets = list_assets()
    if value not in assets:
        value = assets[0] if assets else None
    return gr.update(choices=assets, value=value)


def attach_files(files, current_files):
    saved = save_uploaded_assets(files)
    attached = list(current_files or [])
    attached.extend(str(asset_abs_path(path)) for path in saved)
    value = saved[-1] if saved else None
    preview_panel, preview, download = preview_asset(value)
    return attached, refresh_asset_dropdown(value), preview_panel, preview, download


def preview_asset(relative_path):
    if not relative_path:
        return gr.update(visible=False), None, gr.update(value=None)
    path = asset_abs_path(relative_path)
    if not path.exists():
        return gr.update(visible=False), None, gr.update(value=None)
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}:
        return gr.update(visible=True, open=True), str(path), gr.update(value=str(path))
    return gr.update(visible=True, open=True), None, gr.update(value=str(path))


def delete_selected_asset(relative_path):
    assets = delete_asset(relative_path)
    value = assets[0] if assets else None
    preview_panel, preview, download = preview_asset(value)
    return gr.update(choices=assets, value=value), preview_panel, preview, download

# 对话回调
async def chat_fn(message, history, skill_checkbox, attached_files):
    if not message.strip():
        return "", history, refresh_skills(), refresh_asset_dropdown(), attached_files

    # 提取选中的 skill 名称
    active = []
    if skill_checkbox:
        for item in skill_checkbox:
            # 格式: "✅ code_expert: 描述" -> 提取 code_expert
            name = item.split(":")[0].replace("✅", "").replace("⬜", "").strip()
            active.append(name)

    doc_context = read_uploaded_documents(attached_files, max_chars_per_file=12000)
    agent_message = message
    if doc_context:
        agent_message = (
            f"{message}\n\n"
            "[用户添加资料内容]\n"
            f"{doc_context}\n\n"
            "请优先基于以上资料内容回答；如果资料不足，再说明需要补充的信息。"
        )

    if is_image_generation_request(message):
        try:
            result = generate_image_from_user_query(message)
            image_paths = result["image_paths"]
            prompt_path = result["prompt_path"]
            reuse_note = "复用历史提示词" if result["reused_prompt"] else "新生成提示词"
            reply = (
                f"已生成图片。\n\n"
                f"- 提示词文件：{prompt_path}\n"
                f"- 提示词来源：{reuse_note}\n"
                f"- 图片文件：{', '.join(str(p) for p in image_paths)}"
            )
            append_text_message(history, "user", message)
            append_text_message(history, "assistant", reply)
            for image_path in image_paths:
                append_file_message(history, image_path)
            return "", history, refresh_skills(), refresh_asset_dropdown(
                str(image_paths[0].relative_to(BASEMENT_DIR))
            ), []
        except Exception as exc:
            append_text_message(history, "user", message)
            append_text_message(history, "assistant", f"图片生成失败：{exc}")
            return "", history, refresh_skills(), refresh_asset_dropdown(), []

    # 调用 Agent
    reply = agent.chat(agent_message, active)

    append_text_message(history, "user", message)
    append_text_message(history, "assistant", reply)
    return "", history, refresh_skills(), refresh_asset_dropdown(), []

# 清除对话
def clear_fn():
    agent.clear_memory()
    return [], refresh_skills()

# ============================================================
# 构建 UI
# ============================================================
def build_ui():
    with gr.Blocks(
        title="Qwen3.5-4B 本地助手",
    ) as demo:
        attached_files_state = gr.State([])

        with gr.Row(elem_id="app-shell"):
            with gr.Column(scale=18, min_width=240, elem_id="sidebar"):
                gr.HTML("<div class='sidebar-title'>Skills</div>")
                skill_list = gr.CheckboxGroup(
                    choices=refresh_skills(),
                    label="",
                    interactive=True,
                    elem_id="skill-list",
                )
                refresh_btn = gr.Button("刷新", size="sm", variant="secondary", elem_id="refresh-btn")
                refresh_btn.click(fn=lambda: refresh_skills(), outputs=skill_list)

                gr.HTML("<div class='footer'>vLLM: " + VLLM_BASE_URL + "</div>")

            with gr.Column(scale=64, elem_id="chat-panel"):
                gr.HTML("""
                <div id="topbar">
                    <h1>Qwen3.5 本地助手</h1>
                    <p>输入问题，选择 Skill，或用输入框旁的按钮添加资料。</p>
                </div>
                """)
                chatbot = gr.Chatbot(
                    label="对话",
                    height=650,
                    avatar_images=(None, None),
                    elem_id="chatbot",
                )

                with gr.Row(elem_id="composer-row"):
                    attach_btn = gr.UploadButton(
                        "＋",
                        file_count="multiple",
                        type="filepath",
                        size="sm",
                        variant="secondary",
                        scale=1,
                        min_width=44,
                        elem_id="attach-btn",
                    )
                    msg_box = gr.Textbox(
                        placeholder="输入消息，按 Enter 发送",
                        label="",
                        scale=8,
                        container=False,
                        elem_id="message-box",
                    )
                    send_btn = gr.Button("发送", variant="primary", scale=1, elem_id="send-btn")
                    clear_btn = gr.Button("清空", size="sm", variant="secondary", scale=1, elem_id="clear-btn")

                gr.Examples(
                    examples=[
                        "总结刚才添加的资料，并列出关键结论",
                        "读取 README_PROJECT.md，说明项目怎么启动",
                        "把这段英文翻译成中文：Hello, how are you?",
                        "搜索今天的最新科技新闻",
                    ],
                    inputs=msg_box,
                    label="",
                )

            with gr.Column(scale=18, min_width=240, elem_id="assetbar"):
                with gr.Accordion("Asset 仓库", open=True):
                    with gr.Row(elem_id="asset-actions"):
                        asset_download = gr.DownloadButton(
                            "",
                            value=None,
                            icon=DOWNLOAD_ICON,
                            size="sm",
                            variant="secondary",
                            min_width=34,
                        )
                        asset_refresh_btn = gr.Button(
                            "",
                            icon=REFRESH_ICON,
                            size="sm",
                            variant="secondary",
                            min_width=34,
                        )
                        asset_delete_btn = gr.Button(
                            "",
                            icon=TRASH_ICON,
                            size="sm",
                            variant="stop",
                            min_width=34,
                        )
                    asset_dropdown = gr.Dropdown(
                        choices=list_assets(),
                        label="资源",
                        interactive=True,
                    )
                    with gr.Accordion("预览", open=False, visible=False) as asset_preview_panel:
                        asset_preview = gr.Image(
                            label="",
                            elem_id="asset-preview",
                            interactive=False,
                        )

        # 事件绑定
        msg_box.submit(
            fn=chat_fn,
            inputs=[msg_box, chatbot, skill_list, attached_files_state],
            outputs=[msg_box, chatbot, skill_list, asset_dropdown, attached_files_state],
        )
        send_btn.click(
            fn=chat_fn,
            inputs=[msg_box, chatbot, skill_list, attached_files_state],
            outputs=[msg_box, chatbot, skill_list, asset_dropdown, attached_files_state],
        )
        clear_btn.click(fn=clear_fn, outputs=[chatbot, skill_list])
        attach_btn.upload(
            fn=attach_files,
            inputs=[attach_btn, attached_files_state],
            outputs=[attached_files_state, asset_dropdown, asset_preview_panel, asset_preview, asset_download],
        )
        asset_dropdown.change(
            fn=preview_asset,
            inputs=asset_dropdown,
            outputs=[asset_preview_panel, asset_preview, asset_download],
        )
        asset_refresh_btn.click(
            fn=refresh_asset_dropdown,
            outputs=asset_dropdown,
        )
        asset_delete_btn.click(
            fn=delete_selected_asset,
            inputs=asset_dropdown,
            outputs=[asset_dropdown, asset_preview_panel, asset_preview, asset_download],
        )

    return demo


if __name__ == "__main__":
    demo = build_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=GRADIO_PORT,
        share=False,
        css=CUSTOM_CSS,
        theme=gr.themes.Soft(primary_hue="indigo"),
        allowed_paths=[str(BASEMENT_DIR)],
    )
