from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.payments.schemas import SPaymentsBase
from app.api.payments.service import PaymentsService
from app.database import get_db_session

router = APIRouter(prefix="/payments", tags=["Payment Service"])


@router.post("")
async def create_payment(
    data: SPaymentsBase,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Эндпоинт для добавления нового платежа."""

    payload = data.model_dump()
    clid_ts = {
        "clid": payload["clid"],
        "ts": payload["ts"],
    }
    is_ex_obj = await PaymentsService.get_object_by_arg(clid_ts, session)

    if not is_ex_obj:
        await PaymentsService.create_object(data, session)

