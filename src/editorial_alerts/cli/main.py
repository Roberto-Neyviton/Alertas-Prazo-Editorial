import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from pydantic import TypeAdapter, ValidationError

from editorial_alerts.core.article.schemas import ArticleSchemaIn, ArticleSchemaOut
from editorial_alerts.core.article.services import ArticleService
from editorial_alerts.core.connections.database import (
    DEFAULT_DB_URL,
    DatabaseConnection,
)
from editorial_alerts.core.editorial.schemas import (
    EditorialSchemaIn,
    EditorialSchemaOut,
)
from editorial_alerts.core.editorial.services import EditorialService
from editorial_alerts.core.exceptions import (
    ModelEvaluationError,
    ResourceNotFoundError,
)
from editorial_alerts.core.prediction.predict import DEFAULT_MODEL_PATH
from editorial_alerts.core.prediction.schemas import (
    PredictionSchemaIn,
    PredictionTraceSchemaOut,
)
from editorial_alerts.core.prediction.services import PredictionService

_UUID_ADAPTER = TypeAdapter(UUID)


def _resolve_db_url(cli_db_url: str | None) -> str:
    if cli_db_url:
        return cli_db_url
    return os.getenv("EDITORIAL_ALERTS_DB_URL", DEFAULT_DB_URL)


def _resolve_model_path() -> Path:
    env_path = os.getenv("EDITORIAL_ALERTS_MODEL_PATH")
    return Path(env_path) if env_path else DEFAULT_MODEL_PATH


def _format_validation_error(exc: ValidationError) -> str:
    lines = ["Erro de validação nos dados informados:"]
    for error in exc.errors():
        loc = ".".join(str(part) for part in error.get("loc", ()))
        field_label = loc if loc else "entrada"
        lines.append(f"  - {field_label}: {error.get('msg', 'valor inválido')}")
    return "\n".join(lines)


def _format_article(article: ArticleSchemaOut) -> str:
    deadline_str = article.deadline.isoformat() if article.deadline else "não definido"
    return (
        f"Matéria {article.uuid} | título: {article.title} | "
        f"prazo: {deadline_str} | criada em: {article.created_at.isoformat()}"
    )


def _format_update(update: EditorialSchemaOut) -> str:
    return (
        f"Atualização {update.uuid} | matéria: {update.article_uuid} | "
        f"palavras: {update.remaining_word_count} | "
        f"horas até prazo: {update.hours_until_deadline} | "
        f"etapas: {update.remaining_editorial_steps} | "
        f"criada em: {update.created_at.isoformat()}"
    )


def _format_prediction_outcome(trace: PredictionTraceSchemaOut) -> str:
    prediction = trace.prediction
    if prediction.status == "succeeded" and prediction.result:
        try:
            parsed = json.loads(prediction.result)
        except json.JSONDecodeError:
            return f"status=succeeded | resultado={prediction.result}"

        alert = parsed.get("alert")
        risk_score = parsed.get("risk_score")
        alert_label = "RISCO DE ATRASO" if alert else "NO PRAZO"
        risk_str = (
            f"{risk_score:.4f}"
            if isinstance(risk_score, float)
            else str(risk_score)
        )
        return (
            f"status=succeeded | alerta={alert_label} ({alert}) | "
            f"risco={risk_str}"
        )

    err = prediction.error_message or "erro desconhecido"
    return f"status={prediction.status} | erro={err}"


