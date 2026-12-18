import argparse


def _add_article_parsers(subparsers: argparse._SubParsersAction) -> None:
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

    get_article_parser = subparsers.add_parser(
        "get-article",
        help="Consultar uma matéria específica pelo UUID ou prefixo.",
    )
    get_article_parser.add_argument("article_pos", nargs="?", default=None)
    get_article_parser.add_argument("--article-uuid", "-a", default=None)
    get_article_parser.add_argument(
        "--latest", "-l", action="store_true", help="Usar a última matéria criada."
    )

    subparsers.add_parser(
        "list-articles",
        aliases=["ls"],
        help="Listar todas as matérias registradas (atalho: ls).",
    )


def _add_update_parsers(subparsers: argparse._SubParsersAction) -> None:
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


def _add_prediction_parsers(subparsers: argparse._SubParsersAction) -> None:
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

    get_prediction_parser = subparsers.add_parser(
        "get-prediction",
        help="Consultar resultado rastreável de uma avaliação específica.",
    )
    get_prediction_parser.add_argument("prediction_pos", nargs="?", default=None)
    get_prediction_parser.add_argument("--prediction-uuid", "-p", default=None)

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


def _add_seed_parser(subparsers: argparse._SubParsersAction) -> None:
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
    _add_article_parsers(subparsers)
    _add_update_parsers(subparsers)
    _add_prediction_parsers(subparsers)
    _add_seed_parser(subparsers)
    return parser