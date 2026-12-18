import argparse
from collections.abc import Callable
from pathlib import Path

from sqlalchemy.orm import Session

from editorial_alerts.cli.formatters import (
    format_article,
    format_trace,
    format_update,
)
from editorial_alerts.cli.resolvers import (
    parse_uuid,
    resolve_article_uuid,
    resolve_update_uuid,
)
from editorial_alerts.core.article.schemas import ArticleSchemaIn
from editorial_alerts.core.article.services import ArticleService
from editorial_alerts.core.editorial.schemas import EditorialSchemaIn
from editorial_alerts.core.editorial.services import EditorialService
from editorial_alerts.core.exceptions import InvalidDomainDataError
from editorial_alerts.core.prediction.schemas import PredictionSchemaIn
from editorial_alerts.core.prediction.services import PredictionService

CommandHandler = Callable[[Session, argparse.Namespace, Path], None]


def handle_create_article(
    session: Session, args: argparse.Namespace, _model_path: Path
) -> None:
    title = args.title_opt if args.title_opt is not None else args.title_pos
    if title is None:
        raise InvalidDomainDataError(
            'Informe o título da matéria (ex: editorial-alerts new "Título").'
        )
    payload = ArticleSchemaIn(title=title, deadline=args.deadline)
    article = ArticleService(session).create_article(payload)
    print(format_article(article))


def handle_get_article(
    session: Session, args: argparse.Namespace, _model_path: Path
) -> None:
    raw_id = args.article_uuid or args.article_pos
    article_uuid = resolve_article_uuid(session, raw_id, use_latest=args.latest)
    article = ArticleService(session).get_article(article_uuid)
    print(format_article(article))


def handle_list_articles(
    session: Session, _args: argparse.Namespace, _model_path: Path
) -> None:
    articles = ArticleService(session).list_articles()
    if not articles:
        print("Nenhuma matéria registrada.")
        return
    for article in articles:
        print(format_article(article))


def handle_add_update(
    session: Session, args: argparse.Namespace, _model_path: Path
) -> None:
    article_uuid = resolve_article_uuid(
        session, args.article_uuid, use_latest=args.latest
    )
    payload = EditorialSchemaIn(
        article_uuid=article_uuid,
        remaining_word_count=args.remaining_word_count,
        hours_until_deadline=args.hours_until_deadline,
        remaining_editorial_steps=args.remaining_editorial_steps,
    )
    update = EditorialService(session).register_update(payload)
    print(format_update(update))


def handle_get_update(
    session: Session, args: argparse.Namespace, _model_path: Path
) -> None:
    raw_id = args.editorial_update_uuid or args.update_pos
    update_uuid = resolve_update_uuid(session, raw_id, use_latest=args.latest)
    update = EditorialService(session).get_update(update_uuid)
    print(format_update(update))


def handle_list_updates(
    session: Session, args: argparse.Namespace, _model_path: Path
) -> None:
    raw_id = args.article_uuid or args.article_pos
    article_uuid = resolve_article_uuid(session, raw_id, use_latest=args.latest)
    updates = EditorialService(session).list_article_updates(article_uuid)
    if not updates:
        print(
            "Nenhuma atualização editorial encontrada "
            f"para a matéria '{article_uuid}'."
        )
        return
    for update in updates:
        print(format_update(update))


def handle_evaluate(
    session: Session, args: argparse.Namespace, model_path: Path
) -> None:
    raw_id = args.editorial_update_uuid or args.update_pos
    update_uuid = resolve_update_uuid(session, raw_id, use_latest=args.latest)
    payload = PredictionSchemaIn(
        editorial_update_uuid=update_uuid,
        origin="cli",
    )
    trace = PredictionService(session, model_path=model_path).evaluate_update(
        payload, raise_on_model_error=True
    )
    print(format_trace(trace))


def handle_get_prediction(
    session: Session, args: argparse.Namespace, model_path: Path
) -> None:
    raw_id = args.prediction_uuid or args.prediction_pos
    prediction_uuid = parse_uuid(raw_id)
    trace = PredictionService(session, model_path=model_path).get_prediction_trace(
        prediction_uuid
    )
    print(format_trace(trace))


def handle_history(
    session: Session, args: argparse.Namespace, model_path: Path
) -> None:
    article_uuid = None
    if args.latest or args.article_uuid is not None:
        article_uuid = resolve_article_uuid(
            session, args.article_uuid, use_latest=args.latest
        )
    traces = PredictionService(session, model_path=model_path).list_history(
        article_uuid=article_uuid
    )
    if not traces:
        print("Nenhuma avaliação registrada no histórico.")
        return
    for trace in traces:
        print(format_trace(trace))


def handle_seed(
    session: Session, args: argparse.Namespace, model_path: Path
) -> None:
    art_service = ArticleService(session)
    ed_service = EditorialService(session)
    pred_service = PredictionService(session, model_path=model_path)

    article = art_service.create_article(
        ArticleSchemaIn(title="Reportagem Especial: Energia Solar no Piauí")
    )
    print(format_article(article))

    samples = [
        (400, 36.0, 1),
        (1800, 1.5, 4),
        (600, -2.5, 2),
    ]
    for words, hours, steps in samples:
        upd = ed_service.register_update(
            EditorialSchemaIn(
                article_uuid=article.uuid,
                remaining_word_count=words,
                hours_until_deadline=hours,
                remaining_editorial_steps=steps,
            )
        )
        print(format_update(upd))
        if args.evaluate:
            trace = pred_service.evaluate_update(
                PredictionSchemaIn(editorial_update_uuid=upd.uuid, origin="cli"),
                raise_on_model_error=True,
            )
            print(format_trace(trace))


COMMAND_HANDLERS: dict[str, CommandHandler] = {
    "create-article": handle_create_article,
    "new": handle_create_article,
    "get-article": handle_get_article,
    "list-articles": handle_list_articles,
    "ls": handle_list_articles,
    "add-update": handle_add_update,
    "up": handle_add_update,
    "get-update": handle_get_update,
    "list-updates": handle_list_updates,
    "lu": handle_list_updates,
    "evaluate": handle_evaluate,
    "eval": handle_evaluate,
    "get-prediction": handle_get_prediction,
    "history": handle_history,
    "hist": handle_history,
    "seed": handle_seed,
}