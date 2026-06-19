import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.api.send_queue.models import Queue


class Payment(Base):
    """Платежи полученные от Payment Service."""

    __tablename__ = "payments"

    __table_args__ = (
        UniqueConstraint(
            "clid",
            "ts",
            name="uq_payment_clid_ts",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.UUID)
    clid: Mapped[str] = mapped_column(index=True)
    ts: Mapped[datetime] = mapped_column(index=True)
    payout: Mapped[float] = mapped_column()

    queue: Mapped["Queue"] = relationship(
        "Queue",
        back_populates="payment",
        uselist=False,
    )
