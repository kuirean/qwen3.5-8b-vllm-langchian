@echo off
REM ============================================
REM 环境初始化脚本 —— 重建 Windows 原生 conda 环境
REM ============================================

cd /d "%~dp0"

echo ========================================
echo   Qwen3.5-4B 环境初始化
echo ========================================
echo.

REM [1/4] 跳过删除旧环境（需要管理员权限）
echo [1/4] 准备创建 Windows 原生环境...

echo.
echo [2/4] 创建 Windows 原生 Python 3.11 环境 (llm_win)...
call conda create -n llm_win python=3.11 -y
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] 创建环境失败！
    pause
    exit /b 1
)

REM ---------- 3. 安装核心依赖 ----------
echo.
echo [3/4] 安装核心依赖（这可能需要几分钟）...

call conda activate llm_win

REM PyTorch (CUDA 12.4) — conda 安装速度更快
echo --- 安装 PyTorch + CUDA ---
conda install pytorch torchvision torchaudio pytorch-cuda=12.4 -c pytorch -c nvidia -y

REM 推理依赖（替代 vLLM）
echo --- 安装推理依赖 ---
pip install transformers accelerate uvicorn -i https://pypi.tuna.tsinghua.edu.cn/simple

REM LangChain 系列
echo --- 安装 LangChain ---
pip install langchain langchain-openai langchain-community -i https://pypi.tuna.tsinghua.edu.cn/simple

REM Gradio
echo --- 安装 Gradio ---
pip install gradio -i https://pypi.tuna.tsinghua.edu.cn/simple

REM 文档读取依赖
echo --- 安装文档读取依赖 ---
pip install pypdf python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple

REM 搜索 & 其他
echo --- 安装其他依赖 ---
pip install ddgs mcp -i https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo [4/4] 验证安装...
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"
python -c "import transformers; print(f'Transformers: {transformers.__version__}')"
python -c "import gradio; print(f'Gradio: {gradio.__version__}')"
python -c "import langchain; print(f'LangChain: {langchain.__version__}')"

echo.
echo ========================================
echo   环境初始化完成！
echo.
echo   启动步骤:
echo     1. start.bat   → 启动推理服务
echo     2. app.bat     → 启动 Web UI
echo ========================================

pause
