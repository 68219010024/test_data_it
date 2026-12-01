"""หน้า 22: ส่งออก (กลุ่ม "ข้อมูลและไฟล์") ดาวน์โหลดทุกอย่างได้ในที่เดียว

สร้างไฟล์ในหน่วยความจำตอนกดเปิดหน้า (แคชไว้) ไม่เขียนไฟล์ลงเครื่องเซิร์ฟเวอร์
Excel หลายชีต · CSV รายตาราง (utf-8-sig เปิดใน Excel ภาษาไทยไม่เพี้ยน) · สรุปแบบพิมพ์ได้ (HTML -> พิมพ์เป็น PDF)
"""
import datetime as dt
import html as _html
import io

import numpy as np
import pandas as pd
import streamlit as st

from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

try:   # แผนที่ชื่อคอลัมน์กลางของทั้งเว็บ (ถ้ามี) ใช้ให้หัวตารางตรงกันทุกไฟล์
    from core.export import thai_columns as _thai_columns
except Exception:   # ยังไม่มีโมดูลกลาง ใช้การเรียงคอลัมน์ในหน้านี้แทน
    _thai_columns = None

def _th(t):
    """วันที่แบบไทย วัน/เดือน/ปี พ.ศ. เวลา"""
    return f"{t.day}/{t.month}/{t.year + 543} {t:%H:%M} น."


PAGE = "ส่งออก"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

STD_TH = {"year": "ปี พ.ศ.", "province": "จังหวัด", "region": "ภาค", "people": "ผู้ได้รับผลกระทบ (คน)",
          "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)", "deaths": "ผู้เสียชีวิต (คน)",
          "agri_rai": "พื้นที่การเกษตรเสียหาย (ไร่)", "rows_src": "จำนวนแถวในไฟล์ต้นทาง (แถว)",
          "blank_people": "ผู้ได้รับผลกระทบว่าง (แถว)", "blank_households": "ครัวเรือนว่าง (แถว)",
          "blank_deaths": "ผู้เสียชีวิตว่าง (แถว)", "blank_agri": "พื้นที่เกษตรว่าง (แถว)",
          "flag_domain": "แถวที่ติดธงกฎสามัญสำนึก (แถว)"}
# คำอธิบายคอลัมน์ที่ไม่ใช่ตัวชี้วัดโดยตรง (ใส่ในชีต อ่านก่อน และใต้ตารางตัวอย่าง)
STD_NOTE = ("จำนวนแถวในไฟล์ต้นทาง = จังหวัดนี้ในปีนี้รวมมาจากแถวย่อย (อำเภอ/หมู่บ้าน) กี่แถว · "
            "คอลัมน์ ...ว่าง (แถว) = แถวย่อยที่ไม่ได้กรอกตัวเลขนั้น · "
            "แถวที่ติดธง = แถวย่อยที่ตัวเลขขัดกับสามัญสำนึก (เก็บไว้ ไม่ลบ)")
YEAR_TH = {"n_rec": "จังหวัดที่มีบันทึก (จังหวัด)", "people": "ผู้ได้รับผลกระทบ (คน-ครั้ง)",
           "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)", "deaths": "ผู้เสียชีวิต (คน)",
           "agri_rai": "พื้นที่เกษตรเสียหาย (ไร่)",
           "n_people": "จังหวัดที่มีตัวเลขผู้ได้รับผลกระทบ (จังหวัด)",
           "per_prov_people": "ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (คน)",
           "yoy_people": "เปลี่ยนจากปีก่อน (%)", "death_per_100k": "ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ (คน)",
           "top5_share": "สัดส่วน 5 จังหวัดแรก (%)", "n_over_big": "จังหวัดที่เกิน 100,000 คน (จังหวัด)"}
