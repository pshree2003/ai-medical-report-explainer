"""Personalized Insight Generator: age-aware, severity 0-100, lifestyle suggestions."""
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from src.interpreter import InterpreterEngine
from src.interpreter.rules import run_all_rules


def _age_group(age: Optional[float]) -> str:
    if age is None or (isinstance(age, float) and np.isnan(age)):
        return "Adult"
    a = int(age)
    if a < 18:
        return "Pediatric"
    if a <= 30:
        return "23-30"
    if a <= 50:
        return "31-50"
    return "50+"


def _severity_score(row: pd.Series, rule_findings: List[Dict[str, Any]]) -> int:
    """Overall severity 0 (best) to 100 (worst)."""
    score = 0
    # From rule labels
    high_severity = {"Mild Anemia", "Low Hemoglobin", "Low Platelets", "High", "Low WBC"}
    medium_severity = {"Borderline Low", "Elevated", "Low RBC", "High RBC", "High Platelets", "Borderline/High", "Low HDL", "Borderline high", "High"}
    for f in rule_findings:
        label = f.get("label") or ""
        if label in high_severity:
            score += 25
        elif label in medium_severity:
            score += 12
    # From values
    hb = row.get("Hemoglobin")
    if hb is not None and float(hb) < 10:
        score += 15
    ldl = row.get("LDL")
    if ldl is not None and float(ldl) > 160:
        score += 15
    return min(100, score)


def _lifestyle_suggestions(row: pd.Series, rule_findings: List[Dict[str, Any]]) -> List[str]:
    suggestions = []
    labels = {f.get("label") for f in rule_findings}
    if "Mild Anemia" in labels or "Low Hemoglobin" in labels:
        suggestions.append("Consider iron-rich foods: spinach, dates, lentils, and vitamin C with meals to aid absorption. Avoid tea with meals.")
    if "Borderline/High" in labels or "Borderline high" in labels or "High" in labels:
        for f in rule_findings:
            if f.get("test") in ("Cholesterol", "LDL", "Triglycerides"):
                suggestions.append("Heart-healthy habits: more fiber, less saturated fat, regular walking. Discuss statins with your doctor if needed.")
                break
    if "Low HDL" in labels:
        suggestions.append("Boost HDL with aerobic exercise and healthy fats (nuts, olive oil, avocado).")
    if "Elevated" in labels and (row.get("WBC") or 0) > 11:
        suggestions.append("Rest and hydration if infection is likely. Follow doctor's advice on any prescribed treatment.")
    if not suggestions:
        suggestions.append("Keep up a balanced diet and regular check-ups.")
    return suggestions


class InsightGenerator:
    """Age-aware, severity-scored, lifestyle insight generator."""

    def __init__(self, interpreter: Optional[InterpreterEngine] = None):
        self.interpreter = interpreter or InterpreterEngine()

    def generate(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """For each row: interpretations + age group + severity (0-100) + lifestyle."""
        interpretations = self.interpreter.interpret(df)
        results = []
        for i, row in df.iterrows():
            interp = interpretations[i] if i < len(interpretations) else {"rule_findings": [], "ml_flags": {}}
            rule_findings = interp.get("rule_findings", [])
            age = row.get("Age")
            age_grp = _age_group(age)
            severity = _severity_score(row, rule_findings)
            lifestyle = _lifestyle_suggestions(row, rule_findings)
            risk_label = "Low Risk" if severity < 35 else "Moderate Risk" if severity < 65 else "Higher Risk"
            results.append({
                "age_group": age_grp,
                "severity_score": severity,
                "risk_label": risk_label,
                "findings": rule_findings,
                "ml_flags": interp.get("ml_flags", {}),
                "lifestyle_suggestions": lifestyle,
                "summary": f"Current risk score: {severity}/100 ({risk_label}). " + (
                    f"Interpretation is age-aware for group {age_grp}." if age_grp != "Adult" else "Interpretation is for adults; add age for age-specific ranges."
                ),
            })
        return results