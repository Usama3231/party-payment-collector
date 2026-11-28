@echo off
cd /d "%~dp0"
where cloudflared >nul 2>nul
if errorlevel 1 (
  echo cloudflared is not installed.
  echo Install it with: winget install --id Cloudflare.cloudflared
  pause
  exit /b 1
)
start "" cmd /c "python -m streamlit run streamlit_app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501"
timeout /t 8 /nobreak >nul
echo Keep this window open. Share the https://...trycloudflare.com link printed below.
echo Do NOT share the localhost link. The link changes every time you restart this file.
cloudflared tunnel --url http://127.0.0.1:8501
