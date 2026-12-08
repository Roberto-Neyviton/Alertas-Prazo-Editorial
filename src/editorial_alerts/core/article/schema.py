from datetime import datetime
from uuid import UUID


from editorial_alerts.core.base.schemas import BaseSchema

class ArticleSchemaOut(BaseSchema):
    uuid: UUID
    editorial_update_uuid: UUID
    title: str
    deadline: datetime | None
    created_at: datetime