from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from editorial_alerts.core.editorial.models import EditorialUpdate


class EditorialManager:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        *,
        article_uuid: UUID,
        remaining_word_count: int,
        hours_until_deadline: float,
        remaining_editorial_steps: int,
    ) -> EditorialUpdate:
        update = EditorialUpdate(
            article_uuid=article_uuid,
            remaining_word_count=remaining_word_count,
            hours_until_deadline=hours_until_deadline,
            remaining_editorial_steps=remaining_editorial_steps,
        )
        self._session.add(update)
        self._session.commit()
        self._session.refresh(update)
        return update

    def get_by_uuid(self, update_uuid: UUID) -> EditorialUpdate | None:
        stmt = select(EditorialUpdate).where(EditorialUpdate.uuid == update_uuid)
        return self._session.scalar(stmt)

    def list_by_article(self, article_uuid: UUID) -> list[EditorialUpdate]:
        stmt = (
            select(EditorialUpdate)
            .where(EditorialUpdate.article_uuid == article_uuid)
            .order_by(EditorialUpdate.created_at.desc())
        )
        return list(self._session.scalars(stmt).all())