"""Diet Recommendation Engine: map deficiencies / findings to food suggestions."""
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

# Deficiency/finding -> (foods, short message)
DIET_MAP = {
    "Hemoglobin": (
        ["Spinach", "Dates", "Lentils", "Beans", "Fortified cereals", "Vitamin C with meals"],
        "Iron-rich foods and vitamin C help absorption. Avoid tea with meals.",
    ),
    "RBC": (
        ["Leafy greens", "Meat", "Eggs", "B12-fortified foods", "Folate (legumes, greens)"],
        "B12 and folate support red blood cell production.",
    ),
    "WBC_low": (
        ["Balanced diet", "Protein", "Zinc (nuts, seeds)", "Vitamin C"],
        "Support immunity with balanced nutrition.",
    ),
    "Cholesterol": (
        ["Oats", "Barley", "Nuts", "Olive oil", "Fatty fish", "Less saturated fat"],
        "Fiber and healthy fats; reduce fried and processed foods.",
    ),
    "HDL": (
        ["Aerobic exercise", "Olive oil", "Nuts", "Avocado", "Fatty fish"],
        "Exercise and healthy fats can raise HDL.",
    ),
    "LDL": (
        ["Soluble fiber (oats, beans)", "Plant sterols", "Less trans fat", "More vegetables"],
        "Fiber and less saturated/trans fat help lower LDL.",
    ),
    "Triglycerides": (
        ["Fewer refined carbs and sugars", "More fiber", "Omega-3 (fish)", "Limit alcohol"],
        "Reducing sugars and refined carbs often lowers triglycerides.",
    ),
    "Platelets_low": (
        ["Vitamin B12", "Folate", "Iron-rich foods", "Consult doctor for cause"],
        "Some deficiencies affect platelets; doctor can guide.",
    ),
}


def _get(row: pd.Series, key: str) -> Optional[float]:
    v = row.get(key)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class DietEngine:
    """Rule-based: map lab findings to diet recommendations."""

    def recommend(self, row: pd.Series, findings: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        """
        findings: list of {"test": name, "label": ...} from interpreter.
        Returns list of {"condition": str, "foods": list, "message": str}.
        """
        recs = []
        used = set()

        if findings:
            for f in findings:
                test = (f.get("test") or "").strip()
                label = (f.get("label") or "").strip()
                if test in DIET_MAP and test not in used:
                    foods, msg = DIET_MAP[test]
                    recs.append({"condition": test, "foods": foods, "message": msg})
                    used.add(test)
                if "WBC" in test and "Low" in label and "WBC_low" not in used:
                    foods, msg = DIET_MAP["WBC_low"]
                    recs.append({"condition": "Low WBC", "foods": foods, "message": msg})
                    used.add("WBC_low")
                if "Platelet" in test and "Low" in label and "Platelets_low" not in used:
                    foods, msg = DIET_MAP["Platelets_low"]
                    recs.append({"condition": "Low Platelets", "foods": foods, "message": msg})
                    used.add("Platelets_low")

        # Value-based triggers
        if _get(row, "Hemoglobin") is not None and _get(row, "Hemoglobin") < 12 and "Hemoglobin" not in used:
            foods, msg = DIET_MAP["Hemoglobin"]
            recs.append({"condition": "Low Hemoglobin", "foods": foods, "message": msg})
        if _get(row, "LDL") is not None and _get(row, "LDL") > 100 and "LDL" not in used:
            foods, msg = DIET_MAP["LDL"]
            recs.append({"condition": "LDL", "foods": foods, "message": msg})
        if _get(row, "HDL") is not None and _get(row, "HDL") < 40 and "HDL" not in used:
            foods, msg = DIET_MAP["HDL"]
            recs.append({"condition": "HDL", "foods": foods, "message": msg})
        if _get(row, "Triglycerides") is not None and _get(row, "Triglycerides") > 150:
            foods, msg = DIET_MAP["Triglycerides"]
            recs.append({"condition": "Triglycerides", "foods": foods, "message": msg})
        if _get(row, "Cholesterol") is not None and _get(row, "Cholesterol") > 200 and "Cholesterol" not in used:
            foods, msg = DIET_MAP["Cholesterol"]
            recs.append({"condition": "Cholesterol", "foods": foods, "message": msg})

        return recs