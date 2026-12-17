from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict

from editorial_alerts.core.article.schemas import ArticleSchemaOut
from editorial_alerts.core.base.schemas import BaseSchema
from editorial_alerts.core.editorial.schemas import EditorialSchemaOut


class PredictionSchemaIn(BaseSchema):
    model_config = ConfigDict(extra="forbid")

    editorial_update_uuid: UUID
    origin: Literal["cli", "api"] = "api"


class PredictionSchemaOut(BaseSchema):
    uuid: UUID
    editorial_update_uuid: UUID
    origin: str
    model_version: str
    status: Literal["succeeded", "failed"]
    result: str | None = None
    error_message: str | None = None
    created_at: datetime


class PredictionTraceSchemaOut(BaseSchema):
    prediction: PredictionSchemaOut
    editorial_update: EditorialSchemaOut
    article: ArticleSchemaOut