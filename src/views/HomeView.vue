<template>
  <div class="home">
    <header class="home__header" role="banner">
      <h1 class="home__title">心镜</h1>
      <p class="home__subtitle">心理AI · 心象可视化</p>
      <div class="home__actions">
        <button
          type="button"
          class="home__btn home__btn--secondary"
          aria-label="演示模式"
          @click="showDemoModal = true"
        >
          演示模式
        </button>
        <button
          v-if="hasMessages"
          type="button"
          class="home__btn home__btn--secondary"
          aria-label="导出报告 PNG"
          @click="exportDashboardPng"
        >
          导出报告 PNG
        </button>
        <button
          v-if="hasMessages"
          type="button"
          class="home__btn home__btn--secondary"
          aria-label="重新开始"
          @click="handleReset"
        >
          重新开始
        </button>
      </div>
    </header>

    <!-- 对话服务异常时提示 -->
    <div v-if="chat.lastApiError" class="home__api-error" role="alert">
      <span>对话服务异常：{{ chat.lastApiError }}</span>
      <button type="button" class="home__api-error-dismiss" aria-label="关闭" @click="chat.lastApiError = ''">×</button>
    </div>

    <div class="home__layout">
      <aside class="home__mind" aria-label="心象可视化">
        <MindMirror
          :diary-count="chat.diaryCount"
          :emotion-scores="chat.emotionScores"
          :mind-state="chat.mindState"
          :mirror-phase="mirrorPhase"
        />
      </aside>
      <main class="home__chat" aria-label="对话区域">
        <ChatInterface
          :messages="chat.messages"
          :is-loading="chat.isLoading"
          :typing-message-id="chat.typingMessageId"
          :typing-content="chat.typingContent"
          :emotion-for-message="chat.emotionForMessage"
          @send="onUserSend"
          @export-chat="handleExportChat"
        />
      </main>
      <aside class="home__dashboard" aria-label="情绪分析">
        <EmotionCalendar :refresh-trigger="chat.diaryCount" />
        <StickyNotes />
        <div class="home__dashboard-radar-wrap">
          <EmotionDashboard
            :emotion-scores="chat.emotionScores"
            :trend-data="chat.trendData"
            :emotion-keywords="chat.emotionKeywords"
            :mind-evolution="chat.mindEvolution"
          />
        </div>
      </aside>
    </div>

    <!-- 快速上手引导 -->
    <div v-if="showGuide" class="home__guide" role="dialog" aria-label="使用引导">
      <div class="home__guide-inner">
        <h2>欢迎使用心镜</h2>
        <p>在下方输入框写下此刻的感受，或点击快捷情绪标签、参考示例短语。</p>
        <p>左侧心象会随对话情绪实时变化；右侧有情绪雷达、情感趋势（可点「查看解读」）、情感词云与心象进化，帮助你看清情绪变化。</p>
        <button type="button" class="home__btn home__btn--primary" @click="showGuide = false">
          开始体验
        </button>
      </div>
    </div>

    <!-- 演示模式：3 个预设场景 -->
    <div v-if="showDemoModal" class="home__modal" role="dialog" aria-labelledby="demo-title" aria-modal="true">
      <div class="home__modal-inner">
        <h2 id="demo-title">演示场景</h2>
        <p class="home__modal-hint">选择预设场景快速体验（焦虑 / 喜悦 / 矛盾）</p>
        <div class="home__demo-cards">
          <button
            v-for="scene in demoScenes"
            :key="scene.id"
            type="button"
            class="home__demo-card"
            @click="loadDemoScene(scene)"
          >
            <span class="home__demo-card-title">{{ scene.title }}</span>
            <span class="home__demo-card-desc">{{ scene.desc }}</span>
          </button>
        </div>
        <button type="button" class="home__btn home__btn--secondary" @click="showDemoModal = false">
          关闭
        </button>
      </div>
    </div>

    <!-- 功能说明与交互指引 -->
    <div class="home__judge-guide" role="complementary" aria-label="功能说明">
      <details class="home__judge-details">
        <summary>功能说明与使用指引</summary>
        <ul>
          <li><strong>左侧心象</strong>：随对话情绪实时变化颜色、光效与粒子，是内心的镜像。</li>
          <li><strong>情绪日历</strong>：每天对话会在日历上留下情绪表情；点击某日可查看当日对话记录，并可「保存当日记录」导出。</li>
          <li><strong>情感趋势</strong>：基于对话历史的情感效价变化曲线，点击「查看解读」可看简短回顾。</li>
          <li><strong>情感词云</strong>：从对话中提取的情绪相关词，字号越大出现越频繁。</li>
          <li><strong>心象进化</strong>：每次对话后的心象快照，可看到情绪如何随时间变化。</li>
          <li>输入框下方有快捷情绪标签与示例短语，可直接点击或参考后输入。</li>
          <li>演示模式可加载预设场景（焦虑/喜悦/矛盾）快速体验。</li>
        </ul>
      </details>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import MindMirror from '@/components/MindMirror.vue'
