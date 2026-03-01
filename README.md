# 心境 · 心理AI智能体

**本项目所有开发与修改均在「心境」文件夹内完成。** 后端与前端源码均在此目录。

- **后端**：项目根目录（`app.py`、`run.py`、`qwen_api.py`、`database.py` 等）
- **前端源码**：`frontend/` 目录（Vue 3 + TypeScript，心镜界面、情绪日历、便利贴、对话等）
- **前端构建产物**：`static/frontend/`（由 `frontend/` 执行 build 后生成，供后端直接提供页面）

---

## 快速开始

### 1. 后端：安装依赖并运行

```bash
cd 心境
pip install -r requirements.txt
```

在根目录创建 `.env` 文件（可选）：

```
DASHSCOPE_API_KEY=你的通义千问_key
COZE_API_KEY=你的_coze_key
```

启动后端：

```bash
python run.py
```

浏览器会打开 `http://127.0.0.1:8000/`，即心镜界面。

### 2. 前端：开发与构建

**安装依赖（首次或 package.json 变更时）：**

```bash
cd 心境/frontend
npm install
```

**开发模式**（热更新，需同时运行后端 8000 端口）：

```bash
cd 心境/frontend
npm run dev
```

访问 `http://localhost:5173/`，前端会代理 `/api` 到 `http://localhost:8000`。

**构建并更新页面**（将最新前端打包到 `static/frontend/`，供后端直接服务）：

```bash
cd 心境/frontend
npm run build
```

构建完成后，直接运行 `python run.py`，访问 `http://127.0.0.1:8000/` 即可看到最新界面。

---

## 目录结构

```
心境/
├── app.py              # FastAPI 入口，API + 提供心镜 SPA
├── run.py              # 启动脚本
├── qwen_api.py         # 通义千问 / 心镜人格
├── database.py         # 数据库模型
├── requirements.txt
├── .env                # 环境变量（勿提交）
├── static/
│   └── frontend/       # 前端构建产物（index.html + assets/）
├── templates/          # 旧版 HTML 模板（备用）
├── frontend/           # 前端源码（在此修改界面与心镜）
│   ├── src/
│   │   ├── components/ # 心镜、日历、便利贴、对话等
│   │   ├── views/
│   │   ├── stores/
│   │   └── ...
│   ├── package.json
│   ├── vite.config.ts  # build 输出到 ../static/frontend
│   └── docs/           # 心镜视觉配置说明
└── README.md           # 本说明
```

---

## 修改与协作约定

- **后端**：直接改根目录下的 `app.py`、`qwen_api.py`、`database.py` 等。
- **前端**：所有界面、心镜视觉、情绪日历、便利贴、对话逻辑均在 `frontend/src/` 下修改（如 `frontend/src/components/MindMirror.vue`、`frontend/src/views/HomeView.vue`）。
- **心镜配置**：呼吸参数、情绪颜色等见 `frontend/docs/mind-mirror-config.md`。
- 修改前端后，在 `frontend/` 下执行 `npm run build`，再运行 `python run.py` 即可在 8000 端口看到更新。