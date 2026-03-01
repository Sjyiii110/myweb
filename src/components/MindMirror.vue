<template>
  <div
    ref="containerRef"
    class="mind-mirror"
    :class="{ 'mind-mirror--deep': deepBreathMode }"
    :aria-label="`心镜：${emotionLabel}${deepBreathMode ? ' · 深度呼吸' : ''}`"
    role="img"
    @mousemove="onPointerMove"
    @mouseleave="onPointerLeave"
    @mousedown="onPointerDown"
    @mouseup="onPointerUp"
    @touchstart.passive="onTouchStart"
    @touchmove.passive="onPointerMove"
    @touchend="onPointerUp"
  >
    <canvas
      ref="canvasRef"
      class="mind-mirror__canvas"
      :width="width"
      :height="height"
    />
    <span class="mind-mirror__label">{{ emotionLabel }}</span>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import type { EmotionScores, MindState } from '@/types/emotion'
import {
  getMirrorHslFromNrc,
  getRippleHslaFromNrc,
  getEmotionColorFromNrc,
  getMirrorLayersFromNrc,
  type AppEmotionType,
} from '@/data/nrc-emotion-color'

// ========== 呼吸与涟漪配置（随情绪变化周期与幅度）==========
type BreathConfig = {
  basePulse: { period: number; opacityRange: [number, number]; scaleRange: [number, number] }
  layers: { layer1: number; layer2: number; layer3: number }
  flowPeriod: number
  /** 眼睛随呼吸扩张/收缩的幅度（0 = 不动，0.06 = 约 ±3%） */
  eyeBreathScale: number
}

const BREATH_CONFIG_DEFAULT: BreathConfig = {
  basePulse: { period: 10000, opacityRange: [0.78, 0.96], scaleRange: [0.97, 1.03] },
  layers: { layer1: 8000, layer2: 11000, layer3: 14000 },
  flowPeriod: 18000,
  eyeBreathScale: 0.06,
}

/** 按情绪返回呼吸配置：平静=深慢，喜悦=轻快，悲伤=沉缓，焦虑=浅快，混合=中性 */
function getBreathConfigForEmotion(emotion: AppEmotionType): BreathConfig {
  switch (emotion) {
    case 'calm':
      return {
        basePulse: { period: 12000, opacityRange: [0.8, 0.95], scaleRange: [0.96, 1.04] },
        layers: { layer1: 10000, layer2: 13000, layer3: 16000 },
        flowPeriod: 22000,
        eyeBreathScale: 0.05,
      }
    case 'joy':
      return {
        basePulse: { period: 7000, opacityRange: [0.82, 0.98], scaleRange: [0.98, 1.035] },
        layers: { layer1: 5500, layer2: 8000, layer3: 10000 },
        flowPeriod: 14000,
        eyeBreathScale: 0.07,
      }
    case 'sad':
      return {
        basePulse: { period: 14000, opacityRange: [0.72, 0.9], scaleRange: [0.96, 1.02] },
        layers: { layer1: 12000, layer2: 15000, layer3: 18000 },
        flowPeriod: 25000,
        eyeBreathScale: 0.04,
      }
    case 'anxious':
      return {
        basePulse: { period: 5000, opacityRange: [0.75, 0.94], scaleRange: [0.98, 1.025] },
        layers: { layer1: 4000, layer2: 6000, layer3: 7500 },
        flowPeriod: 11000,
        eyeBreathScale: 0.08,
      }
    case 'mixed':
    default:
      return BREATH_CONFIG_DEFAULT
  }
}

const MAX_RIPPLES = 8
const MAX_PARTICLES = 150
const PARTICLE_POOL_SIZE = 160

/** 应用内情绪类型，与 NRC 情绪-颜色数据集对应 */
type EmotionType = AppEmotionType

/** 情绪判定阈值：低于此值视为平静；主导情绪只需相对最高即可触发对应颜色 */
const EMOTION_DOMINANT_THRESHOLD = 0.28

function deriveEmotionType(scores?: EmotionScores | null): EmotionType {
  if (!scores) return 'calm'
  const { joy, sadness, anger, fear, calm } = scores
  const dominant = Math.max(joy, sadness, anger, fear, calm)
  if (dominant < EMOTION_DOMINANT_THRESHOLD) return 'calm'
  const who = [joy, sadness, anger, fear, calm] as const
  const countMax = who.filter((v) => v === dominant).length
  if (countMax > 1) return 'mixed'
  if (joy === dominant) return 'joy'
  if (sadness === dominant) return 'sad'
  if (fear === dominant) return 'anxious'
  if (anger === dominant) return 'anxious'
  if (calm === dominant) return 'calm'
  return 'mixed'
}

