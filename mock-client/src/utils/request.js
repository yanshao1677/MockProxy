// src/utils/request.js
import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建 axios 实例
const service = axios.create({
    // 指向当前前端服务的 /api 路径，触发 vite 的代理
    baseURL: '/api',
    timeout: 5000
})

// 请求拦截器：每次请求前，自动带上 Token
service.interceptors.request.use(
    config => {
        const token = localStorage.getItem('token')
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`
        }
        return config
    },
    error => {
        return Promise.reject(error)
    }
)

// 响应拦截器：处理全局错误
service.interceptors.response.use(
    response => {
        return response.data
    },
    error => {
        // 如果是 401，说明 Token 过期或未登录
        if (error.response && error.response.status === 401) {
            ElMessage.error('登录过期，请重新登录')
            localStorage.removeItem('token')
            window.location.href = '/login'
        } else {
            ElMessage.error(error.response?.data?.detail || '网络请求错误')
        }
        return Promise.reject(error)
    }
)

export default service