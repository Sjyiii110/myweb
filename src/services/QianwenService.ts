/**
 * 心镜 - 通义千问情感对话 API 服务
 * 使用环境变量保护 API 密钥，OpenAI 兼容接口，情感专用 prompt，错误与降级策略
 */

import type { MindState } from '@/types/emotion'

const EMOTION_AI_PROMPT = (currentMindState: string, detectedEmotions: string) => `你是心理AI"心镜"，一个通过"心象"可视化情感的数字伙伴。

你的回应必须：
1. 先共情确认："我感受到你话中的[情绪关键词]..."
2. 不急于给建议，先帮助用户观察情绪
3. 使用意象引导："如果这种感受有颜色/形状..."
4. 回应简洁（150字内），留出反思空间
5. 偶尔询问身体感受或意象联想

当前心象状态：${currentMindState}
检测到的情绪标签：${detectedEmotions}`

export interface QianwenMessage {
  role: 'system' | 'user' | 'assistant'
  content: string
}

export interface QianwenChatOptions {
  messages: QianwenMessage[]
  currentMindState?: MindState
  detectedEmotions?: string[]
  apiKey?: string
  baseUrl?: string
  model?: string
}

export interface QianwenResponse {
  content: string
  usage?: { prompt_tokens: number; completion_tokens: number }
  error?: string
}

function getApiBase(): string {
  if (import.meta.env.VITE_USE_PROXY === 'true') {
    return '' // 使用 Vite 代理 /api/qwen
  }
  return import.meta.env.VITE_QIANWEN_API_BASE ?? 'https://dashscope.aliyuncs.com/compatible-mode/v1'
}

function getChatUrl(base: string): string {
  return base ? `${base.replace(/\/$/, '')}/chat/completions` : '/api/qwen/chat/completions'
}

function formatMindState(state?: MindState): string {
  if (!state) return '未知'
  const v = state.valence > 0.5 ? '偏积极' : '偏消极'
  const a = state.arousal > 0.5 ? '较强烈' : '较平和'
  const c = state.complexity > 0.5 ? '较复杂' : '较单纯'
  const d = state.depth > 0.5 ? '较深入' : '较浅'
  return `效价${v}、激活度${a}、复杂度${c}、深度${d}`
}

/**
 * 调用通义千问（OpenAI 兼容）对话
 * 上下文记忆 + 情绪状态通过 system 注入
 */
export async function chatWithQianwen(options: QianwenChatOptions): Promise<QianwenResponse> {
  const {
    messages,
    currentMindState,
    detectedEmotions = [],
    apiKey,
    baseUrl,
    model = 'qwen-plus',
  } = options

  const base = baseUrl ?? getApiBase()
  const url = getChatUrl(base)
  const key = apiKey ?? (typeof import.meta !== 'undefined' && (import.meta as any).env?.VITE_QIANWEN_API_KEY)
  const needAuth = !base.startsWith('/') // 直连需要 key，代理则后端带 key

  const systemContent = EMOTION_AI_PROMPT(
    formatMindState(currentMindState),
    detectedEmotions.length ? detectedEmotions.join('、') : '暂无'
  )

  const apiMessages: QianwenMessage[] = [
    { role: 'system', content: systemContent },
    ...messages,
  ]

  const body = {
    model,
    messages: apiMessages.map((m) => ({ role: m.role, content: m.content })),
    max_tokens: 256,
    temperature: 0.8,
  }

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (needAuth && key) {
    headers['Authorization'] = `Bearer ${key}`
  }

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 8000) // 8s 超时

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
      signal: controller.signal,
    })
    clearTimeout(timeout)

    if (!res.ok) {
      const errText = await res.text()
      let errMsg = `API 错误 ${res.status}`
      try {
        const errJson = JSON.parse(errText) as Record<string, unknown>
        const msg =
          (errJson.error as { message?: string })?.message ??
          (errJson.message as string) ??
          (errJson.msg as string) ??
          (errJson.error as string)
        const code = (errJson.code as string) ?? (errJson.error as { code?: string })?.code
        if (msg) errMsg = code ? `[${code}] ${msg}` : String(msg)
        else if (errText.length) errMsg = errText.slice(0, 300)
      } catch {
        if (errText.length) errMsg = errText.slice(0, 300)
      }
      return { content: '', error: errMsg }
    }

    const data = await res.json()
    const content = data.choices?.[0]?.message?.content ?? ''
    const usage = data.usage
    return { content: content.trim(), usage }
  } catch (e) {
    clearTimeout(timeout)
    if (e instanceof Error) {
      if (e.name === 'AbortError') return { content: '', error: '请求超时，请稍后再试' }
      return { content: '', error: e.message || '网络异常' }
    }
    return { content: '', error: '未知错误' }
  }
}

/**
 * 降级：无 API 时的预设回复（演示/离线）
 */
export function getFallbackReply(userText: string, detectedEmotions: string[]): string {
  const labels = detectedEmotions.length ? detectedEmotions.join('、') : '复杂感受'
  return `我感受到你话中的${labels}。如果这种感受有颜色，你觉得会是什么？先不急着找答案，只是感受一下。`
}
