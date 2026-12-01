"""หน้า 14: ค่าผิดปกติ (ใช้ข้อมูลครบ 7 ปีเสมอ)

จังหวัด-ปีที่ผู้ได้รับผลกระทบสูงกว่าจังหวัดอื่นในปีเดียวกันมาก: กล่อง IQR รายปี ฮิสโตแกรม ตารางค่าผิดปกติ
เทียบ Z-score ผลทดสอบ Top 10 ถ้ากันค่าสูงออก การตัดสินใจ (เก็บและติดธง) และกฎความสมเหตุสมผล
ขอบเขต IQR คำนวณสดจากตารางมาตรฐาน และเทียบกับตารางที่โน้ตบุ๊กสร้างไว้
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import ui
from core.theme import current, plotly_layout

PAGE = "ค่าผิดปกติ"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

Z_CUT = 3.0   # |Z| เกินค่านี้ = ค่าผิดปกติแบบ Z-score (เกณฑ์ที่ใช้กันทั่วไป)

m = D.master()
c = current()
out_nb = D.table("eda3_outliers")
iqr_rep = D.table("iqr_report", "clean")
top_test = D.table("outlier_top10_test", "clean")
drc = D.table("domain_rule_check", "clean")

# ---------------------------------------------------------------- คำนวณ IQR และ Z รายปี (people)
rows = []
for y, g in m.dropna(subset=["people"]).groupby("year"):
    v = g["people"]
    q1, q3 = v.quantile(0.25), v.quantile(0.75)
    iqr = q3 - q1
    up = q3 + 1.5 * iqr
    mu, sd = v.mean(), v.std(ddof=0)
    gg = g.assign(q1=q1, q3=q3, upper=up, z=(v - mu) / sd if sd else np.nan)
    rows.append(gg)
P = pd.concat(rows)
P["iqr_out"] = P["people"] > P["upper"]
P["z_out"] = P["z"].abs() > Z_CUT
P["times"] = P["people"] / P["upper"].replace(0, np.nan)
OUT = P[P["iqr_out"]].sort_values("times", ascending=False)
n_out, n_all = len(OUT), len(P)
share_people = OUT["people"].sum() / P["people"].sum() * 100
mx = OUT.iloc[0] if n_out else None

ui.hero(
    kicker=f"ค่าผิดปกติ · ผู้ได้รับผลกระทบรายจังหวัด-ปี · {D.PERIOD}",
    lead=(f"{n_out} จาก {n_all} จังหวัด-ปี ({n_out / n_all * 100:.0f}%) สูงกว่าจังหวัดอื่นในปีเดียวกันมาก "
          f"แต่รวมกันเป็น {share_people:.0f}% ของผู้ได้รับผลกระทบทั้งหมด"),
    sub="ทีมเก็บค่าเหล่านี้ไว้ทั้งหมดและติดธง ไม่ลบ เพราะไม่มีหลักฐานว่าเป็นข้อผิดพลาด",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น
_t_all = list(m.groupby("province")["people"].sum(min_count=1).dropna().sort_values(ascending=False).index[:10])
_k_out = set(zip(OUT["year"], OUT["province"]))
_keep = m[[(yy, pp) not in _k_out for yy, pp in zip(m["year"], m["province"])]]
_t_cut = list(_keep.groupby("province")["people"].sum(min_count=1).dropna().sort_values(ascending=False).index[:10])
_stay = sum(p in _t_cut for p in _t_all)
_med, _mean = float(P["people"].median()), float(P["people"].mean())
ui.brief(
    "มีจังหวัด-ปีไหนที่ตัวเลขสูงผิดจากจังหวัดอื่นมาก และควรลบทิ้งไหม",
    f"มี {n_out} จาก {n_all} จังหวัด-ปีที่เกิน{ui.term('เกณฑ์ IQR')} รวมกันเป็น {share_people:.0f}% ของผู้ได้รับผลกระทบ "
    "ทีมไม่ลบ แต่ติดธงไว้ เพราะไม่มีหลักฐานว่าตัวเลขผิด",
    [("เด่น", f"สูงสุด {mx['province']} ปี {int(mx['year'])}" if mx is not None else "ไม่พบค่าสูงผิดปกติ",
      f"สูงกว่าขอบบนของปีนั้น {mx['times']:.1f} เท่า" if mx is not None else "", "จังหวัดที่โดนหนักสุด"),
     ("ต้องระวัง", "ค่าเฉลี่ยถูกค่าสูงดึงขึ้น",
      f"{ui.term('ค่ากลาง')} {_med:,.0f} คน แต่ค่าเฉลี่ย {_mean:,.0f} คน · ถ้ากันค่าสูงออก Top 10 เดิมเหลือ {_stay} จาก 10",
      "ตรวจความถูกต้อง"),
     ("ควรทำ", "เก็บไว้ ติดธง และสรุปด้วยค่ากลาง",
      f"ขอให้เจ้าของข้อมูลยืนยัน {n_out} รายการนี้ และอ่านอันดับคู่กับจำนวนปีที่ท่วม", "คุณภาพข้อมูล")],
    tag="คำนวณ")

ui.kpis([
    dict(label="จังหวัด-ปีที่เกินเกณฑ์ IQR", value=ui.num(n_out), unit=f"จาก {n_all} จังหวัด-ปีที่มีตัวเลข",
         tag="คำนวณ", color="amber"),
    dict(label="สัดส่วนของผู้ได้รับผลกระทบรวม", value=f"{share_people:.1f}%", unit="มาจากจังหวัด-ปีกลุ่มนี้",
         tag="คำนวณ", color="water"),
    dict(label="สูงสุด", value=(f"{mx['times']:.1f} เท่า" if mx is not None else "-"),
         unit=(f"{mx['province']} ปี {int(mx['year'])} เทียบขอบบน" if mx is not None else ""),
         tag="คำนวณ", color="danger"),
    dict(label=f"เกิน |Z| > {Z_CUT:g}", value=ui.num(int(P["z_out"].sum())), unit="จังหวัด-ปี (วิธีเทียบ)",
         tag="คำนวณ", color="violet"),
])

# ---------------------------------------------------------------- 1) กล่องรายปี
st.markdown("## 1. แต่ละปี จังหวัดไหนสูงกว่าจังหวัดอื่นมาก")
by_y = OUT.groupby("year").size().reindex(D.YEARS).fillna(0).astype(int)
ui.question("ทุกปีมีจังหวัดที่สูงผิดจากจังหวัดอื่นไหม",
            f"{'มีทุกปี' if by_y.min() > 0 else 'มีเกือบทุกปี'} ปีละ {by_y.min()}-{by_y.max()} จังหวัด มากสุดปี {int(by_y.idxmax())} ({by_y.max()} จังหวัด)")
log_box = st.checkbox("ใช้สเกล log (เห็นจังหวัดค่าน้อยชัดขึ้น)", value=True, key="out_box_log")
fig = go.Figure()
for y in D.YEARS:
    g = P[P["year"] == y]
    vals = g["people"].where(g["people"] > 0) if log_box else g["people"]
    fig.add_trace(go.Box(
        y=vals, name=str(y), boxpoints="outliers", marker=dict(color=c["amber"], size=7),
        line=dict(color=c["water"]), fillcolor=c["water_soft"], customdata=g["province"],
        hovertemplate="%{customdata}<br>%{y:,.0f} คน<extra>ปี " + str(y) + "</extra>"))
fig.update_layout(**plotly_layout(height=430, showlegend=False))
fig.update_xaxes(title_text="ปี พ.ศ.", type="category")
fig.update_yaxes(title_text="ผู้ได้รับผลกระทบต่อจังหวัด (คน" + (", สเกล log)" if log_box else ")"),
                 type="log" if log_box else "linear")
C.show(fig)
n_zero = int((P["people"] == 0).sum())
ui.explain(
    what=f"กล่องคือช่วงที่ครึ่งกลางของจังหวัดอยู่ เส้นกลางกล่องคือ{ui.term('ค่ากลาง')} จุดสีส้มเหนือหนวดคือจังหวัดที่เกิน{ui.term('เกณฑ์ IQR')} ของปีนั้น "
         f"รวมทุกปี {n_out} จุด",
    so_what="ข้อมูลเบ้มาก: จังหวัดส่วนใหญ่มีผู้ได้รับผลกระทบไม่มาก แต่มีไม่กี่จังหวัดต่อปีที่สูงกว่าหลายเท่า "
            "ค่าเฉลี่ยจึงถูกดึงขึ้นและไม่ควรใช้แทนจังหวัดทั่วไป",
    now_what=f"ใช้{ui.term('ค่ากลาง')}เวลาบอกว่าจังหวัดทั่วไปโดนแค่ไหน และดูรายชื่อจังหวัดที่เป็นจุดสีส้มแยกเป็นกรณีพิเศษ",
    n=n_all, period=D.PERIOD,
    limit=(f"สเกล log ไม่แสดงจังหวัดที่มีค่า 0 ({n_zero} จังหวัด-ปี) · " if log_box else "")
          + "ไม่รวมจังหวัดที่ไม่มีตัวเลข (ปี 2567 มี 17 จังหวัด) · Plotly วาดหนวดด้วยวิธีเดียวกับเกณฑ์ IQR",
)

# ---------------------------------------------------------------- 2) ฮิสโตแกรม
st.markdown("## 2. ค่าส่วนใหญ่อยู่ตรงไหน")
log_h = st.radio("แกนนอน", ["ตัวเลขจริง", "สเกล log (แบ่งช่องตามหลักสิบ ร้อย พัน)"], horizontal=True,
                 key="out_hist_log")
v = P["people"]
med, mean = float(v.median()), float(v.mean())
ui.question("จังหวัด-ปีส่วนใหญ่มีผู้ได้รับผลกระทบเท่าไร",
            f"{ui.term('ค่ากลาง')} {med:,.0f} คน แต่ค่าเฉลี่ย {mean:,.0f} คน ({mean / med:.1f} เท่าของค่ากลาง) เพราะค่าสูงไม่กี่ค่าดึงขึ้น"
            if med > 0 else f"ค่ากลาง {med:,.0f} คน ค่าเฉลี่ย {mean:,.0f} คน")
figh = go.Figure()
if log_h.startswith("สเกล"):
    lv = np.log10(v[v > 0])
    figh.add_trace(go.Histogram(x=lv, nbinsx=30, marker=dict(color=c["water"], line=dict(color=c["surface"], width=1)),
                                hovertemplate="ช่วง %{x}<br>%{y} จังหวัด-ปี<extra></extra>"))
    ticks = list(range(0, int(np.ceil(lv.max())) + 1))
    figh.update_xaxes(tickvals=ticks, ticktext=[f"{10 ** t:,}" for t in ticks],
                      title_text="ผู้ได้รับผลกระทบต่อจังหวัด-ปี (คน, สเกล log)")
    for val, lab, col in [(med, "ค่ากลาง", c["teal"]), (mean, "ค่าเฉลี่ย", c["danger"])]:
        if val > 0:
            figh.add_vline(x=np.log10(val), line_dash="dash", line_color=col,
                           annotation_text=f"{lab} {val:,.0f}", annotation_position="top")
    lim_h = f"ไม่แสดงจังหวัด-ปีที่มีค่า 0 ({n_zero} จังหวัด-ปี) เพราะ log ของ 0 คำนวณไม่ได้"
else:
    figh.add_trace(go.Histogram(x=v, nbinsx=40, marker=dict(color=c["water"], line=dict(color=c["surface"], width=1)),
                                hovertemplate="%{x} คน<br>%{y} จังหวัด-ปี<extra></extra>"))
    figh.update_xaxes(title_text="ผู้ได้รับผลกระทบต่อจังหวัด-ปี (คน)")
    for val, lab, col in [(med, "ค่ากลาง", c["teal"]), (mean, "ค่าเฉลี่ย", c["danger"])]:
        figh.add_vline(x=val, line_dash="dash", line_color=col, annotation_text=f"{lab} {val:,.0f}",
                       annotation_position="top right")
    lim_h = "แท่งซ้ายสุดรวมจังหวัดเกือบทั้งหมด ให้เลือกสเกล log เพื่อดูรายละเอียด"
figh.update_layout(**plotly_layout(height=380, showlegend=False, margin=dict(l=10, r=10, t=30, b=10)))
figh.update_yaxes(title_text="จำนวนจังหวัด-ปี")
C.show(figh)
ui.explain(
    what=f"กราฟหางยาวไปทางขวา ค่ากลาง {med:,.0f} คน ค่าเฉลี่ย {mean:,.0f} คน สูงสุด {v.max():,.0f} คน",
    so_what="หางยาวแบบนี้เป็นธรรมชาติของภัยพิบัติ (ปีส่วนใหญ่ท่วมเล็ก บางครั้งท่วมใหญ่มาก) "
            "ค่าที่อยู่ปลายหางจึงไม่จำเป็นต้องเป็นข้อผิดพลาด",
    now_what=f"ใช้วิธีที่ทนค่าสุดโต่ง ({ui.term('ค่ากลาง')} {ui.term('IQR')} อันดับ) ในการสรุป และแยกรายงานจังหวัดปลายหาง",
    n=n_all, period=D.PERIOD, limit=lim_h,
)

# ---------------------------------------------------------------- 3) ตารางค่าผิดปกติ
st.markdown("## 3. รายชื่อจังหวัด-ปีที่เกินเกณฑ์ IQR")
tbl = OUT[["year", "province", "people", "q1", "q3", "upper", "times", "z"]].rename(columns={
    "year": "ปี พ.ศ.", "province": "จังหวัด", "people": "ผู้ได้รับผลกระทบ (คน)", "q1": "Q1 ของปี",
    "q3": "Q3 ของปี", "upper": "ขอบบน IQR ของปี", "times": "สูงกว่าขอบบนกี่เท่า", "z": "Z-score"})
tbl["เกิน |Z| > 3 ด้วยไหม"] = np.where(tbl["Z-score"].abs() > Z_CUT, "ใช่", "ไม่ใช่")
ui.table(tbl, height=360, fmt={"สูงกว่าขอบบนกี่เท่า": "{:.1f}", "Z-score": "{:.2f}"})
ui.download(tbl, "ค่าผิดปกติ_IQR")
# ตรวจว่าตรงกับตารางของโน้ตบุ๊ก
if len(out_nb):
    k_live = set(zip(OUT["year"], OUT["province"]))
    k_nb = set(zip(out_nb["ปี พ.ศ."], out_nb["จังหวัด"]))
    same = k_live == k_nb
    st.caption(("ตรงกับตาราง eda3_outliers ของโน้ตบุ๊กทุกแถว" if same else
                f"ต่างจากตาราง eda3_outliers ของโน้ตบุ๊ก {len(k_live ^ k_nb)} แถว (ตรวจวิธีคำนวณควอร์ไทล์)")
               + f" · โน้ตบุ๊กพบ {len(out_nb)} แถว หน้านี้คำนวณสดได้ {n_out} แถว")
ui.how("เกณฑ์ IQR คืออะไร", f"""
- เรียงจังหวัดในปีเดียวกันจากน้อยไปมาก **Q1** = ค่าที่ 25% ของจังหวัดต่ำกว่า **Q3** = ค่าที่ 75% ของจังหวัดต่ำกว่า
- **IQR** = Q3 - Q1 คือ{ui.term('IQR')}
- **ขอบบน** = Q3 + 1.5 x IQR จังหวัดที่สูงกว่าขอบบน = ค่าผิดปกติ (สูงผิดจากจังหวัดอื่นในปีเดียวกันมาก)
- คิดแยกทีละปี เพราะแต่ละปีน้ำท่วมใหญ่ไม่เท่ากัน · ตัวคูณ 1.5 เป็นค่าที่ใช้กันทั่วไป (Tukey)
- **Z-score** = (ค่า - ค่าเฉลี่ยของปี) / ส่วนเบี่ยงเบนมาตรฐานของปี ถ้า |Z| > {Z_CUT:g} ถือว่าผิดปกติ
""")

if len(iqr_rep):
    with st.expander("เกณฑ์ IQR ของทุกตัวชี้วัด (จากโน้ตบุ๊ก ทำความสะอาด)", expanded=not ui.easy()):
        ui.table(iqr_rep, height=330)
        ui.download(iqr_rep, "iqr_ทุกตัวชี้วัด")
        d0 = iqr_rep[iqr_rep["ตัวชี้วัด"].str.contains("เสียชีวิต") & (iqr_rep["ขอบบน (Q3+1.5IQR)"] == 0)]
        st.caption(f"ผู้เสียชีวิต: {len(d0)} ปีที่ขอบบนเป็น 0 (จังหวัดส่วนใหญ่ไม่มีผู้เสียชีวิต) "
                   "ทุกจังหวัดที่มีผู้เสียชีวิตแม้ 1 คนจึงถูกนับเป็นค่าผิดปกติ เกณฑ์ IQR ใช้กับตัวชี้วัดนี้ไม่เหมาะ")

# ---------------------------------------------------------------- 4) IQR เทียบ Z-score
st.markdown("## 4. ใช้วิธีอื่น (Z-score) ได้ผลเหมือนกันไหม")
zc = P.groupby("year").agg(iqr=("iqr_out", "sum"), z=("z_out", "sum")).reindex(D.YEARS)
both = int((P["iqr_out"] & P["z_out"]).sum())
ui.question("Z-score จับค่าผิดปกติได้เท่ากับ IQR ไหม",
            f"IQR จับได้ {n_out} จังหวัด-ปี ส่วน Z-score จับได้ {int(P['z_out'].sum())} (ซ้ำกัน {both}) "
            + ("Z-score จับได้น้อยกว่ามาก" if P['z_out'].sum() < n_out / 2 else "ใกล้เคียงกัน"))
C.show(C.grouped_bars([str(y) for y in zc.index],
                      {"เกณฑ์ IQR (Q3 + 1.5 IQR)": zc["iqr"].tolist(), f"Z-score (|Z| > {Z_CUT:g})": zc["z"].tolist()},
                      "จำนวนจังหวัด-ปีที่ผิดปกติ", height=360))
ui.explain(
    what=f"ทุกปี Z-score จับได้แค่ปีละ {int(zc['z'].min())}-{int(zc['z'].max())} จังหวัด ขณะที่ IQR จับได้ "
         f"{int(zc['iqr'].min())}-{int(zc['iqr'].max())} จังหวัด",
    so_what="Z-score ใช้ค่าเฉลี่ยและส่วนเบี่ยงเบนมาตรฐาน ซึ่งถูกค่าสูงดึงจนพองเอง ค่าสูงจึงดูไม่ผิดปกติ "
            "(ค่าผิดปกติซ่อนตัวเอง) และ Z-score เหมาะกับข้อมูลรูประฆังคว่ำ ซึ่งข้อมูลนี้ไม่ใช่",
    now_what=f"ใช้{ui.term('เกณฑ์ IQR')}เป็นหลักสำหรับข้อมูลเบ้แบบนี้ และใช้ Z-score เป็นตัวเทียบเท่านั้น",
    n=n_all, period=D.PERIOD,
    limit="ทั้งสองวิธีบอกแค่ว่าค่าต่างจากจังหวัดอื่น ไม่ได้บอกว่าค่านั้นผิด",
)

# ---------------------------------------------------------------- 5) ทดสอบ Top 10 ถ้ากันออก
st.markdown("## 5. ถ้ากันค่าผิดปกติออก อันดับจังหวัดเปลี่ยนไหม (ทดสอบเท่านั้น)")
all_rank = m.groupby("province")["people"].sum(min_count=1).dropna().sort_values(ascending=False)
key_out = set(zip(OUT["year"], OUT["province"]))
keep = m[[(y, p) not in key_out for y, p in zip(m["year"], m["province"])]]
cut_rank = keep.groupby("province")["people"].sum(min_count=1).dropna().sort_values(ascending=False)
t_all, t_cut = list(all_rank.index[:10]), list(cut_rank.index[:10])
stay = [p for p in t_all if p in t_cut]
ui.question("ผลจัดอันดับพึ่งค่าผิดปกติมากแค่ไหน",
            f"{'มาก' if len(stay) <= 5 else 'ไม่มาก'}: ถ้ากันออก จังหวัดใน Top 10 เดิมเหลืออยู่ {len(stay)} จาก 10 จังหวัด")
cmp = pd.DataFrame({"อันดับ": range(1, 11), "Top 10 จากข้อมูลจริงทั้งหมด": t_all,
                    "ผู้ได้รับผลกระทบสะสม (คน)": all_rank.iloc[:10].values,
                    "Top 10 ถ้ากันค่าผิดปกติออก (ทดสอบ)": t_cut,
                    "ผู้ได้รับผลกระทบสะสมหลังกัน (คน)": cut_rank.iloc[:10].values})
cmp["ยังอยู่ใน Top 10 ไหม"] = ["ใช่" if p in t_cut else "ไม่ใช่" for p in t_all]
ui.table(cmp, height=380)
ui.download(cmp, "ทดสอบ_top10_กันค่าผิดปกติ")
if len(top_test):
    nb_same = list(top_test.iloc[:, 1]) == t_all and list(top_test.iloc[:, 2]) == t_cut
    st.caption("ตรงกับตาราง outlier_top10_test ของโน้ตบุ๊ก" if nb_same else
               "ลำดับต่างจากตาราง outlier_top10_test ของโน้ตบุ๊กเล็กน้อย (ตรวจวิธีคำนวณควอร์ไทล์)")
out_cnt = OUT.groupby("province").size()
ui.explain(
    what=f"Top 10 เดิมที่หลุดเมื่อกันค่าผิดปกติ: {', '.join(p for p in t_all if p not in t_cut) or 'ไม่มี'} "
         f"· จังหวัดใน Top 10 เดิมมีปีที่เป็นค่าผิดปกติเฉลี่ย {out_cnt.reindex(t_all).fillna(0).mean():.1f} ปี",
    so_what="จังหวัดที่ติดอันดับสูงคือจังหวัดที่เคยเจอน้ำท่วมใหญ่มาก ถ้าลบค่าเหล่านี้จะเท่ากับลบเหตุการณ์ใหญ่ที่สุดออกจากประวัติ "
            "แล้วอันดับจะบอกเรื่องที่ผิดไป",
    now_what="อ่านอันดับพร้อมคำเตือนว่าพึ่งปีที่ท่วมใหญ่ และดูคู่กับจำนวนปีที่ท่วม (หน้า จังหวัดซ้ำซาก)",
    n=len(m), period=D.PERIOD,
    limit="เป็นการทดสอบความไวเท่านั้น ข้อมูลจริงในทุกหน้าไม่ถูกตัดค่าใดออก",
)

# ---------------------------------------------------------------- 6) การตัดสินใจ
st.markdown("## 6. การตัดสินใจของทีม: เก็บไว้และติดธง ไม่ลบ")
cc = st.columns(3)
ui.highlight(cc[0], "เด่น", "ยอดรวมรายปีที่ทีมนับ ตรงกับแถวรวมที่กรมเขียนไว้ในไฟล์ ค่าสูงจึงไม่ได้เกิดจากการพิมพ์ผิดหรือรวมซ้ำของทีม")
ui.highlight(cc[1], "ระวัง", "ค่าสูงตรงกับปีน้ำท่วมใหญ่ที่รู้กันทั่วไป การลบจะทำให้ยอดรวมต่ำกว่าความจริงและอันดับผิด "
             f"(Top 10 เหลือ {len(stay)} จาก 10)")
ui.highlight(cc[2], "ทำ", "เก็บค่าเดิมทุกค่า ติดธงในตาราง ใช้ค่ากลางและอันดับในการสรุป และขอให้เจ้าของข้อมูลยืนยันรายการนี้")
ui.how("ทางเลือกที่ทีมเทียบ", """
| ทางเลือก | ข้อดี | ข้อเสีย |
|---|---|---|
| ลบค่าผิดปกติ | กราฟดูเรียบ | ลบเหตุการณ์ใหญ่จริง ยอดรวมต่ำกว่าความจริง อันดับเปลี่ยน |
| ปรับให้เท่าขอบบน | ลดอิทธิพลค่าสุดโต่ง | สร้างตัวเลขที่ไม่มีในรายงานราชการ |
| **เก็บไว้และติดธง (ทีมเลือก)** | ข้อมูลครบ ตรวจสอบย้อนได้ | ต้องอ่านค่าเฉลี่ยอย่างระวัง |
""", expanded=True)

# ---------------------------------------------------------------- 7) กฎความสมเหตุสมผล
st.markdown("## 7. ตัวเลขขัดกับสามัญสำนึกไหม (กฎความสมเหตุสมผล)")
if len(drc):
    d = drc.sort_values("คิดเป็น (%)", ascending=False)
    hit = d[d["แถวที่เข้าข่าย"] > 0]
    ui.question("มีแถวที่ตัวเลขเป็นไปไม่ได้ไหม",
                f"ค่าติดลบไม่มีเลย แต่มี {len(hit)} กฎที่มีแถวเข้าข่าย มากสุดคือ {d.iloc[0]['กฎที่ตรวจ']} "
                f"{int(d.iloc[0]['แถวที่เข้าข่าย']):,} แถว ({d.iloc[0]['คิดเป็น (%)']:.2f}%)")
    C.show(C.barh(d["กฎที่ตรวจ"].tolist(), d["แถวที่เข้าข่าย"].tolist(), "จำนวนแถวต้นทางที่เข้าข่าย (แถว)",
                  color=c["amber"]))
    ui.explain(
        what=f"เข้าข่ายรวม {int(d['แถวที่เข้าข่าย'].sum()):,} ครั้ง ส่วนใหญ่มาจากกฎ {d.iloc[0]['กฎที่ตรวจ']}",
        so_what="เกิดได้เมื่อแต่ละช่องนับด้วยนิยามต่างกัน เช่น ครัวเรือนนับจากทะเบียนบ้าน แต่คนนับเฉพาะผู้อยู่ในเหตุการณ์ "
                "จึงยังตัดสินไม่ได้ว่าผิด",
        now_what="ติดธงแถวเหล่านี้ (คอลัมน์ flag_domain ในตารางมาตรฐาน) ไม่ลบ และเสนอให้กรมกำหนดนิยามการนับของแต่ละช่อง",
        n=int(m["rows_src"].sum()), period=D.PERIOD,
        limit="นับที่ระดับแถวต้นทาง (หมู่บ้าน/อำเภอ/จังหวัดตามปี) หนึ่งแถวเข้าข่ายได้หลายกฎ",
    )
    ui.table(drc, height=220)
    ui.download(drc, "กฎความสมเหตุสมผล")
ui.link("คุณภาพข้อมูล", "ไปหน้าคุณภาพข้อมูล (ครบถ้วน ถูกต้อง สอดคล้อง ทันสมัย)")

ui.findings(F.build(["outliers", "domain"]))
