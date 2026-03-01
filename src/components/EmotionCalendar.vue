<template>
  <section class="emotion-calendar" role="region" aria-label="情绪日历">
    <h2 class="emotion-calendar__title">情绪日历</h2>
    <p class="emotion-calendar__hint">根据每天的对话，在日历上留下当天的小情绪表情。点击日期可查看当日对话记录。</p>
    <div class="emotion-calendar__header">
      <button
        type="button"
        class="emotion-calendar__nav"
        aria-label="上一月"
        @click="prevMonth"
      >
        ‹
      </button>
      <span class="emotion-calendar__month">{{ displayYear }}年{{ displayMonth }}月</span>
      <button
        type="button"
        class="emotion-calendar__nav"
        aria-label="下一月"
        @click="nextMonth"
      >
        ›
      </button>
    </div>
    <div class="emotion-calendar__weekdays">
      <span v-for="w in weekdays" :key="w" class="emotion-calendar__weekday">{{ w }}</span>
    </div>
    <div class="emotion-calendar__days">
      <template v-for="(cell, i) in calendarCells" :key="i">
        <span
          v-if="cell.empty"
          class="emotion-calendar__day emotion-calendar__day--empty"
        />
        <button
          v-else
          type="button"
          class="emotion-calendar__day"
          :class="{ 'emotion-calendar__day--mood': cell.info }"
          :data-day="cell.day"
          :aria-label="`查看 ${displayYear}年${displayMonth}月${cell.day}日 对话`"
          @click="openDayConversation(cell.day)"
        >
          {{ cell.day }}
          <span v-if="cell.info" class="emotion-calendar__emoji">{{ cell.info.emoji }}</span>
        </button>
      </template>
    </div>

    <!-- 当日对话记录弹层 -->
    <Teleport to="body">
      <div
        v-if="dayModalOpen"
        class="emotion-calendar__modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="day-modal-title"
        @click.self="dayModalOpen = false"
      >
        <div class="emotion-calendar__modal-backdrop" />
        <div class="emotion-calendar__modal-inner">
          <h2 id="day-modal-title" class="emotion-calendar__modal-title">
            {{ selectedDateLabel }} 对话记录
          </h2>
          <p v-if="dayMessages.length === 0" class="emotion-calendar__modal-empty">当日暂无对话记录。</p>
          <div v-else class="emotion-calendar__modal-messages">
            <div
              v-for="(msg, idx) in dayMessages"
              :key="idx"
              class="emotion-calendar__modal-msg"
              :class="msg.role === 'user' ? 'emotion-calendar__modal-msg--user' : 'emotion-calendar__modal-msg--assistant'"
            >
              <span class="emotion-calendar__modal-msg-role">{{ msg.role === 'user' ? '我' : '心镜' }}</span>
              <span class="emotion-calendar__modal-msg-time">{{ formatTime(msg.created_at) }}</span>
              <p class="emotion-calendar__modal-msg-content">{{ msg.content }}</p>
            </div>
          </div>
          <div class="emotion-calendar__modal-actions">
            <button
              v-if="dayMessages.length > 0"
              type="button"
              class="emotion-calendar__modal-btn"
              @click="saveDayConversation"
            >
              保存当日记录
            </button>
            <button type="button" class="emotion-calendar__modal-btn emotion-calendar__modal-btn--secondary" @click="dayModalOpen = false">
              关闭
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </section>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { getOrCreateSessionId } from '@/services/DeepOceanApi'
import { getMoodCalendar, getConversationByDate } from '@/services/DeepOceanApi'
import type { ConversationByDateMessage } from '@/services/DeepOceanApi'

const props = withDefaults(
  defineProps<{
    /** 聊天/日记变化后传入新值，日历会重新拉取当月情绪 */
    refreshTrigger?: number
  }>(),
  { refreshTrigger: 0 }
)

const weekdays = ['日', '一', '二', '三', '四', '五', '六']

/** 实时系统时间（每秒更新），用于日历始终显示正确“今天” */
const systemNow = ref(Date.now())
/** 用户手动切换的月份：非 null 时覆盖 systemNow 的年月 */
const userSelectedYear = ref<number | null>(null)
const userSelectedMonth = ref<number | null>(null)

const displayYear = computed(() => {
  if (userSelectedYear.value !== null) return userSelectedYear.value
  return new Date(systemNow.value).getFullYear()
})
const displayMonth = computed(() => {
  if (userSelectedMonth.value !== null) return userSelectedMonth.value
  return new Date(systemNow.value).getMonth() + 1
})

const datesData = ref<Record<string, { mood: string; emoji: string }>>({})
let systemDateSyncTimer: ReturnType<typeof setInterval> | null = null

const sessionId = getOrCreateSessionId()

const dayModalOpen = ref(false)
const selectedDateStr = ref('')
const dayMessages = ref<ConversationByDateMessage[]>([])

const selectedDateLabel = computed(() => {
  if (!selectedDateStr.value) return ''
  const [y, m, d] = selectedDateStr.value.split('-')
  return `${y}年${Number(m)}月${Number(d)}日`
})

async function loadMonth() {
  const res = await getMoodCalendar(sessionId, displayYear.value, displayMonth.value)
  datesData.value = res.dates || {}
}

const calendarCells = computed(() => {
  const year = displayYear.value
  const month = displayMonth.value
  const first = new Date(year, month - 1, 1)
  const last = new Date(year, month, 0)
  const firstWeekday = first.getDay()
  const totalDays = last.getDate()
  const dates = datesData.value
  const cells: Array<{ empty: true } | { empty: false; day: number; info?: { mood: string; emoji: string } }> = []
  for (let i = 0; i < firstWeekday; i++) cells.push({ empty: true })
  for (let d = 1; d <= totalDays; d++) {
    const key = String(d)
    const info = dates[key]
    cells.push({ empty: false, day: d, info })
  }
  return cells
})

