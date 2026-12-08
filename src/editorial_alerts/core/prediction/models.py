
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from editorial_alerts.core.base.models import Base


class Prediction(Base):
    __tablename__ = "predictions"

    uuid: Mapped[UUID] = mapped_column(primary_key=True, defalt = True)
    editorial_update_uuid: Mapped[UUID] = mapped_column(ForeignKey("editorial_updates.id"), nullable=False)
    origin: Mapped[str] = mapped_column(String(50), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    result: Mapped[str | None] = mapped_column(nullable=True)
    error_message: Mapped[str | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
