<template>
  <div class="workspace">
    <aside class="workspace__sidebar">
      <header class="workspace__header">
        <h1>Cloud AI Assistant</h1>
        <button class="primary" @click="handleNewSession">Новая сессия</button>
      </header>
      <ul class="workspace__sessions">
        <li
          v-for="session in sessions"
          :key="session.id"
          :class="{ active: session.id === activeSessionId }"
          @click="openSession(session.id)"
        >
          <div class="title">{{ session.name }}</div>
          <div class="meta">{{ session.repository_url ?? "No repo selected" }}</div>
        </li>
      </ul>
    </aside>
    <main class="workspace__main">
      <section class="workspace__chat">
        <ChatPanel :messages="messages" :loading="loading" @send="handleSend" />
      </section>
      <section class="workspace__details">
        <RepoBrowser />
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from "vue";

import ChatPanel from "@/components/chat/ChatPanel.vue";
import RepoBrowser from "@/components/repo/RepoBrowser.vue";
import { useSessionStore } from "@/store/session";

const sessionStore = useSessionStore();
const sessions = computed(() => sessionStore.sessions);
const messages = computed(() => sessionStore.activeMessages);
const loading = computed(() => sessionStore.loading);
const activeSessionId = computed(() => sessionStore.activeSessionId);

async function bootstrap() {
  await sessionStore.loadConfig();
  const sessionList = await sessionStore.loadSessions();
  if (sessionList.length) {
    const [first] = sessionList;
    sessionStore.setActiveSession(first.id);
    await sessionStore.subscribeToSession(first.id);
  } else {
    await sessionStore.createSession({});
  }
}

async function handleNewSession() {
  const name = prompt("Название новой сессии", `Workspace ${sessions.value.length + 1}`) ?? undefined;
  await sessionStore.createSession({ name });
}

async function openSession(id: string) {
  sessionStore.setActiveSession(id);
  await sessionStore.subscribeToSession(id);
}

async function handleSend(content: string) {
  await sessionStore.sendMessage(content);
}

onMounted(() => {
  bootstrap().catch((err) => console.error(err));
});
</script>

<style scoped>
.workspace {
  display: grid;
  grid-template-columns: 320px 1fr;
  height: 100vh;
  background: #000;
  color: #c6ffd9;
}

.workspace__sidebar {
  border-right: 1px solid rgba(57, 255, 20, 0.2);
  padding: 1.5rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  background: rgba(5, 5, 5, 0.92);
}

.workspace__header {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.workspace__header h1 {
  font-size: 1.25rem;
  margin: 0;
}

.workspace__sessions {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  overflow-y: auto;
}

.workspace__sessions li {
  padding: 0.75rem;
  border-radius: 0.75rem;
  background: rgba(57, 255, 20, 0.05);
  cursor: pointer;
  transition: background 0.2s ease, transform 0.1s ease;
}

.workspace__sessions li:hover {
  background: rgba(57, 255, 20, 0.12);
  transform: translateX(4px);
}

.workspace__sessions li.active {
  background: linear-gradient(135deg, rgba(57, 255, 20, 0.4), rgba(57, 255, 20, 0.15));
  border: 1px solid rgba(57, 255, 20, 0.5);
  box-shadow: 0 0 12px rgba(57, 255, 20, 0.3);
}

.workspace__sessions .title {
  font-weight: 600;
  margin-bottom: 0.3rem;
}

.workspace__sessions .meta {
  font-size: 0.75rem;
  color: rgba(124, 255, 124, 0.7);
}

.workspace__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 400px;
  gap: 0;
}

.workspace__chat,
.workspace__details {
  border-left: 1px solid rgba(57, 255, 20, 0.15);
  display: flex;
  flex-direction: column;
}

.workspace__chat {
  border-right: 1px solid rgba(57, 255, 20, 0.15);
}

.primary {
  background: linear-gradient(135deg, #004400, #39ff14);
  border: none;
  color: #000;
  font-weight: 600;
  padding: 0.6rem 0.9rem;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  box-shadow: 0 0 12px rgba(57, 255, 20, 0.4);
}

.primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 24px rgba(57, 255, 20, 0.45);
}
</style>
