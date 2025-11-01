<template>
  <div class="chat-panel">
    <div class="chat-panel__messages" ref="scrollRef">
      <MessageBubble
        v-for="message in messages"
        :key="message.id"
        :role="message.role"
        :created-at="message.created_at"
      >
        <MarkdownRenderer :content="message.content" />
      </MessageBubble>
      <div v-if="loading" class="chat-panel__loading">
        <span class="dot"></span>
        <span class="dot"></span>
        <span class="dot"></span>
      </div>
    </div>
    <form class="chat-panel__composer" @submit.prevent="handleSend">
      <textarea
        v-model="input"
        placeholder="Спроси ассистента…"
        rows="3"
        :disabled="loading"
        @keydown.enter.exact.prevent="handleSend"
      ></textarea>
      <div class="actions">
        <button type="submit" class="primary" :disabled="loading || !input.trim()">
          Отправить
        </button>
      </div>
    </form>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from "vue";

import MessageBubble from "@/components/chat/MessageBubble.vue";
import MarkdownRenderer from "@/components/chat/MarkdownRenderer.vue";
import type { ChatMessage } from "@/store/session";

const props = defineProps<{
  messages: ChatMessage[];
  loading: boolean;
}>();

const emit = defineEmits<{
  send: [content: string];
}>();

const input = ref("");
const scrollRef = ref<HTMLDivElement | null>(null);

function handleSend() {
  const content = input.value.trim();
  if (!content) return;
  emit("send", content);
  input.value = "";
}

watch(
  () => props.messages,
  async () => {
    await nextTick();
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight;
    }
  },
  { deep: true }
);
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: linear-gradient(180deg, rgba(0, 0, 0, 0.96), rgba(0, 0, 0, 0.82));
}

.chat-panel__messages {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
}

.chat-panel__composer {
  border-top: 1px solid rgba(57, 255, 20, 0.2);
  padding: 1rem 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  background: rgba(5, 5, 5, 0.95);
}

textarea {
  width: 100%;
  background: rgba(0, 0, 0, 0.7);
  color: #c6ffd9;
  border: 1px solid rgba(57, 255, 20, 0.35);
  border-radius: 0.75rem;
  padding: 0.75rem;
  resize: vertical;
  font: inherit;
  line-height: 1.4;
}

textarea:focus {
  outline: none;
  border-color: rgba(57, 255, 20, 0.7);
  box-shadow: 0 0 0 2px rgba(57, 255, 20, 0.25);
}

.actions {
  display: flex;
  justify-content: flex-end;
}

.primary {
  background: linear-gradient(135deg, #004400, #39ff14);
  border: none;
  color: #000;
  font-weight: 600;
  padding: 0.55rem 1.1rem;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  box-shadow: 0 0 12px rgba(57, 255, 20, 0.4);
}

.primary:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  box-shadow: none;
}

.primary:not(:disabled):hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 18px rgba(57, 255, 20, 0.45);
}

.chat-panel__loading {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: rgba(57, 255, 20, 0.18);
  border-radius: 999px;
  padding: 0.35rem 0.6rem;
  margin-top: 0.5rem;
  align-self: flex-start;
}

.dot {
  width: 8px;
  height: 8px;
  background: #39ff14;
  border-radius: 50%;
  animation: pulse 1.4s infinite ease-in-out;
}

.dot:nth-child(2) {
  animation-delay: 0.2s;
}

.dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes pulse {
  0%,
  80%,
  100% {
    opacity: 0.3;
    transform: scale(0.9);
  }
  40% {
    opacity: 1;
    transform: scale(1.1);
  }
}
</style>
