# Qwen3.5-4B 本地智能助手

基于 **WSL2 vLLM 推理服务 + OpenAI-compatible API + LangChain Agent + Gradio Web UI** 的本地大模型助手。支持多轮对话、工具调用 (7 个工具)、Skill 热加载 (3 个内置 Skill)、MCP 工具服务，以及 **DeepSeek → 即梦/Seedream 文生图** 全自动图片生成流水线。

---

## 当前能力

| 功能 | 说明 |
|------|------|
| **本地推理** | WSL2 中 vLLM 加载 `Qwen3___5-4B`，提供 `/v1/chat/completions` 兼容接口 |
| **Web UI** | Gradio 三栏布局：Skills 侧栏 → 对话区 → Asset 仓库；支持资料上传、对话、图片生成 |
| **Agent 工具 (7个)** | 联网搜索、翻译、文档读取、终端命令、Python 脚本、系统时间、支持文档类型查询 |
| **Skill 系统** | 从 `app/skills/builtin/*.py` 动态加载系统提示词 (`通用助手` / `代码专家` / `文件管理`) |
| **MCP 工具服务** | SSE 暴露文件读写、文档读取、目录搜索和命令执行工具 (端口 8001) |
| **文生图流水线** | DeepSeek V4 Pro 按规范生成提示词 → 火山即梦/Seedream API 出图 → 自动保存到 Asset 仓库 |
| **Asset 仓库** | 上传/预览/下载/删除 图片和文件，持久化在 `basement/` 目录 |
| **备用推理** | `inference_server.py` 提供 transformers + FastAPI 的 Windows 原生推理方案 |

---

## 架构

```text
Browser :7860
  │
  ▼
Gradio UI (app/main.py)  ─── Asset 仓库 (basement/)
  │
  ▼
ChatAgent (app/agent.py)
  ├── SkillManager (app/skills/manager.py)
  ├── LangChain Tools (app/tools/) × 7
  └── Image Pipeline (imgcreation/seedance/image_pipeline.py)
        ├── deepseek_prompt_call.py  →  DeepSeek V4 Pro 生成提示词
        └── jimeng_image_call.py    →  火山即梦/Seedream 文生图

  ▼
OpenAI-compatible API :8000
  ├── start.bat  →  WSL2 Ubuntu-LLM  →  start.sh  →  vLLM serve
  └── inference_server.py  (transformers + FastAPI 备用方案)

MCP SSE Server :8001 (mcp_server.py)
  文件读写 · 文档读取 · 目录搜索 · 命令执行
```

---

## 项目结构

```text
Qwen3_chat/
├── README.md                      # 本文件
├── .env                           # 本地运行配置
├── .gitignore
│
├── setup_env.bat                  # Windows conda 环境初始化 (llm_win)
├── start.bat / start.sh           # 启动 WSL2 vLLM 推理服务
├── start_wsl_vllm.bat             # WSL2 vLLM 启动别名
├── upgrade_wsl_vllm_cuda129.bat   # WSL2 vLLM 升级到 CUDA 12.9
├── upgrade_wsl_vllm_cuda129.sh
├── app.bat / app.sh               # 启动 Gradio Web UI
├── mcp.bat / mcp.sh               # 启动 MCP SSE 工具服务
├── docker-compose.yml             # Docker vLLM 部署
├── inference_server.py            # transformers + FastAPI 备用推理
├── mcp_server.py                  # MCP 工具服务器 (SSE)
├── vllm_tests.json                # OpenAI-compatible API 测试用例
│
├── Qwen3___5-4B/                  # Qwen3.5-4B 模型权重 (~8.7GB)
│   ├── model.safetensors-*.safetensors
│   ├── config.json / tokenizer.json / …
│   └── chat_template.jinja
│
├── app/
│   ├── __init__.py
│   ├── main.py                    # Gradio Web UI (三栏布局)
│   ├── agent.py                   # ReAct Agent + XML 工具解析
│   ├── config.py                  # 全局配置 (端口/超时/路径)
│   ├── tools/
│   │   ├── __init__.py            # 工具注册 (ALL_TOOLS)
│   │   ├── web_search.py          # DuckDuckGo 联网搜索
│   │   ├── translator.py          # 本地模型翻译
│   │   ├── terminal.py            # Shell 命令执行 (危险命令拦截)
│   │   ├── script.py              # 临时 Python 脚本执行
│   │   ├── document.py            # 文档读取 (txt/md/pdf/docx/…)
│   │   └── datetime_tool.py       # 系统时间
│   ├── utils/
│   │   ├── __init__.py
│   │   └── document_reader.py     # 共享文档读取逻辑 (UI+Agent+MCP 复用)
│   └── skills/
│       ├── __init__.py
│       ├── manager.py             # Skill 动态加载器
│       └── builtin/
│           ├── general.py         # 通用助手
│           ├── code_expert.py     # 代码专家
│           └── file_manager.py    # 文件管理
│
├── basement/                      # Asset 仓库 (用户上传 & AI 生成)
│   ├── assets/                    # 用户上传的文件
│   │   └── ui-icons/              # UI 按钮图标 (download/refresh/trash)
│   ├── files/                     # 其他文件
│   └── img/
│       └── updown/                # AI 生成的图片
│
├── imgcreation/
│   └── seedance/
│       ├── textpro.md             # 即梦生图提示词生成规范 (8000字 Skill)
│       ├── deepseek_prompt_call.py # DeepSeek V4 Pro 提示词生成
│       ├── jimeng_image_call.py   # 火山即梦/Seedream 文生图 API
│       ├── image_pipeline.py      # 生图流水线编排 (复用/自动/保存)
│       └── callword/              # 生成的提示词 Markdown 文件
│
├── mcp_server.py                  # MCP SSE 工具服务器 (FastMCP)
│
└── API/                           # 本地私密 API Key (不提交 Git)
    ├── API.md
    ├── deepseek/
    │   └── api.txt                # DeepSeek API Key
    └── huoshan/
        ├── ApiKey.txt             # 火山 API Key
        └── AccessKey.txt          # 火山 AK/SK
```

