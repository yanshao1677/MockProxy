import request from '../utils/request'

// 获取某个接口下的所有 Mock 数据
export function getMockDataList(interfaceId) {
  return request.get(`/mock_data/interface/${interfaceId}`)
}

// 创建 Mock 数据
export function createMockData(data) {
  return request.post('/mock_data', data)
}

// 更新 Mock 数据
export function updateMockData(id, data) {
    // data 里面现在可能包含 { is_stream: true, stream_delay: 0.5 }
  return request.put(`/mock_data/${id}`, data)
}

// 删除 Mock 数据
export function deleteMockData(id) {
  return request.delete(`/mock_data/${id}`)
}