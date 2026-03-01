import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Message, EmotionScores, MindState } from '@/types/emotion'
import { getFallbackReply } from '@/services/QianwenService'
import {
  chat as deepOceanChat,
  getOrCreateSessionId,
  getAgeGroup,
  getDiaryList,
} from '@/services/DeepOceanApi'

/** 从用户/助手文本中抽取简单情绪关键词（演示用） */
function extractEmotionLabels(text: string): string[] {
  const map: Record<string, string[]> = {
    焦虑: ['焦虑', '紧张', '担心', '不安'],
    恐惧: ['恐惧', '害怕', '恐慌', '畏惧'],
    喜悦: ['开心', '高兴', '喜悦', '快乐', '幸福', '愉快'],
    矛盾: ['矛盾', '纠结', '犹豫', '复杂'],
    平静: ['平静', '放松', '安宁', '舒服'],
    愤怒: ['生气', '愤怒', '恼火', '烦躁', '气'],
    悲伤: ['难过', '悲伤', '伤心', '郁闷', '沮丧'],
    期待: ['期待', '盼望'],
    疲惫: ['累', '疲惫', '疲倦'],
  }
  const found: string[] = []
  for (const [label, keywords] of Object.entries(map)) {
    if (keywords.some((k) => text.includes(k))) found.push(label)
  }
  return found.length ? found : ['复杂感受']
}

/** 从情绪标签和文本生成简单五维分数（演示用） */
function simpleEmotionScores(labels: string[], text: string): EmotionScores {
  const base = { joy: 0.2, sadness: 0.2, anger: 0.2, fear: 0.2, calm: 0.2 }
  const len = text.length
  const intensity = Math.min(1, len / 30)
  for (const l of labels) {
    switch (l) {
      case '喜悦':
        base.joy = 0.3 + intensity * 0.5
        break
      case '悲伤':
        base.sadness = 0.3 + intensity * 0.5
        break
      case '愤怒':
        base.anger = 0.3 + intensity * 0.5
        break
      case '焦虑':
      case '恐惧':
        base.fear = 0.3 + intensity * 0.5
        break
      case '平静':
        base.calm = 0.3 + intensity * 0.5
        break
      case '矛盾':
        base.joy += 0.15
        base.sadness += 0.15
        base.anger += 0.1
        break
      default:
        break
    }
  }
  const sum = base.joy + base.sadness + base.anger + base.fear + base.calm
  const scale = 1 / Math.max(sum, 1)
  return {
    joy: Math.min(1, base.joy * scale * 1.2),
    sadness: Math.min(1, base.sadness * scale * 1.2),
    anger: Math.min(1, base.anger * scale * 1.2),
    fear: Math.min(1, base.fear * scale * 1.2),
    calm: Math.min(1, base.calm * scale * 1.2),
  }
}