---

## 快速开始

### 前置环境

| 组件 | 说明 |
|------|------|
| WSL 发行版 | `Ubuntu-LLM` (用户 `mech`) |
| vLLM 虚拟环境 | `/home/mech/venvs/vllm` |
| vLLM 版本 | `0.23.0` |
| GPU | NVIDIA GeForce RTX 5070 Ti Laptop GPU (12GB) |
| CUDA | Windows 驱动暴露 CUDA 13.x；WSL vLLM 用 PyTorch cu129 |
| Windows conda | `llm_win` (Python 3.11 + Gradio 6.x + LangChain) |

如果 Windows 前端依赖未安装：

```bat
setup_env.bat
```

### 1. 启动推理服务

```bat
start.bat
```

此命令进入 WSL2 `Ubuntu-LLM`，激活 vLLM 虚拟环境，执行 `start.sh`。

验证服务：

```bash
curl http://localhost:8000/health
curl http://localhost:8000/v1/models
```

模型名称为 `Qwen3.5-4B`。

### 2. 启动 Web UI

```bat
app.bat
```

浏览器访问：

```
http://localhost:7860
```

`app.bat` 会先检查 `:8000/health`，推理服务未就绪时会提示。

### 3. (可选) 启动 MCP 工具服务

```bat
mcp.bat
```

MCP SSE 端点：`http://localhost:8001/sse`

---

## 配置 `.env`

```ini
# ── 推理服务 ──
MODEL_PATH=/home/mech/models/Qwen3___5-4B
PORT=8000
MAX_MODEL_LEN=4096
GPU_MEMORY_UTILIZATION=0.90
DTYPE=bfloat16
MAX_NUM_SEQS=4

# ── 前端连接 ──
VLLM_BASE_URL=http://localhost:8000/v1
VLLM_MODEL=Qwen3.5-4B
VLLM_MAX_TOKENS=1024
VLLM_TRANSLATE_MAX_TOKENS=1024
VLLM_ENABLE_THINKING=true

# ── 前端端口 ──
GRADIO_PORT=7860

# ── 即梦/Seedream 图片生成 (可选) ──
JIMENG_IMAGE_ENDPOINT=https://visual.volcengineapi.com?Action=CVSync2AsyncSubmitTask&Version=2022-08-31
JIMENG_RESULT_ENDPOINT=https://visual.volcengineapi.com?Action=CVSync2AsyncGetResult&Version=2022-08-31
JIMENG_IMAGE_MODEL=jimeng_t2i_v31
JIMENG_IMAGE_SIZE=1024x1024
VOLCENGINE_REGION=cn-north-1
VOLCENGINE_SERVICE=cv
```

---

## Agent 工具 (7个)

| 工具 | 函数名 | 文件 | 说明 |
|------|--------|------|------|
| 系统时间 | `get_current_datetime` | `tools/datetime_tool.py` | 获取当前日期、时间、星期 |
| 联网搜索 | `web_search` | `tools/web_search.py` | DuckDuckGo 搜索，返回标题/URL/摘要 |
| 翻译 | `translate_text` | `tools/translator.py` | 本地模型多语言翻译，格式 `文本\|目标语言` |
| 文档读取 | `read_document` | `tools/document.py` | 读取项目内 Markdown/代码/JSON/CSV/PDF/DOCX |
| 文档类型 | `list_supported_document_types` | `tools/document.py` | 查看支持的文档扩展名 |
| 终端命令 | `run_terminal` | `tools/terminal.py` | Windows shell 命令执行，危险命令自动拦截 |
| Python 脚本 | `run_script` | `tools/script.py` | 写入临时 .py 文件执行，超时 60s |

