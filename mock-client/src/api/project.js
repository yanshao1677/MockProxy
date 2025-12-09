// src/api/project.js

import request from '../utils/request'

// 获取项目列表 (去掉末尾的 /)
export function getProjectList() {
  return request.get('/projects') 
}

// 创建项目 (去掉末尾的 /)
export function createProject(data) {
  return request.post('/projects', data)
}

// 新增：更新项目
export function updateProject(id, data) {
  return request.put(`/projects/${id}`, data)
}

// 删除项目 (这里本来就没问题，保持原样)
export function deleteProject(id) {
  return request.delete(`/projects/${id}`)
}

// 复制项目
export function copyProject(id) {
  return request.post(`/projects/${id}/copy`)
}

// 导出项目 (获取 JSON 数据)
export function exportProjectApi(id) {
  return request.get(`/projects/${id}/export`)
}

// 导入项目 (上传文件)
export function importProjectApi(fileObj) {
  const formData = new FormData()
  formData.append('file', fileObj)
  return request.post('/projects/import', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}