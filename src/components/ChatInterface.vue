<template>
  <div class="chat-interface" role="region" aria-label="心镜对话">
    <div ref="messagesRef" class="chat-interface__messages" role="log" aria-live="polite">
      <template v-for="msg in messages" :key="msg.id">
        <div
          class="chat-interface__bubble"
          :class="[
            msg.role === 'user' ? 'chat-interface__bubble--user' : 'chat-interface__bubble--assistant',
            { 'chat-interface__bubble--typing': msg.role === 'assistant' && msg.id === typingId },
          ]"
          :data-emotion-intensity="getEmotionIntensity(msg)"
          :title="formatTime(msg.timestamp)"
        >
          <span class="chat-interface__bubble-indicator" :style="bubbleIndicatorStyle(msg)" aria-hidden="true" />
          <div class="chat-interface__bubble-content">
            <template v-if="msg.role === 'assistant' && msg.id === typingId">
              <span v-html="renderedTypingContent"></span>
              <span class="chat-interface__cursor" aria-hidden="true">|</span>
            </template>
            <template v-else>
              <div v-if="msg.role === 'assistant'" class="chat-interface__markdown" v-html="renderMarkdown(msg.content)"></div>
              <div v-else class="chat-interface__plain">{{ msg.content }}</div>
            </template>
          </div>
          <span v-if="msg.role === 'user'" class="chat-interface__time" aria-hidden="true">{{ formatTime(msg.timestamp) }}</span>
        </div>
      </template>
    </div>

    <div class="chat-interface__quick-tags" role="group" aria-label="快捷情绪标签">
      <button
        v-for="tag in quickEmotionTags"
        :key="tag"
        type="button"
        class="chat-interface__tag"
        @click="insertTag(tag)"
      >
        {{ tag }}
      </button>
    </div>

    <form class="chat-interface__input" @submit.prevent="send">
      <textarea
        ref="inputRef"
        v-model="inputText"
        class="chat-interface__textarea"
        placeholder="说说你此刻的感受..."
        rows="2"
        aria-label="输入消息"
        :disabled="isLoading"
        @keydown.enter.exact.prevent="send"
      />
      <p class="chat-interface__example-hint">例如：今天有点累 / 说不清是紧张还是期待 / 心里堵堵的</p>
      <p class="chat-interface__model-hint">已接入千问 Plus AI大模型</p>
      <div class="chat-interface__actions">
        <button
          type="button"
          class="chat-interface__btn chat-interface__btn--secondary"
          aria-label="导出对话"
          @click="exportChat"
        >
          导出
        </button>
        <button
          type="submit"
          class="chat-interface__btn chat-interface__btn--primary"
          :disabled="!inputText.trim() || isLoading"
          aria-label="发送"
        >
          {{ isLoading ? '…' : '发送' }}
        </button>
      </div>
    </form>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { marked } from 'marked'
import type { Message, EmotionScores } from '@/types/emotion'

const props = withDefaults(
  defineProps<{
    messages: Message[]
    isLoading?: boolean
    typingMessageId?: string | null
    typingContent?: string
    emotionForMessage?: (msg: Message) => EmotionScores | undefined
  }>(),
  {
    isLoading: false,
    typingMessageId: null,
    typingContent: '',
    emotionForMessage: undefined,
  }
)

const emit = defineEmits<{
  send: [text: string]
  exportChat: []
}>()

const messagesRef = ref<HTMLElement | null>(null)
const inputRef = ref<HTMLTextAreaElement | null>(null)
const inputText = ref('')

const quickEmotionTags = ['焦虑', '喜悦', '矛盾', '平静', '愤怒', '悲伤', '期待', '疲惫']

const typingId = computed(() => props.typingMessageId)
const typingContent = computed(() => props.typingContent)

// 扩展 Message 用于展示：情绪强度 0–1
function getEmotionIntensity(msg: Message): number {
  const s = props.emotionForMessage ? props.emotionForMessage(msg) : msg.emotionScores
  if (s) {
    const v = (s.joy + s.sadness + s.anger + s.fear + s.calm) / 5
    return Math.min(1, v)
  }
  return 0.5
}

function bubbleIndicatorStyle(msg: Message) {
  const intensity = getEmotionIntensity(msg)
  const hue = 120 + (1 - intensity) * 240
  return {
    background: `linear-gradient(135deg, hsl(${hue}, 50%, 45%), hsl(${hue}, 40%, 35%))`,
    opacity: 0.6 + intensity * 0.4,
  }
}

