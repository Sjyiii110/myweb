<template>
  <div class="emotion-dashboard" role="region" aria-label="情绪分析仪表盘">
    <section class="emotion-dashboard__section" aria-labelledby="radar-title">
      <h2 id="radar-title" class="emotion-dashboard__title">情绪雷达</h2>
      <p class="emotion-dashboard__section-hint">当前对话中五维情绪（喜悦、悲伤、愤怒、恐惧、平静）的分布。</p>
      <div class="emotion-dashboard__radar-wrap" ref="radarWrapRef">
        <canvas ref="radarRef" aria-hidden="true"></canvas>
      </div>
      <p class="emotion-dashboard__hint">喜悦、悲伤、愤怒、恐惧、平静</p>
    </section>

    <section class="emotion-dashboard__section" aria-labelledby="trend-title">
      <h2 id="trend-title" class="emotion-dashboard__title">情感趋势</h2>
      <p class="emotion-dashboard__section-hint">基于对话历史的情感效价变化，从左到右为时间顺序。</p>
      <div class="emotion-dashboard__trend" ref="trendRef">
        <div
          v-for="(point, i) in trendPoints"
          :key="i"
          class="emotion-dashboard__trend-point"
          :style="trendPointStyle(point)"
          :title="`${formatTrendTime(point.time)} 效价 ${(point.valence * 100).toFixed(0)}%`"
        />
      </div>
      <button
        type="button"
        class="emotion-dashboard__interpret-btn"
        aria-label="查看解读"
        @click="showTrendInterpret = !showTrendInterpret"
      >
        {{ showTrendInterpret ? '收起解读' : '查看解读' }}
      </button>
      <p v-if="showTrendInterpret" class="emotion-dashboard__interpret-text">{{ trendInterpretText }}</p>
    </section>

    <section class="emotion-dashboard__section" aria-labelledby="cloud-title">
      <h2 id="cloud-title" class="emotion-dashboard__title">情感词云</h2>
      <p class="emotion-dashboard__section-hint">从对话中提取的情绪相关词，字号越大出现越多。</p>
      <div class="emotion-dashboard__cloud" ref="cloudRef">
        <span
          v-for="item in keywordCloud"
          :key="item.word"
          class="emotion-dashboard__cloud-word"
          :style="{ fontSize: item.size + 'rem', opacity: item.opacity }"
        >
          {{ item.word }}
        </span>
      </div>
    </section>

    <section class="emotion-dashboard__section" aria-labelledby="evolution-title">
      <h2 id="evolution-title" class="emotion-dashboard__title">心象进化</h2>
      <p class="emotion-dashboard__section-hint">左侧心象会随对话情绪实时变化，此处为每次对话后的心象快照。</p>
      <div class="emotion-dashboard__evolution" ref="evolutionRef">
        <div
          v-for="(step, i) in mindEvolutionSteps"
          :key="i"
          class="emotion-dashboard__evolution-step"
          :style="evolutionStepStyle(step)"
        >
          <span class="emotion-dashboard__evolution-label">{{ step.label }}</span>
          <span class="emotion-dashboard__evolution-dot" :style="{ background: step.color }" />
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import {
  Chart,
  RadarController,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
  type ChartConfiguration,
} from 'chart.js'
import type { EmotionScores, MindState } from '@/types/emotion'

Chart.register(RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend)

const props = withDefaults(
  defineProps<{
    emotionScores: EmotionScores
    trendData?: Array<{ time: number; valence: number }>
    emotionKeywords?: Array<{ word: string; weight: number }>
    mindEvolution?: Array<{ time: number; state: MindState }>
  }>(),
  {
    trendData: () => [],
    emotionKeywords: () => [],
    mindEvolution: () => [],
  }
)

const radarRef = ref<HTMLCanvasElement | null>(null)
const radarWrapRef = ref<HTMLElement | null>(null)
const trendRef = ref<HTMLElement | null>(null)
const cloudRef = ref<HTMLElement | null>(null)
const evolutionRef = ref<HTMLElement | null>(null)
const showTrendInterpret = ref(false)

let chartInstance: Chart<'radar'> | null = null
let resizeObserver: ResizeObserver | null = null

const radarData = computed(() => ({
  labels: ['喜悦', '悲伤', '愤怒', '恐惧', '平静'],
  values: [
    props.emotionScores.joy,
    props.emotionScores.sadness,
    props.emotionScores.anger,
    props.emotionScores.fear,
    props.emotionScores.calm,
  ],
}))

const trendPoints = computed(() => {
  const list = [...props.trendData].sort((a, b) => a.time - b.time)
  if (list.length === 0) return [{ time: Date.now(), valence: 0.5 }]
  return list
})

const trendInterpretText = computed(() => {
  const points = trendPoints.value
  const words = props.emotionKeywords.slice(0, 5).map((w) => w.word)
  if (points.length <= 1 && words.length === 0) return '多聊几句后，这里会显示基于对话的情感趋势与关键词解读。'
  const avgValence = points.reduce((s, p) => s + p.valence, 0) / points.length
  const mainMood = avgValence > 0.6 ? '偏积极' : avgValence < 0.4 ? '偏低落' : '较平稳'
  const lastValence = points.length ? points[points.length - 1].valence : 0.5
  const trend = points.length >= 2 && lastValence > points[points.length - 2].valence ? '有所上升' : points.length >= 2 && lastValence < points[points.length - 2].valence ? '有所回落' : ''
  const wordPart = words.length ? `你常提到的情绪词有：${words.join('、')}。` : ''
  return `本段对话中情绪整体${mainMood}，最近一点${trend || '较稳定'}。${wordPart}`
})

