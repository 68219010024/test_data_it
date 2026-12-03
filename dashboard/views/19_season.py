"""หน้า 19: ช่วงเวลา — น้ำท่วมเกิดเดือนไหน ควรเตรียมพร้อมเมื่อไร (ใช้ข้อมูลที่มีวันที่เกิดเหตุเท่านั้น)

ระดับของแถวต่างกันตามปี (อำเภอ/เหตุการณ์ อำเภอ/เขต หมู่บ้าน/เหตุการณ์) จำนวนเหตุการณ์จึงเทียบข้ามปีตรง ๆ ไม่ได้
ทุกกราฟในหน้านี้จึงใช้ "สัดส่วนภายในปี" (เดือนนั้นคิดเป็นกี่ % ของเหตุการณ์ทั้งปี)
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current, plotly_layout

PAGE = "ช่วงเวลา"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

se = D.table("season_month_year", "final")
if se.empty:
    ui.hero(kicker="ช่วงเวลา", lead="ไม่พบไฟล์ข้อมูลรายเดือน (final/season_month_year.csv)")
    st.stop()

se = se.dropna(subset=["month"]).copy()
se["month"] = se["month"].astype(int)
SY = sorted(se["year"].unique().tolist())
NO_DATE = [y for y in D.YEARS if y not in SY]
MON = list(range(1, 13))
c = current()


def share_matrix(col: str) -> pd.DataFrame:
    """ปี x เดือน: % ภายในปี ปีที่ไม่มีตัวเลขคอลัมน์นั้นเลยจะถูกตัดออก (ว่างไม่ใช่ศูนย์)
    เดือนที่ไม่มีแถวในปีที่มีข้อมูล = ไม่มีเหตุการณ์ที่บันทึกในเดือนนั้น จึงนับเป็น 0%"""
    piv = se.pivot_table(index="year", columns="month", values=col, aggfunc=lambda s: s.sum(min_count=1))
    piv = piv.reindex(index=SY, columns=MON)
    has = se.groupby("year")[col].apply(lambda s: s.notna().any()).reindex(SY)
    piv = piv.loc[has[has].index]
    piv = piv.fillna(0)
    return piv.div(piv.sum(axis=1).replace(0, np.nan), axis=0) * 100


def best_window(avg: pd.Series, k: int = 3) -> tuple:
    """ช่วง k เดือนติดกันที่สัดส่วนรวมสูงสุด (วนข้ามปีได้ เช่น พ.ย.-ม.ค.)"""
    vals = avg.reindex(MON).fillna(0).tolist()
    best, start = -1.0, 1
    for i in range(12):
        s = sum(vals[(i + j) % 12] for j in range(k))
        if s > best:
            best, start = s, i + 1
    months = [((start - 1 + j) % 12) + 1 for j in range(k)]
    return months, best


def mname(ms) -> str:
    return " ".join(M.MONTHS_TH[m - 1] for m in ms)


ev = share_matrix("events")
avg = ev.mean(axis=0)
win, win_share = best_window(avg)
prep = ((win[0] - 2) % 12) + 1          # เตรียมให้เสร็จก่อนเริ่มช่วงเสี่ยง 1 เดือน
top3 = avg.sort_values(ascending=False).head(3)
half = avg.reindex(MON)
h2 = float(half.loc[7:12].sum())

ui.hero(
    kicker=f"ช่วงเวลา · ปีที่มีวันที่เกิดเหตุ {SY[0]}-{SY[-1]} ({len(SY)} ปี)",
    lead=(f"เหตุการณ์น้ำท่วมกระจุกช่วง {mname(win)} รวมเฉลี่ย {win_share:.0f}% ของทั้งปี "
          f"ควรเตรียมพร้อมให้เสร็จภายในเดือน{M.MONTHS_TH[prep - 1]}"),
    sub="เทียบเป็นสัดส่วนภายในปีเท่านั้น เพราะแต่ละปีบันทึกแถวคนละระดับ (อำเภอ/หมู่บ้าน)",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น
_pk = ev.idxmax(axis=1)
_in_win = int(sum(int(v) in win for v in _pk))
_lo_m = int(avg.reindex(MON).fillna(0).idxmin())
ui.brief(
    "น้ำท่วมเกิดเดือนไหนมากที่สุด และควรเตรียมพร้อมเมื่อไร",
    f"เฉลี่ยจาก {len(SY)} ปีที่มีวันที่เกิดเหตุ ช่วง {mname(win)} รวม {win_share:.0f}% ของเหตุการณ์ทั้งปี "
    f"จึงควรเตรียมพร้อมให้เสร็จภายในเดือน{M.MONTHS_TH[prep - 1]}",
    [("เด่น", f"ฤดูเสี่ยงคือ {mname(win)}",
      f"เดือนสูงสุดของแต่ละปีตกอยู่ในช่วงนี้ {_in_win} จาก {len(SY)} ปี · ครึ่งปีหลังรวม {h2:.0f}%", "แนวโน้ม 7 ปี"),
     ("ต้องระวัง", "ห้ามเทียบจำนวนเหตุการณ์ข้ามปี",
      "แต่ละปีบันทึกแถวคนละระดับ (อำเภอ/หมู่บ้าน) ใช้ได้แค่สัดส่วนภายในปี"
      + (f" · ปี {', '.join(map(str, NO_DATE))} ไม่มีวันที่เกิดเหตุ" if NO_DATE else ""), "คุณภาพข้อมูล"),
     ("ควรทำ", f"ตรวจอุปกรณ์ให้เสร็จก่อน{M.MONTHS_TH[win[0] - 1]}",
      f"ตรวจเครื่องสูบน้ำ ระบบเตือนภัย และคลังสำรองในช่วงเดือนที่เสี่ยงต่ำ เช่น{M.MONTHS_TH[_lo_m - 1]} "
      f"ให้เสร็จภายใน{M.MONTHS_TH[prep - 1]}", "ปัญหาและแนวทาง")],
    tag="คำนวณ")

st.markdown(
    f'<div class="fd-note"><b>ข้อควรระวังก่อนอ่านหน้านี้</b> แต่ละปีกรม ปภ. บันทึกแถวคนละระดับ '
    f'(เช่น ระดับอำเภอในบางปี ระดับหมู่บ้านในบางปี) ปีที่บันทึกละเอียดจะมีจำนวนแถวมากกว่าเป็นสิบเท่า '
    f'ทั้งที่น้ำไม่ได้ท่วมมากกว่าเป็นสิบเท่า จึง<b>ห้ามเทียบจำนวนเหตุการณ์ข้ามปี</b> หน้านี้ใช้ '
    f'<b>สัดส่วนภายในปี</b> เท่านั้น · ปีที่ไม่มีวันที่เกิดเหตุ: {", ".join(map(str, NO_DATE)) or "ไม่มี"}</div>',
    unsafe_allow_html=True)

ui.kpis([
    dict(label="ช่วง 3 เดือนที่เกิดถี่ที่สุด", value=mname(win), unit=f"รวม {win_share:.0f}% ของทั้งปี",
         tag="คำนวณ", color="danger"),
    dict(label="ควรเตรียมพร้อมให้เสร็จ", value=M.MONTHS_TH[prep - 1], unit="1 เดือนก่อนเข้าช่วงเสี่ยง",
         tag="ข้อเสนอของทีม", color="teal"),
    dict(label="ครึ่งปีหลัง (ก.ค.-ธ.ค.)", value=f"{h2:.0f}%", unit="ของเหตุการณ์เฉลี่ยต่อปี", tag="คำนวณ",
         color="water"),
    dict(label="ปีที่ใช้ได้", value=f"{len(SY)} จาก {len(D.YEARS)}", unit="ปี (มีวันที่เกิดเหตุ)",
         tag="คำนวณ", compare=f"ไม่มีวันที่: {', '.join(map(str, NO_DATE))}" if NO_DATE else "", color="amber"),
])

# ---------------------------------------------------------------- ตารางสี ปี x เดือน
basis = st.radio("นับจาก", ["จำนวนเหตุการณ์", "จำนวนผู้ได้รับผลกระทบ"], horizontal=True, key="s19_basis",
                 help="จำนวนผู้ได้รับผลกระทบบอกว่าเดือนไหนคนเดือดร้อนมาก ส่วนจำนวนเหตุการณ์บอกว่าเดือนไหนเกิดบ่อย")
col = "events" if basis == "จำนวนเหตุการณ์" else "people"
mat = ev if col == "events" else share_matrix("people")
dropped = [y for y in SY if y not in mat.index]
ui.question("แต่ละปี น้ำท่วมเกิดเดือนไหนมากที่สุด",
            f"เฉลี่ยทุกปี 3 เดือนที่{'เกิดถี่' if col == 'events' else 'คนเดือดร้อนมาก'}ที่สุดคือ "
            f"{mname(sorted(mat.mean().sort_values(ascending=False).head(3).index))}")
txt = np.vectorize(lambda v: f"{v:.0f}%" if v >= 0.5 else ("<1%" if v > 0 else "0"), otypes=[str])(mat.values)
fig = C.heat(mat.values, M.MONTHS_TH, [str(y) for y in mat.index], "สัดส่วนภายในปี (%)",
             height=max(280, 48 * len(mat) + 100), text=txt,
             hover="ปี %{y} เดือน %{x}<br>%{z:.1f}% ของทั้งปี<extra></extra>")
fig.update_xaxes(title_text="เดือน")
fig.update_yaxes(title_text="ปี พ.ศ.")
C.show(fig)
peak_by_year = mat.idxmax(axis=1)
ui.explain(
    what=f"แต่ละแถวรวมกันได้ 100% ช่องเข้มคือเดือนที่{'เกิดเหตุการณ์' if col == 'events' else 'คนเดือดร้อน'}มากในปีนั้น "
         f"เดือนสูงสุดของแต่ละปี: " + " · ".join(f"{y} {M.MONTHS_TH[m - 1]}" for y, m in peak_by_year.items()),
    so_what="ช่วงที่เข้มซ้ำกันทุกปีคือฤดูน้ำท่วมของประเทศ ส่วนเดือนสูงสุดที่เลื่อนไปมาเล็กน้อยสะท้อนว่าฝนแต่ละปีมาเร็วช้าต่างกัน",
    now_what=f"ใช้ช่วง {mname(win)} เป็นช่วงเฝ้าระวังสูงสุด และเผื่อเดือนก่อนหน้าไว้สำหรับปีที่ฝนมาเร็ว",
    n=int(se.loc[se["year"].isin(mat.index), col].notna().sum()), period=f"ปี {', '.join(map(str, mat.index))}",
    limit="เทียบได้เฉพาะภายในปี · ช่อง 0 = ไม่มีเหตุการณ์ที่บันทึกวันที่ในเดือนนั้น"
          + (f" · ปี {', '.join(map(str, dropped))} ไม่มีจำนวนคนรายแถว จึงไม่แสดงเมื่อนับจากผู้ได้รับผลกระทบ (ว่างไม่ใช่ศูนย์)"
             if dropped else ""))

# ---------------------------------------------------------------- เฉลี่ยรายเดือน + จุดของแต่ละปี
avg_b = mat.mean(axis=0).reindex(MON)
ui.question("โดยเฉลี่ย เดือนไหนเสี่ยงที่สุด และแต่ละปีแกว่งแค่ไหน",
            f"สูงสุดคือ{M.MONTHS_TH[int(avg_b.idxmax()) - 1]} เฉลี่ย {avg_b.max():.0f}% ของทั้งปี")
fig2 = go.Figure()
inwin = [m in win for m in MON]
fig2.add_trace(go.Bar(x=M.MONTHS_TH, y=avg_b.values, name="ค่าเฉลี่ยของทุกปี",
                      marker=dict(color=[c["danger"] if w else c["water"] for w in inwin]),
                      text=[f"{v:.0f}%" for v in avg_b.values], textposition="outside",
                      textfont=dict(size=11, color=c["muted"]),
                      hovertemplate="%{x}<br>เฉลี่ย %{y:.1f}%<extra></extra>"))
fig2.add_trace(go.Scatter(x=[M.MONTHS_TH[m - 1] for y in mat.index for m in MON],
                          y=[mat.loc[y, m] for y in mat.index for m in MON],
                          customdata=[y for y in mat.index for _ in MON], mode="markers", name="แต่ละปี",
                          marker=dict(size=7, color=c["muted"], opacity=0.7, symbol="circle-open"),
                          hovertemplate="ปี %{customdata} %{x}<br>%{y:.1f}%<extra></extra>"))
fig2.update_layout(**plotly_layout(height=380, showlegend=True))
fig2.update_yaxes(title_text="สัดส่วนภายในปี (%)", rangemode="tozero")
fig2.update_xaxes(title_text="เดือน", type="category")
C.show(fig2)
ui.explain(
    what=f"แท่งสีแดงคือช่วง 3 เดือนติดกันที่รวมแล้วสูงสุด ({mname(win)}) จุดคือค่าของแต่ละปี "
         f"ครึ่งปีหลังรวมเฉลี่ย {float(avg_b.loc[7:12].sum()):.0f}%",
    so_what="ค่าเฉลี่ยบอกช่วงเสี่ยงหลัก ส่วนจุดที่กระจายมากในบางเดือนบอกว่าเดือนนั้นบางปีหนักมาก บางปีเบามาก",
    now_what=f"ตรวจเครื่องสูบน้ำ ระบบเตือนภัย และคลังสำรองให้เสร็จภายใน{M.MONTHS_TH[prep - 1]} "
             f"ก่อนเข้าช่วง{M.MONTHS_TH[win[0] - 1]}",
    n=len(mat), period=f"ปี {', '.join(map(str, mat.index))}",
    limit="ค่าเฉลี่ยของสัดส่วนรายปี ให้น้ำหนักทุกปีเท่ากัน ปีที่บันทึกละเอียดจึงไม่ครอบงำผล")
ui.how("วิธีคิด", f"""
1. ในแต่ละปี: สัดส่วนของเดือน = {'จำนวนเหตุการณ์' if col == 'events' else 'ผู้ได้รับผลกระทบ'}ในเดือนนั้น ÷ ทั้งปี × 100
2. เฉลี่ยสัดส่วนของแต่ละเดือนข้ามปี (ทุกปีมีน้ำหนักเท่ากัน)
3. หาช่วง 3 เดือนติดกันที่สัดส่วนรวมสูงสุด (นับวนข้ามสิ้นปีได้) แล้วเสนอให้เตรียมพร้อมเสร็จก่อนเริ่มช่วงนั้น 1 เดือน
   (ระยะ 1 เดือนเป็นเกณฑ์ที่ทีมตั้งเอง)
