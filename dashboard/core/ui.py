"""ส่วนประกอบหน้าตาที่ใช้ซ้ำทุกหน้า: แถบแบรนด์ เมนู ตัวกรอง การ์ด ตาราง ป้าย และบล็อกคำอธิบาย"""
from __future__ import annotations

import html as _html

import numpy as np
import pandas as pd
import streamlit as st

from . import data as D
from .theme import LABELS, MARKS, current, inject_css, wave_svg

# ---------------------------------------------------------------- โครงเมนู (จัดตามชุดออกแบบที่ส่งมา)
# กลุ่มเมนู -> [ชื่อหน้า]  ชื่อหน้าเป็นคีย์เดียวกับใน app.py
GROUPS = [
    ("ภาพรวม", ["หน้าแรก"]),
    ("สถิติและอันดับ", ["ระดับความเสียหาย", "จังหวัดที่โดนหนักสุด", "วิเคราะห์ตามกลุ่มและภาค",
                        "เจาะลึกรายจังหวัด", "เจาะลึกรายอำเภอ", "ช่วงเวลา", "แนวโน้ม 7 ปี", "เทียบจังหวัด"]),
    ("พื้นที่และตัวชี้วัด", ["จังหวัดซ้ำซาก", "ท่วมกว้างหรือหนัก", "ความสัมพันธ์", "แผนที่", "แผนผังความเสียหาย",
                            "คิดเป็นเงิน"]),
    ("คุณภาพข้อมูล", ["ก่อน-หลังทำความสะอาด", "คุณภาพข้อมูล", "ค่าผิดปกติ", "ตรวจความถูกต้อง"]),
    ("ตัดสินใจ", ["สรุปผล", "ปัญหาและแนวทาง", "น่าลงทุนไหม", "ข้อเสนอจัดสรรงบ"]),
    ("ข้อมูลและไฟล์", ["ตารางข้อมูล", "ส่งออก", "ข้อมูลที่ไม่มี", "คู่มือย่อ"]),
]
GROUP_META = {
    "ภาพรวม": (":material/home:", "เริ่มที่นี่"),
    "สถิติและอันดับ": (":material/bar_chart:", "ใครโดนหนัก มากแค่ไหน เทียบกันอย่างไร"),
    "พื้นที่และตัวชี้วัด": (":material/map:", "ซ้ำซาก กว้างหรือหนัก แผนที่ เงิน"),
    "คุณภาพข้อมูล": (":material/verified:", "ข้อมูลเชื่อถือได้แค่ไหน"),
    "ตัดสินใจ": (":material/lightbulb:", "ควรทำอะไร คุ้มไหม"),
    "ข้อมูลและไฟล์": (":material/database:", "ตาราง ส่งออก ข้อจำกัด คู่มือ"),
}

# หน้าที่คำนวณสดตามตัวกรองปี/จังหวัด (หน้าอื่นใช้ข้อมูลครบ 7 ปีเสมอ และขึ้นแถบบอกไว้)
FILTERED_PAGES = {"แนวโน้ม 7 ปี", "ระดับความเสียหาย", "ท่วมกว้างหรือหนัก", "จังหวัดที่โดนหนักสุด",
                  "คิดเป็นเงิน", "ความสัมพันธ์", "วิเคราะห์ตามกลุ่มและภาค"}

