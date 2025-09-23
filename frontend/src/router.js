import { createRouter, createWebHistory } from 'vue-router'
import GDEMainVueFlow from './GDEMainVueFlow.vue'
import GDEDetail from './GDEDetail.vue'

const routes = [
  {
    path: '/',
    name: 'main',
    component: GDEMainVueFlow
  },
  {
    path: '/detail/:itemKey?',
    name: 'detail',
    component: GDEDetail,
    props: true
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router