from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from editorial_alerts.core.article.models import Article


class ArticleManager:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, *, title: str, deadline: datetime | None = None) -> Article:
        article = Article(title=title, deadline=deadline)
        self._session.add(article)
        self._session.commit()
        self._session.refresh(article)
        return article

    def get_by_uuid(self, article_uuid: UUID) -> Article | None:
        stmt = select(Article).where(Article.uuid == article_uuid)
        return self._session.scalar(stmt)

    def list_all(self) -> list[Article]:
        stmt = select(Article).order_by(Article.created_at.desc())
        return list(self._session.scalars(stmt).all())