"""Health Trend Analyzer: time series across reports + early warning."""
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

NUMERIC_COLS = [
    "Hemoglobin", "WBC", "RBC", "Platelets",
    "Cholesterol", "HDL", "LDL", "Triglycerides"
]


def _ensure_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path = db_path.parent.parent / "data" / "schema.sql"
    if not schema_path.exists():
        schema_path = Path(__file__).resolve().parents[2] / "data" / "schema.sql"
    if schema_path.exists():
        with open(schema_path) as f:
            schema = f.read()
        conn = sqlite3.connect(str(db_path))
        for stmt in schema.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(stmt)
        conn.commit()
        conn.close()


def _numeric_value(x: Any) -> Optional[float]:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class TrendAnalyzer:
    """Track trends across multiple reports; raise early warnings on deterioration."""

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            db_path = Path(__file__).resolve().parents[2] / "data" / "health_reports.db"
        self.db_path = Path(db_path)
        _ensure_db(self.db_path)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def save_report(self, patient_id: str, df: pd.DataFrame, source_file: Optional[str] = None) -> int:
        """Insert one report (one row) into DB; return report_id."""
        if df.empty:
            return -1
        row = df.iloc[0]
        test_date = row.get("Test_Date") or pd.Timestamp.now().strftime("%Y-%m-%d")
        conn = self._conn()
        conn.execute(
            "INSERT OR IGNORE INTO patients (patient_id) VALUES (?)",
            (patient_id,)
        )
        conn.execute(
            """INSERT INTO reports (patient_id, test_date, source_file, extracted_json)
               VALUES (?, ?, ?, ?)""",
            (patient_id, test_date, source_file or "", row.to_json())
        )
        report_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        conn.close()
        return report_id

    def get_reports_df(self, patient_id: str) -> pd.DataFrame:
        """Load all reports for a patient as a single DataFrame (one row per report)."""
        conn = self._conn()
        rows = conn.execute(
            "SELECT id, test_date, extracted_json FROM reports WHERE patient_id = ? ORDER BY test_date",
            (patient_id,)
        ).fetchall()
        conn.close()
        out = []
        for report_id, test_date, js in rows:
            try:
                row = pd.read_json(js, typ="series")
                row["report_id"] = report_id
                row["Test_Date"] = test_date
                out.append(row)
            except Exception:
                pass
        if not out:
            return pd.DataFrame()
        return pd.DataFrame(out)

    def analyze_trends(self, patient_id: str) -> Dict[str, Any]:
        """
        Return trend summary and early warnings.
        Example: "Your hemoglobin dropped consistently for 3 months."
        """
        df = self.get_reports_df(patient_id)
        if df.empty or len(df) < 2:
            return {
                "has_trends": False,
                "message": "Upload more reports over time to see trends.",
                "warnings": [],
                "series": {},
            }
        df = df.sort_values("Test_Date")
        series: Dict[str, List[Tuple[str, float]]] = {}
        warnings: List[str] = []

        for col in NUMERIC_COLS:
            if col not in df.columns:
                continue
            vals = [(str(row["Test_Date"]), _numeric_value(row.get(col))) for _, row in df.iterrows()]
            vals = [(d, v) for d, v in vals if v is not None]
            if len(vals) >= 2:
                series[col] = vals
                # Simple deterioration: last value worse than first (for Hb/RBC/HDL lower is worse; for WBC/LDL etc higher can be worse)
                first_v, last_v = vals[0][1], vals[-1][1]
                if col in ("Hemoglobin", "RBC", "HDL"):
                    if last_v < first_v and (first_v - last_v) / max(first_v, 0.01) > 0.05:
                        warnings.append(f"Your {col} has been trending down over {len(vals)} readings. Consider a follow-up.")
                elif col in ("LDL", "Cholesterol", "Triglycerides", "WBC"):
                    if last_v > first_v and (last_v - first_v) / max(first_v, 0.01) > 0.1:
                        warnings.append(f"Your {col} has been trending up over {len(vals)} readings. Worth discussing with your doctor.")

        return {
            "has_trends": True,
            "message": "Based on your last {} reports.".format(len(df)),
            "warnings": warnings,
            "series": series,
            "report_count": len(df),
        }