"""ธีมน้ำท่วม: สี โหมดสว่าง/มืด ฟอนต์ไทย แอนิเมชัน และธีมกราฟ Plotly"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------- จานสี
LIGHT = {
    "name": "light",
    "page": "#EEF5FB",        # พื้นหน้า ฟ้าจางมาก
    "surface": "#FFFFFF",      # การ์ด
    "surface2": "#F5F9FD",     # การ์ดรอง
    "text": "#10243D",
    "muted": "#4F6478",
    "border": "rgba(16,36,61,0.14)",
    "deep": "#0C447C",         # น้ำลึก (แถบหัว)
    "deep2": "#185FA5",
    "water": "#1B74B0",        # น้ำหลาก (สีหลัก)
    "on_water": "#FFFFFF",     # สีตัวอักษรบนพื้น water
    "water_soft": "#D6E9F7",
    "teal": "#0F6E56",         # ข้อเสนอ
    "amber": "#8F5808",        # ข้อควรระวัง (เข้มขึ้นให้ผ่าน 4.5:1 บนพื้นขาวและฟ้าจาง)
    "danger": "#B3362F",       # ผู้เสียชีวิต
    "violet": "#534AB7",
    "grid": "rgba(16,36,61,0.10)",
    "shadow": "0 10px 28px rgba(12,68,124,0.10)",
    "wave_top": "#185FA5",
    "zebra": "rgba(16,36,61,0.035)",
}

DARK = {
    "name": "dark",
    "page": "#071628",
    "surface": "#0E2439",
    "surface2": "#132D46",
    "text": "#E9F2FA",
    "muted": "#9FBAD2",
    "border": "rgba(233,242,250,0.16)",
    "deep": "#061A2E",
    "deep2": "#0B2B4A",
    "water": "#4FA6DC",
    "on_water": "#06192B",
    "water_soft": "#17364F",
    "teal": "#43C3A2",
    "amber": "#E8AC55",
    "danger": "#F08A83",
    "violet": "#A79CF0",
    "grid": "rgba(233,242,250,0.12)",
    "shadow": "0 10px 28px rgba(0,0,0,0.38)",
    "wave_top": "#0B2B4A",
    "zebra": "rgba(233,242,250,0.05)",
}

# ป้ายข้อมูล 5 แบบ ใช้ทุกการ์ดทั้งเว็บ
LABELS = {
    "ค่าจริง": ("water", "ตัวเลขที่อยู่ในไฟล์ของกรม ปภ. โดยตรง"),
    "คำนวณ": ("teal", "ทีมคำนวณจากข้อมูลในไฟล์"),
    "ค่าประมาณ": ("amber", "ประมาณจากอัตราภายนอกชุดข้อมูล ไม่ใช่ยอดจริง"),
    "ข้อเสนอของทีม": ("violet", "ความเห็นของทีม ไม่ใช่ข้อมูล"),
    "เกณฑ์ที่ทีมตั้งเอง": ("violet", "เส้นแบ่งที่ทีมกำหนด ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ"),
}

# สัญลักษณ์การ์ดไฮไลต์ ความหมายเดียวทั้งเว็บ
MARKS = {
    "เด่น": ("▲", "water", "จุดเด่น"),
    "ระวัง": ("◆", "amber", "ข้อควรระวัง"),
    "ทำ": ("■", "teal", "ข้อเสนอที่ควรทำ"),
    "จำกัด": ("▼", "muted", "ข้อจำกัดของข้อมูล"),
}


def current() -> dict:
    """จานสีของโหมดที่เลือกอยู่"""
    return DARK if st.session_state.get("mode", "light") == "dark" else LIGHT


def toggle_mode() -> None:
    st.session_state["mode"] = "dark" if st.session_state.get("mode", "light") == "light" else "light"


# ---------------------------------------------------------------- CSS
_CSS_DIR = Path(__file__).resolve().parent


@st.cache_data(show_spinner=False)
def _read_css_cached(name: str, mtime: float) -> str:
    return (_CSS_DIR / name).read_text(encoding="utf-8")


def _read_css(name: str) -> str:
    """อ่านไฟล์ CSS โดยแคชตามเวลาแก้ไฟล์ แก้ CSS แล้วรีเฟรชหน้าก็เห็นผลทันที"""
    return _read_css_cached(name, (_CSS_DIR / name).stat().st_mtime)


def inject_css() -> None:
    """ฉีดตัวแปรสีของโหมดที่เลือก + สไตล์หลัก (style.css) + สไตล์โหมดมืด (style_dark.css)"""
    c = current()
    root = (
        ":root {"
        f" --page: {c['page']}; --surface: {c['surface']}; --surface2: {c['surface2']};"
        f" --text: {c['text']}; --muted: {c['muted']}; --border: {c['border']};"
        f" --deep: {c['deep']}; --deep2: {c['deep2']}; --water: {c['water']};"
        f" --water-soft: {c['water_soft']}; --teal: {c['teal']}; --amber: {c['amber']};"
        f" --danger: {c['danger']}; --violet: {c['violet']}; --shadow: {c['shadow']};"
        f" --zebra: {c['zebra']}; --on-water: {c['on_water']};"
        " }"
    )
    css = _read_css("style.css")
    if c["name"] == "dark":
        css += " " + _read_css("style_dark.css")
    st.markdown(
        "<style>@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;500;600;700&display=swap');"
        + root + css + "</style>",
        unsafe_allow_html=True,
    )


def wave_svg() -> str:
    """คลื่น 2 ชั้นสำหรับท้ายแถบหัว (ชั้นหน้าใช้สีพื้นหน้าเพจ เพื่อให้ต่อเนื่องกับเนื้อหา)"""
    c = current()
    # ฝนและฟองน้ำ (ตำแหน่งคงที่ ไม่สุ่ม เพื่อให้หน้าเหมือนเดิมทุกครั้งที่เปิด)
    rain = "".join(
        f'<i style="left:{(i * 37) % 100}%;animation-duration:{1.1 + (i % 5) * .23:.2f}s;'
        f'animation-delay:{(i * .29) % 2:.2f}s"></i>' for i in range(26))
    bubs = "".join(
        f'<span class="fd-bub" style="left:{x}%;width:{s}px;height:{s}px;animation-duration:{d}s;animation-delay:{dl}s"></span>'
        for x, s, d, dl in [(8, 10, 6, 0), (22, 16, 8, 1.5), (47, 8, 5.5, 2.4), (63, 14, 7, .8), (81, 11, 6.5, 3.1), (92, 18, 9, 1.9)])
    path = ("M0 34 Q 90 8 180 34 T 360 34 T 540 34 T 720 34 T 900 34 "
            "T 1080 34 T 1260 34 T 1440 34 T 1620 34 T 1800 34 V 60 H 0 Z")
    return (
        f'<div class="fd-rain" aria-hidden="true">{rain}{bubs}</div>'
        f'<svg class="fd-wave back" viewBox="0 0 1800 60" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="{path}" fill="{c["wave_top"]}"/></svg>'
        f'<svg class="fd-wave front" viewBox="0 0 1800 60" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="{path}" fill="{c["page"]}"/></svg>'
    )


# ---------------------------------------------------------------- ธีมกราฟ
def plotly_layout(height: int = 360, **kw) -> dict:
    """ค่าหน้าตากราฟที่ใช้เหมือนกันทั้งเว็บ"""
    c = current()
    base = dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans Thai, Noto Sans Thai, sans-serif", size=14.5, color=c["text"]),
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                   tickfont=dict(color=c["text"]), title_font=dict(color=c["text"])),
        yaxis=dict(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                   tickfont=dict(color=c["text"]), title_font=dict(color=c["text"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=14, color=c["text"]), title_font=dict(color=c["text"])),
        hoverlabel=dict(font_family="IBM Plex Sans Thai, sans-serif", font_size=14.5),
        colorway=[c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"]],
    )
    base.update(kw)
    return base
