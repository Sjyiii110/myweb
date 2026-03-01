import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './styles/global.css'

try {
  const loading = document.getElementById('app-loading')
  if (loading) loading.remove()
  const app = createApp(App)
  app.use(createPinia())
  app.use(router)
  app.config.errorHandler = (err, _instance, info) => {
    console.error('Vue Error:', err, info)
    const el = document.getElementById('app')
    if (el && !el.querySelector('[data-error]')) {
      el.innerHTML = '<div data-error style="min-height:100vh;padding:2rem;background:#0d0d12;color:#e8e8ed;font-family:system-ui,sans-serif;"><p>页面加载出错，请刷新重试。</p><p style="color:#888;font-size:0.9em;">' + String(err) + '</p></div>'
    }
  }
  app.mount('#app')
} catch (err) {
  console.error(err)
  const loading = document.getElementById('app-loading')
  const el = document.getElementById('app')
  if (loading) loading.remove()
  if (el) {
    el.innerHTML = '<div data-error style="min-height:100vh;padding:2rem;background:#0d0d12;color:#e8e8ed;font-family:system-ui,sans-serif;"><p>加载失败，请刷新重试。</p><p style="color:#888;font-size:0.9em;">' + String(err) + '</p></div>'
  }
}