def _format_trace(trace: PredictionTraceSchemaOut) -> str:
    pred = trace.prediction
    upd = trace.editorial_update
    art = trace.article
    outcome_str = _format_prediction_outcome(trace)
    return (
        f"Predição {pred.uuid} ({pred.created_at.isoformat()}) | "
        f"origem={pred.origin} | modelo={pred.model_version}\n"
        f"  Matéria: {art.title} (uuid={art.uuid})\n"
        f"  Leitura ({upd.uuid}): palavras={upd.remaining_word_count}, "
        f"horas_ate_prazo={upd.hours_until_deadline}, "
        f"etapas={upd.remaining_editorial_steps}\n"
        f"  Resultado: {outcome_str}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="editorial-alerts",
        description="CLI para cadastro editorial e avaliação de risco de atraso.",
    )
    parser.add_argument(
        "--db-url",
        default=None,
        help="URL do banco SQLite (sobrescreve EDITORIAL_ALERTS_DB_URL).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    create_article_parser = subparsers.add_parser(
        "create-article",
        help="Cadastrar uma nova matéria sintética.",
    )
    create_article_parser.add_argument(
        "--title",
        required=True,
        help="Título da matéria (1 a 120 caracteres).",
    )
    create_article_parser.add_argument(
        "--deadline",
        default=None,
        help="Prazo editorial em formato ISO-8601 (opcional).",
    )

    subparsers.add_parser(
        "list-articles",
        help="Listar todas as matérias registradas.",
    )

    add_update_parser = subparsers.add_parser(
        "add-update",
        help="Registrar uma atualização editorial de uma matéria.",
    )
    add_update_parser.add_argument(
        "--article-uuid",
        required=True,
        help="UUID da matéria.",
    )
    add_update_parser.add_argument(
        "--remaining-word-count",
        "--words",
        dest="remaining_word_count",
        required=True,
        help="Quantidade de palavras restantes (>= 0).",
    )
    add_update_parser.add_argument(
        "--hours-until-deadline",
        "--hours",
        dest="hours_until_deadline",
        required=True,
        help="Horas restantes até o prazo (aceita negativo se já passou).",
    )
    add_update_parser.add_argument(
        "--remaining-editorial-steps",
        "--steps",
        dest="remaining_editorial_steps",
        required=True,
        help="Etapas editoriais restantes (>= 0).",
    )

    list_updates_parser = subparsers.add_parser(
        "list-updates",
        help="Listar atualizações editoriais de uma matéria.",
    )
    list_updates_parser.add_argument(
        "--article-uuid",
        required=True,
        help="UUID da matéria.",
    )

    evaluate_parser = subparsers.add_parser(
        "evaluate",
        help="Solicitar avaliação de risco de atraso para uma atualização editorial.",
    )
    evaluate_parser.add_argument(
        "--editorial-update-uuid",
        "--update-uuid",
        dest="editorial_update_uuid",
        required=True,
        help="UUID da atualização editorial.",
    )

    history_parser = subparsers.add_parser(
        "history",
        help="Exibir histórico completo de avaliações de risco.",
    )
    history_parser.add_argument(
        "--article-uuid",
        default=None,
        help="Filtrar histórico pelo UUID da matéria (opcional).",
    )

    return parser


def _execute_command(args: argparse.Namespace) -> None:
    db = DatabaseConnection(url=_resolve_db_url(args.db_url))
    try:
        db.create_tables()
        with db.session() as session:
            if args.command == "create-article":
                payload = ArticleSchemaIn(title=args.title, deadline=args.deadline)
                article = ArticleService(session).create_article(payload)
                print(_format_article(article))
                return

            if args.command == "list-articles":
                articles = ArticleService(session).list_articles()
                if not articles:
                    print("Nenhuma matéria registrada.")
                    return
                for article in articles:
                    print(_format_article(article))
                return

            if args.command == "add-update":
                payload = EditorialSchemaIn(
                    article_uuid=args.article_uuid,
                    remaining_word_count=args.remaining_word_count,
                    hours_until_deadline=args.hours_until_deadline,
                    remaining_editorial_steps=args.remaining_editorial_steps,
                )
                update = EditorialService(session).register_update(payload)
                print(_format_update(update))
                return

            if args.command == "list-updates":
                article_uuid = _UUID_ADAPTER.validate_python(args.article_uuid)
                updates = EditorialService(session).list_article_updates(article_uuid)
                if not updates:
                    print(
                        "Nenhuma atualização editorial encontrada "
                        f"para a matéria '{article_uuid}'."
                    )
                    return
                for update in updates:
                    print(_format_update(update))
                return

            if args.command == "evaluate":
                payload = PredictionSchemaIn(
                    editorial_update_uuid=args.editorial_update_uuid,
                    origin="cli",
                )
                trace = PredictionService(
                    session, model_path=_resolve_model_path()
                ).evaluate_update(payload, raise_on_model_error=True)
                print(_format_trace(trace))
                return

            if args.command == "history":
                article_uuid = (
                    _UUID_ADAPTER.validate_python(args.article_uuid)
                    if args.article_uuid is not None
                    else None
                )
                traces = PredictionService(
                    session, model_path=_resolve_model_path()
                ).list_history(article_uuid=article_uuid)
                if not traces:
                    print("Nenhuma avaliação registrada no histórico.")
                    return
                for trace in traces:
                    print(_format_trace(trace))
                return
    finally:
        db.close()


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        _execute_command(args)
    except ValidationError as exc:
        print(_format_validation_error(exc), file=sys.stderr)
        return 1
    except ResourceNotFoundError as exc:
        print(f"Erro: recurso não encontrado — {exc}", file=sys.stderr)
        return 1
    except ModelEvaluationError as exc:
        print(
            f"Erro ao avaliar o modelo (predição '{exc.prediction_uuid}'): {exc}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
