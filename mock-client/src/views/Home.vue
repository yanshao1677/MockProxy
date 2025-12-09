<template>
    <div class="home-container">
      <el-card class="welcome-card">
        <h2>欢迎使用 Mock 代理平台 🚀</h2>
        <p>这里是您的个人仪表盘。</p>
        <div class="stats">
          <el-statistic title="我的项目" :value="projectCount" />
          <!-- 这里以后可以加更多统计 -->
        </div>
        <div style="margin-top: 20px">
          <el-button type="primary" @click="$router.push('/projects')">
            开始管理项目
          </el-button>
        </div>
      </el-card>
    </div>
  </template>
  
  <script setup>
  import { ref, onMounted } from 'vue'
  import { getProjectList } from '../api/project'
  
  const projectCount = ref(0)
  
  onMounted(async () => {
    try {
      const res = await getProjectList()
      projectCount.value = res.length
    } catch (e) {
      // 忽略错误
    }
  })
  </script>
  
  <style scoped>
  .welcome-card {
    max-width: 800px;
    margin: 50px auto;
    text-align: center;
  }
  .stats {
    margin-top: 30px;
    display: flex;
    justify-content: center;
  }
  </style>