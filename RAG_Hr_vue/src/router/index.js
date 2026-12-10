import { createRouter, createWebHistory } from "vue-router";

const routes = [
  { path: "/", component: () => import("../components/Login.vue") },
  { path: "/chat", component: () => import("../components/Chat.vue") },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

// 未登录不能进入聊天页；已登录直接进入聊天页
router.beforeEach((to) => {
  const token = localStorage.getItem("token");
  if (to.path === "/chat" && !token) return "/";
  if (to.path === "/" && token) return "/chat";
});

export default router;
