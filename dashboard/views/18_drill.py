"""หน้า 18: เจาะลึกรายจังหวัด (ใช้ข้อมูลครบ 7 ปีเสมอ)

เลือก 1 จังหวัด ดูโปรไฟล์ แท่งรายปีเทียบค่าเฉลี่ยประเทศ ปีที่ว่าง/ไม่มีบันทึก ประเภทพืชที่เสียหาย
มูลค่าเงินช่วยเหลือโดยประมาณ และสรุปภาษาง่ายพร้อมข้อเสนอตามกลุ่มความเสี่ยง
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

PAGE = "เจาะลึกรายจังหวัด"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

NO_REGION = "ไม่ระบุภาค"
CROP_TH = {"rice_rai": "นาข้าว", "field_rai": "พืชไร่และพืชผัก", "orchard_rai": "ไม้ผลและไม้ยืนต้น"}

# ข้อเสนอตามกลุ่ม (ข้อเสนอของทีม)
ADVICE = {
    "ซ้ำซากและรุนแรง": "ควรได้งบโครงสร้างถาวรก่อน เช่น ระบบระบายน้ำ คันกั้นน้ำ พื้นที่รับน้ำ "
                       "และแผนเยียวยาที่ตั้งไว้ล่วงหน้าทุกปี เพราะท่วมทั้งบ่อยและหนัก",
    "ซ้ำซากแต่ความรุนแรงต่ำ": "ท่วมบ่อยแต่ไม่หนัก เน้นงานบำรุงรักษาที่ทำได้เร็ว เช่น ขุดลอกคลอง ซ่อมประตูน้ำ "
                              "และให้ชุมชนมีอุปกรณ์และแผนรับมือเอง",
    "นาน ๆ ครั้งแต่รุนแรง": "ท่วมไม่บ่อยแต่หนักเมื่อเกิด เน้นระบบเตือนภัยล่วงหน้า แผนอพยพ "
                            "และการเตรียมกำลังเสริมจากจังหวัดข้างเคียง แทนการสร้างโครงสร้างใหญ่",
    "ความเสี่ยงต่ำ": "ความเสี่ยงต่ำเมื่อเทียบกับจังหวัดอื่น เน้นเฝ้าระวังและรายงานข้อมูลให้ครบทุกปี "
                     "เพื่อให้จับสัญญาณได้ทันถ้าเริ่มท่วมบ่อยขึ้น",
}


@st.cache_data(show_spinner=False)
def prep():
    m = D.master()
    g = m.groupby("province")
    p = pd.DataFrame({k: g[k].sum(min_count=1) for k in D.METRICS})
    p["years"] = g["year"].nunique()
    for k in D.METRICS:
        p[f"rank_{k}"] = p[k].rank(ascending=False, method="min")
        p[f"share_{k}"] = p[k] / p[k].sum() * 100
    s, cut = M.groups(m)
    p["group"] = s.set_index("province")["group"].reindex(p.index)
    p["median_people"] = s.set_index("province")["median_people"].reindex(p.index)
    reg = D.table("province_region", "final").set_index("province")["region"]
    p["region"] = reg.reindex(p.index).fillna(NO_REGION)
    p.loc[p["region"].str.startswith("ไม่มี"), "region"] = NO_REGION
    p = p.sort_values("people", ascending=False)
    y = M.yearly(m)
    crop = D.table("agri_by_crop", "final")
    crop = crop[crop["province"].isin(D.province_list())].copy()   # ตัดแถวหมายเหตุที่หลุดมาเป็นชื่อจังหวัด
    money = M.money_by_province(M.RATE_OLD, crop)
    return m, p, y, crop, money, cut


m, P, Y, CROP, MONEY, cut = prep()
c = current()
n_prov = len(P)
n_years = len(D.YEARS)

provs = list(P.index)   # เรียงตามผู้ได้รับผลกระทบสะสม อันดับ 1 อยู่บนสุด
if st.session_state.get("drill_prov") not in provs:
    st.session_state["drill_prov"] = provs[0]
prov = st.session_state["drill_prov"]
r = P.loc[prov]
d = m[m["province"] == prov].set_index("year").reindex(D.YEARS)
has_rec = d["rows_src"].notna()


def fmt(v, dg=0) -> str:
    return "ว่าง" if pd.isna(v) else f"{float(v):,.{dg}f}"


peak_year = int(d["people"].idxmax()) if d["people"].notna().any() else None
ui.hero(
    kicker=f"เจาะลึก: {prov} · ภาค{r['region']} · {D.PERIOD}",
    lead=(f"{prov} อยู่อันดับ {int(r['rank_people'])} จาก {n_prov} จังหวัด "
          f"มีบันทึกน้ำท่วม {int(r['years'])} จาก {n_years} ปี และอยู่กลุ่ม{r['group']}"),
    sub=(f"หนักที่สุดปี {peak_year} · " if peak_year else "") + "เปลี่ยนจังหวัดได้จากช่องเลือกด้านล่าง",
)
ui.filters(PAGE)
st.selectbox("เลือกจังหวัด (พิมพ์ชื่อเพื่อค้นหา เรียงตามผู้ได้รับผลกระทบสะสม)", provs,
             format_func=lambda x: f"{x} (อันดับ {provs.index(x) + 1})", key="drill_prov")

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (ตามจังหวัดที่เลือก)
_avg_p = Y["per_prov_people"].reindex(D.YEARS)
_above = int((d["people"] > _avg_p).sum())
_n_blank = int(sum(1 for k in D.METRICS for v, h in zip(d[k], has_rec) if h and pd.isna(v)))
_no_rec = [y for y, h in zip(D.YEARS, has_rec) if not h]
_money = MONEY.get(prov, np.nan)
_ans = (f"{prov} อยู่อันดับ {int(r['rank_people'])} จาก {n_prov} จังหวัด ({fmt(r['share_people'], 2)}% ของประเทศ) "
        f"มีผู้ได้รับผลกระทบสูงกว่าค่าเฉลี่ยต่อจังหวัดของประเทศ {_above} จาก {n_years} ปี "
        f"และอยู่กลุ่ม{r['group']}")
ui.brief(
    f"{prov} หนักแค่ไหนเมื่อเทียบกับจังหวัดอื่น และควรทำอะไร",
    _ans,
    [("เด่น", f"หนักสุดปี {peak_year}" if peak_year else "ไม่มีตัวเลขผู้ได้รับผลกระทบ",
      (f"ผู้ได้รับผลกระทบ {fmt(d['people'].max())} คน · ผู้เสียชีวิตสะสม {fmt(r['deaths'])} คน"
       if peak_year else ""), "เทียบจังหวัด"),
     ("ต้องระวัง", "ข้อมูลบางปีไม่ครบ" if (_n_blank or _no_rec) else "ข้อมูลครบทุกปี",
      (f"ช่องตัวเลขว่าง {_n_blank} ช่อง" if _n_blank else "ไม่มีช่องว่าง")
      + (f" · ไม่มีบันทึกปี {', '.join(map(str, _no_rec))}" if _no_rec else "")
      + " · ยอดยังไม่หารประชากรของจังหวัด", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", f"แนวทางสำหรับกลุ่ม{r['group']}",
      ADVICE.get(r["group"], "ติดตามข้อมูลต่อเนื่อง").split(" เช่น")[0]
      + (f" · เงินเยียวยาเกษตรโดยประมาณ {ui.num(_money / 1e6, 1)} ล้านบาทใน 5 ปี ({ui.term('ค่าประมาณขั้นสูง')})"
         if not pd.isna(_money) and _money > 0 else ""), "น่าลงทุนไหม")],
    tag="คำนวณ")

# ---------------------------------------------------------------- โปรไฟล์
st.markdown("## โปรไฟล์จังหวัด")
ui.kpis([
    dict(label="ผู้ได้รับผลกระทบสะสม", value=fmt(r["people"]), unit="คน-ครั้ง",
         compare=f"อันดับ {fmt(r['rank_people'])} จาก {n_prov} · {fmt(r['share_people'], 2)}% ของประเทศ", color="water"),
    dict(label="ผู้เสียชีวิตสะสม", value=fmt(r["deaths"]), unit="คน",
         compare=f"อันดับ {fmt(r['rank_deaths'])} จาก {n_prov}", color="danger"),
    dict(label="พื้นที่เกษตรเสียหายสะสม", value=fmt(r["agri_rai"]), unit="ไร่",
         compare=f"อันดับ {fmt(r['rank_agri_rai'])} จาก {n_prov}", color="amber"),
    dict(label="ปีที่มีบันทึก", value=f"{int(r['years'])}", unit=f"จาก {n_years} ปี", color="teal"),
    dict(label="กลุ่มความเสี่ยง", value=r["group"], unit=f"ภาค{r['region']}", tag="เกณฑ์ที่ทีมตั้งเอง",
         color="violet"),
], per_row=5)

# ---------------------------------------------------------------- แท่งรายปีเทียบค่าเฉลี่ยประเทศ
st.markdown("## 7 ปีที่ผ่านมา เทียบกับค่าเฉลี่ยต่อจังหวัดของทั้งประเทศ")


def bar_vs_avg(metric: str) -> go.Figure:
    vals = d[metric]
    avg = Y[f"per_prov_{metric}"].reindex(D.YEARS)
    x = [str(y) for y in D.YEARS]
    col = {"people": c["water"], "households": c["deep2"], "deaths": c["danger"], "agri_rai": c["amber"]}[metric]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=x, y=[None if pd.isna(v) else v for v in vals], name=prov, marker=dict(color=col),
        text=["" if pd.isna(v) else f"{v:,.0f}" for v in vals],
        textposition="outside", textfont=dict(size=11, color=c["muted"]), cliponaxis=False,
        hovertemplate="ปี %{x}<br>" + prov + ": %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=x, y=[None if pd.isna(v) else v for v in avg], name="ค่าเฉลี่ยต่อจังหวัดของประเทศ",
        mode="lines+markers", line=dict(color=c["muted"], width=2, dash="dash"),
        hovertemplate="ปี %{x}<br>ค่าเฉลี่ยประเทศ: %{y:,.0f}<extra></extra>"))
    # แท่งว่างวาดเป็นศูนย์ไม่ได้ จึงเขียนป้ายไว้ที่ฐานแทน
    for xi, v, h in zip(x, vals, has_rec):
        if pd.isna(v):
            fig.add_annotation(x=xi, y=0, text="ว่าง" if h else "ไม่มีบันทึก", showarrow=False, yshift=10,
                               font=dict(size=11, color=c["muted"]))
    fig.update_layout(**plotly_layout(height=320, showlegend=True, margin=dict(l=10, r=10, t=40, b=10)))
    fig.update_yaxes(title_text=D.METRIC_TH[metric], rangemode="tozero")
    fig.update_xaxes(title_text="ปี พ.ศ.", type="category")
    return fig


above = {k: int((d[k] > Y[f"per_prov_{k}"].reindex(D.YEARS)).sum()) for k in D.METRICS}
ui.question(f"{prov} หนักกว่าจังหวัดทั่วไปไหม",
            f"ผู้ได้รับผลกระทบสูงกว่าค่าเฉลี่ยต่อจังหวัดของประเทศ {above['people']} ปี "
            f"และพื้นที่เกษตรเสียหายสูงกว่า {above['agri_rai']} ปี จาก {n_years} ปี")
g1, g2 = st.columns(2)
for i, k in enumerate(D.METRICS):
    with (g1 if i % 2 == 0 else g2):
        st.markdown(f"**{D.METRIC_TH[k]}**")
        C.show(bar_vs_avg(k))
ui.explain(
    what=(f"ปีที่ผู้ได้รับผลกระทบมากที่สุดคือ {peak_year} ({fmt(d['people'].max())} คน) "
          if peak_year else "ไม่มีตัวเลขผู้ได้รับผลกระทบเลย ")
         + f"เส้นประคือค่าเฉลี่ยต่อจังหวัดของประเทศในปีเดียวกัน",
    so_what=("จังหวัดนี้หนักกว่าจังหวัดทั่วไปเกือบทุกปี ปัญหาเป็นเรื่องประจำ ไม่ใช่โชคร้ายปีเดียว"
             if above["people"] >= 4 else
             "จังหวัดนี้ไม่ได้หนักกว่าจังหวัดทั่วไปทุกปี ความเสียหายมาเป็นบางปี"),
    now_what="ดูปีที่แท่งสูงกว่าเส้นประมาก แล้วถามจังหวัดว่าปีนั้นเกิดอะไร (พายุ น้ำป่า เขื่อนระบาย) เพื่อวางแผนให้ตรงสาเหตุ",
    n=int(has_rec.sum()), period=D.PERIOD,
    limit="ค่าเฉลี่ยประเทศคิดจากจังหวัดที่มีตัวเลขในปีนั้นเท่านั้น · ยอดยังไม่หารประชากรของจังหวัด",
)

# ---------------------------------------------------------------- ปีที่ว่าง / ไม่มีบันทึก
st.markdown("## ปีไหนมีตัวเลข ปีไหนว่าง")


def status(v, h):
    if not h:
        return "ไม่มีบันทึก"
    return "ว่าง" if pd.isna(v) else "มีตัวเลข"


st_tbl = pd.DataFrame({"ปี พ.ศ.": D.YEARS,
                       **{D.METRIC_TH[k]: [status(v, h) for v, h in zip(d[k], has_rec)] for k in D.METRICS}})
no_rec_years = [y for y, h in zip(D.YEARS, has_rec) if not h]
blank_cells = [(y, D.METRIC_TH[k].split(" (")[0]) for k in D.METRICS for y, v, h in zip(D.YEARS, d[k], has_rec)
               if h and pd.isna(v)]
ui.question("ข้อมูลของจังหวัดนี้ครบไหม",
            ("มีบันทึกครบทุกปี" if not no_rec_years else f"ไม่มีบันทึกในปี {', '.join(map(str, no_rec_years))}")
            + (f" และมีช่องตัวเลขว่าง {len(blank_cells)} ช่อง" if blank_cells else " ทุกช่องมีตัวเลข"))
ui.table(st_tbl, height=300)
ui.explain(
    what=("ไม่มีบันทึก = ปีนั้นไม่มีชื่อจังหวัดนี้ในไฟล์ของกรม · ว่าง = มีชื่อจังหวัดแต่ช่องตัวเลขไม่ได้กรอก"),
    so_what=("ปีที่ไม่มีบันทึกอาจแปลว่าไม่ท่วม หรือท่วมแต่ไม่ได้รายงานก็ได้ ข้อมูลชุดนี้แยกสองกรณีไม่ได้ "
             "ช่องที่ว่างต้องไม่ถือเป็น 0"),
    now_what=("ขอให้จังหวัดยืนยันตัวเลขของ " + ", ".join(f"{a} ปี {y}" for y, a in blank_cells[:6])
              if blank_cells else "ข้อมูลครบดี ใช้เทียบข้ามปีได้"),
    n=n_years, period=D.PERIOD,
)

# ---------------------------------------------------------------- ประเภทพืช
st.markdown("## พื้นที่เกษตรที่เสียหาย แยกประเภทพืช (2562-2566)")
cp = CROP[(CROP["province"] == prov) & CROP["year"].isin(M.COMPARABLE_AGRI)].groupby("year")[list(CROP_TH)].sum(min_count=1)
cp = cp.reindex(M.COMPARABLE_AGRI)
tot_crop = cp.sum(min_count=1)
if cp.notna().any().any() and tot_crop.sum() > 0:
    main_crop = tot_crop.idxmax()
    ui.question("พืชประเภทไหนเสียหายมากที่สุด",
                f"{CROP_TH[main_crop]} {fmt(tot_crop[main_crop])} ไร่ "
                f"คิดเป็น {tot_crop[main_crop] / tot_crop.sum() * 100:.0f}% ของพื้นที่เกษตรที่เสียหายช่วง 2562-2566")
    C.show(C.stacked_bars([str(y) for y in cp.index],
                          {CROP_TH[k]: cp[k].fillna(0).tolist() for k in CROP_TH},
                          "พื้นที่เสียหาย (ไร่)", height=340,
                          colors=[c["teal"], c["amber"], c["violet"]], show_text=False))
    miss_y = [str(y) for y in cp.index if cp.loc[y].isna().all()]
    if miss_y:
        st.caption(f"ปีที่ไม่มีข้อมูลแยกประเภทพืชของจังหวัดนี้ (ไม่ใช่ 0): {', '.join(miss_y)}")
    ui.explain(
        what=f"{CROP_TH[main_crop]}เป็นส่วนใหญ่ของพื้นที่เสียหาย",
        so_what=("ความเสียหายส่วนใหญ่ตกกับชาวนา ซึ่งได้เงินช่วยเหลือต่อไร่ต่ำที่สุด"
                 if main_crop == "rice_rai" else
                 "ไม้ผลและพืชไร่ได้เงินช่วยเหลือต่อไร่สูงกว่านาข้าว มูลค่าความเสียหายต่อไร่จึงสูง"),
        now_what="ใช้สัดส่วนพืชนี้วางแผนเยียวยาและแนะนำการปลูกพืชที่ทนน้ำหรือเลื่อนฤดูปลูกให้พ้นช่วงน้ำมาก",
        n=int(cp.notna().any(axis=1).sum()), period="พ.ศ. 2562-2566",
        limit="ปี 2567-2568 ไฟล์ของกรมไม่แยกประเภทพืชแบบเดียวกัน จึงไม่นำมาแสดง",
    )
else:
    st.info("จังหวัดนี้ไม่มีข้อมูลพื้นที่เกษตรแยกประเภทพืชในปี 2562-2566")

# ---------------------------------------------------------------- เงินช่วยเหลือโดยประมาณ
st.markdown("## คิดเป็นเงินช่วยเหลือภาคเกษตรเท่าไร (ค่าประมาณ)")
money = MONEY.get(prov, np.nan)
if not pd.isna(money) and money > 0:
    mrank = int(MONEY.rank(ascending=False, method="min")[prov])
    per_year = cp.fillna(0)
    per_year_baht = (per_year["rice_rai"] * M.RATE_OLD[0] + per_year["field_rai"] * M.RATE_OLD[1]
                     + per_year["orchard_rai"] * M.RATE_OLD[2]).where(cp.notna().any(axis=1))
    ui.kpis([
        dict(label="รวม 5 ปี (2562-2566)", value=ui.num(money / 1e6, 1), unit="ล้านบาท", tag="ค่าประมาณ",
             compare=f"อันดับ {mrank} จาก {len(MONEY)} จังหวัดที่มีข้อมูล", color="amber"),
        dict(label="เฉลี่ยต่อปี", value=ui.num(per_year_baht.mean() / 1e6, 1), unit="ล้านบาท/ปี", tag="ค่าประมาณ",
             compare="เฉลี่ยเฉพาะปีที่มีข้อมูล", color="amber"),
        dict(label="สัดส่วนของทั้งประเทศ", value=f"{money / MONEY.sum() * 100:.1f}", unit="%", tag="ค่าประมาณ",
             color="violet"),
    ])
    C.show(C.bars([str(y) for y in per_year_baht.index], (per_year_baht / 1e6).tolist(),
                  "เงินช่วยเหลือโดยประมาณ (ล้านบาท)", height=300, color=c["amber"], text_fmt="{:,.1f}"))
    ui.explain(
        what=f"ถ้าจ่ายตามอัตราเดิมทุกไร่ที่เสียหาย {prov} จะใช้เงินราว {ui.num(money / 1e6, 1)} ล้านบาทใน 5 ปี",
        so_what="ตัวเลขนี้บอกขนาดภาระงบเยียวยาที่เกิดซ้ำทุกปี ใช้เทียบกับค่าลงทุนป้องกันได้",
        now_what="ถ้าค่าโครงการป้องกันถาวรต่ำกว่าเงินเยียวยาสะสมหลายปี โครงการนั้นน่าลงทุน (ดูหน้า น่าลงทุนไหม)",
        n=int(cp.notna().any(axis=1).sum()), period="พ.ศ. 2562-2566",
        limit=f"{ui.term('ค่าประมาณขั้นสูง')} ใช้อัตราเดิม นาข้าว {M.RATE_OLD[0]:,} / พืชไร่และพืชผัก {M.RATE_OLD[1]:,} / "
              f"ไม้ผลและไม้ยืนต้น {M.RATE_OLD[2]:,} บาทต่อไร่ ไม่มีเพดานต่อราย ตัวเลขจริงจะต่ำกว่านี้",
    )
    ui.link("น่าลงทุนไหม", "ไปหน้า น่าลงทุนไหม")
else:
    st.info("คำนวณเงินช่วยเหลือไม่ได้ เพราะจังหวัดนี้ไม่มีพื้นที่เกษตรเสียหายแยกประเภทพืชในปี 2562-2566")

# ---------------------------------------------------------------- สรุปภาษาง่าย
st.markdown("## สรุปจังหวัดนี้แบบภาษาง่าย")
trend_txt = ""
dp = d["people"].dropna()
if len(dp) >= 4:
    half = len(dp) // 2
    early, late = dp.iloc[:half].mean(), dp.iloc[-half:].mean()
    if early > 0:
        ch = (late / early - 1) * 100
        trend_txt = (f"ช่วงหลังมีผู้ได้รับผลกระทบเฉลี่ย{'มากขึ้น' if ch > 0 else 'น้อยลง'}กว่าช่วงแรก "
                     f"{abs(ch):.0f}% ")
summary = (
    f"จังหวัด{prov} (ภาค{r['region']}) มีบันทึกน้ำท่วม {int(r['years'])} จาก {n_years} ปี "
    f"รวมผู้ได้รับผลกระทบ {fmt(r['people'])} คน-ครั้ง อยู่อันดับ {int(r['rank_people'])} ของประเทศ "
    f"({fmt(r['share_people'], 2)}% ของทั้งประเทศ) "
    + (f"ปีที่หนักที่สุดคือ {peak_year} " if peak_year else "")
    + trend_txt
    + f"มีผู้เสียชีวิตรวม {fmt(r['deaths'])} คน และพื้นที่เกษตรเสียหาย {fmt(r['agri_rai'])} ไร่ "
    + (f"ข้อมูลมีช่องว่าง {len(blank_cells)} ช่อง ควรอ่านตัวเลขด้วยความระวัง " if blank_cells else "")
    + f"จังหวัดนี้อยู่กลุ่ม \"{r['group']}\""
)
with st.container(border=True):
    st.markdown(summary)
    st.markdown(f"**ข้อเสนอของทีม:** {ADVICE.get(r['group'], 'ติดตามข้อมูลต่อเนื่อง')}")
st.caption("ข้อความนี้สร้างอัตโนมัติจากตัวเลขของจังหวัดที่เลือก · ข้อเสนอเป็นของทีม ตามกลุ่มความเสี่ยงซึ่งเป็นเกณฑ์ที่ทีมตั้งเอง")

ui.how("วิธีคิดตัวเลขในหน้านี้", f"""
- **อันดับ** = เรียงยอดสะสม 7 ปีจากมากไปน้อยใน {n_prov} จังหวัด
- **ค่าเฉลี่ยต่อจังหวัดของประเทศ** = ยอดรวมของปีนั้น / จำนวนจังหวัดที่มีตัวเลขในปีนั้น
- **กลุ่มความเสี่ยง** (เกณฑ์ที่ทีมตั้งเอง): เกิดบ่อย = มีบันทึกตั้งแต่ {M.FREQ_CUT} ปี · รุนแรง = {ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบต่อปีตั้งแต่ {ui.num(cut)} คน · ค่ากลางของ{prov} = {fmt(r['median_people'])} คน
- **แนวโน้มในสรุป** = ค่าเฉลี่ยครึ่งหลังของปีที่มีตัวเลข เทียบครึ่งแรก
- **เงินช่วยเหลือ** = ไร่แต่ละประเภทพืช x อัตราเดิมต่อไร่ ปี 2562-2566 (ค่าประมาณ)
- ข้อมูลพืช: final/agri_by_crop.csv ตัดแถวหมายเหตุที่ไม่ใช่ชื่อจังหวัดออกก่อนคำนวณ
""")
ui.link("เทียบจังหวัด", "เทียบจังหวัดนี้กับจังหวัดอื่น")

ui.findings(F.build(["missing", "money"]))
