<template>
  <div class="repo-browser">
    <header class="repo-browser__header">
      <div class="repo-browser__title">
        <h2>Репозиторий</h2>
        <div class="repo-browser__github">
          <template v-if="!sessionStore.activeSession?.github_connected">
            <button class="primary" @click="handleGithubConnect" :disabled="!sessionStore.activeSessionId">
              Подключить GitHub
            </button>
          </template>
          <template v-else>
            <span class="repo-browser__username">
              GitHub: {{ sessionStore.activeSession?.github_username ?? "подключено" }}
            </span>
            <button class="ghost" @click="handleGithubDisconnect">Отключить</button>
          </template>
        </div>
      </div>

      <div v-if="sessionStore.activeSession?.github_connected" class="repo-browser__selectors">
        <label>
          Репозиторий
          <select v-model="selectedRepoFullName" @change="onRepoChange">
            <option value="" disabled>Выберите репозиторий</option>
            <option v-for="repo in repoStore.repos" :key="repo.full_name ?? repo.name" :value="repo.full_name ?? repo.name">
              {{ repo.full_name ?? repo.name }}
            </option>
          </select>
        </label>
        <label>
          Ветка
          <select v-model="selectedBranch" @change="onBranchChange" :disabled="!repoStore.branches.length">
            <option value="" disabled>Выберите ветку</option>
            <option v-for="branch in repoStore.branches" :key="branch" :value="branch">
              {{ branch }}
            </option>
          </select>
        </label>
      </div>

      <div class="meta" v-if="sessionStore.activeSession?.repository_url">
        Активный репозиторий:
        <span>{{ sessionStore.activeSession?.repository_url }}</span>
        <span v-if="sessionStore.activeSession?.default_branch">· {{ sessionStore.activeSession?.default_branch }}</span>
      </div>
    </header>

    <section class="repo-browser__content">
      <aside class="repo-browser__tree">
        <div class="tree__header">
          <span>Файловое дерево</span>
          <button class="ghost" @click="refreshTree" :disabled="!repoStore.hasRepo">Обновить</button>
        </div>
        <div class="tree__body" v-if="repoStore.hasRepo">
          <RepoTree
            :nodes="repoStore.tree"
            :selected-path="repoStore.selectedPath"
            :expanded="expanded"
            @select="handleSelect"
            @expand="handleExpand"
          />
        </div>
        <p v-else class="placeholder">
          Авторизуйтесь в GitHub и выберите репозиторий, чтобы увидеть структуру файлов.
        </p>
      </aside>

      <main class="repo-browser__editor" v-if="repoStore.hasRepo">
        <div class="editor__header">
          <span>{{ repoStore.selectedPath ?? "Выберите файл" }}</span>
          <div class="editor__actions">
            <button class="ghost" @click="repoStore.loadDiff()" :disabled="!repoStore.selectedPath">Обновить diff</button>
            <button class="primary" @click="saveChanges" :disabled="!repoStore.selectedPath">Сохранить</button>
          </div>
        </div>
        <div class="editor__body">
          <MonacoEditor
            v-if="repoStore.selectedPath"
            v-model:value="repoStore.fileContent"
            :language="editorLanguage"
            theme="vs-dark"
            :options="editorOptions"
          />
          <div v-else class="placeholder">Выберите файл в дереве, чтобы открыть редактор.</div>
        </div>
        <footer class="editor__footer">{{ repoStore.statusMessage }}</footer>
      </main>

      <aside class="repo-browser__side" v-if="repoStore.hasRepo">
        <section class="diff">
          <h3>Diff</h3>
          <pre class="diff__content">{{ repoStore.diff }}</pre>
        </section>
        <section class="jobs">
          <h3>Задачи</h3>
          <ul>
            <li v-for="job in sessionStore.activeJobs" :key="job.id">
              <div class="job__header">
                <span class="job__status" :class="`status-${job.status}`">{{ job.status }}</span>
                <span class="job__command">{{ formatCommand(job.command) }}</span>
              </div>
              <div v-if="job.stdout" class="job__log">{{ job.stdout }}</div>
              <div v-if="job.stderr" class="job__log job__log--error">{{ job.stderr }}</div>
            </li>
          </ul>
        </section>
      </aside>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from "vue";

