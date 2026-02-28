"""Rule-based medical interpretation (interpretable logic)."""
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


def _get(row: pd.Series, key: str) -> Any:
    v = row.get(key)
    if pd.isna(v):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def _gender(row: pd.Series) -> str:
    g = (row.get("Gender") or "").strip().upper()
    if g.startswith("F") or g == "FEMALE":
        return "Female"
    if g.startswith("M") or g == "MALE":
        return "Male"
    return "Unknown"


def rule_hemoglobin(row: pd.Series) -> List[Tuple[str, str, str]]:
    """IF Hemoglobin < 12 AND Gender = Female -> Mild Anemia."""
    findings = []
    hb = _get(row, "Hemoglobin")
    if hb is None:
        return findings
    gender = _gender(row)
    if hb < 12:
        if gender == "Female":
            findings.append(("Hemoglobin", "Mild Anemia", "Your hemoglobin is below 12 g/dL. In women, this often suggests mild anemia. Consider iron-rich foods and a doctor's visit if you feel fatigue."))
        else:
            findings.append(("Hemoglobin", "Low Hemoglobin", "Your hemoglobin is below the typical range. This may indicate anemia. Consult a doctor for evaluation."))
    elif hb < 13.5 and gender == "Male":
        findings.append(("Hemoglobin", "Borderline Low", "Your hemoglobin is at the lower end for men. Monitor and consider diet or follow-up if symptomatic."))
    elif hb > 17:
        findings.append(("Hemoglobin", "High", "Your hemoglobin is above the usual range. This can occur with dehydration or other conditions. Discuss with your doctor."))
    return findings


def rule_wbc(row: pd.Series) -> List[Tuple[str, str, str]]:
    findings = []
    wbc = _get(row, "WBC")
    if wbc is None:
        return findings
    if wbc > 11:
        findings.append(("WBC", "Elevated", "Your white blood cell count is high. This can suggest infection or inflammation. If you have fever or infection symptoms, see a doctor."))
    elif wbc < 4:
        findings.append(("WBC", "Low", "Your WBC is below the normal range. This may affect immunity. Your doctor can advise on cause and follow-up."))
    return findings


def rule_rbc(row: pd.Series) -> List[Tuple[str, str, str]]:
    findings = []
    rbc = _get(row, "RBC")
    if rbc is None:
        return findings
    if rbc < 3.9:
        findings.append(("RBC", "Low RBC", "Your red blood cell count is low, which can align with anemia. Often improves with iron and B12; doctor can confirm."))
    elif rbc > 5.5:
        findings.append(("RBC", "High RBC", "Your RBC is above the typical range. Could be due to dehydration or other factors. Discuss with your doctor."))
    return findings


def rule_platelets(row: pd.Series) -> List[Tuple[str, str, str]]:
    findings = []
    plt = _get(row, "Platelets")
    if plt is None:
        return findings
    if plt < 150:
        findings.append(("Platelets", "Low Platelets", "Your platelet count is low, which can affect clotting. Your doctor should evaluate."))
    elif plt > 400:
        findings.append(("Platelets", "High Platelets", "Your platelet count is elevated. This can occur in inflammation or other conditions. Follow up with your doctor."))
    return findings


def rule_lipids(row: pd.Series) -> List[Tuple[str, str, str]]:
    findings = []
    chol = _get(row, "Cholesterol")
    hdl = _get(row, "HDL")
    ldl = _get(row, "LDL")
    tg = _get(row, "Triglycerides")
    if chol is not None and chol > 200:
        findings.append(("Cholesterol", "Borderline/High", "Your total cholesterol is above 200 mg/dL. Diet and exercise help; your doctor may suggest recheck or treatment."))
    if hdl is not None and hdl < 40:
        findings.append(("HDL", "Low HDL", "Your HDL (good cholesterol) is low. Boosting exercise and healthy fats may help. Discuss with your doctor."))
    if ldl is not None and ldl > 100:
        level = "High" if ldl > 160 else "Borderline high"
        findings.append(("LDL", level, "Your LDL is above ideal. Lifestyle changes and possibly medication can reduce cardiovascular risk."))
    if tg is not None and tg > 150:
        findings.append(("Triglycerides", "High", "Your triglycerides are elevated. Reducing sugars and refined carbs often helps. Your doctor can advise."))
    return findings


def run_all_rules(row: pd.Series) -> List[Tuple[str, str, str]]:
    """Run all rule modules and return (test_name, finding_label, explanation)."""
    out: List[Tuple[str, str, str]] = []
    for rule in (rule_hemoglobin, rule_wbc, rule_rbc, rule_platelets, rule_lipids):
        out.extend(rule(row))
    return out
