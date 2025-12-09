<template>
    <div class="detail-container">
        <el-container style="height: calc(100vh - 80px);">

            <!-- 左侧：接口列表 (保持不变) -->
            <el-aside width="300px" class="api-list">
                <div class="list-header">
                    <span>接口列表</span>
                    <el-button type="primary" size="small" :icon="Plus" @click="openAddInterface">
                        添加
                    </el-button>
                </div>
                <el-scrollbar>
                    <div v-for="api in interfaces" :key="api.id" class="api-item"
                        :class="{ active: currentApi?.id === api.id }" @click="selectApi(api)">
                        <div class="api-method" :class="api.method">{{ api.method }}</div>
                        <div class="api-path">{{ api.path }}</div>
                        <div class="status-dot" :class="{ on: api.is_mock_enabled }"></div>
                    </div>
                </el-scrollbar>
            </el-aside>

            <!-- 右侧：内容区 -->
            <el-main class="api-content" v-if="currentApi">
                <el-tabs v-model="activeTab">

                    <!-- TAB 1: 接口设置 (保持不变) -->
                    <el-tab-pane label="接口设置" name="settings">
                        <el-form label-width="100px" style="max-width: 600px; margin-top: 20px;">
                            <el-form-item label="请求方法">
                                <el-select v-model="currentApi.method" style="width: 120px" @change="saveSettings">
                                    <el-option value="GET" label="GET" />
                                    <el-option value="POST" label="POST" />
                                    <el-option value="PUT" label="PUT" />
                                    <el-option value="DELETE" label="DELETE" />
                                    <el-option value="PATCH" label="PATCH" />
                                </el-select>
                            </el-form-item>
                            <el-form-item label="接口路径">
                                <el-input v-model="currentApi.path" placeholder="例如：/user/login"
                                    @change="saveSettings" />
                            </el-form-item>
                            <el-form-item label="接口描述">
                                <el-input v-model="currentApi.description" type="textarea" :rows="2"
                                    @change="saveSettings" />
                            </el-form-item>
                            <el-form-item label="Mock开关">
                                <el-switch v-model="currentApi.is_mock_enabled" active-text="开启拦截"
                                    inactive-text="关闭 (透传)" @change="saveSettings" />
                            </el-form-item>
                            <el-form-item label="Mock策略">
                                <el-radio-group v-model="currentApi.mock_strategy" @change="saveSettings">
                                    <el-radio label="selected">固定返回选中项</el-radio>
                                </el-radio-group>
                            </el-form-item>
                            <el-form-item>
                                <el-button type="danger" @click="handleDeleteInterface">删除此接口</el-button>
                            </el-form-item>
                        </el-form>
                    </el-tab-pane>

                    <!-- TAB 2: Mock 数据 (新增流式配置) -->
                    <el-tab-pane label="Mock 数据" name="mock">
                        <div class="mock-layout">
                            <div class="mock-list">
                                <div style="margin-bottom: 10px; display: flex; justify-content: space-between;">
                                    <span class="sub-title">场景列表</span>
                                    <el-button size="small" :icon="Plus" @click="handleAddMock">新增</el-button>
                                </div>
                                <div v-for="mock in mockDataList" :key="mock.id" class="mock-item"
                                    :class="{ active: currentMock?.id === mock.id }" @click="selectMock(mock)">
                                    <span class="mock-name">{{ mock.name }}</span>
                                    <div class="mock-actions">
                                        <el-tag size="small" type="success" v-if="mock.is_active">使用中</el-tag>
                                        <el-button v-else size="small" link
                                            @click.stop="activateMock(mock)">启用</el-button>
                                    </div>
                                </div>
                            </div>

                            <div class="mock-editor" v-if="currentMock">
                                <div class="editor-toolbar">
                                    <el-input v-model="currentMock.name" placeholder="场景名称" style="width: 150px;" />
                                    <el-input-number v-model="currentMock.status_code" placeholder="状态码" :min="100"
                                        :max="599" style="width: 110px;" />

                                    <!-- 新增：流式配置 -->
                                    <el-divider direction="vertical" />
                                    <el-checkbox v-model="currentMock.is_stream" border size="small">
                                        流式(SSE)
                                    </el-checkbox>
                                    <el-input-number v-if="currentMock.is_stream" v-model="currentMock.stream_delay"
                                        :min="0.1" :step="0.1" size="small" style="width: 100px; margin-left: 10px;"
                                        placeholder="间隔秒" />

                                    <div style="flex:1"></div>
                                    <el-button type="primary" @click="saveMockData">保存</el-button>
                                    <el-button type="danger" link @click="deleteCurrentMock">删除</el-button>
                                </div>

                                <div class="tips" v-if="currentMock.is_stream"
                                    style="background: #f0f9eb; color: #67c23a; padding: 5px; font-size: 12px; margin-bottom: 5px;">
                                    <el-icon>
                                        <InfoFilled />
                                    </el-icon> 提示：开启流式后，JSON 内容应当是一个 <b>数组 [...]</b>，每一项代表一帧数据。
                                </div>

                                <el-input v-model="jsonString" type="textarea" :rows="20" placeholder="请输入 JSON 数据..."
                                    class="json-textarea" />
                                <div class="tips error" v-if="jsonError">JSON 格式错误: {{ jsonError }}</div>
                            </div>
                        </div>
                    </el-tab-pane>

                    <!-- TAB 3: 在线调试 (新增) -->
                    <el-tab-pane label="在线调试" name="debug">
                        <div style="padding: 20px;">
                            <div style="margin-bottom: 20px; display: flex; gap: 10px;">
                                <el-tag size="large">{{ currentApi.method }}</el-tag>
                               <el-input v-model="displayDebugUrl" readonly style="width: 500px;">
                                   
                                </el-input>
                                <el-button type="primary" :loading="debugLoading" @click="runDebug">发送请求</el-button>
                                <el-button @click="debugLog = ''">清空日志</el-button>
                            </div>

                            <div class="debug-console">
                                <div v-if="!debugLog" style="color: #999; padding: 20px; text-align: center;">
                                    点击“发送请求”开始测试，支持查看流式打字机效果
                                </div>
                                <pre v-else>{{ debugLog }}</pre>
                            </div>
                        </div>
                    </el-tab-pane>

                </el-tabs>
            </el-main>

            <el-main v-else class="empty-state">
                <el-empty description="请选择或创建一个接口" />
            </el-main>

        </el-container>

        <!-- 添加接口弹窗 (保持不变) -->
        <el-dialog v-model="addDialogVisible" title="添加接口" width="500px">
            <el-form :model="addForm" label-width="80px">
                <el-form-item label="方法">
                    <el-select v-model="addForm.method">
                        <el-option value="GET" label="GET" />
                        <el-option value="POST" label="POST" />
                        <el-option value="PUT" label="PUT" />
                        <el-option value="DELETE" label="DELETE" />
                    </el-select>
                </el-form-item>
                <el-form-item label="路径">
                    <el-input v-model="addForm.path" placeholder="例如: user/login" />
                </el-form-item>
                <el-form-item label="接口描述">
                    <el-input v-model="addForm.description" type="textarea" :rows="2" />
                </el-form-item>
            </el-form>
            <template #footer>
                <el-button @click="addDialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitAddInterface">确定</el-button>
            </template>
        </el-dialog>
    </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, InfoFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getInterfaceList, createInterface, updateInterface, deleteInterface } from '../../api/interface'
