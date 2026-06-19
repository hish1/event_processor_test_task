from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.clicks.schemas import SClicksBase
from app.api.clicks.service import ClicksService
from app.database import get_db_session

router = APIRouter(prefix="/clicks", tags=["ADs Service"])


@router.post("")
async def create_click(
    data: SClicksBase,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Эндпоинт для добавления нового клика."""

    payload = data.model_dump()
    clid = {
        "clid": payload["clid"],
    }
    is_ex_obj = await ClicksService.get_one_by_arg(clid, session)

    if not is_ex_obj:
        await ClicksService.create_object(data, session)
