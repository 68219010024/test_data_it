"""ส่งออกตาราง 3 รูปแบบ (CSV / Excel / PDF) ให้มีคุณภาพเหมือนกันทุกไฟล์

- หัวคอลัมน์ภาษาไทยพร้อมหน่วย เรียง ปี → จังหวัด → ภาค ก่อน แล้วจึงตัวชี้วัด
- ไม่มีคอลัมน์ดัชนี ค่าว่างคงเป็นค่าว่าง (ไม่แปลงเป็น 0)
- Excel: หัวตารางมีสี ตรึงแถวหัว ตัวกรองอัตโนมัติ ความกว้างคอลัมน์พอดี รูปแบบตัวเลขมีจุลภาค + ชีต "ที่มา"
- PDF: ฟอนต์ไทย (Loma ในโฟลเดอร์ fonts) แนวนอน A4 แบ่งหน้าอัตโนมัติ มีชื่อตาราง ที่มา วันที่ และเลขหน้า
ทุกฟังก์ชันเก็บแคชตามเนื้อหาตาราง เว็บจึงไม่สร้างไฟล์ซ้ำทุกครั้งที่กดหน้า
"""
from __future__ import annotations

import datetime as _dt
import io
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import data as D

SOURCE = "ที่มา: GD027_Flood_Stat2562-2568 กรมป้องกันและบรรเทาสาธารณภัย · ประมวลผลโดยทีม"

# ชื่อคอลัมน์ภายใน -> ชื่อไทยพร้อมหน่วย
COLS = {
    "year": "ปี พ.ศ.", "province": "จังหวัด", "region": "ภาค", "group": "กลุ่มความเสี่ยง",
    "people": "ผู้ได้รับผลกระทบ (คน)", "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)",
    "deaths": "ผู้เสียชีวิต (คน)", "agri_rai": "พื้นที่การเกษตรเสียหาย (ไร่)",
    "rows_src": "จำนวนแถวในไฟล์ต้นทาง (แถว)",
    "blank_people": "ผู้ได้รับผลกระทบว่าง (แถว)", "blank_households": "ครัวเรือนว่าง (แถว)",
    "blank_deaths": "ผู้เสียชีวิตว่าง (แถว)", "blank_agri": "พื้นที่เกษตรว่าง (แถว)",
    "flag_domain": "แถวที่ติดธงกฎโดเมน (แถว)",
    "rice_rai": "นาข้าว (ไร่)", "field_rai": "พืชไร่และพืชผัก (ไร่)", "orchard_rai": "ไม้ผลและไม้ยืนต้น (ไร่)",
    "years": "จำนวนปีที่มีบันทึก (ปี)", "years_over_big": "ปีที่เกิน 100,000 คน (ปี)",
    "years_top10": "ปีที่ติด 10 อันดับแรกของปีนั้น (ปี)", "share": "สัดส่วนของประเทศ (%)",
    "cum_share": "สัดส่วนสะสม (%)", "rank": "อันดับ", "death_per_100k": "ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ (คน)",
    "median_people": "ค่ากลางผู้ได้รับผลกระทบต่อปี (คน)", "total_people": "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)",
    "total_deaths": "ผู้เสียชีวิตสะสม (คน)", "total_agri": "พื้นที่เกษตรเสียหายสะสม (ไร่)",
    "n_prov": "จำนวนจังหวัด", "n_rec": "จังหวัดที่มีบันทึก", "share_people": "ส่วนแบ่งผู้ได้รับผลกระทบ (%)",
    "share_agri": "ส่วนแบ่งพื้นที่เกษตร (%)", "share_prov": "ส่วนแบ่งจำนวนจังหวัด (%)",
    "people_per_prov": "ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (คน)", "per_prov_people": "ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (คน)",
    "n_people": "จังหวัดที่มีตัวเลขผู้ได้รับผลกระทบ", "yoy_people": "เปลี่ยนจากปีก่อน (%)",
    "ppl_per_hh": "คนต่อครัวเรือน", "top5_share": "สัดส่วน 5 จังหวัดแรก (%)", "n_over_big": "จังหวัดที่เกิน 100,000 คน",
    "month": "เดือน", "events": "จำนวนเหตุการณ์ (แถว)", "value": "ค่า", "score": "คะแนน",
    "agri": "พื้นที่เกษตรเสียหาย (ไร่)", "baht": "มูลค่าโดยประมาณ (บาท)", "source": "ที่มา",
}
FIRST = ["ปี พ.ศ.", "ปี", "อันดับ", "ลำดับ", "ข้อ", "จังหวัด", "ภาค", "กลุ่มความเสี่ยง", "กลุ่ม"]
_PLAIN = ("ปี พ.ศ.", "ปี", "อันดับ", "ลำดับ", "ข้อ", "เดือน")    # ตัวเลขที่ไม่ใส่จุลภาค