/** 从情绪分数推导心象状态 */
function scoresToMindState(scores: EmotionScores, depth: number): MindState {
  const joy = scores.joy
  const neg = (scores.sadness + scores.anger + scores.fear) / 3
  const valence = (joy - neg + 1) / 2
  const arousal = Math.min(1, (scores.anger + scores.fear + joy) / 2)
  const complexity = Math.min(1, (scores.joy + scores.sadness + scores.anger) / 2)
  return {
    valence: Math.max(0, Math.min(1, valence)),
    arousal: Math.max(0, Math.min(1, arousal)),
    complexity: Math.max(0, Math.min(1, complexity)),
    depth: Math.max(0, Math.min(1, depth)),
  }
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref<Message[]>([])
  const mindState = ref<MindState>({
    valence: 0.5,
    arousal: 0.3,
    complexity: 0.2,
    depth: 0.2,
  })
  const emotionScores = ref<EmotionScores>({
    joy: 0.2,
    sadness: 0.2,
    anger: 0.2,
    fear: 0.2,
    calm: 0.2,
  })
  const trendData = ref<Array<{ time: number; valence: number }>>([])
  const emotionKeywords = ref<Array<{ word: string; weight: number }>>([])
  const mindEvolution = ref<Array<{ time: number; state: MindState }>>([])
  /** 日记条数，用于心镜三态展示（空之境 / 第一次铭刻 / 丰茂的心象） */
  const diaryCount = ref(0)

  const isLoading = ref(false)
  const typingMessageId = ref<string | null>(null)
  const typingContent = ref('')
  /** 最近一次千问 API 错误（用于界面提示） */
  const lastApiError = ref('')

  const detectedEmotions = computed(() => {
    const lastUser = [...messages.value].reverse().find((m) => m.role === 'user')
    if (!lastUser) return []
    return lastUser.emotionLabels ?? extractEmotionLabels(lastUser.content)
  })

  function addUserMessage(content: string) {
    const labels = extractEmotionLabels(content)
    const scores = simpleEmotionScores(labels, content)
    const depth = Math.min(1, messages.value.length / 10 * 0.3 + 0.2)
    const nextMind = scoresToMindState(scores, depth)
    mindState.value = nextMind
    emotionScores.value = scores
    trendData.value.push({ time: Date.now(), valence: nextMind.valence })
    mindEvolution.value.push({ time: Date.now(), state: { ...nextMind } })
    for (const l of labels) {
      const exist = emotionKeywords.value.find((e) => e.word === l)
      if (exist) exist.weight += 1
      else emotionKeywords.value.push({ word: l, weight: 1 })
    }
    const msg: Message = {
      id: 'u-' + Date.now(),
      role: 'user',
      content,
      timestamp: Date.now(),
      emotionScores: scores,
      emotionLabels: labels,
    }
    messages.value.push(msg)
  }

  function addAssistantMessage(content: string) {
    messages.value.push({
      id: 'a-' + Date.now(),
      role: 'assistant',
      content,
      timestamp: Date.now(),
    })
  }

  async function sendMessage(text: string) {
    addUserMessage(text)
    const assistantId = 'a-' + Date.now()
    messages.value.push({
      id: assistantId,
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    })
    typingMessageId.value = assistantId
    typingContent.value = ''
    isLoading.value = true

    const sessionId = getOrCreateSessionId()
    const ageGroup = getAgeGroup() || undefined
    const { data, error } = await deepOceanChat({
      session_id: sessionId,
      message: text,
      age_group: ageGroup || undefined,
    })

    isLoading.value = false
    if (data?.reply) {
      lastApiError.value = ''
      typewriterEffect(assistantId, data.reply)
      await loadDiaryCount()
    } else {
      lastApiError.value = error || '对话服务未返回内容'
      const fallback = getFallbackReply(text, detectedEmotions.value)
      const idx = messages.value.findIndex((m) => m.id === assistantId)
      if (idx !== -1) messages.value[idx].content = fallback
      typingMessageId.value = null
      typingContent.value = ''
    }
  }

  async function loadDiaryCount() {
    const sessionId = getOrCreateSessionId()
    const list = await getDiaryList(sessionId)
    diaryCount.value = list.length
  }

  function typewriterEffect(messageId: string, fullText: string, speed = 30) {
    let i = 0
    const tick = () => {
      if (i < fullText.length) {
        typingContent.value = fullText.slice(0, i + 1)
        i += 1
        setTimeout(tick, speed)
      } else {
        const idx = messages.value.findIndex((m) => m.id === messageId)
        if (idx !== -1) messages.value[idx].content = fullText
        typingMessageId.value = null
        typingContent.value = ''
      }
    }
    tick()
  }

  function emotionForMessage(msg: Message): EmotionScores | undefined {
    return msg.emotionScores
  }

  function reset() {
    messages.value = []
    mindState.value = { valence: 0.5, arousal: 0.3, complexity: 0.2, depth: 0.2 }
    emotionScores.value = { joy: 0.2, sadness: 0.2, anger: 0.2, fear: 0.2, calm: 0.2 }
    trendData.value = []
    emotionKeywords.value = []
    mindEvolution.value = []
    isLoading.value = false
    typingMessageId.value = null
    typingContent.value = ''
    lastApiError.value = ''
    loadDiaryCount()
  }

  return {
    messages,
    mindState,
    emotionScores,
    trendData,
    emotionKeywords,
    mindEvolution,
    diaryCount,
    isLoading,
    typingMessageId,
    typingContent,
    lastApiError,
    detectedEmotions,
    addUserMessage,
    addAssistantMessage,
    sendMessage,
    emotionForMessage,
    loadDiaryCount,
    reset,
  }
})
