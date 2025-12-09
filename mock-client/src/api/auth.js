// src/api/auth.js
import request from '../utils/request'

// 登录 (表单提交)
export function loginApi(username, password) {
  const formData = new FormData()
  formData.append('username', username)
  formData.append('password', password)
  return request.post('/auth/login', formData)
}

// 注册 (JSON提交)
export function registerApi(data) {
  // data: { username, password, email }
  return request.post('/auth/register', data)
}