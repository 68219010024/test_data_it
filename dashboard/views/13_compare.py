"""หน้า 13: เทียบจังหวัด (ใช้ข้อมูลครบ 7 ปีเสมอ)

เลือก 2-5 จังหวัด แล้วเทียบการ์ดตัวเลข เส้นแนวโน้ม 7 ปี อันดับ กลุ่ม ภาค สัดส่วนของประเทศ และอัตราเสียชีวิต
ค่าว่างแสดงว่า "ว่าง" ไม่แทนด้วย 0
"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "เทียบจังหวัด"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

NO_REGION = "ไม่ระบุภาค"
UNIT = {"people": "คน-ครั้ง", "households": "ครัวเรือน-ครั้ง", "deaths": "คน", "agri_rai": "ไร่"}


@st.cache_data(show_spinner=False)
def profile() -> pd.DataFrame:
    """ตารางรายจังหวัด: ยอดสะสม (ค่าว่างทั้งหมด = ว่าง) อันดับของแต่ละตัวชี้วัด จำนวนปี กลุ่ม ภาค"""
    m = D.master()
    g = m.groupby("province")
    p = pd.DataFrame({k: g[k].sum(min_count=1) for k in D.METRICS})
    p["years"] = g["year"].nunique()
    p["blank_people_years"] = g["people"].apply(lambda s: int(s.isna().sum()))
    for k in D.METRICS:
        p[f"rank_{k}"] = p[k].rank(ascending=False, method="min")
        p[f"share_{k}"] = p[k] / p[k].sum() * 100
    both = m.dropna(subset=["people", "deaths"]).groupby("province")[["people", "deaths"]].sum()
    p["death_per_100k"] = (both["deaths"] / both["people"].replace(0, np.nan) * 100_000).reindex(p.index)
    s, _ = M.groups(m)
    p["group"] = s.set_index("province")["group"].reindex(p.index)
    reg = D.table("province_region", "final").set_index("province")["region"]
    p["region"] = reg.reindex(p.index).fillna(NO_REGION)
    p.loc[p["region"].str.startswith("ไม่มี"), "region"] = NO_REGION
    return p.sort_values("people", ascending=False)


def fmt(v, d=0) -> str:
    return "ว่าง" if pd.isna(v) else f"{float(v):,.{d}f}"


P = profile()
m = D.master()
n_prov = len(P)

# ค่าเริ่มต้น: 3 อันดับแรกตามผู้ได้รับผลกระทบสะสม + จังหวัดอันดับสูงสุดจากภาคอื่น
top3 = list(P.index[:3])
other = P[~P["region"].isin(set(P.loc[top3, "region"]) | {NO_REGION})]
default = top3 + ([other.index[0]] if len(other) else [])

ui.hero(
    kicker=f"เทียบจังหวัดแบบเคียงข้าง · {D.PERIOD}",
    lead=(f"{P.index[0]} มีผู้ได้รับผลกระทบสะสมมากที่สุด {P['people'].iloc[0] / P['people'].iloc[1]:.1f} เท่าของอันดับ 2 "
          f"({P.index[1]}) เลือกจังหวัดที่สนใจมาเทียบได้สูงสุด 5 จังหวัด"),
    sub="ค่าเริ่มต้นคือ 3 อันดับแรก และจังหวัดอันดับสูงสุดจากภาคอื่น เพื่อให้เห็นความต่างระหว่างภาค",
)
ui.filters(PAGE)

sel = st.multiselect("เลือกจังหวัดที่จะเทียบ (2-5 จังหวัด พิมพ์ค้นหาได้)", list(P.index),
                     default=default, max_selections=5, key="cmp_provs")
if len(sel) < 2:
    st.warning("เลือกอย่างน้อย 2 จังหวัดเพื่อเทียบกัน")
    st.stop()

S = P.loc[sel]

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (คิดจากจังหวัดที่เลือกอยู่)
_sp = S["people"].dropna()
_dr = S["death_per_100k"].dropna()
if len(_sp) >= 2 and _sp.min() > 0:
    _b_ans = (f"ในจังหวัดที่เลือก {_sp.idxmax()} มีผู้ได้รับผลกระทบสะสม {fmt(_sp.max())} คน-ครั้ง "
              f"มากกว่า {_sp.idxmin()} ({fmt(_sp.min())}) {_sp.max() / _sp.min():.1f} เท่า "
              f"รวมกันเป็น {S['share_people'].sum():.1f}% ของทั้งประเทศ")
else:
    _b_ans = "จังหวัดที่เลือกมีตัวเลขผู้ได้รับผลกระทบไม่พอเทียบ ลองเลือกจังหวัดอื่น"
_blank = S[S["blank_people_years"] > 0]
_g19 = [p for p in sel if P.loc[p, "group"] == "ซ้ำซากและรุนแรง"]
ui.brief(
    "จังหวัดที่เลือกต่างกันมากแค่ไหน ใครหนักกว่า และหนักแบบไหน",
    _b_ans,
    [("เด่น", f"{_sp.idxmax() if len(_sp) else '-'} หนักที่สุดในกลุ่มที่เลือก",
      (f"อันดับ {fmt(P.loc[_sp.idxmax(), 'rank_people'])} จาก {n_prov} จังหวัด · มีบันทึก "
       f"{int(P.loc[_sp.idxmax(), 'years'])} จาก 7 ปี") if len(_sp) else "ไม่มีตัวเลข", "เจาะลึกรายจังหวัด"),
     ("ต้องระวัง", "อัตราเสียชีวิตไม่ตามยอดผู้ได้รับผลกระทบ" if len(_dr) else "ตัวเลขบางปีว่าง",
      (f"{_dr.idxmax()} เสียชีวิต {_dr.max():.2f} คนต่อผู้ได้รับผลกระทบแสนคน สูงสุดในกลุ่มที่เลือก"
       if len(_dr) else "")
      + (f" · ตัวเลขว่างบางปี: {', '.join(_blank.index)}" if len(_blank) else ""), "ความสัมพันธ์"),
     ("ควรทำ", "แยกแผนตามลักษณะปัญหา",
      (f"{len(_g19)} จาก {len(sel)} จังหวัดอยู่กลุ่มซ้ำซากและรุนแรง ({', '.join(_g19)}) ควรได้แผนระยะยาวก่อน"
       if _g19 else "ไม่มีจังหวัดที่เลือกอยู่กลุ่มซ้ำซากและรุนแรง ใช้งบเตือนภัยและเตรียมพร้อมเป็นหลัก"),
      "จังหวัดซ้ำซาก")],
    tag="คำนวณ")

# ---------------------------------------------------------------- การ์ดเคียงข้าง
st.markdown("## ตัวเลขสะสม 7 ปี แบบเคียงข้าง")
cols = st.columns(len(sel))
for col, prov in zip(cols, sel):
    r = P.loc[prov]
    with col:
        st.markdown(f"### {prov}")
        st.caption(f"ภาค{r['region']} · กลุ่ม{r['group']}")
        ui.stat(col, "ผู้ได้รับผลกระทบสะสม", fmt(r["people"]), "คน-ครั้ง",
                compare=f"อันดับ {fmt(r['rank_people'])} จาก {n_prov}", color="water")
        ui.stat(col, "ผู้เสียชีวิต", fmt(r["deaths"]), "คน",
                compare=f"อันดับ {fmt(r['rank_deaths'])} จาก {n_prov}", color="danger")
        ui.stat(col, "พื้นที่เกษตรเสียหาย", fmt(r["agri_rai"]), "ไร่",
                compare=f"อันดับ {fmt(r['rank_agri_rai'])} จาก {n_prov}", color="amber")
        ui.stat(col, "ปีที่มีบันทึก", f"{int(r['years'])}", "จาก 7 ปี",
                compare=(f"ตัวเลขผู้ได้รับผลกระทบว่าง {int(r['blank_people_years'])} ปี"
                         if r["blank_people_years"] else "มีตัวเลขครบทุกปีที่มีบันทึก"), color="teal")

lead_p = S["people"].idxmax()
ratio = S["people"].max() / S["people"].min() if S["people"].min() and S["people"].notna().all() else np.nan
ui.explain(
    what=f"ในจังหวัดที่เลือก {lead_p} มีผู้ได้รับผลกระทบสะสมมากที่สุด "
         + (f"มากกว่าจังหวัดที่น้อยที่สุด {ratio:.1f} เท่า" if not np.isnan(ratio) else ""),
    so_what="ขนาดปัญหาต่างกันมากแม้เป็นจังหวัดที่ท่วมบ่อยเหมือนกัน การให้ทรัพยากรเท่ากันจะไม่ตรงกับความเสียหาย",
    now_what="ใช้การ์ดนี้คุยกับจังหวัดว่าตัวเลขของตนอยู่ตรงไหนเมื่อเทียบกับจังหวัดใกล้เคียงหรือภาคอื่น",
    n=len(sel), period=D.PERIOD,
    limit="ยอดสะสมเป็นคน-ครั้ง (คนเดิมท่วมหลายปีนับซ้ำ) และยังไม่หารประชากร",
)

# ---------------------------------------------------------------- เส้นแนวโน้ม 7 ปี
st.markdown("## แนวโน้ม 7 ปี ของแต่ละจังหวัด")
metric = st.radio("ตัวชี้วัด", D.METRICS, format_func=D.METRIC_TH.get, horizontal=True, key="cmp_metric")
piv = m[m["province"].isin(sel)].pivot(index="year", columns="province", values=metric).reindex(D.YEARS)
y_all = M.yearly(m)
avg = y_all[f"per_prov_{metric}"].reindex(D.YEARS)
series = {p: [None if pd.isna(v) else float(v) for v in piv.get(p, pd.Series(index=D.YEARS, dtype=float))]
          for p in sel}
peak = {p: (int(piv[p].idxmax()) if p in piv and piv[p].notna().any() else None) for p in sel}
ui.question(f"แต่ละจังหวัดหนักที่สุดปีไหน ({D.METRIC_TH[metric]})",
            " · ".join(f"{p} ปี {peak[p]}" if peak[p] else f"{p} ไม่มีตัวเลข" for p in sel))
C.show(C.multi_line([str(y) for y in D.YEARS], series, D.METRIC_TH[metric], height=380,
                    ref={"ค่าเฉลี่ยต่อจังหวัดของทั้งประเทศ": [None if pd.isna(v) else float(v) for v in avg]}))
gaps = [(p, y) for p in sel for y in D.YEARS if p not in piv or pd.isna(piv.loc[y, p])]
st.caption("เส้นขาดตอน = ปีนั้นไม่มีบันทึกหรือตัวเลขว่าง (ไม่ใช่ 0) "
           + (f"· ช่องที่ขาด: {', '.join(f'{p} {y}' for p, y in gaps)}" if gaps else "· จังหวัดที่เลือกมีตัวเลขครบทุกปี"))
same_peak = len({v for v in peak.values() if v}) == 1
ui.explain(
    what=("ทุกจังหวัดที่เลือกหนักที่สุดในปีเดียวกัน" if same_peak else "จังหวัดที่เลือกหนักที่สุดคนละปี")
         + f" เส้นประคือค่าเฉลี่ยต่อจังหวัดของทั้งประเทศ",
    so_what=("ปีเดียวกันท่วมหนักพร้อมกันหลายจังหวัด แปลว่าเป็นเหตุใหญ่ระดับภาคหรือประเทศ ต้องเตรียมกำลังเสริมจากนอกพื้นที่"
             if same_peak else "ปีที่หนักไม่ตรงกัน แปลว่าใช้อุปกรณ์และกำลังคนหมุนเวียนข้ามจังหวัดได้"),
    now_what="จังหวัดที่เส้นอยู่เหนือเส้นประเกือบทุกปี ควรได้แผนระยะยาว ไม่ใช่แค่งบฉุกเฉินรายปี",
    n=int(piv.notna().sum().sum()), period=D.PERIOD,
    limit="ค่าเฉลี่ยต่อจังหวัดคิดจากจังหวัดที่มีตัวเลขในปีนั้นเท่านั้น",
)

# ---------------------------------------------------------------- ตารางเทียบ
st.markdown("## ตารางเทียบทุกตัวชี้วัด")
rows = [
    ("ภาค", lambda r: r["region"]),
    ("กลุ่มความเสี่ยง (เกณฑ์ที่ทีมตั้งเอง)", lambda r: r["group"]),
    ("ปีที่มีบันทึก (จาก 7 ปี)", lambda r: f"{int(r['years'])}"),
    ("ปีที่ตัวเลขผู้ได้รับผลกระทบว่าง", lambda r: f"{int(r['blank_people_years'])}"),
]
for k in D.METRICS:
    rows += [(f"{D.METRIC_TH[k]} สะสม", lambda r, k=k: fmt(r[k])),
             (f"อันดับ{D.METRIC_TH[k].split(' (')[0]} (จาก {n_prov})", lambda r, k=k: fmt(r[f'rank_{k}'])),
             (f"สัดส่วนของทั้งประเทศ - {D.METRIC_TH[k].split(' (')[0]} (%)", lambda r, k=k: fmt(r[f'share_{k}'], 2))]
rows.append(("ผู้เสียชีวิตต่อผู้ได้รับผลกระทบ 100,000 คน", lambda r: fmt(r["death_per_100k"], 2)))
tbl = pd.DataFrame([{"ตัวชี้วัด": name, **{p: f(P.loc[p]) for p in sel}} for name, f in rows])
ui.table(tbl, height=560)
ui.download(tbl, "เทียบจังหวัด")

dr = S["death_per_100k"].dropna()
ui.explain(
    what=(f"อัตราเสียชีวิตต่อผู้ได้รับผลกระทบสูงสุดคือ {dr.idxmax()} ({dr.max():.2f} คนต่อแสนคน) "
          f"ต่ำสุดคือ {dr.idxmin()} ({dr.min():.2f})") if len(dr) else "ไม่มีตัวเลขพอคำนวณอัตราเสียชีวิต",
    so_what="จังหวัดที่คนเดือดร้อนไม่มากแต่อัตราเสียชีวิตสูง อาจเป็นน้ำป่าไหลหลากหรือเตือนภัยไม่ทัน "
            "ปัญหาจึงคนละแบบกับจังหวัดที่ท่วมขังนาน",
    now_what="จังหวัดที่อัตราเสียชีวิตสูง เน้นระบบเตือนภัยและอพยพ จังหวัดที่ยอดผู้ได้รับผลกระทบสูง เน้นระบายน้ำและเยียวยา",
    n=len(sel), period=D.PERIOD,
    limit="อัตราเสียชีวิตคิดเฉพาะปีที่มีทั้งตัวเลขผู้ได้รับผลกระทบและผู้เสียชีวิต จังหวัดที่ผู้เสียชีวิตน้อยมาก อัตราแกว่งง่าย",
)

ui.how("วิธีคิดตัวเลขในหน้านี้", f"""
- **ยอดสะสม** = ผลบวกทุกปีที่มีตัวเลข ถ้าว่างทุกปีจะแสดง "ว่าง" ไม่ใช่ 0
- **อันดับ** = เรียงจากมากไปน้อยในทั้ง {n_prov} จังหวัด ค่าเท่ากันได้อันดับเดียวกัน
- **สัดส่วนของทั้งประเทศ** = ยอดสะสมของจังหวัด / ยอดสะสมทุกจังหวัด x 100
- **ผู้เสียชีวิตต่อแสนคน** = ผู้เสียชีวิต / ผู้ได้รับผลกระทบ x 100,000 (เฉพาะปีที่มีทั้งสองตัวเลข)
- **กลุ่มความเสี่ยง** (เกณฑ์ที่ทีมตั้งเอง): เกิดตั้งแต่ {M.FREQ_CUT} จาก 7 ปี = เกิดบ่อย · {ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบอยู่ใน {100 - int(M.SEV_Q * 100)}% บนของประเทศ = รุนแรง
- **ภาค** ตามไฟล์ปี 2567-2568 ของกรม จังหวัดที่ไม่มีในไฟล์แสดงเป็น "{NO_REGION}"
""")
ui.link("เจาะลึกรายจังหวัด", "ดูรายละเอียดทีละจังหวัด")

ui.findings(F.build(["concentration", "robust"]))
