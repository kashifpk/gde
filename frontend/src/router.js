import { createRouter, createWebHistory } from 'vue-router'
import GDEMainVueFlow from './GDEMainVueFlow.vue'

const routes = [
  {
    path: '/',
    name: 'main',
    component: GDEMainVueFlow
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
