from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["config"])


@router.get("/config", summary="Frontend bootstrap configuration")
async def read_config(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    return settings.dict_for_frontend()
