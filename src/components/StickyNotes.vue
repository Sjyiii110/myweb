<template>
  <section class="sticky-notes" role="region" aria-label="情绪便利贴">
    <h2 class="sticky-notes__title">情绪便利贴</h2>
    <p class="sticky-notes__hint">点一下最上面那张，看看今天的小语～</p>
    <div class="sticky-notes__pad">
      <span v-for="i in 5" :key="i" class="sticky-notes__leaf" :class="`sticky-notes__leaf--${i}`" aria-hidden="true" />
      <button
        type="button"
        class="sticky-notes__leaf sticky-notes__leaf--top sticky-notes__btn"
        aria-label="今日小语"
        @click="openNote"
      >
        <span class="sticky-notes__btn-text">今日小语</span>
      </button>
    </div>
    <!-- 弹层 -->
    <div
      v-show="modalOpen"
      class="sticky-notes__overlay"
      :class="{ 'sticky-notes__overlay--open': modalOpen }"
      role="dialog"
      aria-modal="true"
      aria-labelledby="sticky-modal-title"
      @click.self="closeModal"
    >
      <div class="sticky-notes__backdrop" />
      <div class="sticky-notes__modal">
        <p id="sticky-modal-title" class="sticky-notes__modal-text">{{ modalText }}</p>
        <button
          type="button"
          class="sticky-notes__modal-close"
          aria-label="关闭"
          @click="closeModal"
        >
          ×
        </button>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { getOrCreateSessionId } from '@/services/DeepOceanApi'
import { getEncouragement } from '@/services/DeepOceanApi'

const modalOpen = ref(false)
const modalText = ref('加载中…')

const sessionId = getOrCreateSessionId()

/** 本地“今天”的 YYYY-MM-DD（不用 UTC，避免时区差一天） */
function getTodayLocal(): string {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

async function openNote() {
  modalOpen.value = true
  modalText.value = '加载中…'
  const today = getTodayLocal()
  try {
    const res = await getEncouragement(sessionId, today)
    modalText.value = res.text || '今天也要对自己好一点～'
  } catch {
    modalText.value = '今天也要对自己好一点～'
  }
}

function closeModal() {
  modalOpen.value = false
}
</script>

<style scoped>
.sticky-notes {
  padding: 1rem;
  border-top: 1px solid var(--color-border);
  min-height: 220px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.sticky-notes__title {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 0.25rem;
  color: var(--color-text);
  width: 100%;
  text-align: center;
}

.sticky-notes__hint {
  font-size: 0.8rem;
  color: var(--color-text-muted);
  margin-bottom: 0.5rem;
  width: 100%;
  text-align: center;
}

.sticky-notes__pad {
  position: relative;
  width: 140px;
  height: 150px;
  margin: 0 auto;
  margin-left: 150px;
  margin-top: 115px;
  display: block;
}

.sticky-notes__leaf {
  position: absolute;
  left: 50%;
  top: 100%;
  transform: translate(-50%, -100%);
  width: 110px;
  height: 128px;
  margin-left: -55px;
  margin-top: -128px;
  border-radius: 2px;
  box-shadow: 2px 4px 10px rgba(0, 0, 0, 0.2);
  pointer-events: none;
}

.sticky-notes__leaf--top {
  z-index: 6;
  transform: translate(-50%, -100%) rotate(-3deg);
  pointer-events: auto;
}

.sticky-notes__leaf--1 {
  z-index: 5;
  transform: translate(-50%, -100%) translate(4px, 4px) rotate(-2deg);
  background: linear-gradient(160deg, #fffde7 0%, #fff9c4 40%, #ffecb3 100%);
  border: 1px solid rgba(200, 180, 100, 0.4);
}

.sticky-notes__leaf--2 {
  z-index: 4;
  transform: translate(-50%, -100%) translate(8px, 8px) rotate(-1deg);
  background: linear-gradient(160deg, #fff8e1 0%, #ffecb3 50%, #ffe082 100%);
  border: 1px solid rgba(200, 170, 80, 0.35);
}

.sticky-notes__leaf--3 {
  z-index: 3;
  transform: translate(-50%, -100%) translate(12px, 12px) rotate(0deg);
  background: linear-gradient(160deg, #e3f2fd 0%, #bbdefb 50%, #90caf9 100%);
  border: 1px solid rgba(140, 180, 220, 0.4);
}

.sticky-notes__leaf--4 {
  z-index: 2;
  transform: translate(-50%, -100%) translate(16px, 16px) rotate(1deg);
  background: linear-gradient(160deg, #e8f5e9 0%, #c8e6c9 50%, #a5d6a7 100%);
  border: 1px solid rgba(140, 200, 150, 0.4);
}

.sticky-notes__leaf--5 {
  z-index: 1;
  transform: translate(-50%, -100%) translate(20px, 20px) rotate(2deg);
  background: linear-gradient(160deg, #fff3e0 0%, #ffe0b2 50%, #ffcc80 100%);
  border: 1px solid rgba(220, 180, 120, 0.4);
}

.sticky-notes__btn {
  background: linear-gradient(160deg, #fffde7 0%, #fff9c4 40%, #ffecb3 100%);
  border: 1px solid rgba(200, 180, 100, 0.4);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: inherit;
  color: #5d4e37;
  font-size: 0.95rem;
  transition: transform var(--transition), box-shadow var(--transition);
}

.sticky-notes__btn:hover {
  transform: translate(-50%, -100%) rotate(-2deg) scale(1.02);
  box-shadow: 4px 8px 18px rgba(0, 0, 0, 0.25);
}

.sticky-notes__btn-text {
  font-weight: 600;
  letter-spacing: 0.5px;
}

/* 弹层 */
.sticky-notes__overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transition: opacity 0.3s ease, visibility 0.3s ease;
}

.sticky-notes__overlay--open {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
}

.sticky-notes__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(8px);
}

.sticky-notes__modal {
  position: relative;
  z-index: 1001;
  max-width: 90%;
  width: 320px;
  min-height: 100px;
  padding: 1.5rem 2.5rem 1.5rem 1.5rem;
  border-radius: var(--radius);
  background: linear-gradient(135deg, #fffde7 0%, #fff9c4 50%, #ffecb3 100%);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
  color: #5d4e37;
  font-size: 1rem;
  line-height: 1.6;
}

.sticky-notes__modal-text {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.sticky-notes__modal-close {
  position: absolute;
  top: 0.75rem;
  right: 0.75rem;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.08);
  color: #5d4e37;
  font-size: 1.25rem;
  line-height: 1;
  cursor: pointer;
  transition: background var(--transition);
}

.sticky-notes__modal-close:hover {
  background: rgba(0, 0, 0, 0.15);
}
</style>
