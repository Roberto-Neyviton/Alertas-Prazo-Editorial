from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from editorial_alerts.core.base.models import Base


class EditorialUpdate(Base):
    __tablename__ = "editorial_updates"

    uuid: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    article_uuid: Mapped[UUID] = mapped_column(
        ForeignKey("articles.uuid"), nullable=False, index=True
    )
    remaining_word_count: Mapped[int] = mapped_column(Integer, nullable=False)
    hours_until_deadline: Mapped[float] = mapped_column(Float, nullable=False)
    remaining_editorial_steps: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )