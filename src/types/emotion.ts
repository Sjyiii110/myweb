/** 五维情绪：喜悦、悲伤、愤怒、恐惧、平静 */
export type EmotionDimension = 'joy' | 'sadness' | 'anger' | 'fear' | 'calm'

export interface EmotionScores {
  joy: number
  sadness: number
  anger: number
  fear: number
  calm: number
}

/** 心象状态：效价、激活度、复杂度、深度 */
export interface MindState {
  valence: number      // 0-1，消极→积极
  arousal: number      // 0-1，平和→强烈
  complexity: number   // 0-1，单纯→混合
  depth: number        // 0-1，简单几何→分形
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: number
  emotionScores?: EmotionScores
  emotionLabels?: string[]
}

export interface ChatExport {
  version: string
  exportedAt: string
  messages: Array<{
    role: string
    content: string
    timestamp: number
    emotionLabels?: string[]
  }>
  mindEvolution: Array<{ time: number; state: MindState }>
}