import { getMockDataList, createMockData, updateMockData, deleteMockData } from '../../api/mockData'
import { getProjectList } from '../../api/project' // 需要获取 project prefix
import { useUserStore } from '../../stores/user' // 获取 Token

const route = useRoute()
const projectId = route.params.id
const userStore = useUserStore()

// --- 状态数据 ---
const projectInfo = ref(null) // 存当前项目信息
const interfaces = ref([])
const currentApi = ref(null)
const activeTab = ref('settings')

const mockDataList = ref([])
const currentMock = ref(null)
const jsonString = ref('')
const jsonError = ref('')

// 调试相关
const debugLog = ref('')
const debugLoading = ref(false)
const debugUrl = computed(() => {
    if (!projectInfo.value || !currentApi.value) return ''
    // 拼接完整的 Mock URL,加上 userStore.username
    // 例如: /api/mock/admin/mall/user/login
    return `/api/mock/${userStore.username}/${projectInfo.value.url_prefix}${currentApi.value.path}`
})

const addDialogVisible = ref(false)
const addForm = ref({ method: 'GET', path: '', description: '' })
// 用于在界面上展示给用户看（不带 /api）
const displayDebugUrl = computed(() => {
    if (!projectInfo.value || !currentApi.value) return ''
    // 展示完整的真实后端地址
    return `${document.location.origin}/api/mock/${userStore.username}/${projectInfo.value.url_prefix}${currentApi.value.path}`
})
// --- 初始化 ---
onMounted(async () => {
    // 1. 获取项目详情(为了拿到 prefix)
    const allProjects = await getProjectList()
    projectInfo.value = allProjects.find(p => p.id == projectId)

    // 2. 加载接口
    loadInterfaces()
})

