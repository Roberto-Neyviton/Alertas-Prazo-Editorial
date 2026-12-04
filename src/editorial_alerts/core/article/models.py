from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from editorial_alerts.core.base.base import Base


class Article(Base):
    __tablename__ = "articles"

    uuid: Mapped[UUID] = mapped_column(primary_key=True, default = uuid4)
    editorial_update_uuid: Mapped[UUID] = mapped_column(ForeignKey("editorial_updates.uuid"), index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

