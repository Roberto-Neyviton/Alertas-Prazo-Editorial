import os
from pathlib import Path

from editorial_alerts.core.connections.database import DEFAULT_DB_URL
from editorial_alerts.core.prediction.predict import DEFAULT_MODEL_PATH


def resolve_db_url(cli_db_url: str | None) -> str:
    if cli_db_url:
        return cli_db_url
    return os.getenv("EDITORIAL_ALERTS_DB_URL", DEFAULT_DB_URL)


def resolve_model_path() -> Path:
    env_path = os.getenv("EDITORIAL_ALERTS_MODEL_PATH")
    return Path(env_path) if env_path else DEFAULT_MODEL_PATH