# คำศัพท์ -> คำอธิบายอย่างง่าย (ใช้กับโหมดอธิบายง่าย)
GLOSSARY = {
    "คน-ครั้ง": "คนเดิมที่ถูกท่วมหลายปี ถูกนับซ้ำตามจำนวนปี",
    "ค่ากลาง": "ค่าของจังหวัดที่อยู่ตรงกลางเมื่อเรียงจากน้อยไปมาก",
    "ค่าเฉลี่ย": "ผลรวมหารจำนวนจังหวัด ถูกดึงขึ้นง่ายด้วยจังหวัดที่เสียหายหนัก",
    "IQR": "ช่วงที่ครึ่งกลางของจังหวัดอยู่",
    "เกณฑ์ IQR": "เส้นที่ใช้ดูว่าจังหวัดไหนสูงผิดจากจังหวัดอื่นมาก",
    "CV": "ความผันผวนเทียบกับค่าเฉลี่ย ยิ่งสูงยิ่งแกว่งมาก",
    "พาเรโต": "กี่จังหวัดแรกที่รวมกันได้ถึง 80%",
    "สหสัมพันธ์ (r)": "ไปด้วยกันแค่ไหน (0 = ไม่เกี่ยวกัน, 1 = ไปด้วยกันเกือบเท่ากัน)",
    "กระทบยอด": "ตรวจว่ายอดที่เรานับ ตรงกับยอดรวมที่กรมเขียนไว้ในไฟล์",
    "ติดธง": "ทำเครื่องหมายไว้ ไม่ลบทิ้ง",
    "จังหวัด-ปี": "หนึ่งจังหวัดในหนึ่งปี นับเป็น 1 หน่วย",
    "ค่าว่าง": "ไม่ได้กรอกตัวเลข ไม่เท่ากับ 0",
    "ค่าประมาณขั้นสูง": "คิดตามอัตราเต็มโดยไม่มีเพดาน ตัวเลขจริงจะต่ำกว่านี้",
    "นิยาม ก": "มีแถวบันทึกของจังหวัดนั้นครบทั้ง 7 ปี",
    "นิยาม ข": "ผู้ได้รับผลกระทบมากกว่า 0 ครบทั้ง 7 ปี",
}


def easy() -> bool:
    """โหมดอธิบายง่ายเปิดอยู่ไหม"""
    return bool(st.session_state.get("easy", True))


def term(name: str) -> str:
    """ศัพท์เทคนิค: โหมดง่ายแสดงคำอธิบายธรรมดา โหมดปกติแสดงศัพท์พร้อมคำอธิบายในวงเล็บ"""
    simple = GLOSSARY.get(name, "")
    if not simple:
        return name
    return simple if easy() else f"{name} ({simple})"


def _group_of(page_name: str) -> str:
    for g, pages in GROUPS:
        if page_name in pages:
            return g
    return GROUPS[0][0]


# ---------------------------------------------------------------- เริ่มหน้า
def setup(page_name: str) -> None:
    """เรียกเป็นบรรทัดแรกของทุกหน้า"""
    if "mode" not in st.session_state:
        st.session_state["mode"] = "dark" if st.query_params.get("mode") == "dark" else "light"
    st.session_state.setdefault("easy", True)
    st.session_state.setdefault("flt", {"years": (min(D.YEARS), max(D.YEARS)), "provinces": []})
    st.session_state.setdefault("flt_ver", 0)
    st.session_state.setdefault("_pages", {})   # ว่างได้ เวลาทดสอบหน้าทีละหน้า
    st.session_state["page_name"] = page_name
    try:
        st.query_params["mode"] = st.session_state["mode"]   # ให้ลิงก์/รีเฟรชจำโหมดสีไว้
        if st.session_state.get("auth"):
            st.query_params["login"] = "1"                    # รีเฟรชแล้วไม่ต้องลงชื่อซ้ำ
    except Exception:
        pass
    inject_css()


# ---------------------------------------------------------------- แถบหัวเรื่องใหญ่ (ประโยคสรุป + คลื่น)
def hero(kicker: str, lead: str, sub: str = "") -> None:
    st.markdown(
        f'<div class="fd-hero"><div class="kicker">{kicker}</div>'
        f'<div class="lead">{lead}</div>'
        + (f'<div class="sub">{sub}</div>' if sub else "")
        + wave_svg() + "</div>",
        unsafe_allow_html=True,
    )


_BRAND_ICON = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
               'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
               '<path d="M12 3C12 3 5 11 5 15a7 7 0 0 0 14 0C19 11 12 3 12 3Z"/></svg>')

_MODE_LABEL = {"light": "สว่าง", "dark": "มืด"}
_LABEL_MODE = {v: k for k, v in _MODE_LABEL.items()}


def _on_mode() -> None:
    v = st.session_state.get("mode_seg")
    if v in _LABEL_MODE:
        st.session_state["mode"] = _LABEL_MODE[v]


