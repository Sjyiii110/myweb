@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

REM ============================================================
REM 心镜 · 心理AI智能体 - Windows 一键启动脚本
REM 双击本文件即可启动后端并自动打开浏览器
REM ============================================================

cd /d %~dp0

echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║           心镜 · 心理AI智能体 启动中...                 ║
echo ║              已接入千问 Plus AI大模型                   ║
echo ╚══════════════════════════════════════════════════════════╝
echo.

REM ============ 检查 Python ============
echo [1/4] 检查 Python 环境...

set PYTHON_CMD=
set PYTHON_VERSION=

REM 尝试 python 命令
where python >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%i in ('python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2^>nul') do set PYTHON_VERSION=%%i
    for /f "tokens=*" %%i in ('python -c "import sys; print(sys.version_info.major)" 2^>nul') do set MAJOR=%%i
    for /f "tokens=*" %%i in ('python -c "import sys; print(sys.version_info.minor)" 2^>nul') do set MINOR=%%i
    if !MAJOR! geq 3 if !MINOR! geq 8 (
        set PYTHON_CMD=python
        echo   √ 找到 Python !PYTHON_VERSION! ^(python^)
        goto :python_found
    )
)

REM 尝试 py 命令
where py >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%i in ('py -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2^>nul') do set PYTHON_VERSION=%%i
    for /f "tokens=*" %%i in ('py -c "import sys; print(sys.version_info.major)" 2^>nul') do set MAJOR=%%i
    for /f "tokens=*" %%i in ('py -c "import sys; print(sys.version_info.minor)" 2^>nul') do set MINOR=%%i
    if !MAJOR! geq 3 if !MINOR! geq 8 (
        set PYTHON_CMD=py
        echo   √ 找到 Python !PYTHON_VERSION! ^(py^)
        goto :python_found
    )
)

REM 尝试 python3 命令
where python3 >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%i in ('python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2^>nul') do set PYTHON_VERSION=%%i
    for /f "tokens=*" %%i in ('python3 -c "import sys; print(sys.version_info.major)" 2^>nul') do set MAJOR=%%i
    for /f "tokens=*" %%i in ('python3 -c "import sys; print(sys.version_info.minor)" 2^>nul') do set MINOR=%%i
    if !MAJOR! geq 3 if !MINOR! geq 8 (
        set PYTHON_CMD=python3
        echo   √ 找到 Python !PYTHON_VERSION! ^(python3^)
        goto :python_found
    )
)

echo   × 未找到 Python 3.8+ 环境
echo.
echo 请安装 Python 3.8 或更高版本：
echo   从 https://www.python.org/downloads/ 下载
echo   安装时请勾选 "Add Python to PATH"
echo.
pause
exit /b 1

:python_found

REM ============ 检查并安装依赖 ============
echo [2/4] 检查项目依赖...

if not exist "requirements.txt" (
    echo   × 未找到 requirements.txt
    pause
    exit /b 1
)

REM 检查关键依赖
%PYTHON_CMD% -c "import fastapi" >nul 2>&1
if %errorlevel% neq 0 (
    echo   ! 正在安装依赖...
    %PYTHON_CMD% -m pip install -r requirements.txt -q
    if %errorlevel% neq 0 (
        echo   × 依赖安装失败
        echo.
        echo 请尝试手动运行：
        echo   %PYTHON_CMD% -m pip install -r requirements.txt
        echo.
        pause
        exit /b 1
    )
    echo   √ 依赖安装完成
) else (
    echo   √ 依赖已就绪
)

REM ============ 检查 .env 配置 ============
echo [3/4] 检查配置文件...

if exist ".env" (
    findstr /C:"DASHSCOPE_API_KEY" /C:"QWEN_API_KEY" .env >nul 2>&1
    if %errorlevel% equ 0 (
        echo   √ API Key 已配置
    ) else (
        echo   ! .env 存在但未配置 API Key
        echo     请在 .env 中添加：DASHSCOPE_API_KEY=你的密钥
    )
) else (
    echo   ! 未找到 .env 配置文件
    echo     如需使用千问API，请创建 .env 并添加：DASHSCOPE_API_KEY=你的密钥
)

REM ============ 检查端口 ============
echo [4/4] 检查端口...

if not defined PORT set PORT=8000

netstat -an | findstr ":!PORT! " | findstr "LISTENING" >nul 2>&1
if %errorlevel% equ 0 (
    echo   ! 端口 !PORT! 已被占用
    for %%p in (8001 8002 8003 8080 3000) do (
        netstat -an | findstr ":%%p " | findstr "LISTENING" >nul 2>&1
        if !errorlevel! neq 0 (
            set PORT=%%p
            echo   √ 将使用端口 !PORT!
            goto :port_found
        )
    )
)
echo   √ 端口 !PORT! 可用
:port_found

REM ============ 启动服务 ============
echo.
echo ════════════════════════════════════════════════════════════
echo   启动成功！浏览器将自动打开...
echo   访问地址：http://127.0.0.1:!PORT!/
echo   按 Ctrl+C 可停止服务
echo ════════════════════════════════════════════════════════════
echo.

%PYTHON_CMD% run.py

echo.
echo 服务已停止
pause
