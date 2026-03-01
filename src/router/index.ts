import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '@/views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
      meta: { title: '心镜 · 心理AI智能体' },
    },
  ],
})

router.afterEach((to) => {
  const title = (to.meta?.title as string) || '心镜'
  document.title = title
})

export default router
