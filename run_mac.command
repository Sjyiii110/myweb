#!/bin/bash
# ============================================================
# 心镜 · 心理AI智能体 - macOS 一键启动脚本
# 双击本文件即可启动后端并自动打开浏览器
# ============================================================

# 切换到脚本所在目录
cd "$(dirname "$0")"

# 彩色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║           心镜 · 心理AI智能体 启动中...                 ║${NC}"
echo -e "${CYAN}║              已接入千问 Plus AI大模型                   ║${NC}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""

# ============ 检查 Python ============
echo -e "${BLUE}[1/4]${NC} 检查 Python 环境..."

# 尝试不同的 Python 命令
PYTHON_CMD=""
for cmd in python3 python; do
    if command -v $cmd &> /dev/null; then
        VERSION=$($cmd -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
        MAJOR=$($cmd -c "import sys; print(sys.version_info.major)" 2>/dev/null)
        MINOR=$($cmd -c "import sys; print(sys.version_info.minor)" 2>/dev/null)
        if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 8 ]; then
            PYTHON_CMD=$cmd
            echo -e "  ${GREEN}✓${NC} 找到 Python $VERSION ($cmd)"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo -e "  ${RED}✗ 未找到 Python 3.8+ 环境${NC}"
    echo ""
    echo -e "${YELLOW}请安装 Python 3.8 或更高版本：${NC}"
    echo "  brew install python3"
    echo "  或从 https://www.python.org/downloads/ 下载"
    echo ""
    read -p "按回车键退出..."
    exit 1
fi

# ============ 检查并安装依赖 ============
echo -e "${BLUE}[2/4]${NC} 检查项目依赖..."

# 检查 requirements.txt 是否存在
if [ ! -f "requirements.txt" ]; then
    echo -e "  ${RED}✗ 未找到 requirements.txt${NC}"
    read -p "按回车键退出..."
    exit 1
fi

# 检查关键依赖是否已安装
MISSING_DEPS=0
for pkg in fastapi uvicorn sqlalchemy; do
    if ! $PYTHON_CMD -c "import $pkg" &> /dev/null; then
        MISSING_DEPS=1
        break
    fi
done

if [ $MISSING_DEPS -eq 1 ]; then
    echo -e "  ${YELLOW}! 正在安装依赖...${NC}"
    $PYTHON_CMD -m pip install -r requirements.txt -q
    if [ $? -ne 0 ]; then
        echo -e "  ${RED}✗ 依赖安装失败${NC}"
        echo ""
        echo "请尝试手动运行："
        echo "  $PYTHON_CMD -m pip install -r requirements.txt"
        echo ""
        read -p "按回车键退出..."
        exit 1
    fi
    echo -e "  ${GREEN}✓${NC} 依赖安装完成"
else
    echo -e "  ${GREEN}✓${NC} 依赖已就绪"
fi

# ============ 检查 .env 配置 ============
echo -e "${BLUE}[3/4]${NC} 检查配置文件..."

if [ -f ".env" ]; then
    if grep -q "DASHSCOPE_API_KEY\|QWEN_API_KEY" .env 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} API Key 已配置"
    else
        echo -e "  ${YELLOW}! .env 存在但未配置 API Key${NC}"
        echo -e "  ${YELLOW}  请在 .env 中添加：DASHSCOPE_API_KEY=你的密钥${NC}"
    fi
else
    echo -e "  ${YELLOW}! 未找到 .env 配置文件${NC}"
    echo -e "  ${YELLOW}  如需使用千问API，请创建 .env 并添加：DASHSCOPE_API_KEY=你的密钥${NC}"
fi

# ============ 检查端口 ============
echo -e "${BLUE}[4/4]${NC} 检查端口..."

PORT=${PORT:-8000}
if lsof -i :$PORT &> /dev/null; then
    echo -e "  ${YELLOW}! 端口 $PORT 已被占用${NC}"
    # 尝试查找空闲端口
    for p in 8001 8002 8003 8080 3000; do
        if ! lsof -i :$p &> /dev/null; then
            export PORT=$p
            echo -e "  ${GREEN}✓${NC} 将使用端口 $PORT"
            break
        fi
    done
else
    echo -e "  ${GREEN}✓${NC} 端口 $PORT 可用"
fi

# ============ 启动服务 ============
echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  启动成功！浏览器将自动打开...${NC}"
echo -e "${GREEN}  访问地址：http://127.0.0.1:${PORT}/${NC}"
echo -e "${GREEN}  按 Ctrl+C 可停止服务${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""

$PYTHON_CMD run.py

# 脚本结束后暂停
echo ""
echo -e "${YELLOW}服务已停止${NC}"
read -p "按回车键退出..."
