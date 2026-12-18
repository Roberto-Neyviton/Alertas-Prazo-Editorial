from uuid import UUID

from fastapi import APIRouter, status

from editorial_alerts.api.dependencies import SessionDep
from editorial_alerts.core.article.schemas import ArticleSchemaIn, ArticleSchemaOut
from editorial_alerts.core.article.services import ArticleService

router = APIRouter(prefix="/articles", tags=["Articles"])


@router.get("", response_model=list[ArticleSchemaOut])
def list_articles(session: SessionDep) -> list[ArticleSchemaOut]:
    return ArticleService(session).list_articles()


@router.post(
    "",
    response_model=ArticleSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_article(
    payload: ArticleSchemaIn,
    session: SessionDep,
) -> ArticleSchemaOut:
    return ArticleService(session).create_article(payload)


@router.get("/{article_uuid}", response_model=ArticleSchemaOut)
def get_article(
    article_uuid: UUID,
    session: SessionDep,
) -> ArticleSchemaOut:
    return ArticleService(session).get_article(article_uuid)
