import argparse
import sys
from collections.abc import Sequence

from pydantic import ValidationError

from editorial_alerts.cli.commands import COMMAND_HANDLERS
from editorial_alerts.cli.config import resolve_db_url, resolve_model_path
from editorial_alerts.cli.formatters import format_validation_error
from editorial_alerts.cli.parser import build_parser
from editorial_alerts.core.connections.database import DatabaseConnection
from editorial_alerts.core.exceptions import (
    EditorialAlertsError,
    InvalidDomainDataError,
    ModelEvaluationError,
    ResourceNotFoundError,
)


def _execute_command(args: argparse.Namespace) -> None:
    handler = COMMAND_HANDLERS[args.command]
    db = DatabaseConnection(url=resolve_db_url(args.db_url))
    model_path = resolve_model_path()
    try:
        db.create_tables()
        with db.session() as session:
            handler(session, args, model_path)
    finally:
        db.close()


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        _execute_command(args)
    except ValidationError as exc:
        print(format_validation_error(exc), file=sys.stderr)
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