""")

# ---------------------------------------------------------------- ตารางรายปี: เดือนสูงสุด + ระดับของแถว
st.markdown("## สรุปรายปี และระดับของแถวที่ต่างกัน")
info = se.groupby("year").agg(level=("ระดับของแถว", "first"), rows=("rows_in_year", "first"),
                              no_date=("rows_outside_year_or_no_date", "first"),
                              events=("events", "sum")).reindex(SY)
rows = []
for y in D.YEARS:
    if y in SY:
        r = ev.loc[y]
        t3 = r.sort_values(ascending=False).head(3)
        rows.append({"ปี พ.ศ.": y, "มีวันที่เกิดเหตุ": "มี", "ระดับของแถว": info.loc[y, "level"],
                     "จำนวนแถวที่มีวันที่": int(info.loc[y, "rows"]),
                     "แถวไม่มีวันที่/อยู่นอกปี": int(info.loc[y, "no_date"]),
                     "เดือนที่เกิดถี่สุด": M.MONTHS_TH[int(r.idxmax()) - 1],
                     "สัดส่วนเดือนสูงสุด (%)": float(r.max()),
                     "3 เดือนแรก": mname(sorted(t3.index)), "3 เดือนแรกรวม (%)": float(t3.sum())})
    else:
        rows.append({"ปี พ.ศ.": y, "มีวันที่เกิดเหตุ": "ไม่มี", "ระดับของแถว": "-",
                     "จำนวนแถวที่มีวันที่": np.nan, "แถวไม่มีวันที่/อยู่นอกปี": np.nan,
                     "เดือนที่เกิดถี่สุด": "-", "สัดส่วนเดือนสูงสุด (%)": np.nan,
                     "3 เดือนแรก": "-", "3 เดือนแรกรวม (%)": np.nan})
yt = pd.DataFrame(rows)
ui.table(yt, height=330, fmt={"สัดส่วนเดือนสูงสุด (%)": "{:,.1f}", "3 เดือนแรกรวม (%)": "{:,.1f}",
                              "จำนวนแถวที่มีวันที่": "{:,.0f}", "แถวไม่มีวันที่/อยู่นอกปี": "{:,.0f}"})
ui.download(yt, "เดือนที่เกิดถี่รายปี")
ratio = info["rows"].max() / info["rows"].min() if info["rows"].min() else np.nan
ui.explain(
    what=f"จำนวนแถวต่อปีต่างกันถึง {ratio:,.0f} เท่า ({ui.num(info['rows'].min())} ถึง {ui.num(info['rows'].max())} แถว) "
         f"เพราะระดับของแถวเปลี่ยนจากอำเภอเป็นหมู่บ้าน · ปี {', '.join(map(str, NO_DATE))} ไม่มีวันที่เกิดเหตุเลย",
    so_what="ถ้าเทียบจำนวนแถวตรง ๆ จะเข้าใจผิดว่าน้ำท่วมเพิ่มขึ้นหลายสิบเท่า สัดส่วนภายในปีจึงเป็นวิธีที่ยุติธรรมกว่า",
    now_what="ขอให้หน่วยงานบันทึกวันที่เกิดเหตุทุกปีในระดับเดียวกัน เพื่อให้ดูแนวโน้มฤดูกาลข้ามปีได้",
    n=len(D.YEARS), period=D.PERIOD,
    limit="ปีที่ไม่มีวันที่ไม่ได้แปลว่าไม่มีน้ำท่วม แต่แปลว่าไฟล์ปีนั้นไม่มีคอลัมน์วันที่ให้ใช้")
st.markdown("**ตารางข้อมูลรายเดือนที่ใช้ (สัดส่วนภายในปี)**")
long = M.season_share(se)[["year", "month", "events", "share", "people", "ระดับของแถว"]].copy()
long["month"] = long["month"].map(lambda m: M.MONTHS_TH[int(m) - 1])
long.columns = ["ปี พ.ศ.", "เดือน", "จำนวนเหตุการณ์ (แถว)", "สัดส่วนภายในปี (%)", "ผู้ได้รับผลกระทบ (คน)", "ระดับของแถว"]
with st.expander("ดูตารางรายเดือนทั้งหมด"):
    ui.table(long, height=380, fmt={"สัดส่วนภายในปี (%)": "{:,.1f}"})
ui.download(long, "สัดส่วนรายเดือน")

# ------------------------------------------------------------ แยกรายภาค (ปี 2567 ปีเดียว)
sr = D.table("season_region_2567", "final")
if len(sr):
    ui.section("แต่ละภาคท่วมคนละเดือน (ปี 2567 ปีเดียว)",
               "ภาพรวมทั้งประเทศบังคับให้เตรียมพร้อมเดือนเดียวกันทุกภาค แต่ข้อมูลรายภาคแสดงว่าไม่ควร")
    hm = sr.pivot(index="region", columns="month", values="share_pct").reindex(columns=MON).fillna(0)
    fig = C.heat(hm.values, [M.MONTHS_TH[m - 1] for m in MON], hm.index.tolist(), "% ของบันทึกในภาค", height=300,
                 text=hm.round(0).astype(int).values)
    C.show(fig)
    peak = {r: int(hm.loc[r].idxmax()) for r in hm.index}
    ui.explain(
        " · ".join(f"{r} สูงสุดเดือน{M.MONTHS_TH[m - 1]} ({hm.loc[r, m]:.0f}%)" for r, m in peak.items()),
        "ภาคใต้ท่วมปลายปี ส่วนภาคอื่นท่วมกลางปี การกำหนดวันเตรียมพร้อมเดียวกันทั้งประเทศจึงผิดสำหรับบางภาค",
        "ให้แต่ละภาคกำหนดวันเตรียมของ คน และเงินสำรองตามเดือนของภาคตัวเอง",
        n=int(sr["rows"].sum()), period="พ.ศ. 2567",
        limit="ไฟล์ดิบมีทั้งภาคและวันที่เฉพาะปี 2567 จึงยืนยันรูปแบบนี้ได้ปีเดียว ควรเก็บข้อมูลภาค-เดือนของปีอื่นเพิ่มเพื่อยืนยัน")

ui.findings(F.build(["season"]))
