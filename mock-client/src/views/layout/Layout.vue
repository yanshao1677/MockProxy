<template>
  <div class="common-layout">
    <el-container class="layout-container">
      
      <!-- 左侧菜单栏 -->
      <el-aside width="200px" class="aside-menu">
        <div class="logo">Mock Platform</div>
        <!-- :default-active 绑定当前路由路径，实现高亮 -->
        <el-menu
          router
          :default-active="route.path" 
          background-color="#001529"
          text-color="#fff"
          active-text-color="#409EFF"
          style="border-right: none;"
        >
          <!-- index="/" 代表点击跳转到首页 -->
          <el-menu-item index="/">
            <el-icon><Odometer /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          
          <!-- index="/projects" 代表点击跳转到项目列表 -->
          <el-menu-item index="/projects">
            <el-icon><List /></el-icon>
            <span>我的项目</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <el-container>
        <!-- 顶部栏 -->
        <el-header class="header">
          <div class="header-content">
            <!-- 面包屑导航 -->
            <el-breadcrumb separator="/">
              <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
              <el-breadcrumb-item v-if="route.path !== '/'">{{ route.meta.title || '当前页面' }}</el-breadcrumb-item>
            </el-breadcrumb>
            
            <el-dropdown>
              <span class="user-info">
                管理员 <el-icon><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="logout">退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>

        <!-- 主内容区 -->
        <el-main class="main-content">
          <router-view />
        </el-main>
      </el-container>

    </el-container>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../../stores/user'
import { Odometer, List, ArrowDown } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const logout = () => {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout-container { height: 100vh; }
.aside-menu { background-color: #001529; color: white; display: flex; flex-direction: column; }
.logo {
  height: 60px;
  line-height: 60px;
  text-align: center;
  font-size: 18px;
  font-weight: bold;
  background-color: #002140;
}
.header { background-color: #fff; border-bottom: 1px solid #ddd; display: flex; align-items: center; }
.header-content { width: 100%; display: flex; justify-content: space-between; align-items: center; }
.main-content { background-color: #f0f2f5; padding: 20px; }
.user-info { cursor: pointer; display: flex; align-items: center; gap: 5px; }
</style>