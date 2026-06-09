# 🤖 Qwen3.5-4B 本地智能助手

基于 **vLLM + LangChain + Gradio** 构建的本地大模型对话系统，支持联网搜索、文件操作、终端命令、Python 脚本执行、Skill 热插拔等能力。

## 🏗️ 架构

```
┌─────────────────────────────────────────────────┐
│              浏览器 :7860 (Gradio UI)             │
│   💬 聊天  │  ⚡ Skills  │  🛠️ 工具面板           │
└────────────────────┬────────────────────────────┘
                     │ REST
┌────────────────────▼────────────────────────────┐
│           LangChain Agent (app/agent.py)          │
│   手动 ReAct 循环  │  多策略工具解析  │  对话记忆     │
└──────┬──────────┬──────────┬────────────────────┘
       │          │          │
  ┌────▼──┐ ┌────▼──┐ ┌────▼──────────────────────┐
  │ vLLM  │ │ 工具集 │ │  Skill 系统 (热插拔)        │
  │ :8000 │ │  5 个  │ │  3 个内置 + 自定义扩展       │
  └───────┘ └───────┘ └───────────────────────────┘
```

## ✨ 功能

| 功能 | 工具名 | 说明 |
|------|--------|------|
| 🕐 系统时间 | `get_current_datetime` | 获取当前日期时间，智能感知"今天""最近"等语义 |
| 🔍 联网搜索 | `web_search` | DuckDuckGo 搜索，免费无需 API Key |
| 🌐 文本翻译 | `translate_text` | 多语言翻译（中/英/日/法等） |
| 💻 终端命令 | `run_terminal` | Shell 命令执行（危险命令自动拦截） |
| 📜 脚本执行 | `run_script` | Python 脚本隔离执行 |
| ⚡ Skill 系统 | 热插拔 | 动态加载 `.py` 模块，无需重启 |

## 📁 项目结构

```
Qwen3_chat/
├── start.sh                  # vLLM 模型服务启动
├── app.sh                    # Web UI 启动
├── .env                      # 环境变量配置
│
├── app/                      # 应用核心
│   ├── main.py               #   Gradio Web UI
│   ├── agent.py              #   ReAct Agent（多策略工具解析）
│   ├── config.py             #   全局配置
│   ├── tools/                #   工具集
│   │   ├── web_search.py     #     联网搜索
│   │   ├── translator.py     #     文本翻译
│   │   ├── terminal.py       #     终端命令
│   │   ├── script.py         #     Python 脚本
│   │   └── datetime_tool.py  #     系统时间
│   └── skills/               #   Skill 系统
│       ├── manager.py        #     加载/热更新
│       └── builtin/
│           ├── general.py    #     通用助手
│           ├── code_expert.py #    代码专家
│           └── file_manager.py #   文件管理
│
├── Qwen3___5-4B/             # 模型文件
├── mcp_server.py             # MCP SSE 工具服务器
├── mcp_config.json           # MCP 参考配置
└── vllm_tests.json           # API 测试用例
```

## 🚀 快速开始

### 环境要求

- Python 3.11+ (conda)
- CUDA GPU (≥12GB 显存)
- Node.js (可选，MCP 需要)

### 1. 安装依赖

```bash
conda activate llm
pip install vllm langchain langchain-openai gradio ddgs mcp
```

### 2. 启动 vLLM 模型服务

```bash
./start.sh
# 等待显示 "Application startup complete"
```

### 3. 启动 Web UI

```bash
./app.sh
# 浏览器打开 http://localhost:7860
```

## ⚙️ 配置

编辑 `.env` 文件：

```ini
MODEL_PATH=/mnt/16T/DATA/AI/Qwen3_chat/Qwen3___5-4B
PORT=8000
MAX_MODEL_LEN=16384
GPU_MEMORY_UTILIZATION=0.50
DTYPE=bfloat16
```

## 🧩 自定义 Skill

在 `app/skills/builtin/` 下创建 `.py` 文件：

```python
name = "我的技能"
description = "技能描述"
system_prompt = """
这是注入到模型对话中的提示词...
"""
```

点击 UI 中的「刷新 Skills」即可热加载。

## 🛠️ API 测试

```bash
# 基础对话
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen3.5-4B",
    "messages": [{"role": "user", "content": "你好"}]
  }'
```

或使用预置测试用例：

```bash
python3 -c "
import json
with open('vllm_tests.json') as f:
    tests = json.load(f)
    print(json.dumps(tests['test_simple_chat']))
" | curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" -d @-
```

## 📊 技术栈

| 组件 | 版本 | 用途 |
|------|------|------|
| vLLM | 0.22.0 | 高性能模型推理 |
| LangChain | 1.3.4 | Agent 编排 |
| Gradio | 5.50.0 | Web UI |
| ddgs | 9.14.4 | 联网搜索 |
| Qwen3.5-4B | - | 基础模型 (Gated DeltaNet + MoE) |

## ⚠️ 注意事项

1. **GPU 显存**：模型占用约 8.6 GiB，建议 ≥10 GiB 空闲显存
2. **联网搜索**：依赖 DuckDuckGo，免费但有限流
3. **终端命令**：危险命令（`rm -rf /` 等）自动拦截
4. **首次启动**：torch.compile 编译需约 20 秒，后续缓存加速至 ~7 秒
