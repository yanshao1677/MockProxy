<!-- src/views/project/ProjectList.vue -->
<template>
  <div class="project-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <h3>我的项目</h3>
          <div class="header-actions">
            <!-- 隐藏的文件上传输入框，用于导入功能 -->
            <input 
              type="file" 
              ref="fileInput" 
              style="display: none" 
              accept=".json" 
              @change="handleImportFile" 
            />
            
            <el-button type="success" @click="triggerImport">
              <el-icon style="margin-right: 5px"><Upload /></el-icon>
              导入项目
            </el-button>
            
            <el-button type="primary" @click="openCreateDialog">
              <el-icon style="margin-right: 5px"><Plus /></el-icon>
              新建项目
            </el-button>
          </div>
        </div>
      </template>
      
      <!-- 项目列表表格 -->
      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="name" label="项目名称" width="150" show-overflow-tooltip />
        
        <!-- 单独显示路由前缀 -->
        <el-table-column prop="url_prefix" label="路由前缀" width="120">
          <template #default="scope">
            <el-tag>{{ scope.row.url_prefix }}</el-tag>
          </template>
        </el-table-column>

        <!-- 完整调用路径 (Base URL) -->
        <el-table-column label="调用地址 (Base URL)" min-width="280">
          <template #default="scope">
            <div class="url-wrapper">
              <!-- 显示格式：/mock/用户名/前缀 -->
              <el-tag type="info" effect="plain" class="url-tag">
                /api/mock/{{ userStore.username }}/{{ scope.row.url_prefix }}
              </el-tag>
              
              <el-tooltip content="点击复制完整路径" placement="top">
                <el-button link type="primary" @click="handleCopyUrl(scope.row)">
                  <el-icon><CopyDocument /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="proxy_target" label="代理目标" min-width="200" show-overflow-tooltip>
          <template #default="scope">
            <span v-if="scope.row.proxy_target" class="proxy-text">{{ scope.row.proxy_target }}</span>
            <el-tag type="info" v-else>无代理</el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        
        <!-- 操作列 -->
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="handleManage(scope.row)">
              管理接口
            </el-button>
            <el-button type="warning" link @click="openEditDialog(scope.row)">
              编辑
            </el-button>
            
            <!-- 更多操作下拉菜单 -->
            <el-dropdown style="margin-left: 10px; margin-right: 10px;">
              <el-button type="info" link>
                更多 <el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="handleCopy(scope.row)">
                    <el-icon><DocumentCopy /></el-icon> 复制项目
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleExport(scope.row)">
                    <el-icon><Download /></el-icon> 导出配置
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>

            <el-button type="danger" link @click="handleDelete(scope.row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 弹窗：新建/编辑共用 -->
    <el-dialog 
      v-model="dialogVisible" 
      :title="isEditMode ? '编辑项目' : '创建新项目'" 
      width="550px"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：商城后台" />
        </el-form-item>
        
        <el-form-item label="路由前缀" prop="url_prefix">
          <el-input v-model="form.url_prefix" placeholder="例如：mall">
            <template #prefix>/</template>
          </el-input>
          <div class="tips">
            调用地址: .../mock/<b>{{ userStore.username }}</b>/<b>{{ form.url_prefix || '{前缀}' }}</b>/...
          </div>
        </el-form-item>
        
        <el-form-item label="代理目标" prop="proxy_target">
          <el-input v-model="form.proxy_target" placeholder="例如：https://httpbin.org" />
          <div class="tips">当接口未配置Mock时，转发到此地址</div>
        </el-form-item>

        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            {{ isEditMode ? '保存修改' : '立即创建' }}
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { 
  Plus, CopyDocument, Upload, Download, DocumentCopy, ArrowDown 
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRouter } from 'vue-router'
import { useUserStore } from '../../stores/user' 

// 引入所有 API
import { 
  getProjectList, createProject, updateProject, deleteProject, 
  copyProject, exportProjectApi, importProjectApi 
} from '../../api/project'

const userStore = useUserStore()
const router = useRouter()
const loading = ref(false)
const tableData = ref([])
const dialogVisible = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const fileInput = ref(null) // 文件上传引用

