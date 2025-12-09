<template>
  <div class="login-container">
    <el-card class="login-card">
      <template #header>
        <h2 class="login-title">
          {{ isRegister ? '注册新账号' : 'Mock 平台登录' }}
        </h2>
      </template>

      <el-form :model="form" ref="formRef" :rules="rules" label-width="0" size="large" :validate-on-rule-change="false" >

        <!-- 用户名 -->
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" />
        </el-form-item>

        <!-- 邮箱 (仅注册显示) -->
        <!-- <el-form-item prop="email" v-if="isRegister">
          <el-input 
            v-model="form.email" 
            placeholder="邮箱 (用于找回密码)" 
            :prefix-icon="Message" 
          />
        </el-form-item> -->

        <!-- 密码 -->
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" :prefix-icon="Lock" show-password />
        </el-form-item>

        <!-- 确认密码 (仅注册显示) -->
        <el-form-item prop="confirmPassword" v-if="isRegister">
          <el-input v-model="form.confirmPassword" type="password" placeholder="确认密码" :prefix-icon="Lock" show-password
            @keyup.enter="handleSubmit" />
        </el-form-item>

        <!-- 按钮 -->
        <el-form-item>
          <el-button type="primary" :loading="loading" class="login-btn" @click="handleSubmit">
            {{ isRegister ? '立即注册' : '登 录' }}
          </el-button>
        </el-form-item>

        <!-- 切换模式 -->
        <div class="toggle-box">
          <el-link type="primary" @click="toggleMode">
            {{ isRegister ? '已有账号？去登录' : '没有账号？去注册' }}
          </el-link>
        </div>

      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { User, Lock, Message } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const formRef = ref(null)

// 模式切换: false=登录, true=注册
const isRegister = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  // email: ''
})

// 校验规则: 确认密码
const validatePass2 = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== form.password) {
    callback(new Error('两次输入密码不一致!'))
  } else {
    callback()
  }
}

// 动态计算规则 (根据模式不同)
const rules = computed(() => {
  const baseRules = {
    username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
    password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
  }

  if (isRegister.value) {
    return {
      ...baseRules,
      // email: [
      //   { required: true, message: '请输入邮箱', trigger: 'blur' },
      //   { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }
      // ],
      confirmPassword: [
        { required: true, validator: validatePass2, trigger: 'blur' }
      ]
    }
  }
  return baseRules
})

// 切换登录/注册
const toggleMode = () => {
 // 1. 切换模式
  isRegister.value = !isRegister.value
  
  // 2. 建议：手动清空一下密码，保留用户名（用户体验更好）
  form.password = ''
  form.confirmPassword = ''
  
  // 3. 等待 DOM 更新后，强制移除红色报错
  nextTick(() => {
    formRef.value?.clearValidate()
  })
}

// 提交处理
const handleSubmit = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        if (isRegister.value) {
          // --- 注册逻辑 ---
          await userStore.register({
            username: form.username,
            password: form.password,
            // email: form.email
          })
          ElMessage.success('注册成功，已自动登录')
        } else {
          // --- 登录逻辑 ---
          await userStore.login(form.username, form.password)
          ElMessage.success('登录成功')
        }

        // 跳转首页
        router.push('/')

      } catch (error) {
        // 错误已经在 request.js 拦截器处理了
        console.error(error)
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #2d3a4b;
  background-image: linear-gradient(135deg, #2d3a4b 0%, #1c232d 100%);
}

.login-card {
  width: 420px;
  border-radius: 8px;
}

.login-title {
  text-align: center;
  margin: 0;
  color: #333;
  font-weight: 600;
}

.login-btn {
  width: 100%;
  font-size: 16px;
  padding: 20px 0;
}

.toggle-box {
  text-align: right;
  margin-top: -10px;
}
</style>