// --- 1. 接口列表逻辑 ---
const loadInterfaces = async () => {
    interfaces.value = await getInterfaceList(projectId)
}

const selectApi = async (api) => {
    currentApi.value = api
    activeTab.value = 'settings'
    debugLog.value = ''
    await loadMockData(api.id)
}

const openAddInterface = () => {
    addForm.value = { method: 'GET', path: '', description: '' }
    addDialogVisible.value = true
}

const submitAddInterface = async () => {
    if (!addForm.value.path) return ElMessage.warning('请输入路径')
    await createInterface({
        project_id: parseInt(projectId),
        ...addForm.value
    })
    ElMessage.success('添加成功')
    addDialogVisible.value = false
    loadInterfaces()
}

const saveSettings = async () => {
    if (!currentApi.value) return
    await updateInterface(currentApi.value.id, {
        method: currentApi.value.method,
        path: currentApi.value.path,
        description: currentApi.value.description,
        is_mock_enabled: currentApi.value.is_mock_enabled,
        mock_strategy: currentApi.value.mock_strategy
    })
    ElMessage.success('设置已更新')
}

const handleDeleteInterface = async () => {
    ElMessageBox.confirm('确定删除该接口吗？', '警告', { type: 'warning' })
        .then(async () => {
            await deleteInterface(currentApi.value.id)
            ElMessage.success('已删除')
            currentApi.value = null
            loadInterfaces()
        })
}

// --- 2. Mock 数据逻辑 ---
const loadMockData = async (interfaceId) => {
    mockDataList.value = await getMockDataList(interfaceId)
    currentMock.value = null
    jsonString.value = ''
}

const selectMock = (mock) => {
    currentMock.value = mock
    jsonString.value = JSON.stringify(mock.response_body, null, 2)
}

const handleAddMock = async () => {
    if (!currentApi.value) return
    const newMock = await createMockData({
        interface_id: currentApi.value.id,
        name: '新场景 ' + (mockDataList.value.length + 1),
        response_body: { "code": 200, "data": {} },
        status_code: 200,
        is_active: mockDataList.value.length === 0,
        is_stream: false, // 默认为非流式
        stream_delay: 0.5
    })
    mockDataList.value.push(newMock)
    selectMock(newMock)
}

const activateMock = async (mock) => {
    mockDataList.value.forEach(m => m.is_active = false)
    mock.is_active = true
    await updateMockData(mock.id, { is_active: true })
    ElMessage.success(`已启用 "${mock.name}"`)
}

const saveMockData = async () => {
    if (!currentMock.value) return
    try {
        jsonError.value = ''
        const bodyObj = JSON.parse(jsonString.value)

        await updateMockData(currentMock.value.id, {
            name: currentMock.value.name,
            status_code: currentMock.value.status_code,
            response_body: bodyObj,
            // 传流式字段
            is_stream: currentMock.value.is_stream,
            stream_delay: currentMock.value.stream_delay
        })

        currentMock.value.response_body = bodyObj
        ElMessage.success('Mock 数据已保存')
    } catch (e) {
        jsonError.value = 'JSON 格式有误'
    }
}

const deleteCurrentMock = async () => {
    if (!currentMock.value) return
    await deleteMockData(currentMock.value.id)
    ElMessage.success('已删除')
    loadMockData(currentApi.value.id)
}

