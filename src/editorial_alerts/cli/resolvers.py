from collections.abc import Sequence
from uuid import UUID

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.orm import Session

from editorial_alerts.core.article.services import ArticleService
from editorial_alerts.core.editorial.schemas import EditorialSchemaOut
from editorial_alerts.core.editorial.services import EditorialService
from editorial_alerts.core.exceptions import (
    InvalidDomainDataError,
    ResourceNotFoundError,
)

UUID_ADAPTER = TypeAdapter(UUID)


def parse_uuid(raw_id: str) -> UUID:
    return UUID_ADAPTER.validate_python(raw_id)


def _resolve_by_prefix(
    raw_id: str,
    candidate_uuids: Sequence[UUID],
    *,
    not_found_msg: str,
    ambiguous_label: str,
) -> UUID:
    try:
        return parse_uuid(raw_id)
    except ValidationError:
        prefix = raw_id.lower()
        matches = [uid for uid in candidate_uuids if str(uid).startswith(prefix)]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise InvalidDomainDataError(
                f"Prefixo '{raw_id}' é ambíguo ({len(matches)} {ambiguous_label} encontradas)."
            ) from None
        raise ResourceNotFoundError(not_found_msg) from None


def resolve_article_uuid(
    session: Session, raw_id: str | None, *, use_latest: bool = False
) -> UUID:
    articles = ArticleService(session).list_articles()
    if use_latest:
        if not articles:
            raise ResourceNotFoundError("Nenhuma matéria cadastrada ainda.")
        return articles[0].uuid

    if not raw_id:
        raise InvalidDomainDataError(
            "Informe --article-uuid (ou prefixo do UUID) ou use --latest (-l)."
        )

    return _resolve_by_prefix(
        raw_id,
        [a.uuid for a in articles],
        not_found_msg=f"Nenhuma matéria encontrada com UUID ou prefixo '{raw_id}'.",
        ambiguous_label="matérias",
    )


def resolve_update_uuid(
    session: Session, raw_id: str | None, *, use_latest: bool = False
) -> UUID:
    articles = ArticleService(session).list_articles()
    ed_service = EditorialService(session)
    all_updates: list[EditorialSchemaOut] = []
    for art in articles:
        all_updates.extend(ed_service.list_article_updates(art.uuid))
    all_updates.sort(key=lambda u: u.created_at, reverse=True)

    if use_latest:
        if not all_updates:
            raise ResourceNotFoundError(
                "Nenhuma atualização editorial cadastrada ainda."
            )
        return all_updates[0].uuid

    if not raw_id:
        raise InvalidDomainDataError(
            "Informe --update-uuid (ou prefixo do UUID) ou use --latest (-l)."
        )

    return _resolve_by_prefix(
        raw_id,
        [u.uuid for u in all_updates],
        not_found_msg=f"Nenhuma atualização encontrada com UUID ou prefixo '{raw_id}'.",
        ambiguous_label="atualizações",
    )