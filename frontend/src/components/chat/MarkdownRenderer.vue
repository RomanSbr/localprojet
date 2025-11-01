<template>
  <div class="markdown" v-html="rendered" />
</template>

<script setup lang="ts">
import MarkdownIt from "markdown-it";
import { computed } from "vue";

const props = defineProps<{
  content: string;
}>();

const md = new MarkdownIt({
  linkify: true,
  breaks: true
});

const rendered = computed(() => md.render(props.content));
</script>

<style scoped>
.markdown :deep(p) {
  margin: 0 0 0.6rem;
}

.markdown :deep(code) {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  background: rgba(0, 0, 0, 0.7);
  border-radius: 0.4rem;
  padding: 0.2rem 0.4rem;
  border: 1px solid rgba(57, 255, 20, 0.3);
}

.markdown :deep(pre) {
  background: rgba(0, 0, 0, 0.85);
  padding: 0.75rem;
  border-radius: 0.75rem;
  overflow-x: auto;
  border: 1px solid rgba(57, 255, 20, 0.25);
  color: #c6ffd9;
}

.markdown :deep(a) {
  color: #39ff14;
  text-decoration: underline;
}
</style>
