"""Medical Value Interpreter: Rule + ML hybrid (Decision Tree for correlations)."""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

from .rules import run_all_rules

# Default path for persistence
DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[2] / "models"


def _safe_float(x: Any) -> float:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


def _feature_row(row: pd.Series) -> np.ndarray:
    """One row to feature vector for ML."""
    feats = [
        _safe_float(row.get("Hemoglobin")),
        _safe_float(row.get("WBC")),
        _safe_float(row.get("RBC")),
        _safe_float(row.get("Platelets")),
        _safe_float(row.get("Cholesterol")),
        _safe_float(row.get("HDL")),
        _safe_float(row.get("LDL")),
        _safe_float(row.get("Triglycerides")),
        _safe_float(row.get("Age")) if row.get("Age") else np.nan,
        1.0 if (str(row.get("Gender") or "").strip().upper().startswith("F")) else 0.0,
    ]
    return np.nan_to_num(np.array(feats), nan=0.0)


FEATURE_NAMES = [
    "Hemoglobin", "WBC", "RBC", "Platelets",
    "Cholesterol", "HDL", "LDL", "Triglycerides", "Age", "Female"
]


def _anemia_label(row: pd.Series) -> int:
    hb = _safe_float(row.get("Hemoglobin"))
    if np.isnan(hb):
        return 0
    return 1 if hb < 12 else 0


def _cardio_risk_label(row: pd.Series) -> int:
    ldl = _safe_float(row.get("LDL"))
    chol = _safe_float(row.get("Cholesterol"))
    if np.isnan(ldl) and np.isnan(chol):
        return 0
    return 1 if (ldl > 130 or (not np.isnan(chol) and chol > 200)) else 0


def _infection_likelihood_label(row: pd.Series) -> int:
    wbc = _safe_float(row.get("WBC"))
    if np.isnan(wbc):
        return 0
    return 1 if wbc > 11 else 0


def train_decision_trees(df: pd.DataFrame, model_dir: Optional[Path] = None) -> Dict[str, DecisionTreeClassifier]:
    """Train small Decision Trees for interpretable flags (anemia, cardio, infection)."""
    model_dir = model_dir or DEFAULT_MODEL_DIR
    model_dir.mkdir(parents=True, exist_ok=True)
    X = np.array([_feature_row(row) for _, row in df.iterrows()])
    models = {}
    for name, label_fn in [
        ("anemia", _anemia_label),
        ("cardio", _cardio_risk_label),
        ("infection", _infection_likelihood_label),
    ]:
        y = np.array([label_fn(row) for _, row in df.iterrows()])
        if np.sum(y) < 2:
            continue
        clf = DecisionTreeClassifier(max_depth=4, random_state=42)
        clf.fit(X, y)
        models[name] = clf
    return models


class InterpreterEngine:
    """Rule + ML hybrid: rules for explanations, optional Decision Trees for hidden correlations."""

    def __init__(self, model_dir: Optional[Path] = None):
        self.model_dir = model_dir or DEFAULT_MODEL_DIR
        self._trees: Dict[str, DecisionTreeClassifier] = {}
        self._load_models()

    def _load_models(self) -> None:
        try:
            import joblib
        except ImportError:
            return
        for name in ("anemia", "cardio", "infection"):
            path = self.model_dir / f"dt_{name}.joblib"
            if path.exists():
                self._trees[name] = joblib.load(path)

    def save_models(self, models: Dict[str, DecisionTreeClassifier]) -> None:
        import joblib
        self.model_dir.mkdir(parents=True, exist_ok=True)
        for name, clf in models.items():
            joblib.dump(clf, self.model_dir / f"dt_{name}.joblib")
        self._trees = models

    def interpret(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """For each row: run rules + optional ML flags. Returns list of dicts with findings."""
        results = []
        for idx, row in df.iterrows():
            rule_findings = run_all_rules(row)
            ml_flags: Dict[str, int] = {}
            if self._trees:
                x = _feature_row(row).reshape(1, -1)
                for name, clf in self._trees.items():
                    ml_flags[name] = int(clf.predict(x)[0])
            results.append({
                "rule_findings": [
                    {"test": t, "label": l, "explanation": e}
                    for t, l, e in rule_findings
                ],
                "ml_flags": ml_flags,
            })
        return results
