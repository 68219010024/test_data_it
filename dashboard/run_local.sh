#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "==============================================="
echo " แดชบอร์ดน้ำท่วมประเทศไทย 2562-2568"
echo "==============================================="
echo
echo "[1/3] ตรวจไลบรารี"
python -m pip install -q -r requirements.txt
echo
echo "[2/3] ตรวจความพร้อม"
python tools/preflight.py
echo
echo "[3/3] เปิดเว็บที่ http://localhost:8501"
python -m streamlit run app.py
