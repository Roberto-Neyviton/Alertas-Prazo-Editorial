from datetime import datetime
from uuid import UUID


from editorial_alerts.core.base.schemas import BaseSchema


class PredictionSchemaOut(BaseSchema):
    uuid: UUID
    editorial_update_uuid: UUID
    origin: str
    model_version: str
    status: str
    result: str | None
    erro_message: str | None
    created_at: datetime