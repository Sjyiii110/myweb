import os
import threading
import webbrowser

import uvicorn


def _load_env() -> None:
    """加载项目根目录 .env：有 python-dotenv 则用，否则简单解析 KEY=VALUE。"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        return
    except ImportError:
        pass
    # 未安装 python-dotenv 时，手动读取 .env
    root = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(root, ".env")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and "=" in line and not line.startswith("#"):
                    key, _, value = line.partition("=")
                    key, value = key.strip(), value.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = value


# 启动前加载 .env，使 DASHSCOPE_API_KEY / QWEN_API_KEY 生效
_load_env()


def _open_browser_once(url: str) -> None:
    """
    uvicorn --reload 会起子进程/重复导入，做一次性保护，避免打开多个标签页。
    """
    flag = os.environ.get("DEEP_OCEAN_OPENED_BROWSER", "")
    if flag == "1":
        return
    os.environ["DEEP_OCEAN_OPENED_BROWSER"] = "1"
    webbrowser.open(url)


def main() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    url = f"http://{host}:{port}/"

    # 稍微延迟一下，等服务起来再打开网页
    threading.Timer(1.0, _open_browser_once, args=(url,)).start()

    uvicorn.run("app:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    main()