import MonacoEditor from "@/components/repo/MonacoEditor.vue";

import RepoTree from "@/components/repo/RepoTree.vue";
import { useRepoStore } from "@/store/repo";
import { useSessionStore } from "@/store/session";

const repoStore = useRepoStore();
const sessionStore = useSessionStore();

const expanded = reactive<Record<string, boolean>>({ ".": true });
const selectedRepoFullName = ref<string>("");
const selectedBranch = ref<string>("");

const editorOptions = {
  automaticLayout: true,
  minimap: { enabled: false },
  fontSize: 14,
  scrollBeyondLastLine: false
};

const editorLanguage = computed(() => {
  const path = repoStore.selectedPath ?? "";
  if (path.endsWith(".ts") || path.endsWith(".tsx")) return "typescript";
  if (path.endsWith(".js") || path.endsWith(".jsx")) return "javascript";
  if (path.endsWith(".py")) return "python";
  if (path.endsWith(".vue")) return "vue";
  if (path.endsWith(".json")) return "json";
  return "plaintext";
});

function resetTreeState() {
  Object.keys(expanded).forEach((key) => delete expanded[key]);
  expanded["."] = true;
  selectedRepoFullName.value = "";
  selectedBranch.value = "";
}

watch(
  () => sessionStore.activeSession,
  async (session) => {
    repoStore.reset();
    resetTreeState();

    if (session?.github_connected) {
      const list = await repoStore.loadRepos();
      if (session?.repository_url) {
        const fullName = extractFullName(session.repository_url);
        const match = list.find((item) => (item.full_name ?? item.name) === fullName);
        if (match) {
          selectedRepoFullName.value = match.full_name ?? match.name;
          await repoStore.loadBranches(selectedRepoFullName.value);
          selectedBranch.value = session.default_branch ?? match.default_branch ?? repoStore.branches[0] ?? "";
        }
      } else if (list.length && !selectedRepoFullName.value) {
        selectedRepoFullName.value = list[0].full_name ?? list[0].name;
        await repoStore.loadBranches(selectedRepoFullName.value);
        selectedBranch.value = repoStore.branches[0] ?? "";
        if (selectedBranch.value) {
          await onBranchChange();
        }
      }
    }

    if (session?.repository_url) {
      repoStore.branch = session.default_branch ?? null;
      await repoStore.loadTree();
    }
  },
  { immediate: true }
);

onMounted(() => {
  window.addEventListener("message", handleWindowMessage);
});

onUnmounted(() => {
  window.removeEventListener("message", handleWindowMessage);
});

function handleWindowMessage(event: MessageEvent) {
  if (typeof event.data !== "object" || !event.data) return;
  if (event.data.type === "github_oauth" && event.data.status === "success") {
    sessionStore.refreshActiveSession().then(() => {
      repoStore.loadRepos();
    });
  }
}

async function handleGithubConnect() {
  await repoStore.startGithubOAuth();
}

async function handleGithubDisconnect() {
  await repoStore.disconnectGithubAccount();
}

async function onRepoChange() {
  if (!selectedRepoFullName.value) return;
  await repoStore.loadBranches(selectedRepoFullName.value);
  selectedBranch.value = repoStore.branches[0] ?? "";
  if (selectedBranch.value) {
    await onBranchChange();
  }
}

async function onBranchChange() {
  if (!selectedRepoFullName.value || !selectedBranch.value) return;
  const repo = repoStore.repos.find((item) => (item.full_name ?? item.name) === selectedRepoFullName.value);
  const repoUrl = repo?.https_url ?? repo?.ssh_url ?? "";
  if (!repoUrl) return;
  await repoStore.setSessionRepo(repoUrl, selectedBranch.value);
}

async function refreshTree() {
  await repoStore.loadTree();
}

async function handleSelect(path: string) {
  await repoStore.selectFile(path);
}

async function handleExpand(path: string) {
  expanded[path] = !expanded[path];
  if (expanded[path]) {
    await repoStore.loadTree(path, 2);
  }
}

