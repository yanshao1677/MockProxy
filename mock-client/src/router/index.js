// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue')
    },
    {
      path: '/',
      name: 'Layout',
      component: () => import('../views/layout/Layout.vue'),
      // 注意：这里删除了 redirect: '/projects'
      children: [
        {
          path: '', // 空路径，代表 http://localhost:5173/
          name: 'Home',
          component: () => import('../views/Home.vue'),
          meta: { title: '仪表盘' }
        },
        {
          path: 'projects', // 对应 http://localhost:5173/projects
          name: 'ProjectList',
          component: () => import('../views/project/ProjectList.vue'),
          meta: { title: '项目列表' }
        },
        {
          path: 'project/:id', // 详情页
          name: 'ProjectDetail',
          component: () => import('../views/project/ProjectDetail.vue'),
          meta: { title: '项目详情' }
        }
      ]
    }
  ]
})


// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router