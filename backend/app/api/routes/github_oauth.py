from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse, JSONResponse

from app.services.github_oauth import get_github_oauth_service, GitHubOAuthService
from app.services.workspace import WorkspaceService, get_workspace_service

router = APIRouter(prefix="/github/oauth", tags=["github"])


@router.get("/login")
async def github_login(
    session_id: UUID = Query(..., description="Идентификатор рабочей сессии"),
    oauth: GitHubOAuthService = Depends(get_github_oauth_service),
) -> dict[str, str]:
    auth_url = oauth.build_authorize_url(session_id)
    return {"auth_url": auth_url}


@router.get("/callback")
async def github_callback(
    code: str,
    state: str,
    oauth: GitHubOAuthService = Depends(get_github_oauth_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> HTMLResponse:
    payload = oauth.parse_state(state)
    session_id = UUID(payload["session_id"])

    token_data = await oauth.exchange_code_for_token(code)
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub token missing")

    user = await oauth.fetch_user(access_token)
    username = user.get("login")

    await workspace.set_github_credentials(session_id, access_token=access_token, username=username)

    html = """
    <html>
      <body style="background:#000;color:#0f0;font-family: sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;">
        <script>
          window.opener && window.opener.postMessage({ type: 'github_oauth', status: 'success', sessionId: '%(session_id)s' }, '*');
          window.close();
        </script>
        <p>Авторизация прошла успешно. Это окно можно закрыть.</p>
      </body>
    </html>
    """ % {"session_id": session_id}
    return HTMLResponse(content=html)


@router.post("/disconnect")
async def github_disconnect(
    payload: dict,
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> JSONResponse:
    session_id_raw = payload.get("session_id")
    if not session_id_raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="session_id is required")
    session_id = UUID(str(session_id_raw))
    await workspace.clear_github_credentials(session_id)
    return JSONResponse({"status": "disconnected"})