// ========== Ripple 对象池 ==========
class Ripple {
  x = 0
  y = 0
  radius = 0
  maxRadius = 80
  opacity = 0.7
  color = 'hsla(220, 50%, 65%, 0.7)'
  speed = 0.06
  alive = false

  reset(x: number, y: number, emotion: EmotionType) {
    this.x = x
    this.y = y
    this.radius = 0
    this.maxRadius = emotion === 'calm' ? 80 : emotion === 'anxious' ? 60 : 120
    this.opacity = 0.7
    this.color = getRippleHslaFromNrc(emotion)
    this.speed = emotion === 'anxious' ? 0.28 : emotion === 'calm' ? 0.2 : 0.24
    this.alive = true
  }

  update(): void {
    this.radius += this.speed
    if (this.radius >= this.maxRadius) {
      this.alive = false
      this.opacity = 0
      return
    }
    this.opacity = Math.max(0, 0.7 * (1 - this.radius / this.maxRadius))
  }
}

// ========== Particle 对象池 ==========
class Particle {
  x = 0
  y = 0
  /** 每个粒子有一个相位偏移，使呼吸效果有微小错开，更像星空 */
  phase = 0
  /** 基础半径（3~6） */
  baseRadius = 4
  /** 每个粒子的大小变化幅度（0.25~0.45），呼吸柔和 */
  sizeVariation = 0.35
  targetX = 0
  targetY = 0
  vx = 0
  vy = 0
  hue = 260
  alive = true

  reset(cx: number, cy: number, emotion: EmotionType) {
    const angle = Math.random() * Math.PI * 2
    const r = 20 + Math.random() * 80
    this.x = cx + Math.cos(angle) * r
    this.y = cy + Math.sin(angle) * r
    this.targetX = this.x
    this.targetY = this.y
    // 相位随机错开，让星星呼吸有层次感
    this.phase = Math.random() * Math.PI * 2
    // 每个粒子的基础大小有随机差异（3~6）
    this.baseRadius = 3 + Math.random() * 3
    // 大小变化幅度随机（0.25~0.45），呼吸柔和
    this.sizeVariation = 0.25 + Math.random() * 0.2
    this.applyEmotion(emotion)
    this.alive = true
  }

  /** 在整栏矩形内随机位置生成（用于心镜整栏光点） */
  resetInRect(w: number, h: number, emotion: EmotionType) {
    this.x = Math.random() * w
    this.y = Math.random() * h
    this.targetX = this.x
    this.targetY = this.y
    this.phase = Math.random() * Math.PI * 2
    this.baseRadius = 3 + Math.random() * 3
    this.sizeVariation = 0.25 + Math.random() * 0.2
    this.applyEmotion(emotion)
    this.alive = true
  }

  /** 仅更新颜色，不改变位置（避免每次输入时光点闪跳） */
  applyEmotion(emotion: EmotionType) {
    this.hue = getEmotionColorFromNrc(emotion).hsl.h
  }

  update(t: number, hoverX?: number, hoverY?: number) {
    if (hoverX != null && hoverY != null) {
      const dx = hoverX - this.x
      const dy = hoverY - this.y
      const dist = Math.hypot(dx, dy)
      if (dist < 180 && dist > 0) {
        this.targetX = this.x + (dx / dist) * 16
        this.targetY = this.y + (dy / dist) * 16
      }
    }
    this.x += (this.targetX - this.x) * 0.05
    this.y += (this.targetY - this.y) * 0.05
  }

  /** 获取与心镜呼吸同步的透明度（带个体相位偏移），呼吸柔和 */
  getOpacity(breathPhase: number): number {
    // breathPhase 是心镜的呼吸相位 0~1，加上个体相位偏移
    const individualPhase = breathPhase * Math.PI * 2 + this.phase
    // 透明度从 0.4 到 0.85，呼吸柔和
    return 0.4 + 0.45 * (0.5 + 0.5 * Math.sin(individualPhase))
  }

