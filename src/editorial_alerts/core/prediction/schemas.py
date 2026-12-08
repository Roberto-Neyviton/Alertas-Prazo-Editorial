from datetime import datetime
from typing import Literal
from uuid import UUID

from editorial_alerts.core.article.schemas import ArticleSchemaOut
from editorial_alerts.core.base.schemas import BaseSchema
from editorial_alerts.core.editorial.schemas import EditorialSchemaOut


class PredictionSchemaIn(BaseSchema):
    editorial_update_uuid: UUID
    origin: Literal["cli", "api"] = "api"


class PredictionSchemaOut(BaseSchema):
    uuid: UUID
    editorial_update_uuid: UUID
    origin: str
    model_version: str
    status: Literal["succeeded", "failed"]
    result: str | None
    error_message: str | None
    created_at: datetime


class PredictionTraceSchemaOut(BaseSchema):
    prediction: PredictionSchemaOut
    editorial_update: EditorialSchemaOut
    article: ArticleSchemaOut