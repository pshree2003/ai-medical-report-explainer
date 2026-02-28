# 🧠 AI-Based Health Report Explainer (Advanced)

**Repository:** [pshree2003/ai-medical-report-explainer](https://github.com/pshree2003/ai-medical-report-explainer)

An AI system that translates medical lab data into human insight: explains values in plain English, tracks trends, predicts risk, and offers diet recommendations with explainable AI (SHAP).

## 🎯 What It Does

- **Upload** PDF or image of your lab report → **Extract** values with OCR + regex → **Explain** in plain English  
- **Personalized insights**: age-aware interpretation, severity score (0–100), lifestyle suggestions  
- **Trend tracking**: upload multiple reports over time → early warning if values worsen  
- **Risk prediction**: anemia, cardiovascular, infection likelihood (ML + SHAP)  
- **Diet recommendations**: map deficiencies to food suggestions  
- **Medical chatbot**: ask questions about your report (e.g. "Why is my WBC high?")  
- **Privacy**: optional local encryption (HIPAA-style thinking)

## 📊 Data Fields Supported

| Field | Description |
|-------|-------------|
| Patient_ID | Unique identifier |
| Test_Date | Date of test |
| Hemoglobin, WBC, RBC, Platelets | CBC |
| Cholesterol, HDL, LDL, Triglycerides | Lipid profile |
| Age, Gender | Demographics |
| Symptoms | Optional |

## 🛠 Tech Stack

| Layer | Tool |
|-------|------|
| OCR | Tesseract |
| Processing | Pandas |
| ML | Scikit-learn, XGBoost |
| Explainability | SHAP |
| Dashboard | Streamlit |
| Storage | SQLite |

## 🚀 Quick Start

### 1. Install Tesseract (required for OCR)

- **Windows**: Download from [GitHub tesseract](https://github.com/UB-Mannheim/tesseract/wiki) and add to PATH, or use: `winget install UB-Mannheim.TesseractOCR`
- **Mac**: `brew install tesseract`
- **Linux**: `sudo apt install tesseract-ocr`

### 2. Create virtual environment and install dependencies

```bash
cd vs-rep-exp
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the app

```bash
streamlit run app.py
```

Open http://localhost:8501. Upload a PDF or image of a lab report (or use sample data), view explanations, trends, risk scores, diet tips, and chat about your report.

## 📁 Project Structure

```
vs-rep-exp/
├── app.py                 # Streamlit dashboard entry
├── config.py              # App config
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   ├── parser/            # Smart Report Parser (OCR + regex)
│   │   ├── __init__.py
│   │   ├── ocr_engine.py
│   │   └── report_parser.py
│   ├── interpreter/       # Rule + ML interpreter
│   │   ├── __init__.py
│   │   ├── rules.py
│   │   └── interpreter_engine.py
│   ├── insights/          # Personalized insight generator
│   │   ├── __init__.py
│   │   └── insight_generator.py
│   ├── trends/            # Health trend analyzer + early warning
│   │   ├── __init__.py
│   │   └── trend_analyzer.py
│   ├── risk/              # Risk prediction + SHAP
│   │   ├── __init__.py
│   │   ├── risk_models.py
│   │   └── explainer.py
│   ├── diet/              # Diet recommendation engine
│   │   ├── __init__.py
│   │   └── diet_engine.py
│   ├── chatbot/           # Medical NLP chatbot
│   │   ├── __init__.py
│   │   └── report_chatbot.py
│   └── privacy/           # Data privacy (encryption)
│       ├── __init__.py
│       └── encryption.py
├── data/
│   ├── schema.sql         # SQLite schema
│   └── synthetic_data.py  # Generate synthetic reports
└── models/                # Trained models (generated at runtime)
```

## 📤 Push to GitHub

```bash
cd vs-rep-exp
git init
git add .
git commit -m "AI-Based Health Report Explainer: parser, interpreter, trends, risk, SHAP, diet, chatbot, Streamlit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git
git push -u origin main
```

Replace `YOUR_USERNAME` and `REPO_NAME` with your GitHub username and repository name. If the repo is already created, clone it first and add these files.

## 📜 License

MIT. For educational and portfolio use. Not for clinical diagnosis.