def topbar(pages: dict, page_name: str) -> None:
    """แถบแบรนด์ + เครื่องมือ (โหมดอธิบายง่าย, โหมดสี) + เมนู 6 กลุ่ม + หน้าย่อย + ทางเดิน"""
    cur_group = _group_of(page_name)
    gnames = [g for g, _ in GROUPS]
    gi = gnames.index(cur_group)
    # เฉพาะหน้าที่มีไฟล์จริง ลำดับคอลัมน์จึงตรงกับตัวชี้ไฮไลต์ (nth-child)
    subs = [s for s in dict(GROUPS)[cur_group] if pages.get(s) is not None or s == page_name]
    si = subs.index(page_name) if page_name in subs else 0
    c = current()

    # ไฮไลต์กลุ่มและหน้าย่อยที่เปิดอยู่ (page_link ไม่มีสถานะ active จึงชี้ด้วย nth-child)
    st.markdown(
        "<style>"
        f".st-key-fdnav [data-testid='stColumn']:nth-child({gi + 1}) div[data-testid='stPageLink'] a "
        f"{{background:{c['water']} !important;border-color:{c['water']} !important;"
        f"box-shadow:0 0 0 3px {c['water_soft']};}}"
        f".st-key-fdnav [data-testid='stColumn']:nth-child({gi + 1}) div[data-testid='stPageLink'] a *"
        f"{{color:{c['on_water']} !important;}}"
        f".st-key-fdsub [data-testid='stColumn']:nth-child({si + 1}) div[data-testid='stPageLink'] a "
        f"{{background:{c['water_soft']} !important;border-color:{c['water']} !important;}}"
        f".st-key-fdsub [data-testid='stColumn']:nth-child({si + 1}) div[data-testid='stPageLink'] a *"
        f"{{color:{c['deep'] if c['name'] == 'light' else c['water']} !important;font-weight:700 !important;}}"
        "</style>", unsafe_allow_html=True)

    with st.container(key="fdtools"):
        c1, c2, c3 = st.columns([6, 2.4, 2.2], gap="small", vertical_alignment="center")
        c1.markdown(
            f'<div class="fd-brand"><span class="mark">{_BRAND_ICON}</span>'
            f'<span><div class="ttl">แดชบอร์ดน้ำท่วมประเทศไทย<span class="fd-chip">ข้อมูลจริง กรม ปภ.</span></div>'
            f'<div class="sub">GD027 Flood Stat · {D.PERIOD} · ทุกตัวเลขคำนวณจากข้อมูลตอนเปิดหน้า</div></span></div>',
            unsafe_allow_html=True)
        with c2:
            st.toggle("โหมดอธิบายง่าย", key="easy",
                      help="เปิด = ใช้คำธรรมดาแทนศัพท์สถิติ  ปิด = แสดงศัพท์และสูตรครบ")
        with c3:
            if st.session_state.get("mode_seg") not in _LABEL_MODE:
                st.session_state["mode_seg"] = _MODE_LABEL[st.session_state.get("mode", "light")]
            st.segmented_control("โหมดสี", list(_LABEL_MODE), key="mode_seg", on_change=_on_mode,
                                 label_visibility="collapsed")

    with st.container(key="fdnav"):
        cols = st.columns(6, gap="small")
        for col, (gname, gpages) in zip(cols, GROUPS):
            icon, hint = GROUP_META[gname]
            with col:
                # ลิงก์กลุ่มชี้ไปหน้าแรกของกลุ่มที่มีไฟล์จริง (กลุ่มไม่หายถ้าหน้าแรกยังไม่ได้สร้าง)
                target = next((pages[p] for p in gpages if pages.get(p) is not None), None)
                if target is not None:
                    st.page_link(target, label=gname, icon=icon, help=hint, width="stretch")

    if len(subs) > 1:
        with st.container(key="fdsub"):
            scols = st.columns(len(subs), gap="small")
            for col, s in zip(scols, subs):
                with col:
                    if pages.get(s) is not None:
                        st.page_link(pages[s], label=s, width="stretch")

    st.markdown(
        f'<div class="fd-crumb">คุณอยู่ที่: <b>{cur_group}</b> › <span class="cur">{page_name}</span>'
        f' · ข้อมูล {D.PERIOD}</div>' + version_badge(), unsafe_allow_html=True)
    try:
        from . import tips
        tips.intro(page_name)       # กล่อง "หน้านี้สื่ออะไร" ใต้เมนู ทุกหน้า
    except Exception:  # noqa: BLE001
        pass


def version_badge() -> str:
    """ที่มาข้อมูล ช่วงข้อมูล วันที่ประมวลผล และเวอร์ชัน (เกณฑ์ข้อ 3.5.3.4.3)"""
    v = D.version_info()
    return (f'<div class="fd-ver"><span><i class="live"></i>ข้อมูลถึง: ปี {v["last_year"]}</span>'
            f'<span>ที่มา: {v["source"]}</span><span>ประมวลผลเมื่อ {v["processed"]}</span>'
            f'<span>{v["rows"]:,} แถว · {v["provinces"]} จังหวัด</span><span>เวอร์ชัน {v["version"]}</span></div>')


