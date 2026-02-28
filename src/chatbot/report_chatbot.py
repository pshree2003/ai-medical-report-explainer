"""Medical NLP Chatbot: contextual Q&A about the user's report (e.g. Why is my WBC high?)."""
import re
from typing import Any, Dict, List, Optional

import pandas as pd


# Simple contextual answers keyed by (parameter, direction) or parameter
QA_TEMPLATES = {
    ("WBC", "high"): "Your white blood cell count (WBC) is elevated. This often indicates your body is fighting an infection or inflammation. If you have fever, sore throat, or other symptoms, see a doctor. Rest and hydration help.",
    ("WBC", "low"): "Your WBC is below the normal range. This can affect immunity. Causes include some medications, bone marrow issues, or viral infections. Your doctor can run further tests.",
    ("Hemoglobin", "low"): "Your hemoglobin is low, which may mean mild anemia. Iron-rich foods (spinach, dates, lentils) and vitamin C can help. If you feel tired or dizzy, consult a doctor.",
    ("Hemoglobin", "high"): "Your hemoglobin is above the typical range. This can happen with dehydration or in some health conditions. Your doctor can interpret this in context.",
    ("RBC", "low"): "Your red blood cell count is low, often seen with anemia. Iron and B12 are important; your doctor can check levels and advise.",
    ("RBC", "high"): "Your RBC is elevated. This can be due to dehydration or other factors. Discuss with your doctor.",
    ("Platelets", "low"): "Your platelet count is low, which can affect blood clotting. Your doctor should evaluate the cause.",
    ("Platelets", "high"): "Your platelet count is high. This can occur with inflammation or other conditions. Follow up with your doctor.",
    ("Cholesterol", "high"): "Your total cholesterol is high. Diet (more fiber, less saturated fat) and exercise help. Your doctor may suggest recheck or medication.",
    ("LDL", "high"): "Your LDL (bad cholesterol) is high, which increases cardiovascular risk. Lifestyle changes and possibly statins can help. Discuss with your doctor.",
    ("HDL", "low"): "Your HDL (good cholesterol) is low. Exercise and healthy fats (nuts, olive oil, fish) can raise it.",
    ("Triglycerides", "high"): "Your triglycerides are elevated. Reducing sugars and refined carbs and adding omega-3 often helps. Your doctor can advise.",
}


def _get_val(row: pd.Series, key: str) -> Optional[float]:
    v = row.get(key)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _ref_range(key: str) -> tuple:
    refs = {
        "WBC": (4, 11), "Hemoglobin": (12, 17), "RBC": (4, 5.5),
        "Platelets": (150, 400), "Cholesterol": (0, 200), "HDL": (40, 60),
        "LDL": (0, 100), "Triglycerides": (0, 150),
    }
    return refs.get(key, (None, None))


class ReportChatbot:
    """Answer questions about the current report using extracted values and templates."""

    def __init__(self):
        self._report_row: Optional[pd.Series] = None
        self._findings: List[Dict[str, Any]] = []

    def set_report(self, row: pd.Series, findings: Optional[List[Dict[str, Any]]] = None) -> None:
        self._report_row = row
        self._findings = findings or []

    def answer(self, question: str) -> str:
        """Return a contextual answer based on report and question."""
        if self._report_row is None:
            return "Please upload a report first so I can answer based on your results."
        q = (question or "").strip().lower()
        if not q:
            return "Ask something about your report, e.g. 'Why is my WBC high?' or 'What does low hemoglobin mean?'"

        # Detect parameter and direction
        param = None
        direction = None
        for key in ["WBC", "Hemoglobin", "RBC", "Platelets", "Cholesterol", "HDL", "LDL", "Triglycerides"]:
            if key.lower() in q or key.replace(" ", "").lower() in q:
                param = key
                break
        if "high" in q or "elevated" in q or "raised" in q:
            direction = "high"
        elif "low" in q or "lower" in q:
            direction = "low"

        if param:
            val = _get(self._report_row, param)
            lo, hi = _ref_range(param)
            if direction is None and lo is not None and hi is not None and val is not None:
                direction = "high" if val > hi else "low" if val < lo else "normal"
            key = (param, direction) if direction else param
            if key in QA_TEMPLATES:
                return QA_TEMPLATES[key]
            if (param, "high") in QA_TEMPLATES and val is not None and hi is not None and val > hi:
                return QA_TEMPLATES[(param, "high")]
            if (param, "low") in QA_TEMPLATES and val is not None and lo is not None and val < lo:
                return QA_TEMPLATES[(param, "low")]

        # Generic
        if "anemia" in q:
            hb = _get(self._report_row, "Hemoglobin")
            if hb is not None and hb < 12:
                return QA_TEMPLATES[("Hemoglobin", "low")]
            return "Anemia is often suggested by low hemoglobin or RBC. Check your report values for Hemoglobin and RBC."
        if "cholesterol" in q or "heart" in q or "cardio" in q:
            return "Look at your Cholesterol, LDL, HDL, and Triglycerides. High LDL and total cholesterol increase heart risk. Diet and exercise help; your doctor can advise on targets."
        if "infection" in q:
            wbc = _get(self._report_row, "WBC")
            if wbc is not None and wbc > 11:
                return QA_TEMPLATES[("WBC", "high")]
            return "WBC (white blood cells) often rises with infection. Check your WBC value on the report."

        return "I can explain specific values from your report. Try asking e.g. 'Why is my WBC high?' or 'What does my hemoglobin mean?'"