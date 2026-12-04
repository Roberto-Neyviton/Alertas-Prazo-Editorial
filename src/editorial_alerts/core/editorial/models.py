from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from editorial_alerts.core.base.base import Base


class EditorialUpdate(Base):
    __tablename__ = "editorial_updates"
    
    uuid: Mapped[UUID] = mapped_column(primary_key=True, defalt = uuid4)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), nullable=False)
    remaining_word_count: Mapped[int] = mapped_column(nullable=False)
    hours_until_deadline: Mapped[float] = mapped_column(nullable=False)
    remaining_editorial_steps: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