# ---------------------------------------------------------------- ตัวกรอง
def filters(page_name: str) -> tuple:
    """คืน (years, provinces) ของหน้าที่กรองได้ ส่วนหน้าที่ไม่กรองจะขึ้นแถบบอกให้ชัด

    เก็บค่าไว้ในตัวแปรธรรมดา (st.session_state['flt']) แล้วสร้างวิดเจ็ตจากค่านั้นทุกรอบ
    ปุ่มล้างตัวกรองเพิ่มเลขเวอร์ชันของ key เพื่อให้วิดเจ็ตถูกสร้างใหม่
    """
    if page_name not in FILTERED_PAGES:
        st.markdown(
            '<div class="fd-note">หน้านี้ใช้ข้อมูลครบ 7 ปีเสมอ ตัวกรองปีและจังหวัดไม่มีผลกับหน้านี้</div>',
            unsafe_allow_html=True)
        return (min(D.YEARS), max(D.YEARS)), []

    flt = st.session_state["flt"]
    ver = st.session_state["flt_ver"]
    with st.expander("ตัวกรอง (ค่าคงอยู่เมื่อสลับหน้า)", expanded=False):
        c1, c2, c3 = st.columns([2, 3, 1])
        with c1:
            years = st.select_slider(
                "ช่วงปี พ.ศ.", options=D.YEARS, value=flt["years"], key=f"w_years_{ver}")
        with c2:
            provs = st.multiselect(
                "จังหวัด (ว่าง = ทุกจังหวัด)", D.province_list(),
                default=[p for p in flt["provinces"] if p in D.province_list()],
                key=f"w_provs_{ver}")
        with c3:
            st.write("")
            if st.button("ล้างตัวกรอง", width="stretch", key=f"w_clear_{ver}"):
                st.session_state["flt"] = {"years": (min(D.YEARS), max(D.YEARS)), "provinces": []}
                st.session_state["flt_ver"] = ver + 1
                st.rerun()
    st.session_state["flt"] = {"years": tuple(years), "provinces": list(provs)}
    return tuple(years), list(provs)


def link(page_name: str, label: str) -> None:
    """ลิงก์ไปหน้าอื่น ถ้ายังไม่มีรายการหน้า (เช่นตอนทดสอบทีละหน้า) จะข้ามไปเงียบ ๆ"""
    target = st.session_state.get("_pages", {}).get(page_name)
    if target is not None:
        st.page_link(target, label=label)


def guard_empty(df: pd.DataFrame, need: str | None = None) -> bool:
    """ไม่มีข้อมูลหลังกรอง: ข้อความไทย + ปุ่มล้างตัวกรอง (ไม่ใช่หน้าล่ม)
    need = ชื่อคอลัมน์ที่หน้านั้นต้องมีตัวเลขอย่างน้อย 1 ค่า (เช่น "people") ถ้ามีบันทึกแต่ค่าว่างทั้งหมด
    (เช่นแม่ฮ่องสอน ปี 2567 มีบันทึกแต่ไม่มีตัวเลขผู้ได้รับผลกระทบ) ถือว่าไม่มีข้อมูลให้คำนวณ"""
    no_values = bool(need) and need in df.columns and len(df) > 0 and df[need].notna().sum() == 0
    if len(df) and not no_values:
        return False
    if no_values:
        st.warning("จังหวัดและปีที่เลือกมีบันทึก แต่ไม่มีตัวเลขผู้ได้รับผลกระทบ (ค่าว่าง ไม่ใช่ศูนย์ ดูหน้า \"ข้อมูลที่ไม่มี\") "
                   "ลองขยายช่วงปีหรือเลือกจังหวัดอื่นเพิ่ม")
    else:
        st.warning("ไม่มีข้อมูลตามตัวกรองที่เลือก ลองขยายช่วงปีหรือเลือกจังหวัดเพิ่ม")
    page = st.session_state.get("page_name", "x")
    if st.button("ล้างตัวกรอง", key=f"empty_clear_{page}"):
        st.session_state["flt"] = {"years": (min(D.YEARS), max(D.YEARS)), "provinces": []}
        st.session_state["flt_ver"] = st.session_state["flt_ver"] + 1
        st.rerun()
    return True


