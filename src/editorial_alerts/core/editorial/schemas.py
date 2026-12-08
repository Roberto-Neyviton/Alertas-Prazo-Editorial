from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from editorial_alerts.core.base.schemas import BaseSchema

NonNegativeInt = Annotated[int, Field(ge=0)]
FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]


class EditorialSchemaIn(BaseSchema):
    article_uuid: UUID
    remaining_word_count: NonNegativeInt
    hours_until_deadline: FiniteFloat
    remaining_editorial_steps: NonNegativeInt


class EditorialSchemaOut(BaseSchema):
    uuid: UUID
    article_uuid: UUID
    remaining_word_count: int
    hours_until_deadline: float
    remaining_editorial_steps: int
    created_at: datetime