const keywordCloud = computed(() => {
  const words = props.emotionKeywords.slice(0, 20)
  const maxW = Math.max(1, ...words.map((w) => w.weight))
  return words.map((w) => ({
    word: w.word,
    size: 0.75 + (w.weight / maxW) * 0.9,
    opacity: 0.6 + (w.weight / maxW) * 0.4,
  }))
})

const mindEvolutionSteps = computed(() => {
  const steps = props.mindEvolution.slice(-8)
  if (steps.length === 0) return [{ label: '初始', color: 'hsl(200, 50%, 50%)', state: null as MindState | null }]
  return steps.map((s, i) => {
    const h = 120 + (1 - s.state.valence) * 240
    return {
      label: `对话 ${i + 1}`,
      color: `hsl(${h}, 50%, 50%)`,
      state: s.state,
      time: s.time,
    }
  })
})

function trendPointStyle(point: { time: number; valence: number }) {
  const total = trendPoints.value.length
  const idx = trendPoints.value.indexOf(point)
  const x = total <= 1 ? 50 : (idx / (total - 1)) * 100
  const y = 100 - point.valence * 100
  return {
    left: `${x}%`,
    top: `${y}%`,
    background: `hsl(${120 + (1 - point.valence) * 240}, 55%, 50%)`,
  }
}

function evolutionStepStyle(step: { label: string; color: string; state: MindState | null }) {
  return { borderColor: step.color }
}

function formatTrendTime(ts: number) {
  return new Date(ts).toLocaleTimeString('zh-CN', { minute: '2-digit', second: '2-digit' })
}

function initRadar() {
  const canvas = radarRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  if (chartInstance) chartInstance.destroy()
  const config: ChartConfiguration<'radar'> = {
    type: 'radar',
    data: {
      labels: radarData.value.labels,
      datasets: [
        {
          label: '当前情绪',
          data: radarData.value.values,
          backgroundColor: 'rgba(124, 108, 247, 0.25)',
          borderColor: 'rgb(124, 108, 247)',
          borderWidth: 2,
          pointBackgroundColor: 'rgb(124, 108, 247)',
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          min: 0,
          max: 1,
          ticks: { stepSize: 0.2 },
        },
      },
      plugins: {
        legend: { display: false },
      },
    },
  }
  chartInstance = new Chart(ctx, config)
}

function resizeRadar() {
  chartInstance?.resize()
}

watch(
  () => props.emotionScores,
  () => {
    if (chartInstance && radarData.value) {
      chartInstance.data.datasets[0].data = radarData.value.values
      chartInstance.update('none')
    }
  },
  { deep: true }
)

onMounted(() => {
  initRadar()
  resizeRadar()
  resizeObserver = new ResizeObserver(resizeRadar)
  if (radarWrapRef.value) resizeObserver.observe(radarWrapRef.value)
})

onUnmounted(() => {
  resizeObserver?.disconnect()
  chartInstance?.destroy()
})
</script>

<style scoped>
.emotion-dashboard {
  display: grid;
  gap: 1rem;
  padding: 1rem;
  overflow-y: auto;
}

.emotion-dashboard__section {
  background: var(--color-surface);
  border-radius: var(--radius);
  padding: 1rem;
  border: 1px solid var(--color-border);
}

.emotion-dashboard__title {
  font-size: 0.95rem;
  font-weight: 600;
  margin-bottom: 0.75rem;
  color: var(--color-text);
}

.emotion-dashboard__radar-wrap {
  position: relative;
  width: 100%;
  min-height: 200px;
}

.emotion-dashboard__radar-wrap canvas {
  display: block;
  max-height: 260px;
}

.emotion-dashboard__hint {
  font-size: 0.8rem;
  color: var(--color-text-muted);
  margin-top: 0.5rem;
}

.emotion-dashboard__section-hint {
  font-size: 0.75rem;
  color: var(--color-text-muted);
  margin-bottom: 0.5rem;
  line-height: 1.4;
}

.emotion-dashboard__interpret-btn {
  margin-top: 0.5rem;
  padding: 0.25rem 0.5rem;
  font-size: 0.8rem;
  color: var(--color-accent);
  background: transparent;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.emotion-dashboard__interpret-btn:hover {
  background: var(--color-surface);
}

.emotion-dashboard__interpret-text {
  margin-top: 0.5rem;
  font-size: 0.85rem;
  color: var(--color-text-muted);
  line-height: 1.5;
}

.emotion-dashboard__trend {
  position: relative;
  height: 120px;
  background: var(--color-bg);
  border-radius: var(--radius-sm);
}

.emotion-dashboard__trend-point {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  transition: left 0.3s ease, top 0.3s ease;
}

.emotion-dashboard__cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  min-height: 60px;
}

.emotion-dashboard__cloud-word {
  color: var(--color-text);
  transition: transform var(--transition);
}

.emotion-dashboard__cloud-word:hover {
  transform: scale(1.1);
}

.emotion-dashboard__evolution {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.emotion-dashboard__evolution-step {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.35rem 0.6rem;
  border-radius: var(--radius-sm);
  border: 2px solid var(--color-border);
  transition: border-color var(--transition);
}

.emotion-dashboard__evolution-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
</style>
