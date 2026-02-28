"""Generate synthetic CBC + lipid reports for demo and ML training."""
import pandas as pd
from pathlib import Path

from src.risk.risk_models import get_synthetic_training_data

def main():
    base = Path(__file__).resolve().parent
    df = get_synthetic_training_data(200)
    df["Patient_ID"] = ["P" + str(i) for i in range(len(df))]
    df["Test_Date"] = pd.date_range("2024-01-01", periods=len(df), freq="D").strftime("%Y-%m-%d")
    df["Symptoms"] = ""
    out = base / "synthetic_reports.csv"
    df.to_csv(out, index=False)
    print("Wrote", out)

if __name__ == "__main__":
    main()