async function openDayConversation(day: number) {
  const y = displayYear.value
  const m = displayMonth.value
  const dateStr = `${y}-${String(m).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  selectedDateStr.value = dateStr
  dayModalOpen.value = true
  dayMessages.value = []
  const res = await getConversationByDate(sessionId, dateStr)
  dayMessages.value = res.messages || []
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso)
    return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } catch {
    return ''
  }
}

function saveDayConversation() {
  if (dayMessages.value.length === 0) return
  const data = {
    date: selectedDateStr.value,
    messages: dayMessages.value,
    exportedAt: new Date().toISOString(),
  }
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `心镜对话_${selectedDateStr.value}.json`
  a.click()
  URL.revokeObjectURL(url)
}

function prevMonth() {
  const y = displayYear.value
  const m = displayMonth.value
  if (m === 1) {
    userSelectedYear.value = y - 1
    userSelectedMonth.value = 12
  } else {
    userSelectedYear.value = y
    userSelectedMonth.value = m - 1
  }
}

function nextMonth() {
  const y = displayYear.value
  const m = displayMonth.value
  if (m === 12) {
    userSelectedYear.value = y + 1
    userSelectedMonth.value = 1
  } else {
    userSelectedYear.value = y
    userSelectedMonth.value = m + 1
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'visible') {
    userSelectedYear.value = null
    userSelectedMonth.value = null
  }
}

watch([displayYear, displayMonth], loadMonth)
watch(() => props.refreshTrigger, loadMonth)
onMounted(() => {
  loadMonth()
  systemDateSyncTimer = setInterval(() => {
    systemNow.value = Date.now()
  }, 1000)
  document.addEventListener('visibilitychange', onVisibilityChange)
})
onUnmounted(() => {
  if (systemDateSyncTimer !== null) {
    clearInterval(systemDateSyncTimer)
    systemDateSyncTimer = null
  }
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

<style scoped>
.emotion-calendar {
  padding: 1rem;
  border-bottom: 1px solid var(--color-border);
}

.emotion-calendar__title {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 0.25rem;
  color: var(--color-text);
}

.emotion-calendar__hint {
  font-size: 0.8rem;
  color: var(--color-text-muted);
  margin-bottom: 0.75rem;
}

.emotion-calendar__header {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  margin-bottom: 0.75rem;
}

.emotion-calendar__nav {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 1.2rem;
  line-height: 1;
  cursor: pointer;
  transition: background var(--transition), border-color var(--transition);
}

.emotion-calendar__nav:hover {
  background: var(--color-border);
  border-color: var(--color-accent);
}

.emotion-calendar__month {
  font-size: 0.95rem;
  font-weight: 600;
  min-width: 6em;
  text-align: center;
}

.emotion-calendar__weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
  margin-bottom: 6px;
  font-size: 0.75rem;
  color: var(--color-text-muted);
  text-align: center;
}

.emotion-calendar__days {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 6px;
}

.emotion-calendar__day {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
  color: var(--color-text);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  cursor: pointer;
  transition: border-color var(--transition), background var(--transition);
}

.emotion-calendar__day:not(.emotion-calendar__day--empty):hover {
  border-color: var(--color-accent);
  background: var(--color-bg);
}

.emotion-calendar__day--empty {
  background: transparent;
  border-color: transparent;
  visibility: hidden;
}

.emotion-calendar__day--mood {
  border-color: var(--color-accent);
}

.emotion-calendar__emoji {
  font-size: 0.85rem;
  margin-top: 2px;
  line-height: 1;
}

/* 当日对话记录弹层 */
.emotion-calendar__modal {
  position: fixed;
  inset: 0;
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.emotion-calendar__modal-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
}

.emotion-calendar__modal-inner {
  position: relative;
  z-index: 1;
  max-width: 480px;
  max-height: 85vh;
  width: 100%;
  background: var(--color-surface);
  border-radius: var(--radius);
  border: 1px solid var(--color-border);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.emotion-calendar__modal-title {
  font-size: 1.1rem;
  font-weight: 600;
  margin-bottom: 0.75rem;
  color: var(--color-text);
}

.emotion-calendar__modal-empty {
  font-size: 0.9rem;
  color: var(--color-text-muted);
  margin: 0.5rem 0;
}

.emotion-calendar__modal-messages {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.emotion-calendar__modal-msg {
  padding: 0.6rem 0.75rem;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
  line-height: 1.5;
}

.emotion-calendar__modal-msg--user {
  background: rgba(124, 108, 247, 0.12);
  border: 1px solid rgba(124, 108, 247, 0.25);
}

.emotion-calendar__modal-msg--assistant {
  background: var(--color-bg);
  border: 1px solid var(--color-border);
}

.emotion-calendar__modal-msg-role {
  font-weight: 600;
  margin-right: 0.5rem;
  color: var(--color-text);
}

.emotion-calendar__modal-msg-time {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.emotion-calendar__modal-msg-content {
  margin: 0.35rem 0 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.emotion-calendar__modal-actions {
  display: flex;
  gap: 0.5rem;
  flex-shrink: 0;
}

.emotion-calendar__modal-btn {
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
  cursor: pointer;
  transition: background var(--transition);
}

.emotion-calendar__modal-btn:first-child {
  background: var(--color-accent);
  color: #fff;
  border: none;
}

.emotion-calendar__modal-btn--secondary {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}
</style>