import type { MirrorPhase } from '@/components/MindMirror.vue'
import ChatInterface from '@/components/ChatInterface.vue'
import EmotionDashboard from '@/components/EmotionDashboard.vue'
import EmotionCalendar from '@/components/EmotionCalendar.vue'
import StickyNotes from '@/components/StickyNotes.vue'
import { useChatStore } from '@/stores/chat'
import type { ChatExport } from '@/types/emotion'
import html2canvas from 'html2canvas'

const chat = useChatStore()
const showGuide = ref(true)
const showDemoModal = ref(false)
const userJustSpoke = ref(false)
let userJustSpokeTimer: ReturnType<typeof setTimeout> | null = null

const hasMessages = computed(() => chat.messages.length > 0)

const mirrorPhase = computed<MirrorPhase>(() => {
  if (chat.isLoading) return 'assistant'
  if (userJustSpoke.value) return 'user'
  return 'idle'
})

function onUserSend(text: string) {
  userJustSpoke.value = true
  if (userJustSpokeTimer) clearTimeout(userJustSpokeTimer)
  userJustSpokeTimer = setTimeout(() => {
    userJustSpoke.value = false
    userJustSpokeTimer = null
  }, 2800)
  chat.sendMessage(text)
}

const demoScenes = [
  {
    id: 'anxiety',
    title: '焦虑',
    desc: '预设焦虑情境对话',
    userLines: ['最近总是睡不好，心里很慌', '担心考试和未来'],
    assistantLines: [
      '我感受到你话中的焦虑、不安。如果这种感受有颜色，你觉得会是什么？先不急着找答案。',
      '这种“慌”在你身体哪个部位最明显？胸口、肩膀还是别处？',
    ],
  },
  {
    id: 'joy',
    title: '喜悦',
    desc: '预设喜悦情境对话',
    userLines: ['今天收到了期待很久的好消息', '整个人都轻飘飘的'],
    assistantLines: [
      '我感受到你话中的喜悦、期待。这种“轻飘飘”像什么颜色或形状？',
      '真好。可以试着把这份感受留在身体里多几秒，再慢慢呼气。',
    ],
  },
  {
    id: 'conflict',
    title: '矛盾',
    desc: '预设矛盾情境对话',
    userLines: ['既想坚持又想放弃', '说不清是委屈还是生气'],
    assistantLines: [
      '我感受到你话中的矛盾、纠结。两种感受可以同时存在，不必立刻选一边。',
      '如果“委屈”和“生气”各有一种颜色，它们会是什么？',
    ],
  },
]

function loadDemoScene(scene: (typeof demoScenes)[0]) {
  chat.reset()
  scene.userLines.forEach((content, i) => {
    chat.addUserMessage(content)
    if (scene.assistantLines[i]) {
      chat.addAssistantMessage(scene.assistantLines[i])
    }
  })
  showDemoModal.value = false
}

function handleReset() {
  if (confirm('确定要清空当前对话并重新开始吗？')) chat.reset()
}

function getExportData(): ChatExport {
  return {
    version: '1.0',
    exportedAt: new Date().toISOString(),
    messages: chat.messages.map((m) => ({
      role: m.role,
      content: m.content,
      timestamp: m.timestamp,
      emotionLabels: m.emotionLabels,
    })),
    mindEvolution: chat.mindEvolution.map((e) => ({ time: e.time, state: e.state })),
  }
}

function handleExportChat() {
  const data = getExportData()
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `心镜对话导出_${new Date().toISOString().slice(0, 10)}.json`
  a.click()
  URL.revokeObjectURL(url)
}

