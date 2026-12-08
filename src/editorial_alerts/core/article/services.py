from uuid import UUID

from sqlalchemy.orm import Session

from editorial_alerts.core.article.manager import ArticleManager
from editorial_alerts.core.article.schemas import ArticleSchemaIn, ArticleSchemaOut
from editorial_alerts.core.base.exceptions import ResourceNotFoundError


class ArticleService:
    def __init__(self, session: Session) -> None:
        self._manager = ArticleManager(session)

    def create_article(self, payload: ArticleSchemaIn) -> ArticleSchemaOut:
        article = self._manager.create(
            title=payload.title,
            deadline=payload.deadline,
        )
        return ArticleSchemaOut.model_validate(article)

    def get_article(self, article_uuid: UUID) -> ArticleSchemaOut:
        article = self._manager.get_by_uuid(article_uuid)
        if article is None:
            raise ResourceNotFoundError(
                f"Matéria '{article_uuid}' não encontrada."
            )
        return ArticleSchemaOut.model_validate(article)

    def list_articles(self) -> list[ArticleSchemaOut]:
        articles = self._manager.list_all()
        return [ArticleSchemaOut.model_validate(item) for item in articles]