# ---------------------------------------------------------------- การ์ดและป้าย
def _tag(label: str) -> str:
    color_key, _ = LABELS.get(label, ("water", ""))
    c = current()
    return f'<span class="fd-tag" style="--accent:{c[color_key]}">{label}</span>'


def stat(col, label: str, value: str, unit: str = "", tag: str = "", compare: str = "",
         color: str = "water") -> None:
    c = current()
    html = (f'<div class="fd-stat" style="--accent:{c[color]}">'
            f'<div class="lab">{label}</div><div class="val">{value}</div>')
    if unit:
        html += f'<div class="unit">{unit}</div>'
    if compare:
        html += f'<div class="cmp">{compare}</div>'
    if tag:
        html += _tag(tag)
    html += "</div>"
    col.markdown(html, unsafe_allow_html=True)


def kpis(items: list, per_row: int | None = None) -> None:
    """แถวการ์ดตัวเลข items = [dict(label, value, unit, tag, compare, color)]"""
    per_row = per_row or len(items)
    for i in range(0, len(items), per_row):
        chunk = items[i:i + per_row]
        cols = st.columns(len(chunk))
        for col, it in zip(cols, chunk):
            stat(col, it["label"], it["value"], it.get("unit", ""), it.get("tag", ""),
                 it.get("compare", ""), it.get("color", "water"))


def highlight(col, kind: str, text: str) -> None:
    mark, color_key, title = MARKS[kind]
    c = current()
    col.markdown(
        f'<div class="fd-hl" style="--accent:{c[color_key]}">'
        f'<div class="t">{mark} {title}</div><div class="b">{text}</div></div>',
        unsafe_allow_html=True)


def marks_legend() -> None:
    c = current()
    parts = []
    for _, (mark, ck, title) in MARKS.items():
        parts.append(f'<span style="color:{c[ck]};margin-right:20px;font-size:15px;font-weight:600">'
                     f'{mark} {title}</span>')
    st.markdown('<div style="margin:4px 0 10px">' + "".join(parts) + "</div>", unsafe_allow_html=True)


def section(title: str, lead: str = "") -> None:
    st.markdown(f"## {title}")
    if lead:
        st.markdown(lead)


def question(q: str, a: str) -> None:
    st.markdown(f'<div class="fd-q"><div class="q">คำถาม: {q}</div><div class="a">{a}</div></div>',
                unsafe_allow_html=True)


def explain(what: str, so_what: str, now_what: str, n=None, period: str = "", limit: str = "") -> None:
    meta = []
    if n is not None:
        meta.append(f"n = {n:,}" if isinstance(n, (int, float)) else f"n = {n}")
    if period:
        meta.append(period)
    html = '<div class="fd-ex">'
    if meta:
        html += f'<div class="lim">ข้อมูล: {" | ".join(meta)}</div>'
    html += (f'<div><b>เห็นอะไร</b> {what}</div>'
             f'<div><b>แปลว่าอะไร</b> {so_what}</div>'
             f'<div><b>ควรทำอะไร</b> {now_what}</div>')
    if limit:
        html += f'<div class="lim">ข้อจำกัด: {limit}</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def how(title: str, body: str, expanded: bool | None = None) -> None:
    """ส่วนกดขยาย: วิธีคิด สูตร ที่มา ข้อจำกัด (โหมดปกติเปิดไว้ให้เลย โหมดง่ายพับไว้)"""
    with st.expander(title, expanded=(not easy()) if expanded is None else expanded):
        st.markdown(body)