PROV_TH = {"rank": "อันดับ", "province": "จังหวัด", "region": "ภาค",
           "people": "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)",
           "households": "ครัวเรือนสะสม (ครัวเรือน-ครั้ง)", "deaths": "ผู้เสียชีวิตสะสม (คน)",
           "agri_rai": "พื้นที่เกษตรเสียหายสะสม (ไร่)",
           "years": "จำนวนปีที่มีบันทึก (ปี)", "years_over_big": "ปีที่เกิน 100,000 คน (ปี)",
           "years_top10": "ปีที่ติด 10 อันดับแรกของปีนั้น (ปี)", "share": "สัดส่วนของทั้งประเทศ (%)",
           "cum_share": "สัดส่วนสะสม (%)", "death_per_100k": "ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ (คน)"}
GRP_TH = {"province": "จังหวัด", "region": "ภาค", "group": "กลุ่มความเสี่ยง (เกณฑ์ที่ทีมตั้งเอง)",
          "years": "จำนวนปีที่มีบันทึก (ปี)", "median_people": "ค่ากลางผู้ได้รับผลกระทบต่อปี (คน)",
          "total_people": "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)", "total_deaths": "ผู้เสียชีวิตสะสม (คน)",
          "total_agri": "พื้นที่เกษตรเสียหายสะสม (ไร่)"}
_PLAIN = ("ปี พ.ศ.", "อันดับ", "ลำดับ")


def _region_map() -> pd.Series:
    reg = D.table("province_region", "final")
    if reg.empty:
        return pd.Series(dtype=object)
    r = reg.set_index("province")["region"].astype(str)
    return r.where(~r.str.startswith("ไม่มี"), "ไม่ระบุภาค")


def clean(df: pd.DataFrame, names: dict | None = None) -> pd.DataFrame:
    """ทำหัวตารางให้สะอาดก่อนส่งออก: ชื่อไทยพร้อมหน่วย ปี/จังหวัด/ภาคขึ้นก่อน ไม่มีดัชนี
    ตัวเลขที่เป็นจำนวนนับเก็บเป็นจำนวนเต็ม (ไม่มี .0) ร้อยละ/อัตราปัด 2 ตำแหน่ง ค่าว่างคงเป็นค่าว่าง"""
    out = df.reset_index(drop=True).copy()
    if names:
        out = out[[k for k in names if k in out.columns]].rename(columns=names)
    if _thai_columns is not None:
        out = _thai_columns(out)
    else:
        first = [c for c in ("ปี พ.ศ.", "อันดับ", "ลำดับ", "จังหวัด", "ภาค") if c in out.columns]
        out = out[first + [c for c in out.columns if c not in first]]
    for c in out.columns:
        s_ = out[c]
        if not pd.api.types.is_numeric_dtype(s_) or pd.api.types.is_bool_dtype(s_):
            continue
        v = s_.dropna()
        if len(v) and np.allclose(v, np.round(v)):
            out[c] = s_.round().astype("Int64")
        else:
            out[c] = s_.round(2)
    return out


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


