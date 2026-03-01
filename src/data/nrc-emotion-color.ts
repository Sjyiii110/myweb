/**
 * NRC Emotion Lexicon & Colour-Emotion Association Dataset
 *
 * 视觉升级：饱和度普遍降低 30%-50%，明度提高，每情绪 2-3 层透明度 + 邻近色渐变
 * 质感方向：通透、氤氲、温润、薄纱感、光晕（避免塑料感、油漆填色）
 */

export type NrcEmotionId =
  | 'anger'
  | 'anticipation'
  | 'disgust'
  | 'fear'
  | 'joy'
  | 'sadness'
  | 'surprise'
  | 'trust'
  | 'calm'
  | 'mixed'

/** 单层颜色：用于多层渐变（外层最透，内层稍实） */
export interface ColorLayer {
  hsl: { h: number; s: number; l: number }
  alpha: number
}

export interface EmotionColorEntry {
  id: NrcEmotionId
  label: string
  /** 主色 HSL（饱和度已降、明度已提，用于插值与兼容） */
  hsl: { h: number; s: number; l: number }
  /** 涟漪/高亮用 HSLA（柔和、略透） */
  hsla: string
  /** 2-3 层透明度：外层最透，内层稍实 */
  layers: ColorLayer[]
  /** 邻近色色相偏移（度），用于径向渐变：主色 + 邻近色 1 + 邻近色 2，如喜悦 [0, 15, -10] => 黄、浅橙、米白向 */
  analogousHues: [number, number, number]
}

/** 饱和度乘数（适度降低，保持可见度） */
const SAT_SCALE = 0.7
/** 明度提升（略轻但不发白） */
const LIFT = 8

function soft(h: number, s: number, l: number): { h: number; s: number; l: number } {
  return {
    h,
    s: Math.round(Math.max(0, Math.min(100, s * SAT_SCALE))),
    l: Math.round(Math.max(0, Math.min(100, l + LIFT))),
  }
}