  /** 获取与心镜呼吸同步的半径（带个体相位偏移），像呼吸的星星 */
  getRadius(breathPhase: number): number {
    const individualPhase = breathPhase * Math.PI * 2 + this.phase
    // 呼吸时大小在 baseRadius * (1 - sizeVariation) ~ baseRadius * (1 + sizeVariation) 之间变化
    // 现在 sizeVariation 是 0.5~0.9，所以大小变化非常明显
    const breathScale = 1 + this.sizeVariation * Math.sin(individualPhase)
    return this.baseRadius * breathScale
  }
}

// ========== 组件 ==========
/** 心镜“眼睛”状态：用户说话=聚拢注视，AI 回应=轻微扩散，沉默=随机漂移 */
export type MirrorPhase = 'idle' | 'user' | 'assistant'

const props = withDefaults(
  defineProps<{
    diaryCount?: number
    emotionScores?: EmotionScores | null
    mindState?: MindState | null
    mirrorPhase?: MirrorPhase
  }>(),
  { diaryCount: 0, emotionScores: null, mindState: null, mirrorPhase: 'idle' }
)

const containerRef = ref<HTMLElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const width = ref(400)
const height = ref(300)

const emotionType = ref<EmotionType>('calm')
const emotionLabel = computed(() => {
  const l: Record<EmotionType, string> = {
    calm: '平静',
    joy: '喜悦',
    sad: '悲伤',
    anxious: '焦虑',
    mixed: '混合',
  }
  return l[emotionType.value] ?? '心镜'
})

const pointerX = ref<number | null>(null)
const pointerY = ref<number | null>(null)
const isHover = ref(false)
const deepBreathMode = ref(false)
let longPressTimer: ReturnType<typeof setTimeout> | null = null
let rafId = 0
let lastT = 0
let animTime = 0
let resizeObserver: ResizeObserver | null = null

let currentMirrorHue = 200
let currentMirrorSat = 48
let currentMirrorLight = 42
/** 情绪色直接过渡：从当前色线性过渡到目标色，时长（ms） */
const MIRROR_COLOR_TRANSITION_DURATION = 2400
let lastTargetEmotion: EmotionType | null = null
let transitionStartHue = 200
let transitionStartSat = 48
let transitionStartLight = 42
let transitionStartTime = 0

const ripplePool: Ripple[] = []
for (let i = 0; i < MAX_RIPPLES; i++) ripplePool.push(new Ripple())
const particlePool: Particle[] = []
for (let i = 0; i < PARTICLE_POOL_SIZE; i++) particlePool.push(new Particle())

let nextRippleIndex = 0
let particlesActive = 0
let mirrorCx = 0
/** 眼睛随光标的偏移量（平滑插值） */
let currentEyeOffsetX = 0
let currentEyeOffsetY = 0
const EYE_LOOK_LERP = 0.09
/** 眼睛神态（倾斜与形状）平滑过渡 */
let currentEyeTiltLeft = 0
let currentEyeTiltRight = 0
let currentEyeScaleRx = 1
let currentEyeScaleRy = 1
const EYE_EXPRESSION_LERP = 0.1
/** 眉毛神态：垂直抬起量（正=抬起，负=下垂），与眼睛同节奏平滑过渡 */
let currentBrowRaise = 0
/** 皱眉量（焦虑/生气时眉心下沉），0=无，1=明显皱眉 */
let currentBrowFurrow = 0
let mirrorCy = 0
let mirrorR = 0

let lastBlinkEndTime = 0
let nextBlinkDelay = 3.5
let blinkStartTime = 0

function spawnRipple(x: number, y: number) {
  const r = ripplePool[nextRippleIndex % MAX_RIPPLES]
  r.reset(x, y, emotionType.value)
  nextRippleIndex++
}

function initParticles() {
  mirrorCx = width.value / 2
  mirrorCy = height.value / 2
  mirrorR = Math.min(width.value, height.value) * 0.30
  particlesActive = Math.min(MAX_PARTICLES, 100 + Math.floor(50 * (props.mindState?.arousal ?? 0.3)))
  const w = width.value
  const h = height.value
  for (let i = 0; i < particlePool.length; i++) {
    const p = particlePool[i]
    if (i < particlesActive) {
      p.resetInRect(w, h, emotionType.value)
    } else {
      p.alive = false
    }
  }
}

/** 情绪变化时只更新光点的颜色与周期，不改变位置 */
function updateParticleStyle(emotion: EmotionType) {
  for (let i = 0; i < particlesActive; i++) {
    const p = particlePool[i]
    if (p.alive) p.applyEmotion(emotion)
  }
}

