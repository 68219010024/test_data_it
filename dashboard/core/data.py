"""อ่านตารางที่โน้ตบุ๊กสร้างไว้ ไม่คำนวณใหม่จากไฟล์ดิบ เว็บจึงเปิดเร็วและตัวเลขตรงกับโน้ตบุ๊ก"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent.parent
FINAL = ROOT / "final"
EDA = ROOT / "eda_output"
CLEAN = ROOT / "clean_output"

YEARS = [2562, 2563, 2564, 2565, 2566, 2567, 2568]
PERIOD = "พ.ศ. 2562-2568"

METRIC_TH = {
    "people": "ผู้ได้รับผลกระทบ (คน)",
    "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)",
    "deaths": "ผู้เสียชีวิต (คน)",
    "agri_rai": "พื้นที่การเกษตรเสียหาย (ไร่)",
}
METRICS = list(METRIC_TH)


@st.cache_data(show_spinner=False)
def _csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig")


def note_source(path: Path) -> None:
    """จดว่าหน้านี้อ่านไฟล์ไหน ใช้แสดงปุ่ม "ดูที่มา" ท้ายหน้า (app.py ล้างรายการก่อนเปิดแต่ละหน้า)"""
    try:
        st.session_state.setdefault("_srcs", {})[str(path)] = path
    except Exception:  # noqa: BLE001  จดไม่ได้ก็ไม่ให้หน้าพัง
        pass


def table(name: str, folder: str = "eda") -> pd.DataFrame:
    """อ่านตารางตามชื่อไฟล์ (ไม่ต้องใส่ .csv) คืนตารางว่างถ้าไฟล์หาย"""
    base = {"eda": EDA, "final": FINAL, "clean": CLEAN}[folder]
    p = base / f"{name}.csv"
    if not p.exists():
        return pd.DataFrame()
    note_source(p)
    return _csv(str(p))


@st.cache_data(show_spinner=False)
def _master_cached() -> pd.DataFrame:
    return pd.read_csv(FINAL / "master_province_year.csv", encoding="utf-8-sig")


def master() -> pd.DataFrame:
    note_source(FINAL / "master_province_year.csv")
    return _master_cached()


@st.cache_data(show_spinner=False)
def headline() -> str:
    p = EDA / "headline.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


@st.cache_data(show_spinner=False)
def exec_summary() -> list:
    p = EDA / "executive_summary.txt"
    return p.read_text(encoding="utf-8").strip().split("\n") if p.exists() else []


APP_VERSION = "3.0 (1 ธ.ค. 2569)"


@st.cache_data(show_spinner=False)
def version_info() -> dict:
    """ข้อมูลเวอร์ชันสำหรับป้ายใต้เมนู: ปีล่าสุด วันที่ประมวลผลตารางมาตรฐาน จำนวนแถว"""
    import datetime as _dt
    m = master()
    ts = _dt.datetime.fromtimestamp((FINAL / "master_province_year.csv").stat().st_mtime)
    th = f"{ts.day}/{ts.month}/{ts.year + 543} {ts:%H:%M} น."
    return {"last_year": int(m["year"].max()), "processed": th, "rows": len(m),
            "provinces": int(m["province"].nunique()), "version": APP_VERSION,
            "source": "GD027 กรม ปภ."}


@st.cache_data(show_spinner=False)
def province_list() -> list:
    return sorted(master()["province"].unique())


# ---------------------------------------------------------------- ตัวเลขหลักของทั้งเว็บ
@st.cache_data(show_spinner=False)
def headline_numbers() -> dict:
    """ตัวเลขบนหน้าแรก คำนวณจากตารางมาตรฐานตอนเปิดเว็บ ไม่พิมพ์ค้าง"""
    m = master()
    grp = table("eda4_group_summary")
    money = table("eda4_money_estimate")
    out = {
        "rows": len(m),
        "people": float(m["people"].sum()),
        "deaths": float(m["deaths"].sum()),
        "agri": float(m["agri_rai"].sum()),
        "provinces": int(m["province"].nunique()),
    }
    years_per_prov = m.groupby("province")["year"].nunique()
    out["def_a"] = int((years_per_prov == 7).sum())
    pos = m[m["people"].fillna(0) > 0].groupby("province")["year"].nunique()
    out["def_b"] = int((pos == 7).sum())

    if not grp.empty:
        row = grp[grp["กลุ่ม"] == "ซ้ำซากและรุนแรง"]
        if len(row):
            out["g19_n"] = int(row["จำนวนจังหวัด"].iloc[0])
            out["g19_share"] = float(row["สัดส่วนผลกระทบ (%)"].iloc[0])
    if not money.empty:
        main = money[(money["อัตรา"] == "อัตราเดิม (หลัก)") & money["ปี พ.ศ."].between(2562, 2566)]
        new = money[(money["อัตรา"] == "อัตราใหม่ (เทียบ)") & money["ปี พ.ศ."].between(2562, 2566)]
        out["money_main"] = float(main["มูลค่าโดยประมาณ (บาท)"].mean())
        out["money_new"] = float(new["มูลค่าโดยประมาณ (บาท)"].mean())
    rb = table("eda4_weight_robustness")
    if not rb.empty:
        always = rb[rb["ติด 10 อันดับแรก (ชุด)"] == rb["จากทั้งหมด (ชุด)"]]["จังหวัด"].tolist()
        out["always_top"] = always
    return out


@st.cache_data(show_spinner=False)
def blank_province_year() -> pd.DataFrame:
    """จังหวัด-ปีที่ไม่มีตัวเลขผู้ได้รับผลกระทบเลย (ใช้ทำแถบคุณภาพข้อมูล)"""
    m = master()
    g = m.copy()
    g["มีตัวเลข"] = g["people"].notna()
    return g[["year", "province", "มีตัวเลข", "people"]]


def filtered(years: tuple, provinces: list) -> pd.DataFrame:
    """ตารางมาตรฐานหลังกรองปีและจังหวัด (ใช้เฉพาะหน้าที่คำนวณสด)"""
    m = master()
    out = m[m["year"].between(years[0], years[1])]
    if provinces:
        out = out[out["province"].isin(provinces)]
    return out
