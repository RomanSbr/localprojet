<template>
  <ul class="tree">
    <li v-for="node in nodes" :key="node.path">
      <div
        class="tree__item"
        :class="{ active: selectedPath === node.path }"
        @click="handleSelect(node)"
      >
        <span v-if="node.type === 'directory'" class="tree__icon" @click.stop="toggle(node)">
          {{ isExpanded(node.path) ? '-' : '+' }}
        </span>
        <span v-else class="tree__icon">•</span>
        <span class="tree__name">{{ node.name }}</span>
      </div>
      <RepoTree
        v-if="node.type === 'directory' && isExpanded(node.path) && node.children?.length"
        :nodes="node.children"
        :selected-path="selectedPath"
        :expanded="expanded"
        @select="emit('select', $event)"
        @expand="emit('expand', $event)"
      />
      <div
        v-if="node.type === 'directory' && isExpanded(node.path) && node.has_more"
        class="tree__load-more"
        @click.stop="emit('expand', node.path)"
      >
        Загрузить ещё...
      </div>
    </li>
  </ul>
</template>

<script setup lang="ts">
defineOptions({ name: "RepoTree" });

import type { RepoTreeNode } from "@/api/github";

const props = defineProps<{
  nodes: RepoTreeNode[];
  selectedPath: string | null;
  expanded: Record<string, boolean>;
}>();

const emit = defineEmits<{
  select: [path: string];
  expand: [path: string];
}>();

const isExpanded = (path: string) => props.expanded[path];

function handleSelect(node: RepoTreeNode) {
  if (node.type === "file") {
    emit("select", node.path);
  } else {
    emit("expand", node.path);
  }
}

function toggle(node: RepoTreeNode) {
  emit("expand", node.path);
}
</script>

<style scoped>
.tree {
  list-style: none;
  margin: 0;
  padding-left: 0.75rem;
  font-size: 0.9rem;
}

.tree__item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.15rem 0.25rem;
  cursor: pointer;
  border-radius: 0.5rem;
  color: rgba(198, 255, 217, 0.85);
}

.tree__item:hover {
  background: rgba(57, 255, 20, 0.12);
}

.tree__item.active {
  background: rgba(57, 255, 20, 0.4);
  color: #101010;
}

.tree__icon {
  width: 1rem;
  text-align: center;
  font-weight: 700;
}

.tree__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree__load-more {
  margin-left: 1.25rem;
  padding: 0.2rem 0.4rem;
  border-radius: 0.4rem;
  cursor: pointer;
  color: rgba(57, 255, 20, 0.85);
}

.tree__load-more:hover {
  background: rgba(57, 255, 20, 0.18);
}
</style>