// --- 3. 在线调试逻辑 (使用 fetch 实现流式读取) ---
const runDebug = async () => {
    if (!debugUrl.value) return
    // 实际请求时，我们需要 /api 来触发 Vite 的代理
    // 所以这里手动拼一个请求用的 URL
    const requestUrl = `/api/mock/${userStore.username}/${projectInfo.value.url_prefix}${currentApi.value.path}`
    debugLog.value = ''
    debugLoading.value = true

    try {
        const response = await fetch(requestUrl, {
            method: currentApi.value.method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${userStore.token}`
            },
            // body...
        })

        if (!response.ok) {
            debugLog.value = `HTTP Error: ${response.status} ${response.statusText}`
            return
        }

        // --- 修改点开始：检测 Content-Type ---
        const contentType = response.headers.get('content-type') || ''
        const isSSE = contentType.includes('text/event-stream')
        // ------------------------------------

        const reader = response.body.getReader()
        const decoder = new TextDecoder()

        while (true) {
            const { done, value } = await reader.read()
            if (done) {
                // --- 修改点：只有 SSE 流式才提示结束 ---
                if (isSSE) {
                    debugLog.value += "\n[DONE] 流式传输结束"
                }
                break
            }

            const text = decoder.decode(value, { stream: true }) // 加个 stream: true 防止截断字符
            debugLog.value += text

            // 这里其实可以加个逻辑：如果是普通 JSON，尝试格式化显示 (可选)
        }

        // 如果不是流式，且看起来像 JSON，尝试格式化一下让它更好看 (优化体验)
        if (!isSSE) {
            try {
                const jsonObj = JSON.parse(debugLog.value)
                debugLog.value = JSON.stringify(jsonObj, null, 2)
            } catch (e) {
                // 不是 JSON 就不管了，原样显示
            }
        }

    } catch (e) {
        debugLog.value = `请求出错: ${e.message}`
    } finally {
        debugLoading.value = false
    }
}
</script>

<style scoped>
.detail-container {
    background: white;
    border: 1px solid #e4e7ed;
    margin: 10px;
}

.api-list {
    border-right: 1px solid #e4e7ed;
    background: #fcfcfc;
}

.list-header {
    padding: 10px;
    border-bottom: 1px solid #eee;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.api-item {
    padding: 12px 10px;
    cursor: pointer;
    border-bottom: 1px solid #f0f0f0;
    display: flex;
    align-items: center;
    font-size: 14px;
}

.api-item:hover {
    background: #f5f7fa;
}

.api-item.active {
    background: #e6f7ff;
    border-right: 2px solid #1890ff;
}

.api-method {
    font-size: 12px;
    font-weight: bold;
    width: 45px;
    margin-right: 5px;
}

.api-method.GET {
    color: #61affe;
}

.api-method.POST {
    color: #49cc90;
}

.api-path {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #ccc;
    margin-left: 5px;
}

.status-dot.on {
    background: #52c41a;
}

/* Mock Editor */
.mock-layout {
    display: flex;
    height: 600px;
    border: 1px solid #eee;
}

.mock-list {
    width: 200px;
    border-right: 1px solid #eee;
    padding: 10px;
    background: #fafafa;
}

.sub-title {
    font-weight: bold;
    font-size: 14px;
    color: #606266;
}

.mock-item {
    padding: 10px;
    margin-top: 5px;
    background: #fff;
    border: 1px solid #ddd;
    border-radius: 4px;
    cursor: pointer;
}

.mock-item.active {
    border-color: #409eff;
    color: #409eff;
}

.mock-name {
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.mock-actions {
    margin-top: 5px;
    display: flex;
    justify-content: flex-end;
}

.mock-editor {
    flex: 1;
    padding: 10px;
    display: flex;
    flex-direction: column;
}

.editor-toolbar {
    margin-bottom: 10px;
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
}

.json-textarea {
    flex: 1;
    font-family: 'Consolas', monospace;
}

.tips {
    font-size: 12px;
    margin-top: 5px;
}

.tips.error {
    color: red;
}

/* Debug Console */
.debug-console {
  background: #1e1e1e;   /* 深色背景 */
  color: #a9b7c6;        /* 浅色文字 */
  padding: 15px;
  height: 400px;
  overflow-y: auto;      /* 允许纵向滚动 */
  border-radius: 4px;
  
  /* 【关键修改 1】强制左对齐，防止继承父级的居中 */
  text-align: left; 
  
  /* 【关键修改 2】使用等宽字体，保证对齐 */
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace; 
  font-size: 13px;
  
  /* 【关键修改 3】保留空白符和换行符，但允许自动换行 */
  white-space: pre-wrap;       
  word-wrap: break-word;
}
</style>