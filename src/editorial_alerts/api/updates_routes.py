from uuid import UUID

from fastapi import APIRouter, status

from editorial_alerts.api.dependencies import SessionDep
from editorial_alerts.core.editorial.schemas import (
    EditorialSchemaIn,
    EditorialSchemaOut,
)
from editorial_alerts.core.editorial.services import EditorialService

router = APIRouter(tags=["Editorial Updates"])


@router.get(
    "/articles/{article_uuid}/updates",
    response_model=list[EditorialSchemaOut],
)
def list_article_updates(
    article_uuid: UUID,
    session: SessionDep,
) -> list[EditorialSchemaOut]:
    return EditorialService(session).list_article_updates(article_uuid)


@router.post(
    "/updates",
    response_model=EditorialSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_update(
    payload: EditorialSchemaIn,
    session: SessionDep,
) -> EditorialSchemaOut:
    return EditorialService(session).register_update(payload)


@router.get("/updates/{update_uuid}", response_model=EditorialSchemaOut)
def get_update(
    update_uuid: UUID,
    session: SessionDep,
) -> EditorialSchemaOut:
    return EditorialService(session).get_update(update_uuid)
