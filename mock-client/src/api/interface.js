import request from '../utils/request'

// 获取项目下的所有接口
export function getInterfaceList(projectId) {
  return request.get(`/interfaces/project/${projectId}`)
}

// 创建接口
export function createInterface(data) {
  return request.post('/interfaces', data)
}

// 更新接口
export function updateInterface(id, data) {
  return request.put(`/interfaces/${id}`, data)
}

// 删除接口
export function deleteInterface(id) {
  return request.delete(`/interfaces/${id}`)
}