工具调用采用严格 XML 格式 (`<tool><name>…</name><arg>…</arg></tool>`)，Agent 最多进行 5 轮 ReAct 循环。

---

## Skill 系统 (3个)

Skill 从 `app/skills/builtin/*.py` 动态加载，每个文件定义 `name`、`description`、`system_prompt`，修改文件后点击 UI 刷新按钮即时生效。

| Skill | 文件 | 说明 |
|-------|------|------|
| 通用助手 | `general.py` | 默认模式，通用问答 |
| 代码专家 | `code_expert.py` | 代码审查、优化建议、Bug 分析、重构指导 |
| 文件管理 | `file_manager.py` | 文件搜索、批量重命名、格式转换、备份策略 |

---

## 文生图流水线

对话中包含 "生成/画/绘制/海报/头像/壁纸/…" 等关键词时自动触发：

```text
用户输入 → is_image_generation_request() 检测
         → find_reusable_prompt() 搜索历史提示词 (相似度 ≥72%)
         → 如无可复用 → DeepSeek V4 Pro 按 textpro.md 规范生成
         → jimeng_image_call.py 调用火山即梦 API 出图
         → 图片保存到 basement/img/updown/
         → UI 自动预览 & 下载
```

生成图片时如果历史中有相似请求的提示词，会复用而不重复调用 DeepSeek（节省 API 费用）。提示词文件保存在 `imgcreation/seedance/callword/`。

---

## Asset 仓库

Web UI 右侧栏提供完整的 Asset 管理：

- **上传**：通过输入框旁的 `＋` 按钮上传图片/文件 → 自动保存到 `basement/assets/`
- **预览**：下拉选择 Asset，图片自动预览
- **下载**：点击下载按钮保存到本地
- **删除**：点击垃圾桶按钮永久删除
- **AI 生成图片** 自动进入仓库，立即可预览/下载

---

## MCP 工具服务

`mcp_server.py` 通过 SSE 暴露以下工具，供支持 MCP 的客户端 (如 Claude Code) 调用：

| 工具 | 说明 |
|------|------|
| `list_directory` | 列出目录内容 |
| `read_file` | 读取文件文本 |
| `write_file` | 写入文件 (覆盖) |
| `read_document` | 读取文档 (txt/md/pdf/docx 等) |
| `list_supported_document_types` | 查看支持格式 |
| `search_files` | 通配符搜索文件 (`*.py`, `start*`) |
| `run_command` | 执行 shell 命令 (可通过 `MCP_ALLOW_COMMAND=0` 禁用) |

安全根目录默认为项目根目录，所有路径操作限制在安全目录内。

---

## Docker 部署

```bash
docker compose up -d
docker logs -f vllm-qwen3.5-4b
docker compose down
```

模型目录 `Qwen3___5-4B` 以只读方式挂载到容器。

---

## API 测试

```bash
# 使用 vllm_tests.json 中的测试用例
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"Qwen3.5-4B","messages":[{"role":"user","content":"你好"}],"max_tokens":200}'
```

---

## 备用推理方案

当 WSL2 vLLM 不可用时，可使用 `inference_server.py` 直接在 Windows 上推理：

```bash
python inference_server.py
```

需要 PyTorch ≥ 2.7.0 以支持 RTX 5070 (Blackwell sm_120)。

---

## 许可证

模型权重 `Qwen3___5-4B/` 遵循 [Qwen License](Qwen3___5-4B/LICENSE)。项目代码为 Apache 2.0。
<name>工具名</name>
<arg>参数</arg>
</tool>
```

同时兼容 ```tool 代码块、裸工具名+参数、无参数时间工具等格式。

## Skill 系统

Skill 是 `app/skills/builtin/` 下的 Python 文件，包含三个变量：

```python
name = "技能名称"
description = "技能描述"
system_prompt = """
注入到 Agent 的系统提示词
"""
```

已有 Skill：

- `通用助手`：默认模式。
- `代码专家`：代码审查、优化建议、Bug 分析、重构指导。
- `文件管理`：文件组织、批量操作、格式转换建议。

在 UI 点击“刷新 Skills”即可重新加载。

## MCP 工具服务

启动：

```bat
mcp.bat
```

服务地址：

```text
http://0.0.0.0:8001/sse
```

可用工具：

- `list_directory`
- `read_file`
- `read_document`
- `list_supported_document_types`
- `write_file`
- `search_files`
- `run_command`

安全配置：

