"""Explainable AI: SHAP to show feature influence (e.g. Cholesterol risk 62% by LDL)."""
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from .risk_models import FEATURE_NAMES, row_to_features, RiskPredictor


def _shap_contributions(model: Any, X: np.ndarray, feature_names: List[str]) -> Optional[Dict[str, float]]:
    """Return feature -> influence fraction (e.g. LDL 62% for cardio risk)."""
    try:
        import shap
    except ImportError:
        return _fallback_influence(model, X, feature_names)
    try:
        # TreeExplainer for XGBoost
        if "xgboost" in str(type(model)).lower() or "xgb" in str(type(model)).lower():
            explainer = shap.TreeExplainer(model, X)
            shap_vals = explainer.shap_values(X)
        else:
            # KernelExplainer as fallback (works for any model)
            f = model.predict_proba if hasattr(model, "predict_proba") else model.predict
            explainer = shap.KernelExplainer(f, X)
            shap_vals = explainer.shap_values(X, nsamples=50)
        if isinstance(shap_vals, list):
            shap_vals = shap_vals[1] if len(shap_vals) > 1 else shap_vals[0]
        abs_vals = np.abs(np.array(shap_vals)).flatten()
        total = abs_vals.sum() or 1e-9
        return {feature_names[i]: float(abs_vals[i] / total) for i in range(min(len(feature_names), len(abs_vals)))}
    except Exception:
        return _fallback_influence(model, X, feature_names)


def _fallback_influence(model: Any, X: np.ndarray, feature_names: List[str]) -> Dict[str, float]:
    """Use model coefficients for LR as interpretable influence."""
    coef = getattr(model, "coef_", None)
    if coef is not None:
        coef = np.array(coef).flatten()
        abs_c = np.abs(coef)
        total = abs_c.sum() or 1e-9
        return {feature_names[i]: float(abs_c[i] / total) for i in range(min(len(feature_names), len(abs_c)))}
    # Equal influence if no coef
    n = len(feature_names)
    return {feature_names[i]: 1.0 / n for i in range(n)}


class SHAPExplainer:
    """Produce SHAP-based influence per risk type."""

    def __init__(self, predictor: Optional[RiskPredictor] = None):
        self.predictor = predictor or RiskPredictor()
        self.predictor.ensure_trained()

    def explain_risk(self, row: pd.Series) -> Dict[str, Dict[str, float]]:
        """
        For each risk (anemia, cardio, infection), return feature influence percentages.
        Example: {"cardio": {"LDL": 0.62, "Cholesterol": 0.20, ...}}
        """
        X = row_to_features(row)
        out = {}
        for prefix in ("anemia", "cardio", "infection"):
            model = self.predictor._models.get(f"{prefix}_lr") or self.predictor._models.get(f"{prefix}_xgb")
            if model is None:
                continue
            contrib = _shap_contributions(model, X, FEATURE_NAMES)
            if contrib:
                out[prefix] = contrib
        return out