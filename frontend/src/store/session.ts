import { defineStore } from "pinia";
import { ref, computed } from "vue";

import client from "@/api/client";
import { SessionWebSocket, type SessionEvent } from "@/api/ws";

export interface Session {
  id: string;
  name: string;
  repository_url?: string | null;
  default_branch?: string | null;
  github_connected: boolean;
  github_username?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  created_at: string;
  finish_reason?: string | null;
}

const wsClient = new SessionWebSocket();

export interface JobEvent {
  id: string;
  status: string;
  command?: string[] | string;
  stdout?: string | null;
  stderr?: string | null;
  created_at?: string;
  started_at?: string | null;
  finished_at?: string | null;
  exit_code?: number | null;
}

export const useSessionStore = defineStore("session", () => {
  const sessions = ref<Session[]>([]);
  const activeSessionId = ref<string | null>(null);
  const messages = ref<Record<string, ChatMessage[]>>({});
  const jobs = ref<Record<string, JobEvent[]>>({});
  const loading = ref(false);
  const config = ref<Record<string, unknown> | null>(null);

  const activeMessages = computed(() => {
    if (!activeSessionId.value) return [];
    return messages.value[activeSessionId.value] ?? [];
  });

  const activeJobs = computed(() => {
    if (!activeSessionId.value) return [];
    return jobs.value[activeSessionId.value] ?? [];
  });

  const activeSession = computed(() => {
    if (!activeSessionId.value) return null;
    return sessions.value.find((session) => session.id === activeSessionId.value) ?? null;
  });

  async function loadConfig() {
    const { data } = await client.get("/config");
    config.value = data;
    return data;
  }

  async function loadSessions() {
    const { data } = await client.get<Session[]>("/sessions");
    sessions.value = data;
    return data;
  }

  async function createSession(payload: { name?: string; repository_url?: string | null }) {
    const { data } = await client.post<Session>("/sessions", payload);
    sessions.value.push(data);
    setActiveSession(data.id);
    await subscribeToSession(data.id);
    return data;
  }

  function setActiveSession(sessionId: string) {
    activeSessionId.value = sessionId;
  }

  async function subscribeToSession(sessionId: string) {
    wsClient.disconnect();
    messages.value[sessionId] = messages.value[sessionId] ?? [];
    jobs.value[sessionId] = jobs.value[sessionId] ?? [];
    wsClient.connect(sessionId, (event: SessionEvent) => {
      if (event.type === "message" || event.type === "history") {
        const payload = event.payload;
        const sessionMessages = messages.value[sessionId] ?? [];
        const exists = sessionMessages.some((message) => message.id === payload.id);
        if (!exists) {
          sessionMessages.push({
            id: payload.id,
            role: payload.role as ChatMessage["role"],
            content: payload.content,
            created_at: payload.created_at,
            finish_reason: payload.finish_reason
          });
          messages.value[sessionId] = [...sessionMessages];
        }
      } else if (event.type === "job") {
        const sessionJobs = jobs.value[sessionId] ?? [];
        const existingIndex = sessionJobs.findIndex((job) => job.id === event.payload.id);
        const jobEvent: JobEvent = {
          id: event.payload.id as string,
          status: event.payload.status as string,
          command: event.payload.command as string[] | string,
          stdout: (event.payload.stdout as string | null) ?? null,
          stderr: (event.payload.stderr as string | null) ?? null,
          created_at: event.payload.created_at as string | undefined,
          started_at: (event.payload.started_at as string | null) ?? null,
          finished_at: (event.payload.finished_at as string | null) ?? null,
          exit_code: (event.payload.exit_code as number | null) ?? null
        };
        if (existingIndex >= 0) {
          sessionJobs.splice(existingIndex, 1, jobEvent);
        } else {
          sessionJobs.unshift(jobEvent);
        }
        jobs.value[sessionId] = [...sessionJobs];
      }
    });
  }

  async function sendMessage(content: string) {
    if (!activeSessionId.value) throw new Error("No active session selected");
    loading.value = true;
    try {
      const { data } = await client.post<{ content: string; message_id: string }>(
        `/sessions/${activeSessionId.value}/chat/messages`,
        { message: content }
      );
      return data;
    } finally {
      loading.value = false;
    }
  }

  async function refreshActiveSession() {
    if (!activeSessionId.value) return null;
    const { data } = await client.get<Session>(`/sessions/${activeSessionId.value}`);
    const index = sessions.value.findIndex((session) => session.id === data.id);
    if (index >= 0) {
      sessions.value.splice(index, 1, data);
    } else {
      sessions.value.push(data);
    }
    return data;
  }

  function reset() {
    wsClient.disconnect();
    sessions.value = [];
    activeSessionId.value = null;
    messages.value = {};
    jobs.value = {};
  }

  return {
    sessions,
    activeSessionId,
    activeMessages,
    activeJobs,
    activeSession,
    loading,
    config,
    loadConfig,
    loadSessions,
    createSession,
    setActiveSession,
    subscribeToSession,
    sendMessage,
    refreshActiveSession,
    reset
  };
});
