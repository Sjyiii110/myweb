import os
import random
import uuid
from datetime import datetime, date
from typing import Dict, List, Optional

from fastapi import FastAPI, Depends, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

from qwen_api import QwenChat
from database import (
    init_db,
    get_db,
    UserSession,
    ConversationMessage,
    DiaryEntry,
)


app = FastAPI(title="心镜 · 心理AI智能体")

# 心境 SPA 前端（融合版）：静态资源
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FRONTEND_DIR = os.path.join(_BASE_DIR, "static", "frontend")
_FRONTEND_INDEX = os.path.join(_FRONTEND_DIR, "index.html")
if os.path.isdir(os.path.join(_FRONTEND_DIR, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(_FRONTEND_DIR, "assets")), name="spa_assets")

# 原深海回声静态文件（保留，供旧链接或资源）
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 初始化数据库表
init_db()

# 使用通义千问作为大模型后端
qwen_client = QwenChat()


class ChatRequest(BaseModel):
    session_id: str
    message: str
    creature: Optional[str] = None  # 可选，不传则统一使用心镜（单一对话伙伴）
    age_group: Optional[str] = None  # 小学生 / 中学生 / 大学生 / 打工人


class ChatResponse(BaseModel):
    reply: str
    mood_tag: str
    diary_id: int


class RoleChatRequest(BaseModel):
    role_id: str
    message: str


class RoleChatResponse(BaseModel):
    reply: str


def simple_mood_analyze(text: str) -> str:
    """
    非严格情绪分析：简单根据关键词打标签，实际项目可接入情绪识别模型。
    """
    negative_keywords = ["难过", "伤心", "崩溃", "压力", "烦", "焦虑", "抑郁", "累", "讨厌"]
    positive_keywords = ["开心", "高兴", "激动", "幸福", "快乐"]

    if any(k in text for k in negative_keywords):
        return "低落"
    if any(k in text for k in positive_keywords):
        return "愉悦"
    return "平静"


def ensure_session(db: Session, session_id: str, age_group: Optional[str]) -> UserSession:
    """
    保证用户 session 在数据库中存在，便于统计与个性化设置。
    """
    from sqlalchemy import select

    q = select(UserSession).where(UserSession.session_id == session_id)
    user = db.scalars(q).first()
    if user:
        # 如果之前没记录年龄段，而这次带上了，则补全
        if age_group and not user.age_group:
            user.age_group = age_group
            db.commit()
            db.refresh(user)
        return user

    user = UserSession(session_id=session_id, age_group=age_group)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# 心境 SPA 入口：根路径及前端路由均返回心境界面
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """首页：心镜 SPA（融合心境 + 深海回声 API）。"""
    if os.path.isfile(_FRONTEND_INDEX):
        return FileResponse(_FRONTEND_INDEX, media_type="text/html")
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/chat", response_class=HTMLResponse)
@app.get("/diary", response_class=HTMLResponse)
async def spa_pages(request: Request):
    """/chat、/diary 由心境 SPA 前端路由处理。"""
    if os.path.isfile(_FRONTEND_INDEX):
        return FileResponse(_FRONTEND_INDEX, media_type="text/html")
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_bot(payload: ChatRequest, db: Session = Depends(get_db)):
    """
    心镜对话接口：统一使用心镜人格，无需选择水母/海龟/海豚。
    读取该 session 的历史记录构造 history，调用大模型并保存消息与日记。
    """
    # 1. 用户 & 会话信息
    ensure_session(db, payload.session_id, payload.age_group)

    # 统一使用心镜人格，不再区分水母/海龟/海豚
    bot_key = "jellyfish"

    # 2. 构造 history：仅取「当天」的对话，保证同一天内连贯、新一天为新对话；取最近 N 条再按时间正序
    from sqlalchemy import select, desc

    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    q = (
        select(ConversationMessage)
        .where(
            ConversationMessage.session_id == payload.session_id,
            ConversationMessage.bot_key == bot_key,
            ConversationMessage.created_at >= today_start,
        )
        .order_by(desc(ConversationMessage.created_at))
        .limit(30)
    )
    history_msgs: List[ConversationMessage] = list(db.scalars(q))
    history_msgs.reverse()
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in history_msgs
    ]

    # 3. 调用通义千问（根据 bot_key 切换人格提示词）
    reply_text = qwen_client.chat(
        bot_key=bot_key,
        user_input=payload.message,
        conversation_id=payload.session_id,
        history=history,
    )

    # 4. 情绪标签
    mood_tag = simple_mood_analyze(payload.message + " " + reply_text)

    # 5. 入库：对话记录
    user_msg = ConversationMessage(
        session_id=payload.session_id,
        bot_key=bot_key,
        role="user",
        content=payload.message,
        mood_tag=mood_tag,
    )
    bot_msg = ConversationMessage(
        session_id=payload.session_id,
        bot_key=bot_key,
        role="assistant",
        content=reply_text,
        mood_tag=mood_tag,
    )
    db.add(user_msg)
    db.add(bot_msg)
    db.commit()

    # 6. 自动生成当次对话的日记摘要
    diary_content = (
        f"【时间】{datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"【心镜】\n"
        f"【我想说】{payload.message}\n"
        f"【Ta 的回应】{reply_text}"
    )
    diary = DiaryEntry(
        session_id=payload.session_id,
        bot_key=bot_key,
        content=diary_content,
        mood_tag=mood_tag,
    )
    db.add(diary)
    db.commit()
    db.refresh(diary)

    return ChatResponse(reply=reply_text, mood_tag=mood_tag, diary_id=diary.id)