@st.cache_data(show_spinner=False)
def build_tables() -> dict:
    """ตารางทั้งหมดที่ส่งออก {ชื่อไฟล์: (ชื่อชีต, คำอธิบาย, ตาราง)} คำนวณจากตารางมาตรฐานตอนเปิดหน้า"""
    m = D.master()
    regm = _region_map()
    y = M.yearly(m).reset_index().rename(columns={"year": "ปี พ.ศ."})
    y = clean(y[["ปี พ.ศ."] + [k for k in YEAR_TH if k in y.columns]].rename(columns=YEAR_TH))
    p = M.provinces(m).reset_index()
    p["region"] = p["province"].map(regm)
    p = clean(p, PROV_TH)
    s, cut = M.groups(m)
    s["region"] = s["province"].map(regm)
    s = clean(s.sort_values(["group", "total_people"], ascending=[True, False]), GRP_TH)
    std = m.assign(region=m["province"].map(regm)).sort_values(["year", "province"])
    std = clean(std, STD_TH)
    fr = pd.DataFrame([{"ลำดับ": i, "ปัญหาที่พบ": f["problem"], "หลักฐาน": f["evidence"],
                        "แปลว่าอะไร": f["meaning"], "ทางเลือกที่เทียบ": " / ".join(f["options"]),
                        "ทางที่เสนอ (ข้อเสนอของทีม)": f["proposed"], "ผลกระทบ": f.get("impact", ""),
                        "ความมั่นใจ": f.get("certainty", ""), "ผู้รับผิดชอบ (เสนอ)": f.get("owner", ""),
                        "กรอบเวลา": f.get("timeframe", ""), "ติดตามผล (KPI)": f["kpi"]}
                       for i, f in enumerate(F.ranked(), 1)])
    return {
        "master_province_year": ("ตารางมาตรฐาน", "ตารางหลัก 1 แถว = 1 จังหวัดใน 1 ปี (ค่าว่าง = ไม่มีตัวเลข ไม่ใช่ 0)",
                                 std),
        "yearly_totals": ("ยอดรวมรายปี", "ยอดรวมและตัวชี้วัดต่อยอดของแต่ละปี", y),
        "province_cumulative": ("สะสมรายจังหวัด", "ยอดสะสม 7 ปี อันดับ และสัดส่วนของทุกจังหวัด", p),
        "top10_people": ("Top 10", "10 จังหวัดที่ผู้ได้รับผลกระทบสะสมสูงสุด", p.head(10)),
        "risk_groups": ("กลุ่มความเสี่ยง", f"จังหวัดแบ่ง 4 กลุ่มตามความถี่ (>= {M.FREQ_CUT} ปี) x ความรุนแรง "
                        f"(ค่ากลาง >= {cut:,.0f} คน)", s),
        "data_dictionary": ("พจนานุกรมข้อมูล", "ความหมาย ชนิด หน่วย ของทุกคอลัมน์", D.table("data_dictionary", "final")),
        "data_quality_summary": ("สรุปคุณภาพข้อมูล", "ผลวัดคุณภาพข้อมูลแต่ละด้าน",
                                 D.table("data_quality_summary", "final")),
        "findings": ("ปัญหาและแนวทาง", "ข้อค้นพบทุกข้อ พร้อมผู้รับผิดชอบ กรอบเวลา และ KPI", fr),
    }


@st.cache_data(show_spinner=False)
def build_excel(stamp: str) -> bytes:
    tabs = build_tables()
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as xw:
        info = pd.DataFrame([
            {"หัวข้อ": "ชื่อชุดข้อมูล", "ค่า": "GD027_Flood_Stat2562-2568 กรมป้องกันและบรรเทาสาธารณภัย"},
            {"หัวข้อ": "ช่วงข้อมูล", "ค่า": D.PERIOD},
            {"หัวข้อ": "ประมวลผลล่าสุด", "ค่า": stamp},
            {"หัวข้อ": "หมายเหตุ", "ค่า": "ช่องว่าง = ไม่มีตัวเลขในไฟล์ต้นทาง ไม่ใช่ 0"},
            {"หัวข้อ": "คอลัมน์ในตารางมาตรฐาน", "ค่า": STD_NOTE},
        ] + [{"หัวข้อ": f"ชีต {sh}", "ค่า": f"{desc} ({len(df):,} แถว)"} for sh, desc, df in tabs.values()])
        info.to_excel(xw, sheet_name="อ่านก่อน", index=False)
        wb = xw.book
        f_int, f_dec = wb.add_format({"num_format": "#,##0"}), wb.add_format({"num_format": "#,##0.00"})
        f_head = wb.add_format({"bold": True, "bg_color": "#0C447C", "font_color": "#FFFFFF", "border": 1,
                                "text_wrap": True, "valign": "vcenter"})
        for sh, _, df in tabs.values():
            df.to_excel(xw, sheet_name=sh[:31], index=False)
            ws = xw.sheets[sh[:31]]
            ws.freeze_panes(1, 0)
            for j, col in enumerate(df.columns):
                ws.write(0, j, col, f_head)
                w = max(len(str(col)), int(df[col].astype(str).str.len().quantile(0.9)) if len(df) else 8)
                fmt = None
                if pd.api.types.is_numeric_dtype(df[col]) and str(col) not in _PLAIN:
                    fmt = f_int if pd.api.types.is_integer_dtype(df[col]) else f_dec
                ws.set_column(j, j, min(max(w + 2, 10), 60), fmt)
            if len(df):
                ws.autofilter(0, 0, len(df), len(df.columns) - 1)
        xw.sheets["อ่านก่อน"].set_column(0, 0, 22)
        xw.sheets["อ่านก่อน"].set_column(1, 1, 90)
    return buf.getvalue()


