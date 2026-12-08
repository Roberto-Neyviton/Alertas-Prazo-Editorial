from datetime import datetime
from uuid import UUID


from editorial_alerts.core.base.schemas import BaseSchema

class EditorialSchemaOut(BaseSchema):
    uuid: UUID
    article_uuid: int
    remaining_word_count: int
    hours_until_deadline: float
    remaining_editorial_steps: int
    created_at: datetime