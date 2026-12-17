from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BeforeValidator, ConfigDict, Field

from editorial_alerts.core.base.schemas import BaseSchema


def _reject_bool_and_float(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError("Valor booleano não é permitido para campo inteiro.")
    if isinstance(value, float):
        raise ValueError("Valor decimal (float) não é permitido para campo inteiro.")
    return value


def _reject_bool(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError("Valor booleano não é permitido para campo numérico.")
    return value


NonNegativeInt = Annotated[
    int,
    BeforeValidator(_reject_bool_and_float),
    Field(ge=0),
]
FiniteFloat = Annotated[
    float,
    BeforeValidator(_reject_bool),
    Field(allow_inf_nan=False),
]


class EditorialSchemaIn(BaseSchema):
    model_config = ConfigDict(extra="forbid")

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