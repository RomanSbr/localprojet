import { defineStore } from "pinia";
import { computed, ref } from "vue";

import client from "@/api/client";
import {
  buildGithubLoginUrl,
  disconnectGithub,
  fetchBranches,
  fetchDiff,
  fetchFile,
  fetchRepoTree,
  fetchRepos,
  updateFile,
  type GitRepoInfo,
  type RepoTreeNode
} from "@/api/github";
import { useSessionStore } from "@/store/session";

export const useRepoStore = defineStore("repo", () => {
  const sessionStore = useSessionStore();
  const tree = ref<RepoTreeNode[]>([]);
  const selectedPath = ref<string | null>(null);
  const fileContent = ref<string>("");
  const diff = ref<string>("");
  const loading = ref(false);
  const branch = ref<string | null>(null);
  const statusMessage = ref<string>("");
  const repos = ref<GitRepoInfo[]>([]);
  const branches = ref<string[]>([]);
  const selectedRepo = ref<string | null>(null);

  const repoUrl = computed(() => {
    const active = sessionStore.activeSession;
    return active?.repository_url ?? null;
  });

  const sessionId = computed(() => sessionStore.activeSessionId);

  const hasRepo = computed(() => Boolean(repoUrl.value));

  async function setSessionRepo(url: string, defaultBranch?: string | null) {
    const sessionId = sessionStore.activeSessionId;
    if (!sessionId) throw new Error("Нет активной сессии");
    await client.patch(`/sessions/${sessionId}`, {
      repository_url: url,
      default_branch: defaultBranch ?? null
    });
    await sessionStore.refreshActiveSession();
    branch.value = defaultBranch ?? null;
    tree.value = [];
    selectedPath.value = null;
    await loadTree();
  }

  async function startGithubOAuth() {
    if (!sessionId.value) throw new Error("Нет активной сессии");
    try {
      const authUrl = await buildGithubLoginUrl(sessionId.value);
      window.open(authUrl, "github_oauth", "width=600,height=700");
    } catch (error) {
      console.error("GitHub OAuth error", error);
      alert("GitHub OAuth недоступен. Проверьте конфигурацию на сервере.");
    }
  }

  async function disconnectGithubAccount() {
    if (!sessionId.value) return;
    await disconnectGithub(sessionId.value);
    repos.value = [];
    branches.value = [];
    selectedRepo.value = null;
    await sessionStore.refreshActiveSession();
  }

  async function loadRepos() {
    if (!sessionId.value) return [];
    repos.value = await fetchRepos(sessionId.value);
    return repos.value;
  }

  async function loadBranches(repoFullName: string) {
    if (!sessionId.value) return [];
    branches.value = await fetchBranches(sessionId.value, repoFullName);
    selectedRepo.value = repoFullName;
    return branches.value;
  }

  function setNodeChildren(path: string, children: RepoTreeNode[]) {
    if (path === "." || path === "") {
      tree.value = children;
      return;
    }
    const segments = path.split("/").filter(Boolean);
    let currentNodes = tree.value;
    let parent: RepoTreeNode | null = null;
    for (const segment of segments) {
      parent = currentNodes.find((node) => node.name === segment) ?? null;
      if (!parent || parent.type !== "directory") return;
      parent.children = parent.children ?? [];
      currentNodes = parent.children;
    }
    if (parent) {
      parent.children = children;
      parent.has_more = false;
    }
  }

  async function loadTree(path = ".", depth = 2) {
    if (!repoUrl.value || !sessionId.value) return [];
    loading.value = true;
    try {
      const data = await fetchRepoTree(sessionId.value, repoUrl.value, { branch: branch.value, path, depth });
      setNodeChildren(path, data);
      return data;
    } finally {
      loading.value = false;
    }
  }

  async function selectFile(path: string) {
    if (!repoUrl.value || !sessionId.value) return;
    selectedPath.value = path;
    const file = await fetchFile(sessionId.value, repoUrl.value, path, branch.value);
    fileContent.value = file.content;
    statusMessage.value = `Последний коммит: ${file.last_commit ?? "N/A"}`;
    await loadDiff();
  }

  async function saveFile(commitMessage?: string) {
    if (!repoUrl.value || !selectedPath.value || !sessionId.value) return;
    await updateFile(sessionId.value, repoUrl.value, {
      path: selectedPath.value,
      content: fileContent.value,
      branch: branch.value,
      commit_message: commitMessage
    });
    statusMessage.value = "Изменения сохранены";
    await loadDiff();
  }

  async function loadDiff(path?: string | null) {
    if (!repoUrl.value || !sessionId.value) return;
    diff.value = await fetchDiff(sessionId.value, repoUrl.value, {
      branch: branch.value,
      path: path ?? selectedPath.value,
      staged: false
    });
  }

  function reset() {
    tree.value = [];
    selectedPath.value = null;
    fileContent.value = "";
    diff.value = "";
    statusMessage.value = "";
    branch.value = null;
    repos.value = [];
    branches.value = [];
    selectedRepo.value = null;
  }

  return {
    tree,
    selectedPath,
    fileContent,
    diff,
    loading,
    branch,
    statusMessage,
    repos,
    branches,
    selectedRepo,
    repoUrl,
    hasRepo,
    setSessionRepo,
    startGithubOAuth,
    disconnectGithubAccount,
    loadRepos,
    loadBranches,
    loadTree,
    selectFile,
    saveFile,
    loadDiff,
    reset
  };
});
