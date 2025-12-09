import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    vue(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  // --- 新增 server 配置 ---
  server: {
    proxy: {
      // 1. 对于管理后台的 API (我们约定在前端用 /api 开头)
      '/api': {
        target: 'http://127.0.0.1:8000', // 后端地址
        changeOrigin: true, // 允许跨域
        // 关键：把前端的 '/api' 替换为空字符串，因为后端没有 '/api' 这个前缀
        // 例如：前端请求 /api/projects -> 转发为 /projects
        rewrite: (path) => path.replace(/^\/api/, '')
      },
      // 2. 对于 Mock 网关的请求
      '/mock': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // Mock 路由后端本来就是 /mock 开头，所以不需要 rewrite
      }
    }
  }
})