def thai_columns(df: pd.DataFrame) -> pd.DataFrame:
    """คืนสำเนาตารางที่หัวคอลัมน์เป็นภาษาไทยพร้อมหน่วย เรียงคอลัมน์หลักไว้หน้า ตัดดัชนีออก"""
    out = df.copy()
    if not isinstance(out.index, pd.RangeIndex) and out.index.name:
        out = out.reset_index()
    out = out.reset_index(drop=True)
    out.columns = [COLS.get(str(c), str(c)) for c in out.columns]
    out = out.loc[:, ~pd.Index(out.columns).duplicated()]
    first = [c for c in FIRST if c in out.columns]
    return out[first + [c for c in out.columns if c not in first]]


def _is_int_col(s: pd.Series, name: str) -> bool:
    if not pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
        return False
    v = s.dropna()
    return len(v) > 0 and bool(np.all(np.isclose(v, np.round(v))))


@st.cache_data(show_spinner=False)
def csv_bytes(df: pd.DataFrame) -> bytes:
    """CSV แบบ UTF-8 มี BOM เปิดใน Excel แล้วภาษาไทยไม่เพี้ยน ตัวเลขจำนวนเต็มไม่มี .0"""
    t = thai_columns(df)
    for c in t.columns:
        if _is_int_col(t[c], c):
            t[c] = t[c].round().astype("Int64")
    return t.to_csv(index=False).encode("utf-8-sig")


@st.cache_data(show_spinner=False)
def excel_bytes(df: pd.DataFrame, title: str) -> bytes:
    """Excel 2 ชีต: ข้อมูล (จัดรูปแบบ) + ที่มา"""
    t = thai_columns(df)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as xw:
        t.to_excel(xw, sheet_name="ข้อมูล", index=False, startrow=2)
        wb, ws = xw.book, xw.sheets["ข้อมูล"]
        f_title = wb.add_format({"bold": True, "font_size": 14, "font_color": "#0C447C"})
        f_sub = wb.add_format({"italic": True, "font_color": "#4F6478"})
        f_head = wb.add_format({"bold": True, "bg_color": "#0C447C", "font_color": "#FFFFFF", "border": 1,
                                "text_wrap": True, "valign": "vcenter", "align": "center"})
        f_int = wb.add_format({"num_format": "#,##0"})
        f_dec = wb.add_format({"num_format": "#,##0.00"})
        ws.write(0, 0, title, f_title)
        ws.write(1, 0, f"{SOURCE} · ข้อมูล {D.PERIOD} · สร้างไฟล์ {_th_now()} · ช่องว่าง = ไม่มีตัวเลขในไฟล์ (ไม่ใช่ 0)", f_sub)
        for j, c in enumerate(t.columns):
            ws.write(2, j, c, f_head)
            s = t[c]
            if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
                fmt = None if c in _PLAIN else f_int if _is_int_col(s, c) else f_dec
                ws.set_column(j, j, min(max(len(c) + 2, 12), 34), fmt)
            else:
                width = max([len(str(c))] + [len(str(x)) for x in s.astype(str).head(300)])
                ws.set_column(j, j, min(max(width + 2, 10), 60))
        ws.set_row(2, 34)
        ws.freeze_panes(3, 0)
        if len(t):
            ws.autofilter(2, 0, 2 + len(t), len(t.columns) - 1)
        meta = pd.DataFrame({"หัวข้อ": ["ชื่อตาราง", "ที่มาข้อมูล", "ช่วงข้อมูล", "จำนวนแถว", "สร้างไฟล์เมื่อ", "หมายเหตุ"],
                             "ค่า": [title, SOURCE, D.PERIOD, len(t), _th_now(),
                                     "ค่าว่าง = ไม่มีตัวเลขในไฟล์ต้นทาง ไม่ใช่ 0 · คน-ครั้ง = คนเดิมที่ท่วมหลายปีถูกนับซ้ำ"]})
        meta.to_excel(xw, sheet_name="ที่มา", index=False)
        xw.sheets["ที่มา"].set_column(0, 0, 18)
        xw.sheets["ที่มา"].set_column(1, 1, 90)
    return buf.getvalue()


def _th_now() -> str:
    t = _dt.datetime.now()
    return f"{t.day}/{t.month}/{t.year + 543} {t:%H:%M} น."


def _cell(v, col: str) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)) or (v is pd.NA):
        return "ว่าง"
    if isinstance(v, (int, np.integer)):
        return str(v) if col in _PLAIN else f"{v:,}"
    if isinstance(v, (float, np.floating)):
        if col in _PLAIN:
            return f"{v:.0f}"
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
    s = str(v)
    return s if len(s) <= 60 else s[:57] + "..."


def _wrap_head(c: str, ncol: int) -> str:
    """ตัดหัวคอลัมน์เป็นหลายบรรทัด: หน่วยในวงเล็บขึ้นบรรทัดใหม่ แล้วตัดคำยาวตามความกว้างคอลัมน์"""
    import textwrap
    width = max(9, int(130 / max(ncol, 1)))
    nl = chr(10)
    parts = c.replace(" (", nl + "(").split(nl)
    lines = []
    for p in parts:
        lines += _thai_wrap(p, width)
    return nl.join(lines[:3])


_MARKS = set(chr(x) for x in [0x0E31] + list(range(0x0E34, 0x0E3B)) + list(range(0x0E47, 0x0E4F)))
_LEAD = set("เแโใไ")


