from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from editorial_alerts.core.base.models import Base


class Prediction(Base):
    __tablename__ = "predictions"

    uuid: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    editorial_update_uuid: Mapped[UUID] = mapped_column(
        ForeignKey("editorial_updates.uuid"), nullable=False, index=True
    )
    origin: Mapped[str] = mapped_column(String(20), nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    result: Mapped[str | None] = mapped_column(String(120), default=None)
    error_message: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )