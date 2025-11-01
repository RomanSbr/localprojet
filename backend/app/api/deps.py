from fastapi import Depends

from app.services.agent import AgentClient, get_agent_client
from app.services.github import GitHubWorkspaceService, get_github_service


def get_agent(agent: AgentClient = Depends(get_agent_client)) -> AgentClient:
    return agent


def get_github(github: GitHubWorkspaceService = Depends(get_github_service)) -> GitHubWorkspaceService:
    return github
