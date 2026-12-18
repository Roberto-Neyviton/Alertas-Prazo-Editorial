import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.orm import Session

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
    EditorialAlertsError,
    InvalidDomainDataError,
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


def _resolve_article_uuid(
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

    # Tenta UUID completo primeiro; se for prefixo curto (ex: 'bf76'), busca correspondência
    try:
        return _UUID_ADAPTER.validate_python(raw_id)
    except ValidationError:
        matches = [a.uuid for a in articles if str(a.uuid).startswith(raw_id.lower())]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise InvalidDomainDataError(
                f"Prefixo '{raw_id}' é ambíguo ({len(matches)} matérias encontradas)."
            ) from None
        raise ResourceNotFoundError(
            f"Nenhuma matéria encontrada com UUID ou prefixo '{raw_id}'."
        ) from None


def _resolve_update_uuid(
    session: Session, raw_id: str | None, *, use_latest: bool = False
) -> UUID:
    articles = ArticleService(session).list_articles()
    all_updates: list[EditorialSchemaOut] = []
    ed_service = EditorialService(session)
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

    try:
        return _UUID_ADAPTER.validate_python(raw_id)
    except ValidationError:
        matches = [
            u.uuid for u in all_updates if str(u.uuid).startswith(raw_id.lower())
        ]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise InvalidDomainDataError(
                f"Prefixo '{raw_id}' é ambíguo ({len(matches)} atualizações encontradas)."
            ) from None
        raise ResourceNotFoundError(
            f"Nenhuma atualização encontrada com UUID ou prefixo '{raw_id}'."
        ) from None


def _format_validation_error(exc: ValidationError) -> str:
    lines = ["Erro de validação nos dados informados:"]
    for error in exc.errors():
        loc = ".".join(str(part) for part in error.get("loc", ()))
        field_label = loc if loc else "entrada"
        lines.append(f"  - {field_label}: {error.get('msg', 'valor inválido')}")
    return "\n".join(lines)


def _format_article(article: ArticleSchemaOut) -> str:
    deadline_str = article.deadline.isoformat() if article.deadline else "não definido"
    short_id = str(article.uuid)[:8]
    return (
        f"Matéria {article.uuid} [{short_id}] | título: {article.title} | "
        f"prazo: {deadline_str} | criada em: {article.created_at.isoformat()}"
    )


def _format_update(update: EditorialSchemaOut) -> str:
    short_id = str(update.uuid)[:8]
    return (
        f"Atualização {update.uuid} [{short_id}] | matéria: {update.article_uuid} | "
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

    # 1. Cadastrar matéria: aceita `new "Título"` ou `create-article --title "Título"`
    create_article_parser = subparsers.add_parser(
        "create-article",
        aliases=["new"],
        help="Cadastrar uma nova matéria sintética (atalho: new).",
    )
    create_article_parser.add_argument(
        "title_pos",
        nargs="?",
        default=None,
        help="Título da matéria (posicional opcional).",
    )
    create_article_parser.add_argument(
        "--title",
        "-T",
        dest="title_opt",
        default=None,
        help="Título da matéria (1 a 120 caracteres).",
    )
    create_article_parser.add_argument(
        "--deadline",
        "-d",
        default=None,
        help="Prazo editorial em formato ISO-8601 (opcional).",
    )

    # Consultar matéria
    get_article_parser = subparsers.add_parser(
        "get-article",
        help="Consultar uma matéria específica pelo UUID ou prefixo.",
    )
    get_article_parser.add_argument("article_pos", nargs="?", default=None)
    get_article_parser.add_argument("--article-uuid", "-a", default=None)
    get_article_parser.add_argument(
        "--latest", "-l", action="store_true", help="Usar a última matéria criada."
    )

    # Listar matérias
    subparsers.add_parser(
        "list-articles",
        aliases=["ls"],
        help="Listar todas as matérias registradas (atalho: ls).",
    )

    # 2. Registrar atualização: aceita `up -l -w 400 -t 12 -s 2` ou comando completo
    add_update_parser = subparsers.add_parser(
        "add-update",
        aliases=["up"],
        help="Registrar atualização editorial (atalho: up).",
    )
    add_update_parser.add_argument(
        "--article-uuid",
        "-a",
        default=None,
        help="UUID (ou prefixo) da matéria.",
    )
    add_update_parser.add_argument(
        "--latest",
        "-l",
        action="store_true",
        help="Vincular automaticamente à última matéria cadastrada.",
    )
    add_update_parser.add_argument(
        "--remaining-word-count",
        "--words",
        "-w",
        dest="remaining_word_count",
        type=int,
        required=True,
        help="Quantidade de palavras restantes (>= 0).",
    )
    add_update_parser.add_argument(
        "--hours-until-deadline",
        "--hours",
        "-t",
        dest="hours_until_deadline",
        type=float,
        required=True,
        help="Horas restantes até o prazo (aceita negativo se já passou).",
    )
    add_update_parser.add_argument(
        "--remaining-editorial-steps",
        "--steps",
        "-s",
        dest="remaining_editorial_steps",
        type=int,
        required=True,
        help="Etapas editoriais restantes (>= 0).",
    )

    # Consultar atualização
    get_update_parser = subparsers.add_parser(
        "get-update",
        help="Consultar atualização específica pelo UUID ou prefixo.",
    )
    get_update_parser.add_argument("update_pos", nargs="?", default=None)
    get_update_parser.add_argument(
        "--editorial-update-uuid",
        "--update-uuid",
        "-u",
        dest="editorial_update_uuid",
        default=None,
    )
    get_update_parser.add_argument(
        "--latest", "-l", action="store_true", help="Usar a última atualização."
    )

    # Listar atualizações
    list_updates_parser = subparsers.add_parser(
        "list-updates",
        aliases=["lu"],
        help="Listar atualizações de uma matéria (atalho: lu).",
    )
    list_updates_parser.add_argument("article_pos", nargs="?", default=None)
    list_updates_parser.add_argument("--article-uuid", "-a", default=None)
    list_updates_parser.add_argument(
        "--latest", "-l", action="store_true", help="Usar a última matéria."
    )

    # 3. Avaliar: aceita `eval -l`, `eval <prefixo>` ou `evaluate --update-uuid ...`
    evaluate_parser = subparsers.add_parser(
        "evaluate",
        aliases=["eval"],
        help="Avaliar risco de atraso com o modelo (atalho: eval).",
    )
    evaluate_parser.add_argument(
        "update_pos",
        nargs="?",
        default=None,
        help="UUID ou prefixo da atualização editorial.",
    )
    evaluate_parser.add_argument(
        "--editorial-update-uuid",
        "--update-uuid",
        "-u",
        dest="editorial_update_uuid",
        default=None,
        help="UUID (ou prefixo) da atualização editorial.",
    )
    evaluate_parser.add_argument(
        "--latest",
        "-l",
        action="store_true",
        help="Avaliar automaticamente a última atualização registrada.",
    )

    # Consultar predição
    get_prediction_parser = subparsers.add_parser(
        "get-prediction",
        help="Consultar resultado rastreável de uma avaliação específica.",
    )
    get_prediction_parser.add_argument("prediction_pos", nargs="?", default=None)
    get_prediction_parser.add_argument("--prediction-uuid", "-p", default=None)

    # 4. Histórico: aceita `hist` ou `history`
    history_parser = subparsers.add_parser(
        "history",
        aliases=["hist"],
        help="Exibir histórico completo de avaliações (atalho: hist).",
    )
    history_parser.add_argument(
        "--article-uuid",
        "-a",
        default=None,
        help="Filtrar pelo UUID ou prefixo da matéria (opcional).",
    )
    history_parser.add_argument(
        "--latest",
        "-l",
        action="store_true",
        help="Filtrar pela última matéria criada.",
    )

    # 5. Seed rápido para demonstração
    seed_parser = subparsers.add_parser(
        "seed",
        help="Criar 1 matéria sintética com 3 atualizações prontas para demonstração.",
    )
    seed_parser.add_argument(
        "--evaluate",
        "-e",
        action="store_true",
        help="Já rodar a predição nas 3 atualizações criadas.",
    )

    return parser


def _execute_command(args: argparse.Namespace) -> None:
    db = DatabaseConnection(url=_resolve_db_url(args.db_url))
    model_path = _resolve_model_path()
    try:
        db.create_tables()
        with db.session() as session:
            if args.command in ("create-article", "new"):
                title = (
                    args.title_opt if args.title_opt is not None else args.title_pos
                )
                if title is None:
                    raise InvalidDomainDataError(
                        "Informe o título da matéria (ex: editorial-alerts new \"Título\")."
                    )
                payload = ArticleSchemaIn(title=title, deadline=args.deadline)
                article = ArticleService(session).create_article(payload)
                print(_format_article(article))
                return

            if args.command == "get-article":
                raw_id = args.article_uuid or args.article_pos
                article_uuid = _resolve_article_uuid(
                    session, raw_id, use_latest=args.latest
                )
                article = ArticleService(session).get_article(article_uuid)
                print(_format_article(article))
                return

            if args.command in ("list-articles", "ls"):
                articles = ArticleService(session).list_articles()
                if not articles:
                    print("Nenhuma matéria registrada.")
                    return
                for article in articles:
                    print(_format_article(article))
                return

            if args.command in ("add-update", "up"):
                article_uuid = _resolve_article_uuid(
                    session, args.article_uuid, use_latest=args.latest
                )
                payload = EditorialSchemaIn(
                    article_uuid=article_uuid,
                    remaining_word_count=args.remaining_word_count,
                    hours_until_deadline=args.hours_until_deadline,
                    remaining_editorial_steps=args.remaining_editorial_steps,
                )
                update = EditorialService(session).register_update(payload)
                print(_format_update(update))
                return

            if args.command == "get-update":
                raw_id = args.editorial_update_uuid or args.update_pos
                update_uuid = _resolve_update_uuid(
                    session, raw_id, use_latest=args.latest
                )
                update = EditorialService(session).get_update(update_uuid)
                print(_format_update(update))
                return

            if args.command in ("list-updates", "lu"):
                raw_id = args.article_uuid or args.article_pos
                article_uuid = _resolve_article_uuid(
                    session, raw_id, use_latest=args.latest
                )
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

            if args.command in ("evaluate", "eval"):
                raw_id = args.editorial_update_uuid or args.update_pos
                update_uuid = _resolve_update_uuid(
                    session, raw_id, use_latest=args.latest
                )
                payload = PredictionSchemaIn(
                    editorial_update_uuid=update_uuid,
                    origin="cli",
                )
                trace = PredictionService(
                    session, model_path=model_path
                ).evaluate_update(payload, raise_on_model_error=True)
                print(_format_trace(trace))
                return

            if args.command == "get-prediction":
                raw_id = args.prediction_uuid or args.prediction_pos
                prediction_uuid = _UUID_ADAPTER.validate_python(raw_id)
                trace = PredictionService(
                    session, model_path=model_path
                ).get_prediction_trace(prediction_uuid)
                print(_format_trace(trace))
                return

            if args.command in ("history", "hist"):
                article_uuid = None
                if args.latest or args.article_uuid is not None:
                    article_uuid = _resolve_article_uuid(
                        session, args.article_uuid, use_latest=args.latest
                    )
                traces = PredictionService(
                    session, model_path=model_path
                ).list_history(article_uuid=article_uuid)
                if not traces:
                    print("Nenhuma avaliação registrada no histórico.")
                    return
                for trace in traces:
                    print(_format_trace(trace))
                return

            if args.command == "seed":
                art_service = ArticleService(session)
                ed_service = EditorialService(session)
                pred_service = PredictionService(session, model_path=model_path)

                article = art_service.create_article(
                    ArticleSchemaIn(title="Reportagem Especial: Energia Solar no Piauí")
                )
                print(_format_article(article))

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
                    print(_format_update(upd))
                    if args.evaluate:
                        trace = pred_service.evaluate_update(
                            PredictionSchemaIn(
                                editorial_update_uuid=upd.uuid, origin="cli"
                            ),
                            raise_on_model_error=True,
                        )
                        print(_format_trace(trace))
                return
    finally:
        db.close()


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        _execute_command(args)
    except ValidationError as exc:
        print(_format_validation_error(exc), file=sys.stderr)
        return 2
    except InvalidDomainDataError as exc:
        print(f"Erro nos dados informados — {exc}", file=sys.stderr)
        return 2
    except ResourceNotFoundError as exc:
        print(f"Erro: recurso não encontrado — {exc}", file=sys.stderr)
        return 1
    except ModelEvaluationError as exc:
        print(
            f"Erro ao avaliar o modelo (predição registrada em '{exc.prediction_uuid}'): {exc}",
            file=sys.stderr,
        )
        return 1
    except EditorialAlertsError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()