async function saveChanges() {
  await repoStore.saveFile();
}

function formatCommand(command?: string[] | string) {
  if (!command) return "";
  return Array.isArray(command) ? command.join(" ") : command;
}

function extractFullName(repoUrl: string): string {
  try {
    const clean = repoUrl.replace(/\.git$/, "").replace(/^git@github.com:/, "https://github.com/");
    const parts = clean.split("/");
    return parts.slice(-2).join("/");
  } catch (err) {
    return "";
  }
}
</script>

<style scoped>
.repo-browser {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  height: 100%;
  background: rgba(0, 0, 0, 0.88);
  padding: 1rem;
  color: #c6ffd9;
}

.repo-browser__header {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}

.repo-browser__title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.repo-browser__github {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.repo-browser__username {
  font-weight: 600;
  color: #39ff14;
}

.repo-browser__selectors {
  display: flex;
  gap: 1rem;
  align-items: flex-end;
}

.repo-browser__selectors label {
  display: flex;
  flex-direction: column;
  font-size: 0.85rem;
  gap: 0.35rem;
  color: #39ff14;
}

.repo-browser__selectors select {
  background: #050505;
  border: 1px solid rgba(57, 255, 20, 0.4);
  border-radius: 0.6rem;
  padding: 0.5rem 0.75rem;
  color: #c6ffd9;
}

.repo-browser__content {
  flex: 1;
  display: grid;
  grid-template-columns: 280px 1fr 320px;
  gap: 1rem;
  min-height: 0;
}

.repo-browser__tree,
.repo-browser__editor,
.repo-browser__side {
  background: rgba(5, 5, 5, 0.92);
  border: 1px solid rgba(57, 255, 20, 0.2);
  border-radius: 0.9rem;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.tree__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
  font-weight: 600;
  color: #39ff14;
}

.tree__body {
  flex: 1;
  overflow-y: auto;
}

.editor__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
  font-weight: 600;
  color: #39ff14;
}

.editor__body {
  flex: 1;
  background: rgba(0, 0, 0, 0.85);
  border-radius: 0.75rem;
  overflow: hidden;
}

.editor__footer {
  margin-top: 0.75rem;
  font-size: 0.8rem;
  color: rgba(198, 255, 217, 0.7);
}

.diff {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.diff__content {
  flex: 1;
  background: rgba(0, 0, 0, 0.85);
  border-radius: 0.75rem;
  padding: 0.75rem;
  overflow: auto;
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.85rem;
  color: #c6ffd9;
}

.jobs {
  margin-top: 1rem;
}

.jobs ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.job__header {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.job__status {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #39ff14;
}

.status-queued {
  color: #f1fa8c;
}
.status-running {
  color: #39ff14;
}
.status-succeeded {
  color: #39ff14;
}
.status-failed {
  color: #ff5555;
}

.job__log {
  background: rgba(0, 0, 0, 0.75);
  padding: 0.6rem;
  border-radius: 0.6rem;
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.8rem;
  white-space: pre-wrap;
  color: #c6ffd9;
}

.job__log--error {
  border: 1px solid rgba(255, 85, 85, 0.4);
}

.meta span {
  color: #39ff14;
  margin-left: 0.5rem;
}

.placeholder {
  opacity: 0.6;
  font-size: 0.9rem;
  color: #7cff7c;
}

.primary,
.secondary,
.ghost {
  border-radius: 0.75rem;
  padding: 0.6rem 1rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
}

.primary {
  background: linear-gradient(135deg, #004400, #39ff14);
  color: #000;
  box-shadow: 0 0 12px rgba(57, 255, 20, 0.4);
}

.secondary {
  background: rgba(57, 255, 20, 0.2);
  color: #c6ffd9;
}

.ghost {
  background: transparent;
  border: 1px dashed rgba(57, 255, 20, 0.5);
  color: #39ff14;
}

select:focus {
  outline: none;
  border-color: rgba(57, 255, 20, 0.8);
  box-shadow: 0 0 0 2px rgba(57, 255, 20, 0.25);
}
</style>
