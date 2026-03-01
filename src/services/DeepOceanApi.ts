/**
 * 心镜 - 深海回声 FastAPI 后端接口封装
 * 用于情绪日历、情绪便利贴、对话、日记
 */

const STORAGE_KEY_SESSION = 'xinjing_session_id'
const STORAGE_KEY_AGE = 'xinjing_age_group'

export function getOrCreateSessionId(): string {
  let sid = localStorage.getItem(STORAGE_KEY_SESSION)
  if (!sid) {
    sid = crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`
    localStorage.setItem(STORAGE_KEY_SESSION, sid)
  }
  return sid
}

export function getAgeGroup(): string {
  return localStorage.getItem(STORAGE_KEY_AGE) || ''
}

export function setAgeGroup(age: string): void {
  localStorage.setItem(STORAGE_KEY_AGE, age)
}

export interface ChatPayload {
  session_id: string
  message: string
  creature?: string
  age_group?: string
}

export interface ChatResponse {
  reply: string
  mood_tag: string
  diary_id: number
}

export async function chat(payload: ChatPayload): Promise<{ data?: ChatResponse; error?: string }> {
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    if (!res.ok) {
      const text = await res.text()
      return { error: text || `HTTP ${res.status}` }
    }
    const data = (await res.json()) as ChatResponse
    return { data }
  } catch (e) {
    return { error: e instanceof Error ? e.message : '网络异常' }
  }
}

export interface MoodCalendarResponse {
  year: number
  month: number
  dates: Record<string, { mood: string; emoji: string }>
}

export async function getMoodCalendar(
  sessionId: string,
  year: number,
  month: number
): Promise<MoodCalendarResponse> {
  const params = new URLSearchParams({
    session_id: sessionId,
    year: String(year),
    month: String(month),
  })
  const res = await fetch(`/api/mood-calendar?${params}`)
  if (!res.ok) return { year, month, dates: {} }
  return res.json()
}

export interface EncouragementResponse {
  text: string
  source: 'conversation' | 'default'
}

export async function getEncouragement(
  sessionId: string,
  dateStr: string
): Promise<EncouragementResponse> {
  const params = new URLSearchParams({ session_id: sessionId, date_str: dateStr })
  const res = await fetch(`/api/encouragement?${params}`)
  if (!res.ok) return { text: '今天也要对自己好一点～', source: 'default' }
  return res.json()
}

export interface DiaryEntry {
  id: number
  created_at: string
  bot_key: string
  content: string
  mood_tag: string | null
}

export async function getDiaryList(sessionId: string): Promise<DiaryEntry[]> {
  const res = await fetch(`/api/diary?session_id=${encodeURIComponent(sessionId)}`)
  if (!res.ok) return []
  return res.json()
}

export interface ConversationByDateMessage {
  role: string
  content: string
  created_at: string
  mood_tag?: string | null
}

export interface ConversationByDateResponse {
  date: string
  messages: ConversationByDateMessage[]
}

export async function getConversationByDate(
  sessionId: string,
  dateStr: string
): Promise<ConversationByDateResponse> {
  const params = new URLSearchParams({
    session_id: sessionId,
    date: dateStr,
  })
  const res = await fetch(`/api/conversation-by-date?${params}`)
  if (!res.ok) return { date: dateStr, messages: [] }
  return res.json()
}
