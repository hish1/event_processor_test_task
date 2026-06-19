
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.api.send_queue.models import Queue


class Click(Base):
    """Клики полученные от ADs Service."""

    __tablename__ = "clicks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.UUID)
    clid: Mapped[str] = mapped_column(unique=True, index=True)
    ad_id: Mapped[int] = mapped_column()
    click_spend: Mapped[float] = mapped_column()
    ts: Mapped[datetime] = mapped_column()

    queues: Mapped["Queue"] = relationship(
        "Queue",
        back_populates="click",
        uselist=True,
    )
