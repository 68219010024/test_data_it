"""หน้าเข้าสู่ระบบ (ตามชุดออกแบบหน้าจอ หน้า 1)

กติกาการแข่งขันให้เตรียม "บัญชีผู้ใช้ทดสอบ" ให้กรรมการ เว็บนี้แสดงข้อมูลสาธารณะแบบอ่านอย่างเดียว
จึงมีปุ่ม "เข้าชมโดยไม่ต้องลงชื่อ" ด้วย เพื่อไม่ให้ใครเข้าเว็บไม่ได้เพราะลืมรหัส
บัญชีทดสอบตั้งค่าได้ใน .streamlit/secrets.toml ([auth] user/password) ถ้าไม่ตั้ง ใช้ค่าทดสอบด้านล่าง
"""
from __future__ import annotations

import hmac

import streamlit as st

from . import data as D
from .theme import inject_css, wave_svg

DEMO_USER = "demo"          # บัญชีทดสอบสำหรับกรรมการ (ไม่ใช่บัญชีจริงของใคร)
DEMO_PASS = "flood2568"


def _creds() -> tuple[str, str]:
    try:
        a = st.secrets["auth"]
        return str(a["user"]), str(a["password"])
    except Exception:
        return DEMO_USER, DEMO_PASS


def is_in() -> bool:
    if st.session_state.get("auth"):
        return True
    if st.query_params.get("login") == "1":      # รีเฟรชหน้าแล้วไม่ต้องลงชื่อซ้ำ
        st.session_state["auth"] = True
        return True
    return False


def _enter(who: str) -> None:
    st.session_state["auth"] = True
    st.session_state["who"] = who
    st.query_params["login"] = "1"


def login_page() -> None:
    if "mode" not in st.session_state:
        st.session_state["mode"] = "dark" if st.query_params.get("mode") == "dark" else "light"
    inject_css()
    n = D.headline_numbers()
    v = D.version_info()
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown(
            '<div class="fd-login-hero">'
            '<div style="position:relative;z-index:1;font-size:15px;color:#BBD9F2">'
            'แข่งขันทักษะการวิเคราะห์ข้อมูล รายการที่ 59 · ระดับ ปวช.</div>'
            '<div class="big">แดชบอร์ดน้ำท่วมประเทศไทย<br>7 ปี (2562-2568)</div>'
            '<div class="s">จังหวัดไหนท่วมซ้ำซาก หนักแค่ไหน และควรจัดงบป้องกันอย่างไร '
            '· ข้อมูลจริงจากกรมป้องกันและบรรเทาสาธารณภัย (GD027)</div>'
            '<div class="fd-login-kpi">'
            f'<div class="k"><div class="l">ผู้ได้รับผลกระทบรวม</div><div class="v">{n["people"] / 1e6:,.1f} ล้าน</div>'
            '<div class="l">คน-ครั้ง</div></div>'
            f'<div class="k" style="animation-delay:.1s"><div class="l">ผู้เสียชีวิตรวม</div><div class="v">{n["deaths"]:,.0f}</div>'
            '<div class="l">คน</div></div>'
            f'<div class="k" style="animation-delay:.2s"><div class="l">กลุ่มซ้ำซากและรุนแรง</div>'
            f'<div class="v">{n.get("g19_n", 0)}</div><div class="l">จังหวัด</div></div>'
            '</div>' + wave_svg() + '</div>', unsafe_allow_html=True)
    with right:
        st.write("")
        st.markdown("### เข้าสู่ระบบ")
        st.caption("ใช้บัญชีทดสอบด้านล่าง หรือเข้าชมได้เลยโดยไม่ต้องลงชื่อ")
        with st.form("login", border=True):
            u = st.text_input("ชื่อผู้ใช้", placeholder="demo")
            p = st.text_input("รหัสผ่าน", type="password", placeholder="••••••••")
            ok = st.form_submit_button("เข้าสู่ระบบ", type="primary", use_container_width=True)
        if ok:
            cu, cp = _creds()
            if hmac.compare_digest(u.strip(), cu) and hmac.compare_digest(p, cp):
                _enter(u.strip())
                st.rerun()
            else:
                st.error("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง ลองดูบัญชีทดสอบในกรอบด้านล่าง หรือกด 'เข้าชมโดยไม่ต้องลงชื่อ'")
        if st.button("เข้าชมโดยไม่ต้องลงชื่อ", use_container_width=True):
            _enter("ผู้เยี่ยมชม")
            st.rerun()
        st.markdown(
            '<div class="fd-demo">🔑 <b>บัญชีทดสอบสำหรับกรรมการ</b><br>'
            f'ชื่อผู้ใช้ <code>{DEMO_USER}</code> · รหัสผ่าน <code>{DEMO_PASS}</code><br>'
            '<span style="color:var(--muted)">เว็บแสดงข้อมูลสาธารณะแบบอ่านอย่างเดียว ไม่มีการแก้ไขข้อมูล</span></div>',
            unsafe_allow_html=True)
        st.caption(f"ข้อมูลถึงปี {v['last_year']} · ประมวลผลเมื่อ {v['processed']} · เวอร์ชัน {v['version']}")
