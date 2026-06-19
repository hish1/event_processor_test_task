import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SPaymentsBase(BaseModel):
    """Базовая схема для Payments."""

    clid: str
    payout: float
    ts: datetime.date

    model_config = ConfigDict(from_attributes=True)


class SPaymentsWithId(SPaymentsBase):
    """Схема для Payments с id."""

    id: UUID

