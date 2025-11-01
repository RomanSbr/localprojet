<template>
  <div :class="['bubble', role]">
    <header class="bubble__header">
      <span class="bubble__role">{{ displayRole }}</span>
      <span class="bubble__timestamp">{{ formattedTimestamp }}</span>
    </header>
    <div class="bubble__content">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  role: "user" | "assistant" | "system" | "tool";
  createdAt: string;
}>();

const displayRole = computed(() => {
  switch (props.role) {
    case "user":
      return "You";
    case "assistant":
      return "AI";
    case "system":
      return "System";
    case "tool":
      return "Tool";
    default:
      return props.role;
  }
});

const formattedTimestamp = computed(() => {
  const date = new Date(props.createdAt);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
});
</script>

<style scoped>
.bubble {
  padding: 1rem;
  border-radius: 1rem;
  margin-bottom: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  max-width: 80%;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.05);
}

.bubble.user {
  align-self: flex-end;
  background: rgba(57, 255, 20, 0.2);
  border: 1px solid rgba(57, 255, 20, 0.4);
  box-shadow: 0 0 10px rgba(57, 255, 20, 0.25);
}

.bubble.assistant {
  align-self: flex-start;
  background: rgba(0, 0, 0, 0.6);
  border: 1px solid rgba(57, 255, 20, 0.15);
}

.bubble__header {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #39ff14;
  opacity: 0.75;
}

.bubble__content {
  line-height: 1.6;
  font-size: 0.95rem;
  white-space: pre-wrap;
  color: #c6ffd9;
}
</style>