def _thai_wrap(text: str, width: int) -> list:
    """ตัดบรรทัดภาษาไทยแบบง่าย: ตัดที่ช่องว่างก่อน ถ้าไม่มีจึงตัดตามความยาว
    โดยไม่แยกสระ/วรรณยุกต์ออกจากพยัญชนะ และไม่ทิ้งสระหน้า (เ แ โ ใ ไ) ไว้ท้ายบรรทัด"""
    out, cur = [], ""
    for w in text.split(" "):
        cand = (cur + " " + w) if cur else w
        if len(cand) <= width or not cur:
            cur = cand
        else:
            out.append(cur)
            cur = w
        while len(cur) > width + 2:
            k = width
            while k < len(cur) and cur[k] in _MARKS:
                k += 1
            while k > 1 and cur[k - 1] in _LEAD:
                k -= 1
            out.append(cur[:k])
            cur = cur[k:]
    if cur:
        out.append(cur)
    return out


@st.cache_data(show_spinner=False)
def pdf_bytes(df: pd.DataFrame, title: str) -> bytes:
    """PDF ตาราง A4 แนวนอน ฟอนต์ไทย แบ่งหน้าอัตโนมัติ (วาดด้วย matplotlib ไม่ต้องติดตั้งไลบรารีเพิ่ม)"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    from matplotlib.backends.backend_pdf import PdfPages

    fdir = Path(__file__).resolve().parent.parent.parent / "fonts"
    fam = "sans-serif"
    for fn in ("Loma.otf", "Loma-Bold.otf"):
        p = fdir / fn
        if p.exists():
            fm.fontManager.addfont(str(p))
    if (fdir / "Loma.otf").exists():
        fam = fm.FontProperties(fname=str(fdir / "Loma.otf")).get_name()

    t = thai_columns(df)
    for c in t.columns:
        if _is_int_col(t[c], c):
            t[c] = t[c].round().astype("Int64")
    cols = list(t.columns)
    ncol = max(len(cols), 1)
    fsize = 9 if ncol <= 6 else 8 if ncol <= 9 else 6.5
    rows_per_page = 24 if ncol <= 9 else 28
    pages = max(1, int(np.ceil(len(t) / rows_per_page)))
    head_lines = max(_wrap_head(c, ncol).count(chr(10)) + 1 for c in cols) if cols else 1
    rows_per_page = rows_per_page - 2 * max(0, head_lines - 1)   # หัวตารางสูงขึ้น ใส่แถวต่อหน้าน้อยลง
    pages = max(1, int(np.ceil(len(t) / rows_per_page)))
    buf = io.BytesIO()
    with plt.rc_context({"font.family": fam, "pdf.fonttype": 42}):
        with PdfPages(buf) as pdf:
            for pi in range(pages):
                part = t.iloc[pi * rows_per_page:(pi + 1) * rows_per_page]
                fig = plt.figure(figsize=(11.69, 8.27))
                fig.text(0.04, 0.955, title, fontsize=15, weight="bold", color="#0C447C")
                fig.text(0.04, 0.925, f"{SOURCE} · ข้อมูล {D.PERIOD} · สร้างไฟล์ {_th_now()}", fontsize=8.5, color="#4F6478")
                ax = fig.add_axes([0.04, 0.07, 0.92, 0.83])
                ax.axis("off")
                cells = [[_cell(v, c) for v, c in zip(r, cols)] for r in part.itertuples(index=False)]
                if not cells:
                    cells = [["ไม่มีข้อมูล"] + [""] * (ncol - 1)]
                tb = ax.table(cellText=cells, colLabels=[_wrap_head(c, ncol) for c in cols],
                              loc="upper center", cellLoc="right", colLoc="center")
                tb.auto_set_font_size(False)
                tb.set_fontsize(fsize)
                tb.scale(1, 1.35)
                for (r, cidx), cell in tb.get_celld().items():
                    cell.set_edgecolor("#C9D6E3")
                    if r == 0:
                        cell.set_facecolor("#0C447C")
                        cell.get_text().set_color("#FFFFFF")
                        cell.get_text().set_weight("bold")
                        cell.set_height(cell.get_height() * (1.2 + 0.75 * head_lines))
                    else:
                        if r % 2 == 0:
                            cell.set_facecolor("#F2F7FC")
                        col = cols[cidx] if cidx < len(cols) else ""
                        if col not in t.columns or not pd.api.types.is_numeric_dtype(t[col]):
                            cell.get_text().set_ha("left")
                            cell._loc = "left"
                        if cells[r - 1][cidx] == "ว่าง":
                            cell.get_text().set_color("#8A9BAD")
                fig.text(0.04, 0.03, "ว่าง = ไม่มีตัวเลขในไฟล์ต้นทาง (ไม่ใช่ 0)", fontsize=8, color="#4F6478")
                fig.text(0.96, 0.03, f"หน้า {pi + 1} / {pages} · {len(t):,} แถว", fontsize=8, color="#4F6478", ha="right")
                pdf.savefig(fig)
                plt.close(fig)
    return buf.getvalue()
