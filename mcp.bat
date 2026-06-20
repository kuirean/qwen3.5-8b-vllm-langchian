@echo off
REM ============================================
REM MCP SSE Server 启动脚本 (Windows)
REM 为 vLLM 提供文件系统和命令执行工具
REM ============================================

cd /d "%~dp0"

REM 激活 conda 环境
call conda activate llm_win
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] 无法激活 conda 环境 llm_win，请先运行 setup_env.bat
    pause
    exit /b 1
)

REM 安全目录（工具只能操作此目录下的文件）
set MCP_SAFE_ROOT=%cd%
REM 是否允许命令执行（1=允许, 0=禁止）
set MCP_ALLOW_COMMAND=1

echo ========================================
echo   MCP Tool Server 启动
echo ========================================
echo   地址: http://0.0.0.0:8001/sse
echo   安全目录: %MCP_SAFE_ROOT%
echo   命令执行: 启用
echo.
echo   可用工具:
echo     - list_directory  列出目录
echo     - read_file       读取文件
echo     - write_file      写入文件
echo     - search_files    搜索文件
echo     - run_command     执行命令
echo ========================================
echo.

python mcp_server.py

pause
