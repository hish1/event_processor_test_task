import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SQueueBase(BaseModel):
    """Базовая схема для Queue, готовая для отправки."""

    clid: str
    payout: float
    click_spend: float
    click_ts: datetime.datetime
    payment_ts: datetime.datetime
    payout_currency: str
    click_spend_currency: str

    model_config = ConfigDict(from_attributes=True)


class SQueueWithId(SQueueBase):
    """Схема для Queue с id и остальными параметрами."""

    id: UUID
    sent_status: bool
    click_id: UUID
    payment_id: UUID
