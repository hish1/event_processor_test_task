from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import ops
from app.api.clicks.models import Click
from app.api.clicks.schemas import SClicksBase
from app.service import BaseService


class ClicksService(BaseService):
    @classmethod
    async def create_object(
        cls,
        data: SClicksBase,
        session: AsyncSession,
    ) -> None:

        await ops.create(Click, data.model_dump(), session)

    @classmethod
    async def get_one_by_arg(
        cls,
        values: Dict[str, Any],
        session: AsyncSession,
    ) -> Click | None:

        result: Click | None = await ops.find_one_by_arg(Click, values, session)

        return result

    @classmethod
    async def get_by_clids(
        cls,
        clids: list[str],
        session: AsyncSession,
    ) -> list[Click]:

        stmt = select(Click).where(Click.clid.in_(clids))

        result = await session.execute(stmt)

        return result.scalars().all()
