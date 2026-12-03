"""แดชบอร์ด "รายงานวิเคราะห์สถานการณ์และพื้นที่เสี่ยงภัยน้ำท่วมของประเทศไทย"

ข้อมูล: GD027_Flood_Stat2562-2568 กรมป้องกันและบรรเทาสาธารณภัย
รัน: streamlit run app.py   (จากโฟลเดอร์ dashboard)
"""
import sys
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

st.set_page_config(
    page_title="แดชบอร์ดน้ำท่วมประเทศไทย 2562-2568",
    layout="wide",
    initial_sidebar_state="collapsed",
)

V = HERE / "views"
SPEC = [
    # (ชื่อหน้า, ไฟล์, หน้าเริ่มต้นไหม)  ชื่อหน้าต้องตรงกับ GROUPS ใน core/ui.py
    ("หน้าแรก", "01_home.py", True),
    ("แนวโน้ม 7 ปี", "02_trend.py", False),
    ("ระดับความเสียหาย", "03_bands.py", False),
    ("ท่วมกว้างหรือหนัก", "04_width.py", False),
    ("จังหวัดที่โดนหนักสุด", "05_top10.py", False),
    ("จังหวัดซ้ำซาก", "06_chronic.py", False),
    ("คุณภาพข้อมูล", "07_quality.py", False),
    ("ตรวจความถูกต้อง", "08_accuracy.py", False),
    ("คิดเป็นเงิน", "09_money.py", False),
    ("ข้อเสนอจัดสรรงบ", "10_budget.py", False),
    ("ตารางข้อมูล", "11_data.py", False),
    ("ความสัมพันธ์", "12_correlation.py", False),
    ("เทียบจังหวัด", "13_compare.py", False),
    ("ค่าผิดปกติ", "14_outliers.py", False),
    ("ปัญหาและแนวทาง", "15_problems.py", False),
    ("แผนที่", "16_map.py", False),
    ("วิเคราะห์ตามกลุ่มและภาค", "17_groups.py", False),
    ("เจาะลึกรายจังหวัด", "18_drill.py", False),
    ("ช่วงเวลา", "19_season.py", False),
    ("สรุปผล", "20_summary.py", False),
    ("น่าลงทุนไหม", "21_breakeven.py", False),
    ("ส่งออก", "22_export.py", False),
    ("ข้อมูลที่ไม่มี", "23_missing.py", False),
    ("คู่มือย่อ", "24_guide.py", False),
    ("แผนผังความเสียหาย", "25_tree.py", False),
    ("ก่อน-หลังทำความสะอาด", "26_before_after.py", False),
    ("เจาะลึกรายอำเภอ", "27_district.py", False),
]

pages = {
    name: st.Page(str(V / fname), title=name, url_path=fname[3:-3], default=is_default)
    for name, fname, is_default in SPEC
    if (V / fname).exists()          # สร้างหน้าทีละหน้าได้ หน้าที่ยังไม่มีไฟล์จะถูกข้าม
}
st.session_state["_pages"] = pages

from core import auth  # noqa: E402

if not auth.is_in():
    auth.login_page()
    st.stop()

# จับเวลาการสร้างหน้า แสดงท้ายหน้าเป็นหลักฐานด้านความเร็ว (เกณฑ์ข้อ 3.5.6)
import time  # noqa: E402

_t0 = time.perf_counter()
# สถานะกำลังโหลด + ถ้าหน้าใดผิดพลาด แสดงข้อความภาษาไทยและทางแก้ แทนข้อความ error ภาษาอังกฤษ (เกณฑ์ข้อ 3.5.4.2)
# (สัญญาณ rerun/stop ของ Streamlit สืบทอดจาก BaseException จึงไม่ถูกจับที่นี่)
st.session_state["_srcs"] = {}   # รายการไฟล์ที่หน้านี้อ่าน ใช้แสดง "ดูที่มา" ท้ายหน้า
_nav = st.navigation(list(pages.values()), position="hidden")
try:
    with st.spinner("กำลังโหลดหน้า... (ครั้งแรกอาจใช้เวลา 1-2 วินาที)"):
        _nav.run()
except Exception as _err:  # noqa: BLE001
    if st.session_state.get("_raise"):      # ตอนรันชุดทดสอบ ให้ error ขึ้นจริง จะได้เห็นว่าหน้าไหนพัง
        raise
    import traceback

    st.error("ขออภัย หน้านี้แสดงผลไม่สำเร็จ ข้อมูลของคุณไม่ได้เสียหาย ลองทางเลือกด้านล่างได้เลย")
    _c1, _c2, _c3 = st.columns(3)
    if _c1.button("ล้างตัวกรองแล้วลองใหม่", width="stretch", key="err_clear"):
        st.session_state["flt"] = {"years": (2562, 2568), "provinces": []}
        st.session_state["flt_ver"] = st.session_state.get("flt_ver", 0) + 1
        st.rerun()
    if _c2.button("ลองใหม่อีกครั้ง", width="stretch", key="err_retry"):
        st.rerun()
    if "หน้าแรก" in pages:
        _c3.page_link(pages["หน้าแรก"], label="กลับหน้าแรก", icon=":material/home:")
    with st.expander("รายละเอียดสำหรับผู้พัฒนา"):
        st.code(f"{type(_err).__name__}: {_err}\n\n" + traceback.format_exc()[-1500:])
from core import tips as _tips  # noqa: E402

_tips.render(st.session_state.get("page_name", ""))   # กล่อง "อ่านแล้วได้อะไร / เงินควรไปทางไหน" ท้ายทุกหน้า
_ms = (time.perf_counter() - _t0) * 1000
_log = st.session_state.setdefault("_timing", [])
_log.append(_ms)
del _log[:-50]
_med = sorted(_log)[len(_log) // 2]
st.markdown(
    f'<div class="fd-foot"><span>⏱ หน้านี้คำนวณเสร็จใน <b>{_ms / 1000:.2f} วินาที</b> '
    f'(ค่ากลางของ {len(_log)} ครั้งล่าสุดในเซสชันนี้ {_med / 1000:.2f} วินาที)</span>'
    '<span>วิธีที่ทำให้เร็ว: โน้ตบุ๊กคำนวณล่วงหน้าเป็น CSV · เว็บอ่านไฟล์ครั้งเดียวแล้วเก็บแคช (st.cache_data)</span>'
    '<span>ที่มา: GD027_Flood_Stat2562-2568 กรมป้องกันและบรรเทาสาธารณภัย</span></div>',
    unsafe_allow_html=True)
