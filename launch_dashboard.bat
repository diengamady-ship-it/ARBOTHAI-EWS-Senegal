@echo off
title ARBOTHAI-EWS Dashboard Launcher
color 0A

echo ============================================
echo   ARBOTHAI-EWS - Dashboard Launcher
echo   Senegal Epidemiological Surveillance
echo ============================================
echo.

cd /d "%~dp0"

echo [1/2] Lancement de Streamlit...
start "Streamlit Server" cmd /k "python -m streamlit run app.py --server.headless true"

echo [2/2] Attente du demarrage de Streamlit (5s)...
timeout /t 5 /nobreak >nul

echo [2/2] Lancement du tunnel Cloudflare...
echo.
echo ============================================
echo   Le lien public va s'afficher ci-dessous.
echo   Envoyez-le a votre professeur !
echo   (Gardez cette fenetre ouverte)
echo ============================================
echo.

cloudflared.exe tunnel --url http://localhost:8501
