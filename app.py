"""
AI-Based Health Report Explainer - Streamlit Dashboard.
Upload PDF/Image -> Extract & explain, diet recommendations, AI chat, trend tracking.
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Project root
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import config
from src.parser import ReportParser
from src.insights import InsightGenerator
from src.trends import TrendAnalyzer
from src.risk.risk_models import RiskPredictor
from src.risk.explainer import SHAPExplainer
from src.diet import DietEngine
from src.chatbot import ReportChatbot
from src.privacy import PrivacyLayer

config.ensure_dirs()

st.set_page_config(
    page_title="Health Report Explainer",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom style: color-coded indicators, clean layout
st.markdown("""
<style>
    .metric-card { padding: 1rem; border-radius: 8px; margin: 0.5rem 0; }
    .low-risk { background: #d4edda; color: #155724; }
    .mid-risk { background: #fff3cd; color: #856404; }
    .high-risk { background: #f8d7da; color: #721c24; }
    .stDownloadButton button { width: 100%%; }
</style>
""", unsafe_allow_html=True)

st.title("🧠 AI-Based Health Report Explainer")
st.caption("Upload a lab report (PDF or image). Get plain-English explanations, diet tips, risk scores, and trend tracking.")

# Sidebar: upload & options
with st.sidebar:
    st.header("📤 Input")
    upload = st.file_uploader("Upload report (PDF or image)", type=["pdf", "png", "jpg", "jpeg", "webp"])
    patient_id = st.text_input("Patient ID (for trends)", value="default")
    age = st.number_input("Age (optional)", min_value=1, max_value=120, value=None, step=1)
    gender = st.selectbox("Gender (optional)", ["", "Male", "Female", "Other"])
    use_sample = st.checkbox("Use sample data instead", value=False)

    st.header("🔒 Privacy")
    encrypt = st.checkbox("Encrypt stored data (HIPAA-style)", value=False)

# Initialize components
@st.cache_resource
def get_components():
    parser = ReportParser()
    insight_gen = InsightGenerator()
    trend_analyzer = TrendAnalyzer(ROOT / "data" / "health_reports.db")
    risk_predictor = RiskPredictor(ROOT / "models")
    risk_predictor.ensure_trained()
    shap_explainer = SHAPExplainer(risk_predictor)
    diet_engine = DietEngine()
    chatbot = ReportChatbot()
    privacy = PrivacyLayer()
    return parser, insight_gen, trend_analyzer, risk_predictor, shap_explainer, diet_engine, chatbot, privacy

parser, insight_gen, trend_analyzer, risk_predictor, shap_explainer, diet_engine, chatbot, privacy = get_components()

# Parse input
df = pd.DataFrame()
if use_sample:
    sample_path = ROOT / "data" / "synthetic_reports.csv"
    if sample_path.exists():
        df = pd.read_csv(sample_path).head(1)
        if age is not None:
            df["Age"] = age
        elif "Age" not in df.columns or pd.isna(df["Age"].iloc[0]):
            df["Age"] = 30
        if gender:
            df["Gender"] = gender
        elif "Gender" not in df.columns or (df["Gender"].iloc[0] in (None, "", pd.NA)):
            df["Gender"] = "Female"
        if "Patient_ID" not in df.columns:
            df["Patient_ID"] = patient_id
        if "Test_Date" not in df.columns:
            df["Test_Date"] = pd.Timestamp.now().strftime("%Y-%m-%d")
    else:
        from src.risk.risk_models import get_synthetic_training_data
        df = get_synthetic_training_data(1)
        df["Patient_ID"] = patient_id
        df["Test_Date"] = pd.Timestamp.now().strftime("%Y-%m-%d")
        df["Age"] = age if age is not None else 30
        df["Gender"] = gender if gender else "Female"
elif upload:
    content = upload.read()
    filename = upload.name
    df = parser.parse_file(content=content, filename=filename, patient_id=patient_id, age=age or None, gender=gender or None)
    if df.empty or df.iloc[0].isna().all():
        st.warning("Could not extract values from the file. Try a clearer image/PDF or use sample data.")
    else:
        trend_analyzer.save_report(patient_id, df, filename)

if df.empty:
    st.info("👆 Upload a PDF or image of your lab report, or enable **Use sample data** to try the app.")
    st.stop()

row = df.iloc[0]
chatbot.set_report(row)

# Tabs: Summary | Full explanation | Diet | Trends | AI Chat | Risk & SHAP
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "✔ Summary", "📋 Full explanation", "🥗 Diet", "📈 Trends", "💬 AI Chat", "⚠ Risk & SHAP"
])

# Insights
insights_list = insight_gen.generate(df)
insights = insights_list[0] if insights_list else {}

with tab1:
    st.subheader("Your report at a glance")
    sev = insights.get("severity_score", 0)
    risk_label = insights.get("risk_label", "—")
    if sev < 35:
        st.success(f"**Risk score: {sev}/100 (Low Risk)** — {risk_label}")
    elif sev < 65:
        st.warning(f"**Risk score: {sev}/100 (Moderate Risk)** — {risk_label}")
    else:
        st.error(f"**Risk score: {sev}/100 (Higher Risk)** — {risk_label}")
    st.write(insights.get("summary", ""))
    st.write("**Findings:**")
    for f in insights.get("findings", [])[:5]:
        expl = (f.get("explanation") or "")[:200]
        st.write(f"- **{f.get('test', '')}** — {f.get('label', '')}: {expl}...")

with tab2:
    st.subheader("Plain-English explanation")
    for f in insights.get("findings", []):
        with st.expander(f"{f.get('test', '')} — {f.get('label', '')}"):
            st.write(f.get("explanation", ""))
    if not insights.get("findings"):
        st.write("No rule-based findings for this report. Values may be within normal range.")

with tab3:
    st.subheader("Diet recommendations") 
    recs = diet_engine.recommend(row, insights.get("findings"))
    for r in recs:
        st.markdown(f"**{r.get('condition', '')}**")
        st.write("Foods: ", ", ".join(r.get("foods", [])))
        st.write(r.get("message", ""))
        st.divider()
    if not recs:
        st.write("No specific diet recommendations for this report. Keep a balanced diet.")

with tab4:
    st.subheader("Health trend analyzer")
    trend = trend_analyzer.analyze_trends(patient_id)
    st.write(trend.get("message", ""))
    for w in trend.get("warnings", []):
        st.warning(w)
    series = trend.get("series", {})
    if series:
        import plotly.graph_objects as go
        for name, points in list(series.items())[:6]:
            dates = [p[0] for p in points]
            vals = [p[1] for p in points]
            fig = go.Figure(data=[go.Scatter(x=dates, y=vals, mode="lines+markers")])
            fig.update_layout(title=name, xaxis_title="Date", yaxis_title="Value", height=220)
            st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.subheader("Ask about your report")
    q = st.chat_input("e.g. Why is my WBC high?")
    if q:
        with st.chat_message("user"):
            st.write(q)
        ans = chatbot.answer(q)
        with st.chat_message("assistant"):
            st.write(ans)

with tab6:
    st.subheader("Risk prediction & explainability")
    probs = risk_predictor.predict_proba(row)
    for risk_name, preds in probs.items():
        p = preds.get("combined", preds.get("logistic_regression", preds.get("xgboost", 0)))
        st.metric(risk_name.capitalize() + " risk (probability)", f"{p:.0%}")
    st.caption("Trained on synthetic data (Logistic Regression + XGBoost).")
    st.subheader("Explainable AI (SHAP / coefficients)")
    try:
        expl = shap_explainer.explain_risk(row)
        for risk_name, contrib in expl.items():
            st.write(f"**{risk_name.capitalize()} risk** — main drivers:")
            for feat, frac in sorted(contrib.items(), key=lambda x: -x[1])[:5]:
                st.write(f"- {feat}: {frac:.0%}")
    except Exception as e:
        st.caption("Explanation unavailable: " + str(e))

# Downloadable summary
st.sidebar.divider()
summary_lines = [
    f"Patient: {patient_id}",
    f"Risk score: {insights.get('severity_score', '—')}/100",
    f"Summary: {insights.get('summary') or ''}",
]
for f in insights.get("findings", []):
    summary_lines.append(f"- {f.get('test')}: {f.get('label')} — {(f.get('explanation') or '')[:150]}")
summary_text = "\n".join(summary_lines)
st.download_button("Download summary (txt)", summary_text, file_name="health_report_summary.txt", mime="text/plain")