function draw(t: number) {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const w = width.value
  const h = height.value
  const speed = deepBreathMode.value ? 0.5 : 1
  animTime += (t - lastT) * speed
  lastT = t
  const tSlow = animTime

  ctx.clearRect(0, 0, w, h)

  mirrorCx = w / 2
  mirrorCy = h / 2
  mirrorR = Math.min(w, h) * 0.30

  // 镜面颜色：从当前色到目标色直接线性过渡（情绪变化时重新开始一段过渡）
  const targetHsl = getMirrorHslFromNrc(emotionType.value)
  const emotion = emotionType.value
  if (lastTargetEmotion !== emotion) {
    lastTargetEmotion = emotion
    transitionStartHue = currentMirrorHue
    transitionStartSat = currentMirrorSat
    transitionStartLight = currentMirrorLight
    transitionStartTime = tSlow
  }
  const elapsed = tSlow - transitionStartTime
  if (elapsed < MIRROR_COLOR_TRANSITION_DURATION) {
    const t = Math.min(1, elapsed / MIRROR_COLOR_TRANSITION_DURATION)
    let dh = (targetHsl.h - transitionStartHue + 360) % 360
    if (dh > 180) dh -= 360
    currentMirrorHue = (transitionStartHue + dh * t + 360) % 360
    currentMirrorSat = transitionStartSat + (targetHsl.s - transitionStartSat) * t
    currentMirrorLight = transitionStartLight + (targetHsl.l - transitionStartLight) * t
  } else {
    currentMirrorHue = targetHsl.h
    currentMirrorSat = targetHsl.s
    currentMirrorLight = targetHsl.l
  }

  const breathConfig = getBreathConfigForEmotion(emotionType.value)
  const { basePulse: emotionPulse, layers: _emotionLayers, flowPeriod: _emotionFlow, eyeBreathScale: _ } = breathConfig
  const { basePulse: defaultPulse, layers: defaultLayers, flowPeriod: defaultFlowPeriod } = BREATH_CONFIG_DEFAULT

  /** 呼吸与光晕漂移使用固定周期，避免切换情绪时相位/光晕突变、呼吸“从头开始” */
  const layer1 = Math.sin((tSlow / defaultLayers.layer1) * Math.PI * 2) * 0.5 + 0.5
  const layer2 = Math.sin((tSlow / defaultLayers.layer2) * Math.PI * 2) * 0.5 + 0.5
  const layer3 = Math.sin((tSlow / defaultLayers.layer3) * Math.PI * 2) * 0.5 + 0.5
  const breath = layer1 * 0.4 + layer2 * 0.4 + layer3 * 0.2
  const arousal = props.mindState?.arousal ?? 0.3
  const breathAmplitude = 0.12 + arousal * 0.08
  const [opMin, opMax] = emotionPulse.opacityRange
  const mirrorOpacity = opMin + (opMax - opMin) * (0.5 + breathAmplitude * Math.sin((tSlow / defaultPulse.period) * Math.PI * 2))
  const [scMin, scMax] = emotionPulse.scaleRange
  const scale = scMin + (scMax - scMin) * (0.5 + 0.5 * Math.sin((tSlow / defaultPulse.period) * Math.PI * 2))
  const glowRadius = 2 + 4 * Math.sin((tSlow / defaultPulse.period) * Math.PI * 2)

  /** 呼吸相位 0..1（吸高呼低），用于镜面高光与眼睛随呼吸缩放 */
  const breathPhase = 0.5 + 0.5 * Math.sin((tSlow / defaultPulse.period) * Math.PI * 2)

  const hoverScale = isHover.value ? 1.02 : 1
  const r = mirrorR * scale * hoverScale

  const flowPhase = (tSlow / defaultFlowPeriod) * Math.PI * 2
  const driftX = Math.sin(flowPhase) * w * 0.02
  const driftY = Math.cos(flowPhase * 0.7) * h * 0.015
  const gx = mirrorCx + driftX
  const gy = mirrorCy + driftY

  const ambientSat = Math.max(6, Math.min(18, currentMirrorSat * 0.2))
  const ambientL = Math.min(72, currentMirrorLight + 28) * 0.85
  const opacityOut = (a: number) => (a <= 0 ? 0 : Math.min(1, 0.15 + 0.85 * a))

  ctx.save()
  ctx.globalAlpha = opacityOut(mirrorOpacity * 0.9)
  const haloRadius = Math.hypot(w, h) * 0.65
  const ambient = ctx.createRadialGradient(gx, gy, 0, gx, gy, haloRadius)
  const centerColor = `hsla(${currentMirrorHue}, ${Math.min(32, ambientSat + 8)}%, ${ambientL}%, ${opacityOut(0.42)})`
  const t0 = Math.min(0.999, r / haloRadius)
  ambient.addColorStop(0, centerColor)
  ambient.addColorStop(t0, centerColor)
  ambient.addColorStop(t0 + (1 - t0) * 0.4, `hsla(${currentMirrorHue}, ${ambientSat}%, ${ambientL}%, ${opacityOut(0.26)})`)
  ambient.addColorStop(t0 + (1 - t0) * 0.7, `hsla(${currentMirrorHue}, ${ambientSat}%, ${ambientL}%, ${opacityOut(0.12)})`)
  ambient.addColorStop(1, 'hsla(0, 0%, 43%, 0)')
  ctx.fillStyle = ambient
  ctx.fillRect(0, 0, w, h)
  ctx.restore()

  const mirrorLayers = getMirrorLayersFromNrc(emotionType.value)
  const hue = currentMirrorHue
  const analogousLeft = (hue - 12 + 360) % 360
  const analogousRight = (hue + 14) % 360
  const l0 = Math.max(20, currentMirrorSat - 10)
  const l1 = currentMirrorLight
  const l2 = Math.max(10, currentMirrorLight - 12)
  const darkenInside = 0.7
  const l0D = l0 * darkenInside
  const l1D = l1 * darkenInside
  const l2D = l2 * darkenInside
  const opacityIn = (a: number) => (a <= 0 ? 0 : Math.min(1, 0.5 + 0.5 * a))

  ctx.save()
  ctx.globalAlpha = opacityIn(mirrorOpacity)
  const mainRadial = ctx.createRadialGradient(gx, gy, 0, gx, gy, r * 1.05)
  mainRadial.addColorStop(0, `hsla(${hue}, ${l0D}%, ${Math.min(55, (l1 + 18) * darkenInside)}%, ${opacityIn(mirrorLayers[2]?.alpha ?? 0.44)})`)
  mainRadial.addColorStop(0.35, `hsla(${hue}, ${currentMirrorSat}%, ${l1D}%, ${opacityIn(mirrorLayers[1]?.alpha ?? 0.36)})`)
  mainRadial.addColorStop(0.7, `hsla(${analogousRight}, ${l0D}%, ${(l2 + 8) * darkenInside}%, ${opacityIn(mirrorLayers[0]?.alpha ?? 0.22)})`)
  mainRadial.addColorStop(0.92, `hsla(${currentMirrorHue}, ${Math.max(16, currentMirrorSat - 4)}%, ${Math.max(15, l2D)}%, ${opacityIn((mirrorLayers[0]?.alpha ?? 0.22) * 0.5)})`)
  mainRadial.addColorStop(1, `hsla(${currentMirrorHue}, ${Math.max(12, currentMirrorSat - 6)}%, ${Math.max(13, l2D)}%, 0)`)
  ctx.fillStyle = mainRadial
  ctx.beginPath()
  ctx.arc(gx, gy, r * 0.98, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()

  const coreBreath = breathPhase
  ctx.save()
  ctx.globalAlpha = opacityIn((0.08 + 0.06 * coreBreath) * mirrorOpacity)
  const highlight = ctx.createRadialGradient(
    gx - r * 0.15,
    gy - r * 0.2,
    0,
    gx,
    gy,
    r * 0.5
  )
  highlight.addColorStop(0, `hsla(0, 0%, 69%, ${opacityIn(0.35)})`)
  highlight.addColorStop(0.5, `hsla(0, 0%, 64%, ${opacityIn(0.12)})`)
  highlight.addColorStop(1, 'hsla(0, 0%, 35%, 0)')
  ctx.fillStyle = highlight
  ctx.beginPath()
  ctx.arc(gx, gy, r * 0.92, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()

  ctx.save()
  const strokeSat = Math.max(18, currentMirrorSat - 12)
  ctx.strokeStyle = `hsla(${currentMirrorHue}, ${strokeSat}%, 41%, ${opacityIn(0.2 + 0.12 * breath)})`
  ctx.lineWidth = 1.5 + glowRadius * 0.3
  ctx.shadowColor = `hsla(${currentMirrorHue}, ${strokeSat}%, 46%, ${opacityIn(0.25)})`
  ctx.shadowBlur = 6 + glowRadius * 2
  ctx.beginPath()
  ctx.arc(gx, gy, r, 0, Math.PI * 2)
  ctx.stroke()
  ctx.restore()

  // 镜面眼睛：与球同中心 (gx,gy)，随呼吸轻微扩张/收缩
  const eyeCenterY = gy - r * 0.14
  const eyeSpacing = r * 0.28
  const eyeRadiusX = r * 0.065
  const eyeRadiusY = r * 0.14

  /** 眼睛随呼吸的缩放：吸时略大、呼时略小（与镜面呼吸同相位） */
  const eyeBreathMult = 1 + (breathPhase - 0.5) * 2 * breathConfig.eyeBreathScale

  const tSec = tSlow / 1000
  if (lastBlinkEndTime === 0 && blinkStartTime === 0) lastBlinkEndTime = tSec
  if (blinkStartTime === 0 && tSec >= lastBlinkEndTime + nextBlinkDelay) {
    blinkStartTime = tSec
  }
  let eyeScaleY = 1
  if (blinkStartTime > 0) {
    const elapsed = tSec - blinkStartTime
    if (elapsed < 0.07) eyeScaleY = 1 - (elapsed / 0.07) * 0.96
    else if (elapsed < 0.22) eyeScaleY = 0.04
    else if (elapsed < 0.32) eyeScaleY = 0.04 + ((elapsed - 0.22) / 0.1) * 0.96
    else {
      eyeScaleY = 1
      lastBlinkEndTime = blinkStartTime + 0.32
      nextBlinkDelay = 2.5 + Math.random() * 4
      blinkStartTime = 0
    }
  }
  let drawEyeRx = eyeRadiusX * eyeBreathMult
  let drawEyeRy = eyeRadiusY * eyeScaleY * eyeBreathMult

  /** 按情绪给眼睛与眉毛加神态：目标值平滑过渡 */
  const DEG = Math.PI / 180
  let targetTiltLeft = 0
  let targetTiltRight = 0
  let targetScaleRx = 1
  let targetScaleRy = 1
  let targetBrowRaise = 0
  let targetBrowFurrow = 0
  switch (emotionType.value) {
    case 'joy':
      targetTiltLeft = -14 * DEG
      targetTiltRight = 14 * DEG
      targetScaleRx = 1.02
      targetScaleRy = 0.9
      targetBrowRaise = 1.5
      break
    case 'sad':
      targetTiltLeft = 0
      targetTiltRight = 0
      targetScaleRx = 1.12
      targetScaleRy = 1.18
      targetBrowRaise = 0.5
      targetBrowFurrow = 1
      break
    case 'anxious':
      // 焦虑：眼睛微微向内倾斜，略微睁大，眉头轻皱
      targetTiltLeft = 6 * DEG
      targetTiltRight = -6 * DEG
      targetScaleRx = 1.0
      targetScaleRy = 1.08  // 眼睛略微睁大，表现警觉/不安
      targetBrowRaise = -0.6  // 眉毛轻微下压
      targetBrowFurrow = 0.6  // 眉头轻皱
      break
    case 'calm':
    case 'mixed':
    default:
      targetBrowFurrow = 0
      break
  }
  currentEyeTiltLeft += (targetTiltLeft - currentEyeTiltLeft) * EYE_EXPRESSION_LERP
  currentEyeTiltRight += (targetTiltRight - currentEyeTiltRight) * EYE_EXPRESSION_LERP
  currentEyeScaleRx += (targetScaleRx - currentEyeScaleRx) * EYE_EXPRESSION_LERP
  currentEyeScaleRy += (targetScaleRy - currentEyeScaleRy) * EYE_EXPRESSION_LERP
  currentBrowRaise += (targetBrowRaise - currentBrowRaise) * EYE_EXPRESSION_LERP
  currentBrowFurrow += (targetBrowFurrow - currentBrowFurrow) * EYE_EXPRESSION_LERP
  drawEyeRx *= currentEyeScaleRx
  drawEyeRy *= currentEyeScaleRy

  const eyeTiltLeft = currentEyeTiltLeft
  const eyeTiltRight = currentEyeTiltRight

  /** 眼睛在限定范围内随光标移动：范围与镜面半径成比例，无光标时平滑回中 */
  const eyeLookMaxX = r * 0.14
  const eyeLookMaxY = r * 0.12
  const halfW = w / 2
  const halfH = h / 2
  let targetEyeOffsetX = 0
  let targetEyeOffsetY = 0
  if (pointerX.value != null && pointerY.value != null && isHover.value) {
    const dx = (pointerX.value - gx) / halfW
    const dy = (pointerY.value - gy) / halfH
    targetEyeOffsetX = Math.max(-eyeLookMaxX, Math.min(eyeLookMaxX, dx * eyeLookMaxX))
    targetEyeOffsetY = Math.max(-eyeLookMaxY, Math.min(eyeLookMaxY, dy * eyeLookMaxY))
  }
  currentEyeOffsetX += (targetEyeOffsetX - currentEyeOffsetX) * EYE_LOOK_LERP
  currentEyeOffsetY += (targetEyeOffsetY - currentEyeOffsetY) * EYE_LOOK_LERP

  const eyeOffsetX = currentEyeOffsetX
  const eyeOffsetY = currentEyeOffsetY

  const browGap = r * 0.055
  const browHalfLen = drawEyeRx * 1.55
  const browArchBase = r * 0.034
  const browArchAmp = r * 0.11
  const browYOffset = -drawEyeRy - browGap
  const browThick = Math.max(1.5, r * 0.05)
  const furrowPx = currentBrowFurrow * r * 0.04

  ;[
    { cx: gx - eyeSpacing + eyeOffsetX, cy: eyeCenterY + eyeOffsetY, tilt: eyeTiltLeft, isLeft: true },
    { cx: gx + eyeSpacing + eyeOffsetX, cy: eyeCenterY + eyeOffsetY, tilt: eyeTiltRight, isLeft: false },
  ].forEach(({ cx, cy, tilt, isLeft }) => {
    const browY = cy + browYOffset
    const arch = browArchBase + currentBrowRaise * browArchAmp

    ctx.save()
    if (tilt !== 0) {
      ctx.translate(cx, cy)
      ctx.rotate(tilt)
      ctx.translate(-cx, -cy)
    }
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.beginPath()
    if (isLeft) {
      ctx.moveTo(cx - browHalfLen, browY)
      ctx.quadraticCurveTo(cx, browY - arch - furrowPx * 0.6, cx + browHalfLen, browY - furrowPx)
    } else {
      ctx.moveTo(cx - browHalfLen, browY - furrowPx)
      ctx.quadraticCurveTo(cx, browY - arch - furrowPx * 0.6, cx + browHalfLen, browY)
    }
    ctx.strokeStyle = 'rgba(255, 252, 248, 0.75)'
    ctx.lineWidth = browThick * 1.35
    ctx.stroke()
    ctx.strokeStyle = 'rgba(255, 252, 248, 0.94)'
    ctx.lineWidth = browThick
    ctx.stroke()
    ctx.restore()

    ctx.save()
    if (tilt !== 0) {
      ctx.translate(cx, cy)
      ctx.rotate(tilt)
      ctx.translate(-cx, -cy)
    }
    ctx.fillStyle = 'rgba(255, 252, 248, 0.96)'
    ctx.beginPath()
    ctx.ellipse(cx, cy, drawEyeRx, drawEyeRy, 0, 0, Math.PI * 2)
    ctx.fill()
    ctx.strokeStyle = `hsla(${currentMirrorHue}, ${Math.max(18, currentMirrorSat - 12)}%, 55%, 0.35)`
    ctx.lineWidth = 1
    ctx.stroke()
    ctx.restore()
  })

  for (const ripple of ripplePool) {
    if (!ripple.alive) continue
    ripple.update()
    if (!ripple.alive || ripple.radius <= 0 || ripple.opacity < 0.06) continue
    ctx.save()
    ctx.strokeStyle = ripple.color
    ctx.globalAlpha = ripple.opacity
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.arc(ripple.x, ripple.y, ripple.radius, 0, Math.PI * 2)
    ctx.stroke()
    ctx.restore()
  }

  const hx = pointerX.value ?? mirrorCx
  const hy = pointerY.value ?? mirrorCy
  for (let i = 0; i < particlesActive; i++) {
    const p = particlePool[i]
    if (!p.alive) continue
    p.update(tSlow, isHover.value ? hx : undefined, isHover.value ? hy : undefined)
    // 使用心镜呼吸相位 breathPhase（0~1），让星星与心镜同步呼吸
    const opacity = p.getOpacity(breathPhase)
    const radius = p.getRadius(breathPhase)
    ctx.save()
    // 星星效果：更强的光晕，随呼吸变化
    ctx.shadowColor = `hsla(${p.hue}, ${Math.min(60, currentMirrorSat + 20)}%, 70%, ${opacity * 0.8})`
    ctx.shadowBlur = radius * 2.5
    ctx.fillStyle = `hsla(${p.hue}, ${Math.min(55, currentMirrorSat + 16)}%, 85%, ${opacity})`
    ctx.beginPath()
    ctx.arc(p.x, p.y, radius, 0, Math.PI * 2)
    ctx.fill()
    ctx.restore()
  }

  rafId = requestAnimationFrame(draw)
}

function onPointerMove(e: MouseEvent | TouchEvent) {
  const t = 'touches' in e ? e.touches[0] : e
  if (!t) return
  const rect = containerRef.value?.getBoundingClientRect()
  if (!rect) return
  pointerX.value = (t.clientX - rect.left) * (width.value / rect.width)
  pointerY.value = (t.clientY - rect.top) * (height.value / rect.height)
  isHover.value = true
}

function onPointerLeave() {
  pointerX.value = null
  pointerY.value = null
  isHover.value = false
}

function onPointerDown(e: MouseEvent | TouchEvent) {
  const t = 'touches' in e ? e.touches[0] : e
  if (!t) return
  const rect = containerRef.value?.getBoundingClientRect()
  if (!rect) return
  const x = (t.clientX - rect.left) * (width.value / rect.width)
  const y = (t.clientY - rect.top) * (height.value / rect.height)
  spawnRipple(x, y)
  longPressTimer = setTimeout(() => {
    longPressTimer = null
    deepBreathMode.value = true
  }, 2000)
}

function onPointerUp() {
  if (longPressTimer) {
    clearTimeout(longPressTimer)
    longPressTimer = null
  }
}

function onTouchStart(e: TouchEvent) {
  if (e.touches.length > 0) {
    const t = e.touches[0]
    const rect = containerRef.value?.getBoundingClientRect()
    if (rect) {
      pointerX.value = (t.clientX - rect.left) * (width.value / rect.width)
      pointerY.value = (t.clientY - rect.top) * (height.value / rect.height)
      isHover.value = true
    }
  }
}

function resize() {
  if (!containerRef.value) return
  const rect = containerRef.value.getBoundingClientRect()
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  width.value = Math.round(rect.width * dpr)
  height.value = Math.round(rect.height * dpr)
  initParticles()
}

watch(
  () => [props.emotionScores, props.mindState],
  () => {
    const next = deriveEmotionType(props.emotionScores)
    emotionType.value = next
    updateParticleStyle(next)
  },
  { deep: true }
)

watch(deepBreathMode, (v) => {
  if (v) {
    const t = setTimeout(() => {
      deepBreathMode.value = false
    }, 15000)
    return () => clearTimeout(t)
  }
})

onMounted(() => {
  emotionType.value = deriveEmotionType(props.emotionScores)
  resize()
  initParticles()
  lastT = performance.now()
  animTime = lastT
  rafId = requestAnimationFrame(draw)
  resizeObserver = new ResizeObserver(resize)
  if (containerRef.value) resizeObserver.observe(containerRef.value)
})

onUnmounted(() => {
  cancelAnimationFrame(rafId)
  resizeObserver?.disconnect()
  if (longPressTimer) clearTimeout(longPressTimer)
})
</script>

<style scoped>
.mind-mirror {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 180px;
  border-radius: var(--radius);
  overflow: hidden;
  contain: layout style paint;
  cursor: pointer;
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  mix-blend-mode: normal;
  isolation: isolate;
}

.mind-mirror::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.06);
}

.mind-mirror--deep {
  animation: deep-breath-pulse 6s ease-in-out infinite;
}

@keyframes deep-breath-pulse {
  0%,
  100% {
    filter: brightness(0.98);
  }
  50% {
    filter: brightness(1.03);
  }
}

.mind-mirror__canvas {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  mix-blend-mode: normal;
}

.mind-mirror__label {
  position: absolute;
  bottom: 0.5rem;
  left: 50%;
  transform: translateX(-50%);
  font-size: 0.8rem;
  color: var(--color-text-muted);
  text-shadow: 0 0 8px rgba(0, 0, 0, 0.4), 0 1px 2px rgba(0, 0, 0, 0.5);
  pointer-events: none;
  z-index: 2;
}
</style>
