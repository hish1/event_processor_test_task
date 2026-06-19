from typing import Any, Dict

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app import ops
from app.settings import settings
from app.api.send_queue.models import Queue
from app.api.send_queue.schemas import SQueueBase
from app.service import BaseService

BATCH_SIZE = 100

class QueueService(BaseService):
    @classmethod
    async def get_one_by_arg(
        cls,
        value: Dict[str, Any],
        session: AsyncSession,
    ) -> Queue | None:

        result: Queue | None = await ops.find_one_by_arg(Queue, value, session)

        return result

    @classmethod
    async def create_object(
        cls,
        data: SQueueBase,
        session: AsyncSession,
    ) -> None:

        await ops.create(Queue, data.model_dump(), session)

    @classmethod
    async def get_pending(
        cls,
        batch_size: int,
        session: AsyncSession,
    ) -> list[Queue]:
        """ """

        pending: list[Queue] = await ops.find_many_by_arg(
            Queue,
            filter_by={"sent_status": False}, 
            session=session,
            batch_size=batch_size
        )

        return pending

    @classmethod
    async def send_to_advantage(
        cls,
        payload: dict,
    ) -> bool:

        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.ADVANTAGE_URL,
                json=payload,
                headers={"Authorization": f"Bearer {settings.ADVANTAGE_TOKEN}"},
            )

        return response.status_code == 200
