// src/stores/user.js
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { loginApi, registerApi } from '../api/auth' // 使用封装好的 API

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  //存储用户名
  const username = ref(localStorage.getItem('username') || '')
   // 辅助函数：解析 Token 拿用户名 (我们的 Token Payload 里有 'sub': username)
  const parseUser = (accessToken) => {
    try {
      // 简单粗暴解析 Base64 也可以，或者安装 jwt-decode
      // 这里演示简单解析 JWT Payload
      const payload = JSON.parse(atob(accessToken.split('.')[1]))
      username.value = payload.sub
      localStorage.setItem('username', payload.sub)
    
    } catch (e) {
      console.error('Token解析失败', e)
    }
  }
  
  // 登录动作
  async function login(username, password) {
    // 调用 API
    const res = await loginApi(username, password)
    
    // 保存 Token
    token.value = res.access_token
    localStorage.setItem('token', res.access_token)
    // 解析并存用户名
    parseUser(res.access_token)
  }

  // --- 新增：注册动作 ---
  async function register(registerForm) {
    // 调用注册 API
    const res = await registerApi(registerForm)
    
    // 注册成功后，后端直接返回了 Token，所以我们直接自动登录
    token.value = res.access_token
    localStorage.setItem('token', res.access_token)
    // 解析并存用户名
    parseUser(res.access_token)
  }

  // 退出动作
  function logout() {
    token.value = ''
    localStorage.removeItem('token')
    localStorage.removeItem('username')
  }

  return { token, username, login, register, logout }
})