import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SClicksBase(BaseModel):
    """Базовая схема для Clicks."""

    clid: str
    ad_id: int
    click_spend: float
    ts: datetime.date

    model_config = ConfigDict(from_attributes=True)


class SClicksWithId(SClicksBase):
    """Схема для Clicks с id."""

    id: UUID

