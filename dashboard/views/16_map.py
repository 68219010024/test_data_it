"""หน้า 16: แผนที่ (ใช้ข้อมูลครบ 7 ปีเสมอ)

แผนที่วงกลมรายจังหวัด ขนาดวงกลม = ค่าตัวชี้วัด สีตามกลุ่มความเสี่ยงหรือตามภาค
และแผนที่เคลื่อนไหวรายปี ดูว่าน้ำท่วมย้ายไปที่ไหนใน 7 ปี
ทุกตัวเลขคำนวณจากตารางมาตรฐานตอนเปิดหน้า ตำแหน่งจังหวัดทีมใส่เอง (core/geo.py)
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import geo
from core import metrics as M
from core import ui
from core.theme import current, plotly_layout

PAGE = "แผนที่"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

YEARS_KEY = "years_rec"
METRIC_OPTS = {**D.METRIC_TH, YEARS_KEY: "จำนวนปีที่เกิด (ปี จาก 7 ปี)"}
NO_REGION = "ไม่ระบุภาค"


@st.cache_data(show_spinner=False)
def base_tables():
    m = D.master()
    s, cut = M.groups(m)
    reg = D.table("province_region", "final")[["province", "region"]].copy()
    reg["region"] = reg["region"].where(~reg["region"].str.startswith("ไม่มี"), NO_REGION)
    info = s[["province", "group"]].merge(reg, on="province", how="left")
    info["region"] = info["region"].fillna(NO_REGION)
    return m, info, cut


def value_table(m: pd.DataFrame, metric: str, year) -> pd.DataFrame:
    """ค่าต่อจังหวัด year = None คือรวมทุกปี  ค่าว่างคงเป็นค่าว่าง (sum min_count=1)"""
    d = m if year is None else m[m["year"] == year]
    if metric == YEARS_KEY:
        v = d.groupby("province")["year"].nunique().astype(float)
    else:
        v = d.groupby("province")[metric].sum(min_count=1)
    return v.rename("value").reset_index()


m, info, cut = base_tables()
c = current()

# ---------------------------------------------------------------- ประโยคสรุปบนหัว (ผู้ได้รับผลกระทบสะสม)
pv = value_table(m, "people", None).merge(info, on="province", how="left")
top10 = pv.nlargest(10, "value")
reg_top10 = top10["region"].value_counts()
reg_share = pv.groupby("region")["value"].sum(min_count=1) / pv["value"].sum() * 100
reg_share = reg_share.drop(NO_REGION, errors="ignore").sort_values(ascending=False)
lead_reg, lead_n = reg_top10.index[0], int(reg_top10.iloc[0])

ui.hero(
    kicker=f"แผนที่น้ำท่วมรายจังหวัด · {D.PERIOD}",
    lead=(f"10 จังหวัดที่ผู้ได้รับผลกระทบสะสมมากที่สุด อยู่ภาค{lead_reg} {lead_n} จังหวัด "
          + (f"และทั้งภาครับผลกระทบรวม {reg_share.iloc[0]:.1f}% ของประเทศ" if reg_share.index[0] == lead_reg
             else f"ส่วนภาค{reg_share.index[0]} รับผลกระทบรวม {reg_share.iloc[0]:.1f}% ของประเทศ")),
    sub="วงกลมยิ่งใหญ่ ยิ่งเสียหายมาก · เลือกตัวชี้วัด ปี และการแยกสีได้ด้านล่าง",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- ตัวเลือก
st.markdown("## แผนที่ความเสียหายรายจังหวัด")
k1, k2, k3 = st.columns([2.2, 1.4, 1.6])
metric = k1.selectbox("ตัวชี้วัด (ขนาดวงกลม)", list(METRIC_OPTS), format_func=METRIC_OPTS.get, key="map_metric")
year_opt = k2.selectbox("ปี", ["รวม 7 ปี"] + D.YEARS, key="map_year",
                        format_func=lambda y: y if isinstance(y, str) else f"พ.ศ. {y}")
color_by = k3.radio("แยกสีตาม", ["กลุ่มความเสี่ยง", "ภาค"], horizontal=True, key="map_color")

year = None if isinstance(year_opt, str) else int(year_opt)
if metric == YEARS_KEY and year is not None:
    st.info("จำนวนปีที่เกิดนับได้เฉพาะเมื่อดูรวม 7 ปี จึงแสดงแบบรวม 7 ปีให้แทน")
    year = None
period_txt = D.PERIOD if year is None else f"พ.ศ. {year}"
vlabel = METRIC_OPTS[metric]
unit = vlabel.split("(")[-1].rstrip(")") if "(" in vlabel else ""

vt = value_table(m, metric, year).merge(info, on="province", how="left")
gcol = "group" if color_by == "กลุ่มความเสี่ยง" else "region"
blank = sorted(vt[vt["value"].isna()]["province"])
no_rec = sorted(set(D.province_list()) - set(vt["province"]))
shown = vt.dropna(subset=["value"]).copy()
shown["กลุ่ม"] = shown["group"]
shown["ภาค"] = shown["region"]

if ui.guard_empty(shown):
    st.stop()

top5 = shown.nlargest(5, "value")
reg_of_top = shown.nlargest(10, "value")["region"].value_counts()
by_reg = shown.groupby("region")["value"].sum() / shown["value"].sum() * 100 if shown["value"].sum() else None

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (ตามตัวเลือกด้านบน)
_mname = vlabel.split(" (")[0]
_tr = reg_of_top.drop(NO_REGION, errors="ignore")
_br = by_reg.drop(NO_REGION, errors="ignore").sort_values(ascending=False) if (
    by_reg is not None and metric != YEARS_KEY) else pd.Series(dtype=float)
_ans = (f"{_mname} ({period_txt}) มากที่สุดที่ {top5['province'].iloc[0]} ({ui.num(top5['value'].iloc[0])} {unit}) "
        + (f"10 อันดับแรกอยู่ภาค{_tr.index[0]} {int(_tr.iloc[0])} จังหวัด" if len(_tr) else ""))
if len(_br):
    _ans += f" และภาค{_br.index[0]} รับไป {_br.iloc[0]:.1f}% ของทั้งประเทศ"
_g10 = shown.nlargest(10, "value")["group"].value_counts()
ui.brief(
    "ความเสียหายกระจุกอยู่ภาคไหน จังหวัดไหนของประเทศ",
    _ans,
    [("เด่น", f"5 วงกลมใหญ่สุด: {', '.join(top5['province'])}",
      f"ใน 10 อันดับแรกเป็นกลุ่ม{_g10.index[0]} {int(_g10.iloc[0])} จังหวัด" if len(_g10) else "", "จังหวัดที่โดนหนักสุด"),
     ("ต้องระวัง", "วงกลมบอกจังหวัด ไม่ใช่จุดที่ท่วมจริง",
      (f"ตัวเลขว่าง {len(blank)} จังหวัดจึงไม่มีวงกลม · " if blank else "")
      + "ยอดยังไม่หารประชากร จังหวัดใหญ่จึงดูหนักกว่า", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "วางคลังอุปกรณ์ใกล้กลุ่มวงกลมใหญ่",
      (f"เริ่มจากภาค{_br.index[0]} แล้วใช้ตารางจัดอันดับเลือกจังหวัดภายในเขต" if len(_br)
       else "ใช้ตารางจัดอันดับเลือกจังหวัดภายในเขต"), "วิเคราะห์ตามกลุ่มและภาค")],
    tag="คำนวณ")

ui.question(
    f"{vlabel.split(' (')[0]}{'สะสม' if year is None and metric != YEARS_KEY else ''} กระจุกอยู่ตรงไหนของประเทศ ({period_txt})",
    f"มากที่สุดคือ {top5['province'].iloc[0]} ({ui.num(top5['value'].iloc[0])} {unit}) "
    f"และ 10 อันดับแรกอยู่ภาค{reg_of_top.index[0]} {int(reg_of_top.iloc[0])} จังหวัด",
)
fig = C.bubble_map(shown, "value", vlabel, group_col=gcol, height=860,
                   extra_cols=["กลุ่ม", "ภาค"])
C.show(fig)
st.caption(f"ตำแหน่งวงกลม: {geo.GEO_LABEL}")
st.caption("เส้นขอบประเทศโหลดจากอินเทอร์เน็ต ถ้าออฟไลน์จะเห็นแค่วงกลม ให้ดูตารางจัดอันดับด้านล่างแทน "
           "· ชื่อจังหวัดแสดงเฉพาะ 10 อันดับแรก ชี้ที่วงกลมเพื่อดูจังหวัดอื่น")
if blank or no_rec:
    parts = []
    if blank:
        parts.append(f"มีบันทึกแต่ตัวเลขว่าง {len(blank)} จังหวัด (ไม่ใช่ 0 จึงไม่วาดวงกลม): {', '.join(blank)}")
    if no_rec:
        parts.append(f"ไม่มีแถวบันทึกในช่วงนี้ {len(no_rec)} จังหวัด")
    st.caption(" · ".join(parts))

if by_reg is not None and metric != YEARS_KEY:
    br = by_reg.drop(NO_REGION, errors="ignore").sort_values(ascending=False)
    so = (f"ภาค{br.index[0]} รับไป {br.iloc[0]:.1f}% และภาค{br.index[1]} {br.iloc[1]:.1f}% "
          "ความเสียหายจึงไม่ได้กระจายเท่ากันทั่วประเทศ แต่เกาะกลุ่มตามพื้นที่ลุ่มและลุ่มน้ำใหญ่")
else:
    so = ("จังหวัดที่เกิดน้ำท่วมแทบทุกปีกระจายอยู่หลายภาค ความถี่อย่างเดียวจึงบอกไม่ได้ว่าใครหนัก "
          "ต้องดูคู่กับขนาดความเสียหาย")
grp_top = shown.nlargest(10, "value")["group"].value_counts()
ui.explain(
    what=f"วงกลมใหญ่ที่สุด 5 อันดับคือ {', '.join(top5['province'])} "
         f"ใน 10 อันดับแรกเป็นกลุ่ม{grp_top.index[0]} {int(grp_top.iloc[0])} จังหวัด",
    so_what=so,
    now_what="ใช้แผนที่เลือกที่ตั้งคลังอุปกรณ์และกำลังสำรองระดับเขตให้ใกล้กลุ่มวงกลมใหญ่ "
             "แล้วใช้ตารางด้านล่างเรียงลำดับจังหวัดภายในเขต",
    n=len(shown), period=period_txt,
    limit=f"กลุ่มความเสี่ยงเป็นเกณฑ์ที่ทีมตั้งเอง (เกิดตั้งแต่ {M.FREQ_CUT} ปี และ{ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบ "
          f"ตั้งแต่ {ui.num(cut)} คน) · ภาคตามไฟล์ปี 2567-2568 ของกรม · ยอดยังไม่หารประชากร",
)

# ---------------------------------------------------------------- ตารางจัดอันดับ (สำรองเมื่อแผนที่ไม่ขึ้น)
with st.expander(f"ตารางจัดอันดับตาม{vlabel} ({period_txt}) ใช้แทนแผนที่ได้", expanded=False):
    tb = vt.sort_values("value", ascending=False, na_position="last").reset_index(drop=True)
    yrs = m.groupby("province")["year"].nunique()
    out = pd.DataFrame({
        "อันดับ": np.where(tb["value"].notna(), np.arange(1, len(tb) + 1), np.nan),
        "จังหวัด": tb["province"], "ภาค": tb["region"], "กลุ่มความเสี่ยง": tb["group"],
        vlabel: tb["value"],
        "สัดส่วนของทั้งประเทศ (%)": (tb["value"] / tb["value"].sum() * 100) if metric != YEARS_KEY else np.nan,
        "จำนวนปีที่มีบันทึก (จาก 7)": tb["province"].map(yrs),
    })
    if metric == YEARS_KEY:
        out = out.drop(columns=["สัดส่วนของทั้งประเทศ (%)"])
    ui.table(out, height=420, fmt={"สัดส่วนของทั้งประเทศ (%)": "{:.2f}"})
    ui.download(out, f"แผนที่_อันดับ_{metric}_{year or 'รวม'}")

# ---------------------------------------------------------------- น้ำท่วมย้ายที่ไปไหนใน 7 ปี
st.markdown("## น้ำท่วมย้ายไปที่ไหนบ้างใน 7 ปี")
a1, a2 = st.columns([2.2, 3])
metric_a = a1.selectbox("ตัวชี้วัด (แผนที่เคลื่อนไหว)", D.METRICS, format_func=D.METRIC_TH.get, key="map_anim_metric")
color_a = a2.radio("แยกสีตาม ", ["กลุ่มความเสี่ยง", "ภาค"], horizontal=True, key="map_anim_color")
vlab_a = D.METRIC_TH[metric_a]


@st.cache_data(show_spinner=False)
def anim_table(metric: str) -> pd.DataFrame:
    mm, inf, _ = base_tables()
    grid = pd.MultiIndex.from_product([D.YEARS, sorted(inf["province"])], names=["year", "province"]).to_frame(index=False)
    d = grid.merge(mm[["year", "province", metric, "rows_src"]], on=["year", "province"], how="left")
    d = d.merge(inf, on="province", how="left")
    d = d[d["province"].isin(geo.PROV_COORD)]
    d["lat"] = d["province"].map(lambda p: geo.PROV_COORD[p][0])
    d["lon"] = d["province"].map(lambda p: geo.PROV_COORD[p][1])
    d["สถานะ"] = np.where(d[metric].notna(), d[metric].map(lambda v: f"{v:,.0f}"),
                          np.where(d["rows_src"].notna(), "ว่าง (ไม่ใช่ 0)", "ไม่มีบันทึก"))
    d["_size"] = d[metric].fillna(0).clip(lower=0)   # ใช้กำหนดขนาดเท่านั้น ค่าว่างไม่วาด (ขนาด 0)
    return d


ad = anim_table(metric_a)
acol = "group" if color_a == "กลุ่มความเสี่ยง" else "region"
cmap = {"ซ้ำซากและรุนแรง": c["danger"], "ซ้ำซากแต่ความรุนแรงต่ำ": c["amber"],
        "นาน ๆ ครั้งแต่รุนแรง": c["water"], "ความเสี่ยงต่ำ": c["muted"],
        "เหนือ": c["water"], "กลาง": c["amber"], "ตะวันออก": c["teal"],
        "ตะวันออกเฉียงเหนือ": c["violet"], "ใต้": c["danger"], NO_REGION: c["muted"]}
order = sorted(ad[acol].dropna().unique())
fa = px.scatter_geo(
    ad, lat="lat", lon="lon", size="_size", color=acol, animation_frame="year",
    hover_name="province", custom_data=["สถานะ", acol], size_max=48,
    color_discrete_map=cmap, category_orders={acol: order, "year": D.YEARS})
fa.update_traces(hovertemplate="%{hovertext}<br>" + vlab_a + ": %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
                 marker=dict(opacity=0.75, line=dict(color=c["surface"], width=1)))
for fr in fa.frames:
    for tr in fr.data:
        tr.hovertemplate = "%{hovertext}<br>" + vlab_a + ": %{customdata[0]}<br>%{customdata[1]}<extra></extra>"
# กรอบเดียวกับแผนที่ด้านบน: เต็มความกว้าง เห็นทั้งประเทศ (ไม่ใส่ป้ายชื่อประเทศ เพราะเฟรมแอนิเมชันอ้างลำดับชั้นข้อมูล)
C.geo_frame(fa, labels=False)
for fr in fa.frames:          # ชั้นข้อมูลเลื่อนไป 1 ตำแหน่งหลังใส่ชั้นพื้นประเทศ
    fr.traces = [i + 1 for i in range(len(fr.data))]
fa.update_layout(**plotly_layout(height=820, showlegend=True, margin=dict(l=0, r=0, t=10, b=0),
                                 legend_title_text=""))
if fa.layout.sliders:
    fa.layout.sliders[0].update(currentvalue=dict(prefix="ปี พ.ศ. ", font=dict(color=c["text"])),
                                font=dict(color=c["text"]))
if fa.layout.updatemenus:
    fa.layout.updatemenus[0].update(font=dict(color="#10243D"))
    try:
        fa.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 1200
    except Exception:
        pass

# ใครหนักสุดในแต่ละปี และภาคที่หนักสุดของปีนั้น
yr = ad.dropna(subset=[metric_a])
lead_rows = []
for y_, g_ in yr.groupby("year"):
    tot = g_[metric_a].sum()
    rs = g_.groupby("region")[metric_a].sum().drop(NO_REGION, errors="ignore").sort_values(ascending=False)
    top = g_.nlargest(1, metric_a).iloc[0]
    lead_rows.append({"ปี พ.ศ.": int(y_), "จังหวัดที่หนักสุด": top["province"],
                      vlab_a: top[metric_a],
                      "ภาคที่หนักสุด": rs.index[0] if len(rs) else "-",
                      "ส่วนแบ่งของภาคนั้น (%)": rs.iloc[0] / tot * 100 if tot and len(rs) else np.nan,
                      "จังหวัดที่มีตัวเลข": int(g_["province"].nunique())})
lead = pd.DataFrame(lead_rows)
reg_counts = lead["ภาคที่หนักสุด"].value_counts()

ui.question("แต่ละปีน้ำท่วมหนักอยู่ภาคเดิมหรือย้ายที่",
            f"ภาค{reg_counts.index[0]} หนักที่สุด {int(reg_counts.iloc[0])} จาก {len(lead)} ปี "
            + (f"ปีที่เหลือย้ายไปภาค{' ภาค'.join(reg_counts.index[1:])}" if len(reg_counts) > 1 else "ทุกปีอยู่ภาคเดียวกัน"))
C.show(fa)
st.caption(f"ตำแหน่งวงกลม: {geo.GEO_LABEL}")
st.caption("กดปุ่มเล่นหรือเลื่อนแถบปีใต้แผนที่ · ขนาดวงกลมเทียบกันได้ทุกปี (ใช้สเกลเดียวกัน) "
           "· จังหวัดที่ตัวเลขว่างหรือไม่มีบันทึกในปีนั้นจะไม่มีวงกลม ชี้ที่ตำแหน่งเพื่อดูสถานะ")

# แท่งซ้อนส่วนแบ่งรายภาค ใช้ดูการย้ายที่แบบไม่ต้องกดเล่น
regs = [r for r in ["เหนือ", "ตะวันออกเฉียงเหนือ", "กลาง", "ตะวันออก", "ใต้", NO_REGION]
        if r in set(yr["region"])]
piv = yr.groupby(["year", "region"])[metric_a].sum().unstack().reindex(columns=regs)
share = piv.div(piv.sum(axis=1), axis=0) * 100
st.markdown(f"**ส่วนแบ่ง{vlab_a.split(' (')[0]}ของแต่ละภาค รายปี (%)**")
C.show(C.stacked_bars([str(y) for y in share.index],
                      {r: share[r].fillna(0).round(1).tolist() for r in regs},
                      "ส่วนแบ่งของทั้งประเทศในปีนั้น (%)", height=360,
                      colors=[cmap[r] for r in regs]))
swing = (share.max() - share.min()).drop(NO_REGION, errors="ignore").sort_values(ascending=False)
ui.explain(
    what=f"ภาคที่หนักสุดแต่ละปีสลับกันไป ภาค{reg_counts.index[0]} นำ {int(reg_counts.iloc[0])} ปี "
         f"ส่วนแบ่งของภาค{swing.index[0]} แกว่งมากที่สุด ต่ำสุด {share[swing.index[0]].min():.0f}% "
         f"ถึงสูงสุด {share[swing.index[0]].max():.0f}%",
    so_what="พื้นที่ที่หนักที่สุดย้ายตามทิศทางของพายุและฝนในแต่ละปี "
            "แผนรับมือที่ตั้งไว้ภาคเดียวตายตัวจะไม่พอ ต้องย้ายกำลังและอุปกรณ์ได้",
    now_what="วางคลังอุปกรณ์ถาวรในภาคที่หนักบ่อย และมีชุดเคลื่อนที่เร็วข้ามภาคสำหรับปีที่ฝนไปตกหนักที่อื่น",
    n=len(yr), period=D.PERIOD,
    limit="ส่วนแบ่งคิดจากจังหวัดที่มีตัวเลขเท่านั้น ปีที่มีจังหวัดตัวเลขว่าง (เช่น 2567) ส่วนแบ่งของภาคนั้นจะต่ำกว่าจริง "
          "· จังหวัดที่ไม่มีข้อมูลภาคในไฟล์ของกรมรวมไว้เป็น \"ไม่ระบุภาค\"",
)
with st.expander("ตารางจังหวัดและภาคที่หนักที่สุดของแต่ละปี"):
    ui.table(lead, height=300, fmt={"ส่วนแบ่งของภาคนั้น (%)": "{:.1f}"})
    ui.download(lead, f"แผนที่_หนักสุดรายปี_{metric_a}")

ui.how("วิธีทำแผนที่นี้", f"""
- **ตำแหน่ง**: ข้อมูลของกรม ปภ. ไม่มีพิกัด ทีมใส่ตำแหน่งตัวเมืองของแต่ละจังหวัดเอง ({len(geo.PROV_COORD)} จังหวัด) วงกลมจึงบอกแค่ "จังหวัดไหน" ไม่ได้บอกจุดที่น้ำท่วมจริง
- **ขนาดวงกลม**: พื้นที่วงกลมเป็นสัดส่วนกับค่า (ใช้รากที่สอง) วงกลมที่ใหญ่กว่า 2 เท่าแปลว่าค่ามากกว่าราว 4 เท่า
- **รวม 7 ปี**: บวกค่าของทุกปี ปีที่ว่างไม่นับเป็น 0 ถ้าว่างทุกปีจังหวัดนั้นจะไม่มีวงกลม
- **กลุ่มความเสี่ยง** (เกณฑ์ที่ทีมตั้งเอง): เกิดบ่อย = มีบันทึกตั้งแต่ {M.FREQ_CUT} จาก 7 ปี · รุนแรง = {ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบต่อปีตั้งแต่ {ui.num(cut)} คน (เปอร์เซ็นไทล์ที่ {int(M.SEV_Q * 100)} ของประเทศ)
- **ภาค**: ตามคอลัมน์ภาคในไฟล์ปี 2567-2568 ของกรม
""")

ui.findings(F.build(["region", "concentration"]))
