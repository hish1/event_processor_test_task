from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import ops
from app.api.payments.models import Payment
from app.api.send_queue.models import Queue
from app.api.payments.schemas import SPaymentsBase
from app.service import BaseService


class PaymentsService(BaseService):
    @classmethod
    async def get_one_by_arg(
        cls,
        value: Dict[str, Any],
        session: AsyncSession,
    ) -> Payment | None:

        result: Payment | None = await ops.find_one_by_arg(Payment, value, session)

        return result

    @classmethod
    async def create_object(
        cls,
        data: SPaymentsBase,
        session: AsyncSession,
    ) -> None:

        await ops.create(Payment, data.model_dump(), session)

    @classmethod
    async def get_payments_without_queue(
        cls,
        batch_size: int,
        session: AsyncSession
    ) -> list[Payment] | None:

        stmt: Payment | None = (
            select(Payment)
            .outerjoin(Queue, Payment.id == Queue.payment_id)
            .where(Queue.id.is_(None))
            .limit(batch_size)
        )
        result = await session.execute(stmt)
        return result.scalars().all()
