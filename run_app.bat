@echo off
cd /d "%~dp0"
echo Starting Health Report Explainer...
echo.
echo Open in your browser: http://localhost:8501
echo Press Ctrl+C to stop the server.
echo.
python -m streamlit run app.py
pause
