from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import ConfigDict, StringConstraints

from editorial_alerts.core.base.schemas import BaseSchema

NonEmptyTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]


class ArticleSchemaIn(BaseSchema):
    model_config = ConfigDict(extra="forbid")

    title: NonEmptyTitle
    deadline: datetime | None = None


class ArticleSchemaOut(BaseSchema):
    uuid: UUID
    title: str
    deadline: datetime | None
    created_at: datetime