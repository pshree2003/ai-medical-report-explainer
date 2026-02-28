"""App configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
DB_PATH = BASE_DIR / "data" / "health_reports.db"
MODELS_DIR = BASE_DIR / "models"

# Reference ranges (adult, common units)
REFERENCE_RANGES = {
    "Hemoglobin": {"min": 12.0, "max": 17.0, "unit": "g/dL", "gender_aware": True},
    "WBC": {"min": 4.0, "max": 11.0, "unit": "10^9/L"},
    "RBC": {"min": 4.0, "max": 5.5, "unit": "10^12/L", "gender_aware": True},
    "Platelets": {"min": 150, "max": 400, "unit": "10^9/L"},
    "Cholesterol": {"min": 0, "max": 200, "unit": "mg/dL"},
    "HDL": {"min": 40, "max": 60, "unit": "mg/dL"},
    "LDL": {"min": 0, "max": 100, "unit": "mg/dL"},
    "Triglycerides": {"min": 0, "max": 150, "unit": "mg/dL"},
}

# Female-specific ranges
FEMALE_RANGES = {
    "Hemoglobin": {"min": 12.0, "max": 15.5},
    "RBC": {"min": 3.9, "max": 5.2},
}

def ensure_dirs():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
