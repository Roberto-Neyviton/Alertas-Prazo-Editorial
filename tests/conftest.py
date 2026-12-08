from collections.abc import Generator
from pathlib import Path

import joblib
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sqlalchemy.orm import Session

from editorial_alerts.core.connections.database import DatabaseConnection
from editorial_alerts.core.prediction.predict import load_model


@pytest.fixture(autouse=True)
def clear_model_cache() -> Generator[None, None, None]:
    load_model.cache_clear()
    yield
    load_model.cache_clear()


@pytest.fixture
def db_connection(tmp_path: Path) -> Generator[DatabaseConnection, None, None]:
    db_file = tmp_path / "test_editorial_alerts.db"
    db = DatabaseConnection(f"sqlite:///{db_file}")
    db.create_tables()
    yield db
    db.close()


@pytest.fixture
def session(db_connection: DatabaseConnection) -> Generator[Session, None, None]:
    with db_connection.session() as db_session:
        yield db_session


@pytest.fixture(scope="session")
def dummy_model_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    model_dir = tmp_path_factory.mktemp("models")
    model_file = model_dir / "editorial-deadline-risk-v1.joblib"

    # Ordem das features: [remaining_word_count, hours_until_deadline, remaining_editorial_steps]
    X_train = [
        [100, 24.0, 1],   # Baixo risco
        [0, 12.0, 0],     # Baixo risco
        [1500, 1.5, 4],   # Alto risco
        [800, -2.0, 3],   # Alto risco (prazo estourado)
    ]
    y_train = [0, 0, 1, 1]

    pipeline = Pipeline([("classifier", LogisticRegression())])
    pipeline.fit(X_train, y_train)
    joblib.dump(pipeline, model_file)
    return model_file