// 模式控制：false=新建, true=编辑
const isEditMode = ref(false)
const currentEditId = ref(null)

const form = reactive({
  name: '',
  url_prefix: '',
  proxy_target: '',
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  url_prefix: [{ required: true, message: '请输入路由前缀', trigger: 'blur' }],
}

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const res = await getProjectList()
    tableData.value = res
  } finally {
    loading.value = false
  }
}

// 打开新建弹窗
const openCreateDialog = () => {
  isEditMode.value = false
  currentEditId.value = null
  form.name = ''
  form.url_prefix = ''
  form.proxy_target = ''
  form.description = ''
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

// 打开编辑弹窗
const openEditDialog = (row) => {
  isEditMode.value = true
  currentEditId.value = row.id
  // 回填数据
  form.name = row.name
  form.url_prefix = row.url_prefix
  form.proxy_target = row.proxy_target
  form.description = row.description
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

// 统一提交逻辑 (新建/修改)
const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (valid) {
      submitting.value = true
      try {
        if (isEditMode.value) {
          await updateProject(currentEditId.value, form)
          ElMessage.success('修改成功')
        } else {
          await createProject(form)
          ElMessage.success('创建成功')
        }
        dialogVisible.value = false
        loadData()
      } catch (e) {
        console.error(e)
      } finally {
        submitting.value = false
      }
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm(
    `确定要删除项目 "${row.name}" 吗？`,
    '警告',
    { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
  ).then(async () => {
    await deleteProject(row.id)
    ElMessage.success('已删除')
    loadData()
  })
}

const handleManage = (row) => {
  router.push(`/project/${row.id}`) 
}

// --- 复制调用地址 ---
const handleCopyUrl = (row) => {
  // 替换成真实的后端地址
  // 如果部署在同一台机器，建议用 window.location.hostname 动态获取当前 IP
  // const backendBase = `http://${window.location.hostname}:8000` 
  const backendBase = document.location.origin 
  const textToCopy = `${backendBase}/api/mock/${userStore.username}/${row.url_prefix}`
  
  // --- 兼容性复制逻辑开始 ---
  
  // 1. 尝试使用现代 API (需要 HTTPS 或 localhost)
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(textToCopy).then(() => {
      ElMessage.success('已复制')
    }).catch(() => {
      ElMessage.error('复制失败')
    })
  } else {
    // 2. 降级方案：使用 execCommand (支持 HTTP)
    try {
      const textArea = document.createElement("textarea")
      textArea.value = textToCopy
      
      // 防止页面滚动
      textArea.style.position = "fixed"
      textArea.style.left = "-9999px"
      textArea.style.top = "0"
      
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      
      const successful = document.execCommand('copy')
      document.body.removeChild(textArea)
      
      if (successful) {
        ElMessage.success('已复制')
      } else {
        throw new Error('execCommand failed')
      }
    } catch (err) {
      console.error('Fallback copy failed', err)
      ElMessage.error('复制失败，请手动复制')
    }
  }
  // --- 兼容性逻辑结束 ---
}

// --- 复制项目 ---
const handleCopy = async (row) => {
  try {
    loading.value = true
    await copyProject(row.id)
    ElMessage.success('项目已复制')
    loadData()
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

// --- 导出项目 ---
const handleExport = async (row) => {
  try {
    const data = await exportProjectApi(row.id)
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `mock_${row.name}_${new Date().getTime()}.json`
    link.click()
    URL.revokeObjectURL(link.href)
    ElMessage.success('导出成功')
  } catch (e) {
    console.error(e)
  }
}

// --- 导入项目 ---
const triggerImport = () => {
  fileInput.value.click()
}

const handleImportFile = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  event.target.value = '' // 清空以允许重复上传
  
  try {
    loading.value = true
    await importProjectApi(file)
    ElMessage.success('导入成功')
    loadData()
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-actions {
  display: flex;
  gap: 10px;
}
.tips {
  font-size: 12px;
  color: #999;
  line-height: 1.5;
  margin-top: 5px;
}
.url-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
}
.url-tag {
  font-family: 'Consolas', monospace; 
  font-size: 13px;
}
.proxy-text {
  font-family: 'Consolas', monospace;
  color: #666;
}
</style>