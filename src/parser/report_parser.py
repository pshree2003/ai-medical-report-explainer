"""Smart Report Parser: OCR + regex to structured dataframe."""
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from .ocr_engine import extract_text_from_file

# Regex patterns for common lab value formats (value, optional unit, optional ref range)
PATTERNS = {
    "Hemoglobin": re.compile(
        r"(?:Hemoglobin|Hb|Hgb)\s*[:\s]*([\d.]+)\s*(?:g/dL)?",
        re.IGNORECASE
    ),
    "WBC": re.compile(
        r"(?:WBC|White\s*Blood\s*Cell|Leucocyte)\s*[:\s]*([\d.]+)\s*(?:x?\s*10\^?9/L)?",
        re.IGNORECASE
    ),
    "RBC": re.compile(
        r"(?:RBC|Red\s*Blood\s*Cell|Erythrocyte)\s*[:\s]*([\d.]+)\s*(?:x?\s*10\^?12/L)?",
        re.IGNORECASE
    ),
    "Platelets": re.compile(
        r"(?:Platelet|PLT|Thrombocyte)\s*[:\s]*([\d.]+)\s*(?:x?\s*10\^?9/L)?",
        re.IGNORECASE
    ),
    "Cholesterol": re.compile(
        r"(?:Total\s*)?Cholesterol\s*[:\s]*([\d.]+)\s*(?:mg/dL)?",
        re.IGNORECASE
    ),
    "HDL": re.compile(
        r"HDL\s*[:\s]*([\d.]+)\s*(?:mg/dL)?",
        re.IGNORECASE
    ),
    "LDL": re.compile(
        r"LDL\s*[:\s]*([\d.]+)\s*(?:mg/dL)?",
        re.IGNORECASE
    ),
    "Triglycerides": re.compile(
        r"Triglyceride[s]?\s*[:\s]*([\d.]+)\s*(?:mg/dL)?",
        re.IGNORECASE
    ),
}

# Fallback: generic "Name: number unit"
GENERIC = re.compile(
    r"(Hemoglobin|Hb|WBC|RBC|Platelet|Cholesterol|HDL|LDL|Triglyceride)\w*\s*[:\s]*([\d.]+)",
    re.IGNORECASE
)

NAME_ALIAS = {
    "hb": "Hemoglobin", "hgb": "Hemoglobin",
    "wbc": "WBC", "rbc": "RBC", "plt": "Platelets",
    "hdl": "HDL", "ldl": "LDL", "tg": "Triglycerides", "triglyceride": "Triglycerides",
}


def _parse_number(s: str) -> Optional[float]:
    try:
        return float(re.sub(r"[^\d.]", "", s) or "0")
    except (ValueError, TypeError):
        return None


def _extract_values_from_text(text: str) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for name, pat in PATTERNS.items():
        m = pat.search(text)
        if m:
            v = _parse_number(m.group(1))
            if v is not None:
                out[name] = v
    # Fallback
    for m in GENERIC.finditer(text):
        key = m.group(1).strip().lower()
        for alias, canonical in NAME_ALIAS.items():
            if alias in key or key in alias:
                if canonical not in out:
                    v = _parse_number(m.group(2))
                    if v is not None:
                        out[canonical] = v
                break
    return out


def _extract_date(text: str) -> Optional[str]:
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d %b %Y", "%B %d, %Y"):
        pat = re.escape(fmt.replace("%d", "\\d{1,2}").replace("%m", "\\d{1,2}").replace("%Y", "\\d{4}").replace("%b", "[A-Za-z]+").replace("%B", "[A-Za-z]+"))
        m = re.search(pat, text)
        if m:
            try:
                dt = datetime.strptime(m.group(0).replace(" ", "-"), fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                pass
    # Simple YYYY-MM-DD or DD-MM-YYYY
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})|(\d{1,2})[-/](\d{1,2})[-/](\d{4})", text)
    if m:
        if m.group(1):
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        d, mo, y = m.group(4), m.group(5), m.group(6)
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None


class ReportParser:
    """Parse PDF/image lab reports to structured DataFrame."""

    def __init__(self):
        self.last_raw_text = ""

    def parse_file(
        self,
        file_path: Optional[Union[str, Path]] = None,
        content: Optional[bytes] = None,
        filename: Optional[str] = None,
        patient_id: str = "default",
        age: Optional[int] = None,
        gender: Optional[str] = None,
        symptoms: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Parse a report file (PDF or image) into a single-row DataFrame with columns:
        Patient_ID, Test_Date, Hemoglobin, WBC, RBC, Platelets, Cholesterol, HDL, LDL, Triglycerides, Age, Gender, Symptoms.
        """
        path = Path(file_path) if file_path else None
        if content and filename:
            path = Path(filename)
        if path is None and not content:
            return self._empty_df()
        raw = extract_text_from_file(path, content)
        self.last_raw_text = raw
        return self.parse_text(
            raw, patient_id=patient_id, age=age, gender=gender, symptoms=symptoms
        )

    def parse_text(
        self,
        text: str,
        patient_id: str = "default",
        test_date: Optional[str] = None,
        age: Optional[int] = None,
        gender: Optional[str] = None,
        symptoms: Optional[str] = None,
    ) -> pd.DataFrame:
        """Parse raw OCR/text into structured DataFrame."""
        values = _extract_values_from_text(text)
        if not test_date:
            test_date = _extract_date(text) or datetime.now().strftime("%Y-%m-%d")
        row = {
            "Patient_ID": patient_id,
            "Test_Date": test_date,
            "Hemoglobin": values.get("Hemoglobin"),
            "WBC": values.get("WBC"),
            "RBC": values.get("RBC"),
            "Platelets": values.get("Platelets"),
            "Cholesterol": values.get("Cholesterol"),
            "HDL": values.get("HDL"),
            "LDL": values.get("LDL"),
            "Triglycerides": values.get("Triglycerides"),
            "Age": age,
            "Gender": gender,
            "Symptoms": symptoms,
        }
        return pd.DataFrame([row])

    def _empty_df(self) -> pd.DataFrame:
        return pd.DataFrame(columns=[
            "Patient_ID", "Test_Date", "Hemoglobin", "WBC", "RBC", "Platelets",
            "Cholesterol", "HDL", "LDL", "Triglycerides", "Age", "Gender", "Symptoms"
        ])
