<template>
  <div ref="containerRef" class="monaco-editor" />
</template>

<script setup lang="ts">
import loader from "@monaco-editor/loader";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps({
  value: { type: String, default: "" },
  language: { type: String, default: "plaintext" },
  theme: { type: String, default: "vs-dark" },
  options: { type: Object as () => Record<string, unknown>, default: () => ({}) }
});

const emit = defineEmits<{
  "update:value": [value: string];
}>();

const containerRef = ref<HTMLDivElement | null>(null);
let editor: import("monaco-editor").editor.IStandaloneCodeEditor | null = null;

async function createEditor() {
  if (!containerRef.value) return;
  const monaco = await loader.init();
  editor = monaco.editor.create(containerRef.value, {
    value: props.value ?? "",
    language: props.language,
    theme: props.theme,
    automaticLayout: true,
    minimap: { enabled: false },
    ...props.options
  });

  editor.onDidChangeModelContent(() => {
    const current = editor?.getValue() ?? "";
    if (current !== props.value) {
      emit("update:value", current);
    }
  });
}

onMounted(() => {
  createEditor();
});

onBeforeUnmount(() => {
  editor?.dispose();
  editor = null;
});

watch(
  () => props.value,
  (value) => {
    if (editor && typeof value === "string" && editor.getValue() !== value) {
      editor.setValue(value);
    }
  }
);

watch(
  () => props.language,
  async (language) => {
    if (editor && language) {
      const monaco = await loader.init();
      const model = editor.getModel();
      if (model) {
        monaco.editor.setModelLanguage(model, language);
      }
    }
  }
);

watch(
  () => props.theme,
  async (theme) => {
    if (theme) {
      const monaco = await loader.init();
      monaco.editor.setTheme(theme);
    }
  }
);
</script>

<style scoped>
.monaco-editor {
  width: 100%;
  height: 100%;
}
</style>