- `MCP_SAFE_ROOT`：工具可访问的根目录，默认项目根目录。
- `MCP_ALLOW_COMMAND`：是否允许命令执行，`1` 启用，`0` 禁用。

## 图片生成工作流

图片提示词模块位于 `imgcreation/seedance/`。

核心文件：

- `textpro.md`：即梦/Seedream 生图提示词规范，覆盖摄影、海报、产品、游戏原画、游戏特效、游戏素材、游戏 UI、游戏场景、中国风、水墨风等。
- `deepseek_prompt_call.py`：读取 `textpro.md` 和当前脚本上下文，调用 DeepSeek V4 Pro 生成规范化图片提示词。
- `jimeng_image_call.py`：调用火山即梦/Seedream 文生图接口并保存图片。
- `image_pipeline.py`：对话入口使用的完整流程，负责复用相似提示词、生成提示词、生成图片、登记资源。
- `callword/`：保存生成的 Markdown 提示词文件。
- `basement/img/updown/`：保存即梦生成的图片。
- `basement/assets/`：保存用户上传到 Asset 仓库的资料或图片。

使用：

```powershell
python imgcreation\seedance\deepseek_prompt_call.py "中式女侠游戏原画"
```

直接调用即梦生图：

```powershell
python imgcreation\seedance\jimeng_image_call.py "中式女侠游戏原画，水墨风，电影光影"
```

默认读取：

```text
API/deepseek/api.txt
```

API key 文件支持两种写法：

```text
sk-...
```

或：

```text
DEEPSEEK_API_KEY=sk-...
```

输出文件名格式：

```text
yyyyMMdd-HHmmss_关键词.md
```

即梦接口配置位于 `.env`：

```env
JIMENG_IMAGE_ENDPOINT=https://visual.volcengineapi.com?Action=CVSync2AsyncSubmitTask&Version=2022-08-31
JIMENG_RESULT_ENDPOINT=https://visual.volcengineapi.com?Action=CVSync2AsyncGetResult&Version=2022-08-31
JIMENG_IMAGE_MODEL=jimeng_t2i_v31
JIMENG_IMAGE_SIZE=1024x1024
JIMENG_RESPONSE_FORMAT=b64_json
VOLCENGINE_REGION=cn-north-1
VOLCENGINE_SERVICE=cv
```

默认 `JIMENG_IMAGE_ENDPOINT` 使用火山文档 `85621/1756900` 中的 visual 异步任务接口：提交任务 `CVSync2AsyncSubmitTask`，查询任务 `CVSync2AsyncGetResult`。该接口签名使用 `API/huoshan/AccessKey.txt` 中的 `AccessKeyId` / `SecretAccessKey`，固定 `VOLCENGINE_REGION=cn-north-1`、`VOLCENGINE_SERVICE=cv`。

`API/huoshan/ApiKey.txt` 会继续保留并被读取；如果你将 endpoint 改回火山方舟 OpenAI-compatible 图片接口，则可通过 `ApiKey.txt`、`ARK_API_KEY` 或 `VOLCENGINE_ARK_API_KEY` 提供 Bearer API Key。

可选参数：

```powershell
python imgcreation\seedance\deepseek_prompt_call.py "水墨风山海经场景" --model deepseek-v4-pro --thinking enabled --reasoning-effort high
```

## API 测试

基础测试：

```bash
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen3.5-4B",
    "messages": [{"role": "user", "content": "你好，请用一句话介绍你自己"}],
    "temperature": 0.7,
    "max_tokens": 200
  }'
```

项目也提供 `vllm_tests.json`，里面包含中文问答、代码生成、翻译、多轮对话、摘要、工具调用、流式输出、JSON 输出等样例 payload。

## 安全注意

- 不要提交 `API/deepseek/api.txt`、`API/huoshan/ApiKey.txt`、`API/huoshan/AccessKey.txt` 或任何真实密钥。
- `run_terminal` 和 MCP `run_command` 都能执行系统命令，使用前确认命令作用范围。
- `run_script` 会在项目根目录执行临时 Python 文件，脚本仍可能读写项目文件。
- Windows 推理服务对 Transformers/PyTorch 版本较敏感；RTX 50 系列建议使用支持 Blackwell 的新版本 PyTorch。

## 常见问题

### Web UI 提示推理服务未启动

先运行：

```bat
start.bat
```

确认：

```text
http://localhost:8000/health
```

返回健康状态后再运行：

```bat
app.bat
```

### DeepSeek 图片提示词脚本报缺少 API key

检查：

```text
API/deepseek/api.txt
```

或设置环境变量：

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
```

### 旧的豆包脚本找不到

图片提示词调用已切换为 DeepSeek：

```text
imgcreation/seedance/deepseek_prompt_call.py
```

如 IDE 仍打开 `doubao_prompt_call.py`，请切换到新的 DeepSeek 脚本。