export const NRC_EMOTION_COLOR_DATASET: Record<NrcEmotionId, EmotionColorEntry> = {
  anger: {
    id: 'anger',
    label: '愤怒',
    hsl: soft(0, 72, 48),
    hsla: `hsla(${soft(0, 72, 48).h}, ${soft(0, 72, 48).s}%, ${soft(0, 72, 48).l}%, 0.9)`,
    layers: [
      { hsl: soft(0, 40, 55), alpha: 0.58 },
      { hsl: soft(0, 50, 50), alpha: 0.74 },
      { hsl: soft(0, 72, 48), alpha: 0.88 },
    ],
    analogousHues: [0, 12, -8],
  },
  anticipation: {
    id: 'anticipation',
    label: '期待',
    hsl: soft(32, 85, 52),
    hsla: `hsla(32, ${soft(32, 85, 52).s}%, ${soft(32, 85, 52).l}%, 0.9)`,
    layers: [
      { hsl: soft(32, 45, 62), alpha: 0.56 },
      { hsl: soft(32, 55, 58), alpha: 0.72 },
      { hsl: soft(32, 85, 52), alpha: 0.86 },
    ],
    analogousHues: [32, 42, 22],
  },
  disgust: {
    id: 'disgust',
    label: '厌恶',
    hsl: soft(120, 35, 42),
    hsla: `hsla(120, ${soft(120, 35, 42).s}%, ${soft(120, 35, 42).l}%, 0.88)`,
    layers: [
      { hsl: soft(120, 25, 55), alpha: 0.56 },
      { hsl: soft(120, 30, 50), alpha: 0.72 },
      { hsl: soft(120, 35, 42), alpha: 0.84 },
    ],
    analogousHues: [120, 105, 135],
  },
  fear: {
    id: 'fear',
    label: '恐惧',
    hsl: soft(260, 45, 22),
    hsla: `hsla(260, ${soft(260, 45, 22).s}%, ${soft(260, 45, 22).l}%, 0.88)`,
    layers: [
      { hsl: soft(260, 28, 38), alpha: 0.6 },
      { hsl: soft(260, 35, 32), alpha: 0.76 },
      { hsl: soft(260, 45, 22), alpha: 0.88 },
    ],
    analogousHues: [260, 248, 272],
  },
  joy: {
    id: 'joy',
    label: '喜悦',
    hsl: soft(48, 88, 55),
    hsla: `hsla(48, ${soft(48, 88, 55).s}%, ${soft(48, 88, 55).l}%, 0.9)`,
    layers: [
      { hsl: soft(55, 35, 78), alpha: 0.54 },
      { hsl: soft(50, 50, 72), alpha: 0.72 },
      { hsl: soft(48, 88, 55), alpha: 0.86 },
    ],
    analogousHues: [48, 38, 58],
  },
  sadness: {
    id: 'sadness',
    label: '悲伤',
    hsl: soft(218, 55, 38),
    hsla: `hsla(218, ${soft(218, 55, 38).s}%, ${soft(218, 55, 38).l}%, 0.9)`,
    layers: [
      { hsl: soft(218, 32, 52), alpha: 0.56 },
      { hsl: soft(218, 42, 48), alpha: 0.74 },
      { hsl: soft(218, 55, 38), alpha: 0.86 },
    ],
    analogousHues: [218, 205, 230],
  },
  surprise: {
    id: 'surprise',
    label: '惊讶',
    hsl: soft(52, 90, 62),
    hsla: `hsla(52, ${soft(52, 90, 62).s}%, ${soft(52, 90, 62).l}%, 0.9)`,
    layers: [
      { hsl: soft(52, 40, 75), alpha: 0.56 },
      { hsl: soft(52, 55, 70), alpha: 0.72 },
      { hsl: soft(52, 90, 62), alpha: 0.84 },
    ],
    analogousHues: [52, 42, 62],
  },
  trust: {
    id: 'trust',
    label: '信任',
    hsl: soft(205, 55, 48),
    hsla: `hsla(205, ${soft(205, 55, 48).s}%, ${soft(205, 55, 48).l}%, 0.9)`,
    layers: [
      { hsl: soft(205, 32, 60), alpha: 0.56 },
      { hsl: soft(205, 42, 56), alpha: 0.72 },
      { hsl: soft(205, 55, 48), alpha: 0.86 },
    ],
    analogousHues: [205, 192, 218],
  },
  calm: {
    id: 'calm',
    label: '平静',
    hsl: soft(200, 48, 42),
    hsla: `hsla(200, ${soft(200, 48, 42).s}%, ${soft(200, 48, 42).l}%, 0.9)`,
    layers: [
      { hsl: soft(200, 28, 58), alpha: 0.58 },
      { hsl: soft(200, 38, 52), alpha: 0.74 },
      { hsl: soft(200, 48, 42), alpha: 0.86 },
    ],
    analogousHues: [200, 188, 212],
  },
  mixed: {
    id: 'mixed',
    label: '混合',
    hsl: soft(272, 48, 48),
    hsla: `hsla(272, ${soft(272, 48, 48).s}%, ${soft(272, 48, 48).l}%, 0.9)`,
    layers: [
      { hsl: soft(272, 28, 58), alpha: 0.56 },
      { hsl: soft(272, 38, 54), alpha: 0.72 },
      { hsl: soft(272, 48, 48), alpha: 0.84 },
    ],
    analogousHues: [272, 258, 286],
  },
}

export type AppEmotionType = 'calm' | 'joy' | 'sad' | 'anxious' | 'mixed'

const APP_TO_NRC: Record<AppEmotionType, NrcEmotionId> = {
  calm: 'calm',
  joy: 'joy',
  sad: 'sadness',
  anxious: 'anger',
  mixed: 'mixed',
}

export function getEmotionColorFromNrc(emotion: AppEmotionType): EmotionColorEntry {
  const nrcId = APP_TO_NRC[emotion]
  return NRC_EMOTION_COLOR_DATASET[nrcId] ?? NRC_EMOTION_COLOR_DATASET.calm
}

export function getMirrorHslFromNrc(emotion: AppEmotionType): { h: number; s: number; l: number } {
  return getEmotionColorFromNrc(emotion).hsl
}

export function getRippleHslaFromNrc(emotion: AppEmotionType): string {
  return getEmotionColorFromNrc(emotion).hsla
}

/** 镜面多层 + 邻近色信息（用于径向渐变与呼吸） */
export function getMirrorLayersFromNrc(emotion: AppEmotionType): EmotionColorEntry['layers'] {
  return getEmotionColorFromNrc(emotion).layers
}

export function getAnalogousHuesFromNrc(emotion: AppEmotionType): [number, number, number] {
  return getEmotionColorFromNrc(emotion).analogousHues
}