def _tbl_html(df: pd.DataFrame) -> str:
    head = "".join(f"<th>{_html.escape(str(c))}</th>" for c in df.columns)
    body = []
    for _, r in df.iterrows():
        cells = []
        for col, v in zip(df.columns, r):
            if v is None or v is pd.NA or (isinstance(v, (float, np.floating)) and np.isnan(v)):
                cells.append("<td class='n'>ว่าง</td>")
            elif isinstance(v, (int, np.integer)) and not isinstance(v, bool):
                cells.append(f"<td class='n'>{v}</td>" if str(col) in _PLAIN else f"<td class='n'>{v:,}</td>")
            elif isinstance(v, (float, np.floating)):
                cells.append(f"<td class='n'>{v:,.0f}</td>" if float(v).is_integer() else f"<td class='n'>{v:,.2f}</td>")
            else:
                cells.append(f"<td>{_html.escape(str(v))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


YEAR_PRINT = ["ปี พ.ศ.", "จังหวัดที่มีบันทึก (จังหวัด)", "ผู้ได้รับผลกระทบ (คน-ครั้ง)", "ผู้ได้รับผลกระทบ (ครัวเรือน)",
              "ผู้เสียชีวิต (คน)", "พื้นที่เกษตรเสียหาย (ไร่)"]
TOP_PRINT = ["อันดับ", "จังหวัด", "ภาค", "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)", "จำนวนปีที่มีบันทึก (ปี)",
             "สัดส่วนของทั้งประเทศ (%)", "สัดส่วนสะสม (%)"]


def _pick(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    """เลือกคอลัมน์ตามชื่อ (ไม่ใช้ตำแหน่ง) คอลัมน์ที่ไม่มีข้ามไป"""
    return df[[c for c in cols if c in df.columns]]


@st.cache_data(show_spinner=False)
def build_print_html(stamp: str) -> str:
    n = D.headline_numbers()
    ctx = F.context()
    tabs = build_tables()
    ranked = F.ranked()
    kp = [("ผู้ได้รับผลกระทบรวม 7 ปี", f"{n['people']:,.0f}", "คน-ครั้ง (คนเดิมที่ท่วมหลายปีถูกนับซ้ำ)"),
          ("ผู้เสียชีวิตรวม", f"{n['deaths']:,.0f}", "คน"),
          ("พื้นที่การเกษตรเสียหายรวม", f"{n['agri']:,.0f}", "ไร่ (นิยามเปลี่ยนตั้งแต่ปี 2566)"),
          ("จังหวัดที่ครอบคลุม 80%", f"{ctx['n80']}", f"จาก {ctx['n_prov']} จังหวัด รวม {ctx['c80']:.1f}%"),
          ("กลุ่มซ้ำซากและรุนแรง", f"{ctx['g_n']}", f"จังหวัด รวม {ctx['g_share']:.1f}% ของผู้ได้รับผลกระทบ"),
          ("เงินช่วยเหลือภาคเกษตร (ค่าประมาณ)", f"{ctx['money_main'] / 1e6:,.0f}", "ล้านบาทต่อปี เฉลี่ย 2562-2566")]
    cards = "".join(f"<div class='k'><div class='l'>{_html.escape(a)}</div><div class='v'>{b}</div>"
                    f"<div class='u'>{_html.escape(u)}</div></div>" for a, b, u in kp)
    summ = "".join(f"<p>{_html.escape(s)}</p>" for s in D.exec_summary() if s.strip())
    finds = "".join(
        f"<div class='f'><h3>{i}. {_html.escape(f['problem'])}</h3>"
        f"<p><b>ผลกระทบ</b> {f.get('impact', '-')} · <b>ความมั่นใจ</b> {f.get('certainty', '-')}</p>"
        f"<p><b>หลักฐาน</b> {_html.escape(f['evidence'])}</p>"
        f"<p><b>แปลว่าอะไร</b> {_html.escape(f['meaning'])}</p>"
        f"<p><b>ทางที่เสนอ (ข้อเสนอของทีม)</b> {_html.escape(f['proposed'])}</p>"
        f"<p><b>ผู้รับผิดชอบ / กรอบเวลา</b> {_html.escape(f.get('owner') or '-')} · "
        f"{_html.escape(f.get('timeframe') or '-')}</p>"
        f"<p><b>ติดตามผล</b> {_html.escape(f['kpi'])}</p></div>" for i, f in enumerate(ranked, 1))
    head = D.headline()
    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8">
<title>สรุปผลวิเคราะห์น้ำท่วมประเทศไทย {D.PERIOD}</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;600;700&display=swap');
body{{font-family:'IBM Plex Sans Thai','Noto Sans Thai',Tahoma,sans-serif;color:#10243D;margin:28px;line-height:1.65;font-size:14px}}
h1{{color:#0C447C;margin:0 0 4px;font-size:24px}} h2{{color:#0C447C;border-bottom:2px solid #1B74B0;padding-bottom:4px;margin-top:26px;font-size:18px}}
h3{{margin:0 0 4px;font-size:15px}} .meta{{color:#4F6478;font-size:12.5px}}
.lead{{background:#EEF5FB;border-left:6px solid #1B74B0;padding:10px 14px;font-size:16px;font-weight:600}}
.ks{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}} .k{{border:1px solid #c9d8e6;border-top:4px solid #1B74B0;border-radius:8px;padding:8px 12px}}
.k .l{{color:#4F6478;font-size:12.5px}} .k .v{{font-size:22px;font-weight:700}} .k .u{{color:#4F6478;font-size:12px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}} th,td{{border:1px solid #c9d8e6;padding:4px 8px;text-align:left}} th{{background:#EEF5FB}}
td.n{{text-align:right}} .f{{border:1px solid #c9d8e6;border-radius:8px;padding:8px 12px;margin:8px 0;page-break-inside:avoid}} .f p{{margin:2px 0}}
@media print{{body{{margin:10mm}} .noprint{{display:none}} h2{{page-break-after:avoid}}}}
</style></head><body>
<p class="noprint meta">กด Ctrl+P (หรือ Cmd+P) แล้วเลือก "บันทึกเป็น PDF" เพื่อได้ไฟล์ PDF</p>
<h1>สรุปผลวิเคราะห์สถานการณ์และพื้นที่เสี่ยงภัยน้ำท่วมของประเทศไทย</h1>
<div class="meta">ข้อมูล GD027_Flood_Stat2562-2568 กรม ปภ. · {D.PERIOD} · ประมวลผลข้อมูล {stamp} ·
ตารางมาตรฐาน {n['rows']:,} แถว {n['provinces']} จังหวัด · พิมพ์จากแดชบอร์ดเมื่อ {_th(dt.datetime.now())}</div>
{f'<p class="lead">{_html.escape(head)}</p>' if head else ''}
<h2>ตัวเลขสำคัญ</h2><div class="ks">{cards}</div>
<h2>บทสรุปสำหรับผู้บริหาร</h2>{summ or '<p>ยังไม่มีไฟล์บทสรุป</p>'}
<h2>ยอดรวมรายปี</h2>{_tbl_html(_pick(tabs['yearly_totals'][2], YEAR_PRINT))}
<h2>10 จังหวัดที่ผู้ได้รับผลกระทบสะสมสูงสุด</h2>{_tbl_html(_pick(tabs['top10_people'][2], TOP_PRINT))}
<h2>ปัญหาที่พบและแนวทาง ({len(ranked)} ข้อ เรียงตามผลกระทบ x ความมั่นใจ)</h2>{finds}
<h2>ข้อจำกัดสำคัญ</h2>
<p>ยอดสะสมเป็นคน-ครั้ง · ไม่มีจำนวนประชากรรายจังหวัด · ปี 2567 มี {ctx['n_blank67']} จาก {ctx['n_rec67']} จังหวัดไม่มีตัวเลขผู้ได้รับผลกระทบ ·
นิยามพื้นที่เกษตรเปลี่ยนตั้งแต่ปี 2566 · เงินช่วยเหลือเป็นค่าประมาณขั้นสูง ไม่ใช่ยอดจ่ายจริง · ข้อเสนอทุกข้อเป็นของทีม</p>
</body></html>"""


# ---------------------------------------------------------------- ข้อมูลเวอร์ชัน
mp = D.FINAL / "master_province_year.csv"
stamp = _th(dt.datetime.fromtimestamp(mp.stat().st_mtime)) if mp.exists() else "-"
tabs = build_tables()
m = D.master()

ui.hero(
    kicker=f"ส่งออกข้อมูล · {D.PERIOD}",
    lead=f"ดาวน์โหลดทุกตารางได้ในที่เดียว: Excel {len(tabs)} ชีต, CSV แยกตาราง และสรุปแบบพิมพ์ได้",
    sub=f"ประมวลผลข้อมูลล่าสุด {stamp} · ตัวเลขในไฟล์ตรงกับตัวเลขบนเว็บ เพราะคำนวณจากตารางเดียวกัน",
)
ui.filters(PAGE)

ui.kpis([
    dict(label="ช่วงข้อมูล", value="7 ปี", unit=D.PERIOD, tag="ค่าจริง", color="water"),
    dict(label="ตารางมาตรฐาน", value=ui.num(len(m)), unit="แถว (จังหวัด-ปี)", tag="คำนวณ",
         compare=f"{m['province'].nunique()} จังหวัด · {m.shape[1]} คอลัมน์", color="teal"),
    dict(label="ตารางที่ส่งออกได้", value=ui.num(len(tabs)), unit="ตาราง", tag="คำนวณ",
         compare=f"รวม {sum(len(t[2]) for t in tabs.values()):,} แถว", color="violet"),
    dict(label="ประมวลผลล่าสุด", value=stamp.split(" ")[0], unit=f"เวลา {' '.join(stamp.split(' ')[1:])}",
         tag="ค่าจริง", compare="เวลาแก้ไขไฟล์ final/master_province_year.csv", color="amber"),
], per_row=4)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น
_n_blank = int(m["people"].isna().sum())
_tot_rows = sum(len(t[2]) for t in tabs.values())
ui.brief(
    "ถ้าจะเอาข้อมูลไปใช้ต่อ ควรโหลดไฟล์ไหน",
    f"โหลด Excel ไฟล์เดียวได้ครบ {len(tabs)} ตาราง ({_tot_rows:,} แถว) หรือเลือก CSV ทีละตาราง "
    f"ทุกไฟล์ใช้หัวคอลัมน์ภาษาไทยพร้อมหน่วย และตัวเลขตรงกับบนเว็บ",
    [("เด่น", f"ตารางมาตรฐาน {len(m):,} แถว",
      f"1 แถว = 1 จังหวัดใน 1 ปี · {m['province'].nunique()} จังหวัด · มีคอลัมน์ภาคให้แล้ว", "ตารางข้อมูล"),
     ("ต้องระวัง", "ช่องว่างไม่ใช่ 0",
      f"ผู้ได้รับผลกระทบว่าง {_n_blank} จังหวัด-ปี ถ้าเปิดใน Excel แล้วรวมยอด อย่าเติม 0 เอง", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "ลองไฟล์ตัวอย่างเล็กก่อน",
      "ไฟล์ตัวอย่าง 20 แถวด้านล่างใช้ทดสอบว่าโปรแกรมเปิดภาษาไทยได้ถูกต้อง ก่อนโหลดไฟล์เต็ม", "คู่มือย่อ")],
    tag="คำนวณ")

# ---------------------------------------------------------------- 0) ไฟล์ตัวอย่างเล็ก
st.markdown("## ไฟล์ตัวอย่างเล็กสำหรับทดสอบเร็ว")
sample = tabs["master_province_year"][2].head(20)
s1, s2 = st.columns([1, 2])
with s1:
    st.download_button(f"ดาวน์โหลดไฟล์ตัวอย่าง ({len(sample)} แถว, CSV)", csv_bytes(sample),
                       file_name="flood_sample_20rows.csv", mime="text/csv", width="stretch",
                       key="dl_csv_sample", help="20 แถวแรกของตารางมาตรฐาน หัวคอลัมน์ภาษาไทย บันทึกแบบ UTF-8 พร้อม BOM")
with s2:
    st.markdown(f"20 แถวแรกของตารางมาตรฐาน (ปี {sample['ปี พ.ศ.'].min()} · {len(sample.columns)} คอลัมน์ "
                "หัวภาษาไทยพร้อมหน่วย) ไฟล์เล็ก เปิดได้ทันที ใช้เช็กว่า Excel หรือโปรแกรมของคุณอ่านภาษาไทยและตัวเลขถูกต้อง")
with st.expander("ดูตัวอย่าง 20 แถว และความหมายคอลัมน์", expanded=False):
    ui.table(sample, height=320)
    st.caption(STD_NOTE)

# ---------------------------------------------------------------- 1) Excel
st.markdown("## 1) ไฟล์ Excel รวมทุกตาราง")
e1, e2 = st.columns([1, 2])
with e1:
    try:
        st.download_button("ดาวน์โหลด Excel (ทุกชีต)", build_excel(stamp),
                           file_name=f"flood_th_2562-2568_{stamp.split(' ')[0].replace('/', '-')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", width="stretch", key="dl_xlsx_all")
    except Exception as e:   # เครื่องที่ไม่มี xlsxwriter ยังใช้ CSV ได้
        st.warning(f"สร้างไฟล์ Excel ไม่ได้บนเครื่องนี้ ({type(e).__name__}) ใช้ปุ่ม CSV ด้านล่างแทน")
with e2:
    st.markdown("ชีตแรกชื่อ **อ่านก่อน** บอกที่มา ช่วงปี วันที่ประมวลผล และคำอธิบายทุกชีต "
                "ช่องว่างในไฟล์คือ **ไม่มีตัวเลข** ไม่ใช่ 0")

# ---------------------------------------------------------------- 2) CSV ทีละตาราง
st.markdown("## 2) CSV ทีละตาราง")
st.caption("บันทึกแบบ UTF-8 พร้อม BOM เปิดด้วย Excel แล้วภาษาไทยไม่เพี้ยน")
items = list(tabs.items())
for i in range(0, len(items), 4):
    cols = st.columns(4)
    for col, (fname, (sh, desc, df)) in zip(cols, items[i:i + 4]):
        with col:
            st.download_button(f"{sh} ({len(df):,} แถว)", csv_bytes(df),
                               file_name=f"{fname}.csv", mime="text/csv", width="stretch",
                               key=f"dl_csv_{fname}", help=desc)

# ---------------------------------------------------------------- 3) สรุปแบบพิมพ์
st.markdown("## 3) สรุปแบบพิมพ์ได้ (ทำเป็น PDF)")
p1, p2 = st.columns([1, 2])
with p1:
    st.download_button("ดาวน์โหลดสรุปแบบพิมพ์ (HTML)", build_print_html(stamp).encode("utf-8"),
                       file_name="flood_summary_print.html", mime="text/html", width="stretch",
                       key="dl_print_html")
with p2:
    st.markdown("ไฟล์มีตัวเลขสำคัญ บทสรุปผู้บริหาร ยอดรายปี Top 10 และปัญหาพร้อมแนวทางทุกข้อ "
                "**วิธีทำเป็น PDF:** เปิดไฟล์ด้วยเบราว์เซอร์ กด Ctrl+P แล้วเลือก \"บันทึกเป็น PDF\"")

# ---------------------------------------------------------------- บัญชีไฟล์
st.markdown("## รายการไฟล์ที่ดาวน์โหลดได้")
lst = pd.DataFrame(
    [{"ไฟล์": "flood_th_2562-2568_*.xlsx", "เนื้อหา": f"รวมทุกตาราง {len(tabs) + 1} ชีต (รวมชีตอ่านก่อน)",
      "จำนวนแถว": sum(len(t[2]) for t in tabs.values())}]
    + [{"ไฟล์": f"{k}.csv", "เนื้อหา": f"{sh}: {desc}", "จำนวนแถว": len(df)} for k, (sh, desc, df) in tabs.items()]
    + [{"ไฟล์": "flood_sample_20rows.csv", "เนื้อหา": "ตัวอย่าง 20 แถวแรกของตารางมาตรฐาน (ทดสอบเร็ว)",
        "จำนวนแถว": len(sample)}]
    + [{"ไฟล์": "flood_summary_print.html", "เนื้อหา": "สรุปแบบพิมพ์ได้ (ตัวเลขสำคัญ บทสรุป ข้อค้นพบ)",
        "จำนวนแถว": float("nan")}])
ui.table(lst, height=420)
st.caption("จำนวนแถวของไฟล์ HTML แสดงเป็น ว่าง เพราะไม่ใช่ตาราง")

with st.expander("ข้อมูลเวอร์ชันและบัญชีไฟล์ทั้งโปรเจกต์ (manifest)"):
    ver = pd.DataFrame([
        {"รายการ": "ชุดข้อมูลต้นทาง", "ค่า": "GD027_Flood_Stat2562-2568 (7 ไฟล์) กรม ปภ."},
        {"รายการ": "ช่วงข้อมูล", "ค่า": D.PERIOD},
        {"รายการ": "ประมวลผลล่าสุด (ตารางมาตรฐาน)", "ค่า": stamp},
        {"รายการ": "ตารางมาตรฐาน", "ค่า": f"{len(m):,} แถว · {m.shape[1]} คอลัมน์ · {m['province'].nunique()} จังหวัด"},
        {"รายการ": "ค่าว่างผู้ได้รับผลกระทบ (จังหวัด-ปี)", "ค่า": f"{int(m['people'].isna().sum())} แถว (ไม่นับเป็น 0)"},
    ])
    ui.table(ver, height=260)
    man = D.table("manifest", "final")
    if len(man):
        st.markdown(f"**บัญชีไฟล์ที่โน้ตบุ๊กสร้าง ({len(man)} ไฟล์)**")
        ui.table(man, height=320)

st.markdown("## ไปต่อ")
l1, l2 = st.columns(2)
with l1:
    ui.link("ตารางข้อมูล", "ดูตารางและค้นหาก่อนดาวน์โหลด")
with l2:
    ui.link("คู่มือย่อ", "อ่านคู่มือการใช้เว็บ")
