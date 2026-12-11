import { createRouter, createWebHashHistory, createWebHistory, type RouteRecordRaw } from 'vue-router';
import HomeView from '@/views/HomeView.vue';

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: HomeView,
    meta: {
      title: 'Taikisha India — IoT & Digital Engineering',
    },
  },
  {
    path: '/products/i-tips',
    name: 'product-i-tips',
    component: () => import('@/views/ModuleBriefView.vue'),
    props: { moduleId: 'i-tips' },
    meta: { title: 'i-TIPS — Industrial IoT Suite (Integrated Plant Suite) | Taikisha India' },
  },
  {
    path: '/products/i-vision',
    name: 'product-i-vision',
    component: () => import('@/views/ModuleBriefView.vue'),
    props: { moduleId: 'i-vision' },
    meta: { title: 'i-Vision — Industrial Vision | Taikisha India' },
  },
  {
    path: '/products/i-assist',
    name: 'product-i-assist',
    component: () => import('@/views/ModuleBriefView.vue'),
    props: { moduleId: 'i-assist' },
    meta: { title: 'i-Assist — Industrial Assist | Taikisha India' },
  },
  {
    path: '/research/xr',
    name: 'research-xr',
    component: () => import('@/views/ModuleBriefView.vue'),
    props: { moduleId: 'xr' },
    meta: { title: 'XR — Extended Reality | Taikisha India' },
  },
  {
    path: '/research/physical-ai',
    name: 'research-physical-ai',
    component: () => import('@/views/ModuleBriefView.vue'),
    props: { moduleId: 'physical-ai' },
    meta: { title: 'Physical AI — Embodied Control & Motion | Taikisha India' },
  },
  {
    path: '/research/i-motion',
    redirect: '/research/physical-ai',
  },
  {
    path: '/privacy',
    name: 'privacy',
    component: () => import('@/views/LegalView.vue'),
    props: { documentType: 'privacy' },
    meta: { title: 'Privacy Policy | Taikisha India IoT' },
  },
  {
    path: '/terms',
    name: 'terms',
    component: () => import('@/views/LegalView.vue'),
    props: { documentType: 'terms' },
    meta: { title: 'Terms of Use | Taikisha India IoT' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'Page Not Found | Taikisha India IoT' },
  },
];

const useHashRouter = import.meta.env.VITE_ROUTER_MODE === 'hash';
const baseUrl = import.meta.env.BASE_URL || '/';

const router = createRouter({
  history: useHashRouter ? createWebHashHistory(baseUrl) : createWebHistory(baseUrl),
  routes,
  scrollBehavior(to, from, savedPosition) {
    // Always start cleanly at the top on initial page load / refresh (ignore stale hashes or saved scroll)
    if (from.matched.length === 0) {
      return { top: 0, left: 0 };
    }
    if (savedPosition) {
      return savedPosition;
    }
    if (to.hash) {
      return { el: to.hash, behavior: 'smooth', top: 84 };
    }
    return { top: 0, left: 0 };
  },
});

router.afterEach((to) => {
  if (typeof document !== 'undefined' && typeof to.meta?.title === 'string') {
    document.title = to.meta.title;
  }
});

export default router;
