import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.api.clicks.models import Click
    from app.api.payments.models import Payment


class Queue(Base):
    """Данные для отправления в AdVantage."""

    __tablename__ = "queue"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, index=True, default=uuid.UUID)
    clid: Mapped[str] = mapped_column()
    payout: Mapped[float] = mapped_column()
    click_spend: Mapped[float] = mapped_column()
    click_ts: Mapped[datetime] = mapped_column()
    payment_ts: Mapped[datetime] = mapped_column()
    payout_currency: Mapped[str] = mapped_column(default="USD")
    click_spend_currency: Mapped[str] = mapped_column(default="USD")

    sent_status: Mapped[bool] = mapped_column(default=False)

    click_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clicks.id"))
    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payments.id"), unique=True)

    click: Mapped["Click"] = relationship(
        "Click",
        back_populates="queues",
        uselist=False,
    )
    payment: Mapped["Payment"] = relationship(
        "Payment",
        back_populates="queue",
        uselist=False,
    )