function formatTime(ts: number) {
  const d = new Date(ts)
  return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function renderMarkdown(raw: string) {
  try {
    return (marked.parse(raw, { async: false }) as string) || ''
  } catch {
    return escapeHtml(raw)
  }
}

function escapeHtml(s: string) {
  const div = document.createElement('div')
  div.textContent = s
  return div.innerHTML
}

const renderedTypingContent = computed(() => renderMarkdown(typingContent.value))

function insertTag(tag: string) {
  const t = inputText.value.trim()
  inputText.value = t ? `${t}，${tag}` : tag
  inputRef.value?.focus()
}

function send() {
  const text = inputText.value.trim()
  if (!text || props.isLoading) return
  emit('send', text)
  inputText.value = ''
}

function exportChat() {
  emit('exportChat')
}

// 虚拟滚动：只对可见区域渲染（此处简化，仅滚动到底部）
watch(
  () => props.messages.length,
  () => nextTick(() => scrollToBottom()),
  { flush: 'post' }
)
watch(
  () => props.typingContent,
  () => nextTick(() => scrollToBottom()),
  { flush: 'post' }
)

function scrollToBottom() {
  messagesRef.value?.scrollTo({ top: messagesRef.value.scrollHeight, behavior: 'smooth' })
}
</script>

<style scoped>
.chat-interface {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.chat-interface__messages {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.chat-interface__bubble {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  max-width: 85%;
  padding: 0.75rem 1rem;
  border-radius: var(--radius);
  transition: transform var(--transition), box-shadow var(--transition);
}

.chat-interface__bubble:hover .chat-interface__time {
  opacity: 1;
}

.chat-interface__bubble--user {
  align-self: flex-end;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
}

.chat-interface__bubble--assistant {
  align-self: flex-start;
  background: hsla(250, 30%, 18%, 0.8);
  border: 1px solid hsla(250, 25%, 35%, 0.5);
}

.chat-interface__bubble-indicator {
  flex-shrink: 0;
  width: 4px;
  border-radius: 2px;
  align-self: stretch;
  min-height: 1.5em;
}

.chat-interface__bubble-content {
  flex: 1;
  min-width: 0;
  word-break: break-word;
}

.chat-interface__markdown,
.chat-interface__plain {
  line-height: 1.6;
}

.chat-interface__markdown :deep(p) {
  margin: 0 0 0.5em;
}
.chat-interface__markdown :deep(p:last-child) {
  margin-bottom: 0;
}

.chat-interface__cursor {
  animation: blink 1s step-end infinite;
  color: var(--color-accent);
}

@keyframes blink {
  50% { opacity: 0; }
}

.chat-interface__time {
  flex-shrink: 0;
  font-size: 0.75rem;
  color: var(--color-text-muted);
  opacity: 0;
  transition: opacity var(--transition);
}

.chat-interface__quick-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0 1rem 0.5rem;
}

.chat-interface__tag {
  padding: 0.35rem 0.75rem;
  font-size: 0.85rem;
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  transition: background var(--transition), border-color var(--transition);
}

.chat-interface__tag:hover {
  background: var(--color-border);
  border-color: var(--color-accent);
}

.chat-interface__input {
  padding: 1rem;
  border-top: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.chat-interface__textarea {
  width: 100%;
  padding: 0.75rem 1rem;
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  resize: none;
  min-height: 60px;
}

.chat-interface__textarea:focus {
  outline: none;
  border-color: var(--color-accent);
}

.chat-interface__example-hint {
  margin-top: 0.35rem;
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.chat-interface__model-hint {
  margin-top: 0.75rem;
  margin-bottom: 0;
  font-size: 0.7rem;
  color: var(--color-text-muted);
  opacity: 0.85;
}

.chat-interface__actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
}

.chat-interface__btn {
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
  transition: background var(--transition), opacity var(--transition);
}

.chat-interface__btn--primary {
  background: var(--color-accent);
  color: #fff;
}

.chat-interface__btn--primary:hover:not(:disabled) {
  filter: brightness(1.1);
}

.chat-interface__btn--primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.chat-interface__btn--secondary {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text);
}

.chat-interface__btn--secondary:hover {
  background: var(--color-border);
}
</style>