/** 导出仪表盘为 PNG（竞赛数据可视化导出） */
async function exportDashboardPng() {
  const el = document.querySelector('.home__dashboard')
  if (!el) return
  const canvas = await html2canvas(el as HTMLElement, { useCORS: true, scale: 2 })
  const url = canvas.toDataURL('image/png')
  const a = document.createElement('a')
  a.href = url
  a.download = `心镜情绪分析_${new Date().toISOString().slice(0, 10)}.png`
  a.click()
}

onMounted(() => {
  const guideClosed = sessionStorage.getItem('xinjing-guide-closed')
  if (guideClosed === '1') showGuide.value = false
  chat.loadDiaryCount()
})
</script>

<style scoped>
.home {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.home__header {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--color-border);
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.home__title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
}

.home__subtitle {
  font-size: 0.9rem;
  color: var(--color-text-muted);
  margin: 0;
}

.home__actions {
  margin-left: auto;
  display: flex;
  gap: 0.5rem;
}

.home__btn {
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
  transition: background var(--transition), opacity var(--transition);
}

.home__btn--primary {
  background: var(--color-accent);
  color: #fff;
}

.home__btn--primary:hover {
  filter: brightness(1.1);
}

.home__btn--secondary {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}

.home__btn--secondary:hover {
  background: var(--color-border);
}

.home__api-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  background: rgba(248, 113, 113, 0.15);
  border: 1px solid rgba(248, 113, 113, 0.4);
  color: #fca5a5;
  font-size: 0.85rem;
  flex-shrink: 0;
}
.home__api-error-dismiss {
  padding: 0.2rem 0.5rem;
  color: inherit;
  font-size: 1.2rem;
  line-height: 1;
}

.home__layout {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1.6fr 1fr;
  grid-template-rows: 1fr;
  min-height: 0;
  gap: 0;
}

@media (max-width: 900px) {
  .home__layout {
    grid-template-columns: 1fr;
    grid-template-rows: 200px 1fr minmax(0, 1fr);
  }
}

.home__mind {
  min-height: 0;
  min-width: 0;
  padding: 0.5rem;
  border-right: 1px solid var(--color-border);
  overflow: hidden;
}

.home__chat {
  min-height: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--color-border);
  overflow: hidden;
}

.home__dashboard {
  min-height: 0;
  min-width: 0;
  overflow-y: auto;
  padding: 0;
}

.home__dashboard-radar-wrap {
  margin-top: -100px;
}

.home__guide {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}

.home__guide-inner {
  background: var(--color-surface);
  border-radius: var(--radius);
  padding: 2rem;
  max-width: 400px;
  border: 1px solid var(--color-border);
}

.home__guide-inner h2 {
  margin-bottom: 1rem;
  font-size: 1.25rem;
}

.home__guide-inner p {
  margin-bottom: 0.75rem;
  color: var(--color-text-muted);
  font-size: 0.95rem;
}

.home__guide-inner button {
  margin-top: 1rem;
}

.home__modal {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}

.home__modal-inner {
  background: var(--color-surface);
  border-radius: var(--radius);
  padding: 1.5rem;
  max-width: 480px;
  border: 1px solid var(--color-border);
}

.home__modal-inner h2 {
  margin-bottom: 0.5rem;
  font-size: 1.2rem;
}

.home__modal-hint {
  font-size: 0.85rem;
  color: var(--color-text-muted);
  margin-bottom: 1rem;
}

.home__demo-cards {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.home__demo-card {
  text-align: left;
  padding: 1rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--color-border);
  background: var(--color-bg);
  color: var(--color-text);
  transition: border-color var(--transition), background var(--transition);
}

.home__demo-card:hover {
  border-color: var(--color-accent);
  background: var(--color-surface);
}

.home__demo-card-title {
  display: block;
  font-weight: 600;
  margin-bottom: 0.25rem;
}

.home__demo-card-desc {
  font-size: 0.85rem;
  color: var(--color-text-muted);
}

.home__judge-guide {
  position: fixed;
  bottom: 0.5rem;
  left: 0.5rem;
  font-size: 0.8rem;
  color: var(--color-text-muted);
  z-index: 50;
}

.home__judge-details summary {
  cursor: pointer;
  padding: 0.25rem 0.5rem;
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
}

.home__judge-details ul {
  margin: 0.5rem 0 0;
  padding-left: 1.25rem;
  max-width: 260px;
}
</style>
