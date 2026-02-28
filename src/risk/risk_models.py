"""Risk Prediction: Logistic Regression + XGBoost for Anemia, Cardiovascular, Infection."""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    import joblib
except ImportError:
    joblib = None

FEATURE_NAMES = [
    "Hemoglobin", "WBC", "RBC", "Platelets",
    "Cholesterol", "HDL", "LDL", "Triglycerides", "Age", "Female"
]


def _safe_float(x: Any) -> float:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def row_to_features(row: pd.Series) -> np.ndarray:
    female = 1.0 if (str(row.get("Gender") or "").strip().upper().startswith("F")) else 0.0
    return np.array([
        _safe_float(row.get("Hemoglobin")),
        _safe_float(row.get("WBC")),
        _safe_float(row.get("RBC")),
        _safe_float(row.get("Platelets")),
        _safe_float(row.get("Cholesterol")),
        _safe_float(row.get("HDL")),
        _safe_float(row.get("LDL")),
        _safe_float(row.get("Triglycerides")),
        _safe_float(row.get("Age")),
        female,
    ], dtype=np.float64).reshape(1, -1)


def anemia_label(row: pd.Series) -> int:
    hb = _safe_float(row.get("Hemoglobin"))
    return 1 if hb > 0 and hb < 12 else 0


def cardio_label(row: pd.Series) -> int:
    ldl = _safe_float(row.get("LDL"))
    chol = _safe_float(row.get("Cholesterol"))
    return 1 if (ldl > 130 or chol > 200) else 0


def infection_label(row: pd.Series) -> int:
    wbc = _safe_float(row.get("WBC"))
    return 1 if wbc > 11 else 0


def get_synthetic_training_data(n: int = 500) -> pd.DataFrame:
    """Generate synthetic CBC + lipid data with labels for training."""
    np.random.seed(42)
    data = []
    for _ in range(n):
        female = np.random.choice([0, 1])
        age = float(np.random.randint(18, 70))
        hb = 14 - 3 * female * np.random.rand() + np.random.randn() * 0.8
        wbc = 7 + np.random.randn() * 2
        rbc = 4.5 + np.random.randn() * 0.4
        plt = 250 + np.random.randn() * 50
        chol = 180 + np.random.randn() * 30
        hdl = 50 + np.random.randn() * 10
        ldl = 110 + np.random.randn() * 25
        tg = 120 + np.random.randn() * 40
        data.append({
            "Hemoglobin": max(6, min(18, hb)),
            "WBC": max(2, min(18, wbc)),
            "RBC": max(3.5, min(6, rbc)),
            "Platelets": max(100, min(450, plt)),
            "Cholesterol": max(120, min(280, chol)),
            "HDL": max(30, min(80, hdl)),
            "LDL": max(70, min(200, ldl)),
            "Triglycerides": max(60, min(300, tg)),
            "Age": age,
            "Gender": "Female" if female else "Male",
        })
    return pd.DataFrame(data)


class RiskPredictor:
    """Train and run Logistic Regression + XGBoost for anemia, cardio, infection risk."""

    def __init__(self, model_dir: Optional[Path] = None):
        self.model_dir = Path(model_dir) if model_dir else Path(__file__).resolve().parents[2] / "models"
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self._models: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if not joblib:
            return
        for name in ("anemia_lr", "anemia_xgb", "cardio_lr", "cardio_xgb", "infection_lr", "infection_xgb"):
            path = self.model_dir / f"{name}.joblib"
            if path.exists():
                self._models[name] = joblib.load(path)

    def train(self, df: Optional[pd.DataFrame] = None) -> None:
        from sklearn.linear_model import LogisticRegression
        try:
            import xgboost as xgb
        except ImportError:
            xgb = None
        df = df or get_synthetic_training_data()
        X = np.vstack([row_to_features(row) for _, row in df.iterrows()])
        for prefix, label_fn in [
            ("anemia", anemia_label),
            ("cardio", cardio_label),
            ("infection", infection_label),
        ]:
            y = np.array([label_fn(row) for _, row in df.iterrows()])
            if np.sum(y) < 5:
                continue
            lr = LogisticRegression(max_iter=500, random_state=42)
            lr.fit(X, y)
            self._models[f"{prefix}_lr"] = lr
            if xgb:
                xgb_model = xgb.XGBClassifier(n_estimators=50, max_depth=3, random_state=42)
                xgb_model.fit(X, y)
                self._models[f"{prefix}_xgb"] = xgb_model
        if joblib:
            for name, obj in self._models.items():
                joblib.dump(obj, self.model_dir / f"{name}.joblib")

    def predict_proba(self, row: pd.Series) -> Dict[str, Dict[str, float]]:
        """Return probabilities for anemia, cardio, infection (lr and xgb if available)."""
        X = row_to_features(row)
        out = {}
        for prefix in ("anemia", "cardio", "infection"):
            probs = {}
            lr = self._models.get(f"{prefix}_lr")
            if lr is not None:
                p = lr.predict_proba(X)[0]
                probs["logistic_regression"] = float(p[1])
            xgb_m = self._models.get(f"{prefix}_xgb")
            if xgb_m is not None:
                p = xgb_m.predict_proba(X)[0]
                probs["xgboost"] = float(p[1])
            if probs:
                probs["combined"] = np.mean(list(probs.values()))
                out[prefix] = probs
        return out

    def ensure_trained(self) -> None:
        if not self._models:
            self.train()