# ===== 情绪日历 & 情绪便利贴 =====

MOOD_EMOJI: Dict[str, str] = {
    "低落": "🌧️",
    "愉悦": "☀️",
    "平静": "😌",
}

DEFAULT_ENCOURAGEMENTS: List[str] = [
    "即使今天没有倾诉，也别忘了你值得被温柔以待。",
    "今天没有和海底伙伴聊天也没关系，明天可以再来扔一只漂流瓶～",
    "你已经在很努力地生活了，记得对自己好一点。",
    "偶尔的沉默也是被允许的，等你准备好了，我们都在这里。",
    "今天的小小一步，都是明天的勇气。",
    "你并不孤单，深海里有温柔在等你。",
    "休息一下也没关系，明天又是新的一天。",
    "你已经做得很好了，给自己一个拥抱吧。",
]


@app.get("/api/mood-calendar")
async def get_mood_calendar(
    session_id: str,
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    """
    按月份返回有对话的日期及当天情绪标签与对应小表情，供首页情绪日历展示。
    返回格式：{ "dates": { "1": { "mood": "愉悦", "emoji": "☀️" }, "15": { ... } } }
    """
    from sqlalchemy import func, select

    # 当月第一天与下月第一天（用于区间）
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    start_str = start.isoformat()
    end_str = end.isoformat()

    # 按 date(created_at) 分组，取当天最后一条日记的 mood_tag（先按日期倒序，再去重取第一条）
    q = (
        select(
            func.date(DiaryEntry.created_at).label("day_date"),
            DiaryEntry.mood_tag,
        )
        .where(
            DiaryEntry.session_id == session_id,
            func.date(DiaryEntry.created_at) >= start_str,
            func.date(DiaryEntry.created_at) < end_str,
        )
        .order_by(DiaryEntry.created_at.desc())
    )
    rows = db.execute(q).all()

    # 每个日期只保留一条（当天最后一条）
    seen: Dict[str, str] = {}
    for row in rows:
        day_date = row[0]
        mood_tag = (row[1] or "平静").strip()
        if day_date and len(str(day_date)) >= 10:
            s = str(day_date)
            day_num = s.split("-")[2].lstrip("0") or "0"
            if day_num not in seen:
                seen[day_num] = mood_tag

    dates_obj: Dict[str, Dict[str, str]] = {}
    for d, mood in seen.items():
        dates_obj[d] = {"mood": mood, "emoji": MOOD_EMOJI.get(mood, "😌")}
    return {"year": year, "month": month, "dates": dates_obj}


@app.get("/api/encouragement")
async def get_encouragement(
    session_id: str,
    date_str: str,
    db: Session = Depends(get_db),
):
    """
    情绪便利贴内容：若当天有对话则根据对话生成鼓励语，否则返回随机正面语。
    返回：{ "text": "...", "source": "conversation" | "default" }
    """
    from sqlalchemy import desc, select

    try:
        target = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        target = date.today()
    start = datetime.combine(target, datetime.min.time())
    end = datetime.combine(target, datetime.max.time())

    q = (
        select(DiaryEntry)
        .where(
            DiaryEntry.session_id == session_id,
            DiaryEntry.created_at >= start,
            DiaryEntry.created_at <= end,
        )
        .order_by(desc(DiaryEntry.created_at))
        .limit(1)
    )
    entry = db.execute(q).scalars().first()

    if entry:
        mood = entry.mood_tag or "平静"
        emoji = MOOD_EMOJI.get(mood, "😌")
        text = f"今天你和心镜聊了聊，情绪是{mood} {emoji}，记得对自己温柔一点～"
        return {"text": text, "source": "conversation"}
    text = random.choice(DEFAULT_ENCOURAGEMENTS)
    return {"text": text, "source": "default"}


@app.get("/api/diary")
async def list_diaries(session_id: str, db: Session = Depends(get_db)):
    """
    查询当前 session 的历史日记。
    """
    from sqlalchemy import select, desc

    q = (
        select(DiaryEntry)
        .where(DiaryEntry.session_id == session_id)
        .order_by(desc(DiaryEntry.created_at))
    )
    records: List[DiaryEntry] = list(db.scalars(q))
    return [
        {
            "id": d.id,
            "created_at": d.created_at.isoformat(),
            "bot_key": d.bot_key,
            "content": d.content,
            "mood_tag": d.mood_tag,
        }
        for d in records
    ]


@app.get("/api/conversation-by-date")
async def get_conversation_by_date(
    session_id: str,
    date_str: str,
    db: Session = Depends(get_db),
):
    """
    按日期查询当日对话记录，供情绪日历点击「查看当日对话」使用。
    返回：{ "date": "yyyy-mm-dd", "messages": [ { "role": "user"|"assistant", "content": "...", "created_at": "..." } ] }
    """
    from sqlalchemy import select, asc

    try:
        target = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return {"date": date_str, "messages": []}
    day_start = datetime.combine(target, datetime.min.time())
    day_end = datetime.combine(target, datetime.max.time())

    q = (
        select(ConversationMessage)
        .where(
            ConversationMessage.session_id == session_id,
            ConversationMessage.created_at >= day_start,
            ConversationMessage.created_at <= day_end,
        )
        .order_by(asc(ConversationMessage.created_at))
    )
    msgs: List[ConversationMessage] = list(db.scalars(q))
    return {
        "date": date_str,
        "messages": [
            {
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.isoformat(),
                "mood_tag": msg.mood_tag,
            }
            for msg in msgs
        ],
    }


# ===== 共情角色（碎念板块） =====

EMPATHY_ROLES = {
    "shell_girl": {
        "name": "捡贝壳的女孩",
        "story": "总觉得自己不够好，喜欢把不开心藏在海风里。",
        "style": "温柔、有点自卑但努力治愈自己。",
    },
    "night_shift_turtle": {
        "name": "熬夜搬砖的海龟",
        "story": "每天都在加班的海龟，外表憨厚，内心也会偷偷难过。",
        "style": "憨厚、爱自嘲，希望有人陪他唠嗑。",
    },
    "lonely_dolphin": {
        "name": "社恐海豚",
        "story": "看起来很会说笑话，其实在线下很怕主动社交。",
        "style": "幽默却敏感，擅长用玩笑化解尴尬。",
    },
}


@app.get("/api/roles")
async def list_roles():
    """
    返回可选的共情虚拟角色列表。
    """
    return [
        {"id": rid, "name": info["name"], "story": info["story"], "style": info["style"]}
        for rid, info in EMPATHY_ROLES.items()
    ]


@app.post("/api/roles/chat", response_model=RoleChatResponse)
async def chat_with_role(payload: RoleChatRequest):
    """
    与虚拟角色进行简单的“碎念”对话。
    这里不额外调用大模型，只做风格化回复示例，便于快速落地。
    如果后续需要更强的代入感，可在此处接入大模型 + 角色设定。
    """
    role = EMPATHY_ROLES.get(payload.role_id)
    if not role:
        return RoleChatResponse(reply="我还没在海底找到这个小伙伴，要不先跟水母聊聊？")

    base = (
        f"我是{role['name']}，\n"
        f"其实我也常常这样想：{role['story']}\n\n"
        f"听你说「{payload.message}」，我有点想抱抱你。\n"
        f"在我的世界里，我会这样对自己说：\n"
        f"—— {role['style']} 的我，会先允许自己难过一会儿，然后慢慢往海浪里扔掉一点点压力。\n"
        f"你也可以试着给自己一点耐心，好吗？"
    )
    return RoleChatResponse(reply=base)


# 心境 SPA 前端路由回退（须放在所有 /api 路由之后）
@app.get("/{path:path}", response_class=HTMLResponse)
async def spa_fallback(path: str):
    """未匹配的 GET（如 /xxx）返回心境 SPA，由前端路由处理。"""
    if path.startswith("api/") or path.startswith("api"):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Not Found")
    if os.path.isfile(_FRONTEND_INDEX):
        return FileResponse(_FRONTEND_INDEX, media_type="text/html")
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="心镜前端未部署")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