def download(df: pd.DataFrame, name: str, label: str = "ดาวน์โหลดตารางนี้ (CSV)") -> None:
    """ปุ่มดาวน์โหลด 3 แบบ: CSV / Excel / PDF (หัวคอลัมน์ไทยพร้อมหน่วย ดู core/export.py)
    ไฟล์ถูกสร้างตอนกดปุ่มเท่านั้น หน้าเว็บจึงไม่ช้าลง"""
    from . import export as X
    title = name.replace("_", " ")
    snap = df.copy()
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("⬇ CSV" if label.startswith("ดาวน์โหลดตารางนี้") else label,
                           lambda: X.csv_bytes(snap), file_name=f"{name}.csv", mime="text/csv",
                           key=f"dl_{name}", on_click="ignore", width="stretch")
    with c2:
        st.download_button("⬇ Excel", lambda: X.excel_bytes(snap, title), file_name=f"{name}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key=f"dlx_{name}", on_click="ignore", width="stretch")
    with c3:
        st.download_button("⬇ PDF", lambda: X.pdf_bytes(snap, title), file_name=f"{name}.pdf",
                           mime="application/pdf", key=f"dlp_{name}", on_click="ignore", width="stretch")


def num(x, digits: int = 0) -> str:
    try:
        f = float(x)
        if np.isnan(f):
            return "-"
        return f"{f:,.{digits}f}"
    except (TypeError, ValueError):
        return "-"


# ---------------------------------------------------------------- ตาราง HTML (สีตามโหมดได้)
_PLAIN_NUM_COLS = ("ปี", "year", "อันดับ", "ลำดับ", "ข้อ", "บรรทัด")
_OK = ("ตรง", "ผ่าน", "ใช่", "เหมือน", "สูง")
_BAD = ("ไม่ตรง", "ไม่ผ่าน", "ต่าง")
_MUTED = ("ไม่มี", "-", "ไม่ใช่")


def table(df: pd.DataFrame, height: int = 380, fmt: dict | None = None, max_rows: int = 800,
          wrap: bool = True) -> None:
    """ตารางข้อมูลแบบ HTML: หัวตารางติดบน เลื่อนได้ ตัวเลขชิดขวา ค่าสถานะระบายสี
    fmt = {ชื่อคอลัมน์: "{:,.1f}"} ใช้กำหนดทศนิยมเอง"""
    if df is None or len(df) == 0:
        st.info("ไม่มีข้อมูลให้แสดงในตารางนี้")
        return
    fmt = fmt or {}
    show = df.head(max_rows)
    head = []
    kinds = {}
    for col in show.columns:
        is_num = pd.api.types.is_numeric_dtype(show[col]) and not pd.api.types.is_bool_dtype(show[col])
        kinds[col] = is_num
        head.append(f'<th class="{"n" if is_num else ""}">{_html.escape(str(col))}</th>')
    rows = []
    for _, r in show.iterrows():
        tds = []
        for col in show.columns:
            v = r[col]
            if kinds[col]:
                if pd.isna(v):
                    cell, cls = "ว่าง", "n fd-mu"
                elif col in fmt:
                    cell, cls = fmt[col].format(v), "n"
                elif any(k in str(col) for k in _PLAIN_NUM_COLS):
                    cell, cls = f"{int(v)}", "n"
                else:
                    whole = float(v).is_integer()
                    cell, cls = (f"{v:,.0f}" if whole else f"{v:,.2f}"), "n"
            else:
                if pd.isna(v):
                    cell, cls = "ว่าง", "fd-mu"
                else:
                    s = str(v)
                    cell = _html.escape(s)
                    cls = ""
                    if s.endswith(" ไม่ผ่าน"):
                        cls = "fd-bad"
                    elif s.endswith(" ระวัง"):
                        cls = "fd-warn"
                    elif s.endswith(" ผ่าน") or s.endswith(" ครบ"):
                        cls = "fd-ok"
                    elif s in _BAD or s.startswith("ไม่ตรง") or s.startswith("ไม่ผ่าน"):
                        cls = "fd-bad"
                    elif s in _OK or s.startswith("ตรง ") or s == "ตรง":
                        cls = "fd-ok"
                    elif s.startswith("ไม่มี") or s in _MUTED:
                        cls = "fd-mu"
            tds.append(f'<td class="{cls}">{cell}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    html = (f'<div class="fd-tbl-wrap" style="max-height:{height}px">'
            f'<table class="fd-tbl"><thead><tr>{"".join(head)}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')
    st.markdown(html, unsafe_allow_html=True)
    if len(df) > max_rows:
        st.caption(f"แสดง {max_rows:,} แถวแรกจาก {len(df):,} แถว ดาวน์โหลดเพื่อดูทั้งหมด")


# ---------------------------------------------------------------- สูตร / ต้นไม้ตัวชี้วัด
def formula(terms: list, ops: list | None = None) -> None:
    """แสดงสูตร terms = [(ข้อความ, คำอธิบายใต้)] ops = ตัวเชื่อม เช่น ['=', 'x']"""
    ops = ops or ["=", "x"] + ["x"] * max(0, len(terms) - 3)
    parts = []
    for i, (txt, sub) in enumerate(terms):
        parts.append(f'<span class="term">{_html.escape(txt)}<span class="sub">{_html.escape(sub)}</span></span>')
        if i < len(terms) - 1:
            parts.append(f'<span class="op">{ops[i]}</span>')
    st.markdown(f'<div class="fd-formula">{"".join(parts)}</div>', unsafe_allow_html=True)


def tree(levels: list) -> None:
    """ต้นไม้ตัวชี้วัด levels = [[(ป้าย, ค่า, หน่วย, สีคีย์)...], ...] บนลงล่าง"""
    c = current()
    out = ['<div class="fd-tree">']
    for li, lv in enumerate(levels):
        out.append('<div class="lv">')
        for lab, val, unit, ck in lv:
            out.append(f'<div class="nd" style="--accent:{c.get(ck, c["water"])}">'
                       f'<div class="l">{_html.escape(lab)}</div><div class="v">{val}</div>'
                       f'<div class="u">{_html.escape(unit)}</div></div>')
        out.append("</div>")
        if li < len(levels) - 1:
            out.append('<div class="ar">&#9660;</div>')
    out.append("</div>")
    st.markdown("".join(out), unsafe_allow_html=True)


# ---------------------------------------------------------------- บล็อก ปัญหาที่พบ -> แนวทางแก้
def finding(problem: str, evidence: str, meaning: str, options: list, proposed: str, kpi: str,
            tag: str = "ข้อเสนอของทีม", impact: str = "", certainty: str = "", no: int | None = None,
            owner: str = "", timeframe: str = "") -> None:
    """ปัญหาที่พบ -> แปลว่า -> ทางเลือกที่เทียบ -> ทางที่เสนอ -> ติดตามผล (ควรเพิ่ม/ควรลดอะไร)"""
    c = current()
    badges = ""
    if impact:
        badges += f'<span class="fd-tag" style="--accent:{c["amber"]}">ผลกระทบ {impact}</span>'
    if certainty:
        badges += f'<span class="fd-tag" style="--accent:{c["teal"]}">ความมั่นใจ {certainty}</span>'
    badges += _tag(tag)
    opts = "".join(f"<li>{_html.escape(o)}</li>" for o in options)
    extra = ""
    if owner or timeframe:
        extra = (f'<div class="k">ผู้รับผิดชอบ / เวลา</div><div>{_html.escape(owner or "-")} · '
                 f'{_html.escape(timeframe or "-")}</div>')
    st.markdown(
        '<div class="fd-find"><div class="hd">'
        + (f'<span class="no">{no}</span>' if no else "")
        + f'<span class="pb">{_html.escape(problem)}</span></div>'
        f'<div style="margin-top:6px">{badges}</div>'
        '<div class="row">'
        f'<div class="k">ปัญหาที่พบ (หลักฐาน)</div><div>{evidence}</div>'
        f'<div class="k">แปลว่าอะไร</div><div>{meaning}</div>'
        f'<div class="k">ทางเลือกที่เทียบ</div><div><ul>{opts}</ul></div>'
        f'<div class="k">ทางที่เสนอ</div><div class="good">{proposed}</div>'
        f'<div class="k">ติดตามผล (ควรเพิ่ม/ลด)</div><div class="down">{kpi}</div>'
        f'{extra}</div></div>',
        unsafe_allow_html=True)


def findings(items: list, title: str = "ปัญหาที่พบ และแนวทางแก้", start_no: int = 1) -> None:
    """แสดงรายการ finding (dict ตามพารามิเตอร์ของ finding) ท้ายหน้า"""
    if not items:
        return
    st.markdown(f"## {title}")
    st.caption("ข้อเสนอทุกข้อเป็นของทีม ผลที่คาดหวังเป็นค่าประมาณ ยังไม่มีผลทดลองรองรับ "
               "ตัวเลขทุกตัวในกล่องคำนวณจากข้อมูลตอนเปิดหน้า")
    for i, it in enumerate(items, start_no):
        finding(no=i, **it)


# ---------------------------------------------------------------- แผนผังต้นไม้แนวนอน (ตามชุดออกแบบ หน้าต้นไม้)
def _htree_node(n: dict) -> str:
    c = current()
    col = c.get(n.get("color", "water"), n.get("color", c["water"]))
    card = (f'<div class="ht-card" style="--accent:{col}">'
            f'<div class="ht-top"><span class="ht-lab">{_html.escape(str(n["label"]))}</span>'
            f'<span class="ht-dot"></span></div>'
            f'<div class="ht-val">{n.get("value", "")}</div>'
            + (f'<div class="ht-sub">{n["sub"]}</div>' if n.get("sub") else "") + '</div>')
    kids = n.get("children") or []
    if not kids:
        return f'<div class="ht">{card}</div>'
    inner = "".join(f'<div class="ht-kid">{_htree_node(k)}</div>' for k in kids)
    return f'<div class="ht">{card}<div class="ht-kids">{inner}</div></div>'


def htree(root: dict, legend: list | None = None) -> None:
    """ต้นไม้แนวนอน: ราก (ซ้าย) แตกเป็นกิ่งไปทางขวา
    root = {label, value, sub, color(คีย์สีธีมหรือรหัสสี), children:[...]}  legend = [(สีคีย์, คำอธิบาย)]"""
    c = current()
    leg = ""
    if legend:
        leg = '<div class="ht-legend">' + "".join(
            f'<span><i style="background:{c.get(k, k)}"></i>{_html.escape(t)}</span>' for k, t in legend) + "</div>"
    st.markdown(f'<div class="ht-wrap">{leg}{_htree_node(root)}</div>', unsafe_allow_html=True)


def sources(items: list, title: str = "ดูที่มาของตัวเลข") -> None:
    """แถวปุ่ม "ที่มา" ใต้การ์ด/ตาราง items = [(ข้อความปุ่ม, ชื่อหน้า)] หน้าที่ยังไม่มีไฟล์จะถูกข้าม"""
    pages = st.session_state.get("_pages", {})
    items = [(lab, p) for lab, p in items if pages.get(p) is not None]
    if not items:
        return
    with st.container(key=f"fdsrc_{abs(hash((title,) + tuple(items))) % 10**8}"):
        st.markdown(f'<div class="fd-src-t">🔎 {_html.escape(title)}</div>', unsafe_allow_html=True)
        cols = st.columns(min(len(items), 5))
        for i, (lab, p) in enumerate(items):
            with cols[i % len(cols)]:
                st.page_link(pages[p], label=lab, icon=":material/arrow_outward:", width="stretch")


# ---------------------------------------------------------------- หัวหน้าแบบ "คำถามของหน้านี้ + คำตอบสั้น + 3 การ์ด" (ตามชุดออกแบบ)
_BRIEF_KIND = {"เด่น": ("teal", "เด่น"), "ต้องระวัง": ("danger", "ต้องระวัง"), "ควรทำ": ("water", "ควรทำ")}


def brief(question: str, answer: str, cards: list | None = None, tag: str = "คำนวณ") -> None:
    """กล่องสรุปบนหัวหน้า: ซ้าย = คำถามของหน้านี้ ขวา = คำตอบสั้น (มีป้ายข้อมูล)
    cards = [(ชนิด "เด่น"|"ต้องระวัง"|"ควรทำ", หัวเรื่อง, คำอธิบาย, ชื่อหน้าที่ปุ่ม 'ดูต่อ' พาไป หรือ None)]"""
    c = current()
    color_key, _ = LABELS.get(tag, ("teal", ""))
    st.markdown(
        '<div class="fd-brief"><div class="bq"><div class="k">คำถามของหน้านี้</div>'
        f'<div class="q">{question}</div></div>'
        f'<div class="ba"><div class="k">คำตอบสั้น <span class="fd-pill" style="--accent:{c[color_key]}">● {tag}</span></div>'
        f'<div class="a">{answer}</div></div></div>', unsafe_allow_html=True)
    if not cards:
        return
    pages = st.session_state.get("_pages", {})
    cols = st.columns(len(cards))
    for i, (col, (kind, title, text, page)) in enumerate(zip(cols, cards)):
        ck, lab = _BRIEF_KIND.get(kind, ("water", kind))
        with col:
            with st.container(key=f"fdbc_{kind}_{i}_{abs(hash(title)) % 10**6}"):
                st.markdown(
                    f'<div class="fd-bcard" style="--accent:{c[ck]}"><span class="fd-pill2">{lab}</span>'
                    f'<div class="t">{title}</div><div class="d">{text}</div></div>', unsafe_allow_html=True)
                if page and pages.get(page) is not None:
                    st.page_link(pages[page], label="ดูต่อ →")
