import { createRouter, createWebHistory } from "vue-router";

const ChatWorkspace = () => import("@/pages/ChatWorkspace.vue");

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      name: "root",
      redirect: { name: "workspace" }
    },
    {
      path: "/workspace",
      name: "workspace",
      component: ChatWorkspace
    }
  ]
});

export default router;
