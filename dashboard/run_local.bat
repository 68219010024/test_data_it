@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===============================================
echo  แดชบอร์ดน้ำท่วมประเทศไทย 2562-2568
echo ===============================================
echo.
echo [1/3] ตรวจไลบรารี
python -m pip install -q -r requirements.txt
echo.
echo [2/3] ตรวจความพร้อม
python tools\preflight.py
if errorlevel 1 (
  echo.
  echo ตรวจไม่ผ่าน แก้ตามข้อความด้านบนก่อน แล้วรันใหม่
  pause
  exit /b 1
)
echo.
echo [3/3] เปิดเว็บที่ http://localhost:8501
python -m streamlit run app.py
pause
