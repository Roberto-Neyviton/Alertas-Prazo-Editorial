from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path
from typing import Literal

import joblib
from sklearn.pipeline import Pipeline

MODEL_VERSION = "sklearn-logistic-v1"
ModelPredictionStatus = Literal ["succeeded", "failed"]

@dataclass(frozen=True)
class ModelPredictionResult:
    status: ModelPredictionStatus