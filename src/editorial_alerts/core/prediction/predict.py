import os
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path
from typing import Literal

import joblib
from sklearn.pipeline import Pipeline


MODEL_VERSION = "editorial-deadline-risk-v1"
PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_MODEL_PATH = Path(
    os.getenv(
        "EDITORIAL_ALERTS_MODEL_PATH",
        str(PROJECT_ROOT / "data" / "editorial-deadline-risk-v1.joblib"),
    )
)
ModelPredictionStatus = Literal["succeeded", "failed"]


@dataclass(frozen=True)
class ModelPredictionResult:
    status: ModelPredictionStatus
    model_version: str = MODEL_VERSION
    alert: bool | None = None
    risk_score: float | None = None
    error_message: str | None = None


@lru_cache(maxsize=1)
def load_model(model_path: Path = DEFAULT_MODEL_PATH) -> Pipeline:
    return joblib.load(model_path)


def run_prediction(
    remaining_word_count: int,
    hours_until_deadline: float,
    remaining_editorial_steps: int,
    model_path: Path = DEFAULT_MODEL_PATH,
) -> ModelPredictionResult:
    inputs = (remaining_word_count, hours_until_deadline, remaining_editorial_steps)
    if any(isinstance(v, bool) or not isfinite(v) for v in inputs):
        return ModelPredictionResult(
            status="failed",
            error_message="As três entradas devem ser números finitos.",
        )
    if remaining_word_count < 0 or remaining_editorial_steps < 0:
        return ModelPredictionResult(
            status="failed",
            error_message="Palavras e etapas restantes não podem ser negativas.",
        )

    try:
        model = load_model(model_path)
        features = [[
            int(remaining_word_count),
            float(hours_until_deadline),
            int(remaining_editorial_steps),
        ]]
        pred_label = bool(model.predict(features)[0])
        risk_score = (
            float(model.predict_proba(features)[0][1])
            if hasattr(model, "predict_proba")
            else None
        )
        return ModelPredictionResult(
            status="succeeded",
            alert=pred_label,
            risk_score=risk_score,
        )
    except Exception as exc:
        return ModelPredictionResult(
            status="failed",
            error_message=f"Falha ao executar o modelo: {exc}",
        )