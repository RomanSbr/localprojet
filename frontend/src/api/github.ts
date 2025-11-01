import client from "@/api/client";

export interface RepoTreeNode {
  type: "file" | "directory";
  name: string;
  path: string;
  size?: number;
  modified_at?: number;
  has_more?: boolean;
  children?: RepoTreeNode[];
}

export const fetchRepoTree = async (
  sessionId: string,
  repoUrl: string,
  options: { branch?: string | null; path?: string; depth?: number } = {}
) => {
  const { branch, path = ".", depth = 2 } = options;
  const { data } = await client.get<RepoTreeNode[]>("/github/tree", {
    params: {
      session_id: sessionId,
      repo_url: repoUrl,
      branch: branch ?? undefined,
      path,
      depth
    }
  });
  return data;
};

export const fetchFile = async (sessionId: string, repoUrl: string, path: string, branch?: string | null) => {
  const { data } = await client.get("/github/file", {
    params: {
      session_id: sessionId,
      repo_url: repoUrl,
      path,
      branch: branch ?? undefined
    }
  });
  return data;
};

export const updateFile = async (
  sessionId: string,
  repoUrl: string,
  payload: { path: string; content: string; commit_message?: string; branch?: string | null }
) => {
  const { data } = await client.put(
    "/github/file",
    {
      path: payload.path,
      content: payload.content,
      commit_message: payload.commit_message,
      branch: payload.branch ?? undefined
    },
    {
      params: {
        session_id: sessionId,
        repo_url: repoUrl
      }
    }
  );
  return data;
};

export const fetchDiff = async (
  sessionId: string,
  repoUrl: string,
  options: { branch?: string | null; path?: string | null; staged?: boolean } = {}
) => {
  const { data } = await client.get<{ diff: string }>("/github/diff", {
    params: {
      session_id: sessionId,
      repo_url: repoUrl,
      branch: options.branch ?? undefined,
      path: options.path ?? undefined,
      staged: options.staged ?? false
    }
  });
  return data.diff;
};

export const fetchRepos = async (sessionId: string) => {
  const { data } = await client.get<GitRepoInfo[]>("/github/repos", {
    params: {
      session_id: sessionId
    }
  });
  return data;
};

export const fetchBranches = async (sessionId: string, repoFullName: string) => {
  const { data } = await client.get<string[]>("/github/branches", {
    params: {
      session_id: sessionId,
      repo_full_name: repoFullName
    }
  });
  return data;
};

export const buildGithubLoginUrl = async (sessionId: string) => {
  const { data } = await client.get<{ auth_url: string }>("/github/oauth/login", {
    params: {
      session_id: sessionId
    }
  });
  return data.auth_url;
};

export const disconnectGithub = async (sessionId: string) => {
  await client.post("/github/oauth/disconnect", { session_id: sessionId });
};

export interface GitRepoInfo {
  name: string;
  full_name?: string | null;
  https_url?: string | null;
  ssh_url?: string | null;
  default_branch?: string | null;
  description?: string | null;
}
