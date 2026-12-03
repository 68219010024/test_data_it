"""หน้า 17: วิเคราะห์ตามกลุ่มและภาค (คำนวณสดตามตัวกรองปี/จังหวัด)

ก) กลุ่มเสี่ยง 4 กลุ่ม (ความถี่ x ความรุนแรง) + ความไวต่อเกณฑ์
ข) ภาค: ยอดรวม เทียบต่อจังหวัด ภาค x ปี อัตราเสียชีวิต การกระจายรายจังหวัด
ค) ตารางไขว้ กลุ่ม x ภาค
"""
import math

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

PAGE = "วิเคราะห์ตามกลุ่มและภาค"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

GORDER = ["ซ้ำซากและรุนแรง", "ซ้ำซากแต่ความรุนแรงต่ำ", "นาน ๆ ครั้งแต่รุนแรง", "ความเสี่ยงต่ำ"]
NO_REG = "ไม่มีข้อมูลภาคในไฟล์"

hero_slot = st.container()   # หัวหน้าเติมทีหลัง เพื่อให้ประโยคสรุปตรงกับตัวกรองรอบนี้
years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)
if ui.guard_empty(df):
    st.stop()
reg = D.table("province_region", "final")
lead = "แบ่งจังหวัดเป็น 4 กลุ่มตามความถี่และความรุนแรง แล้วดูว่าผลกระทบไปกระจุกที่กลุ่มและภาคใด"
if len(df) and df["people"].notna().any() and len(reg):
    _rs = M.region_summary(df, reg)
    _rs = _rs[~_rs["region"].astype(str).str.startswith("ไม่มี")]
    if len(_rs):
        _t = _rs.iloc[0]
        lead = (f"ภาค{_t['region']}มี {int(_t['n_prov'])} จังหวัด ({_t['share_prov']:.0f}% ของจังหวัดที่มีบันทึก) "
                f"แต่รับผลกระทบ {_t['share_people']:.0f}% ของผู้ได้รับผลกระทบทั้งหมดในช่วงที่เลือก")
with hero_slot:
    ui.hero(kicker=f"กลุ่มเสี่ยงและภาค · ปี {years[0]}-{years[1]}", lead=lead,
            sub="กลุ่มเสี่ยงใช้เกณฑ์ที่ทีมตั้งเอง · ภาคตามการแบ่งของกรม ปภ. ในไฟล์ปี 2567-2568 · คำนวณสดตามตัวกรอง")

c = current()
GCOL = {"ซ้ำซากและรุนแรง": c["danger"], "ซ้ำซากแต่ความรุนแรงต่ำ": c["amber"],
        "นาน ๆ ครั้งแต่รุนแรง": c["water"], "ความเสี่ยงต่ำ": c["muted"]}
n_years = int(df["year"].nunique())
period = f"ปี {years[0]}-{years[1]}" + (f" · {len(provs)} จังหวัดที่เลือก" if provs else "")

# เกณฑ์ "เกิดบ่อย" ของทีมคือ 6 จาก 7 ปี ถ้าเลือกช่วงปีสั้นกว่า 7 ปี ปรับตามสัดส่วนเดิม
freq_cut = M.FREQ_CUT if n_years >= len(D.YEARS) else max(1, math.ceil(M.FREQ_CUT / len(D.YEARS) * n_years))

S, cut = M.groups(df, freq_cut=freq_cut, sev_q=M.SEV_Q)
S["group"] = pd.Categorical(S["group"], GORDER, ordered=True)
GS = M.group_summary(S.assign(group=S["group"].astype(str)))
GS = GS.set_index("group").reindex(GORDER)
GS["n_prov"] = GS["n_prov"].fillna(0).astype(int)
tot_d = GS["deaths"].sum()
GS["share_prov"] = GS["n_prov"] / GS["n_prov"].sum() * 100
GS["share_deaths"] = GS["deaths"] / tot_d * 100 if tot_d else np.nan

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (ตามตัวกรอง)
_tg = GS.loc["ซ้ำซากและรุนแรง"]
_rk = pd.DataFrame()
if len(reg) and df["people"].notna().any():
    _rk = M.region_summary(df, reg)
    _rk = _rk[~_rk["region"].astype(str).str.startswith("ไม่มี")].reset_index(drop=True)
_ans = (f"กลุ่มซ้ำซากและรุนแรง {int(_tg['n_prov'])} จังหวัด ({ui.num(_tg['share_prov'], 0)}% ของจังหวัด) "
        f"รับผู้ได้รับผลกระทบ {ui.num(_tg['share_people'], 0)}%")
if len(_rk):
    _ans += f" · ภาคที่หนักสุดคือภาค{_rk.iloc[0]['region']} ({_rk.iloc[0]['share_people']:.0f}%)"
_ans += f" ({period})"
_lo = GS.loc["นาน ๆ ครั้งแต่รุนแรง"]
ui.brief(
    "ความเสียหายไปกระจุกที่กลุ่มจังหวัดไหนและภาคไหน",
    _ans,
    [("เด่น", f"กลุ่มซ้ำซากและรุนแรงรับ {ui.num(_tg['share_people'], 0)}%",
      f"เกิดอย่างน้อย {freq_cut} ปี และ{ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบตั้งแต่ {ui.num(cut)} คนต่อปี",
      "จังหวัดซ้ำซาก"),
     ("ต้องระวัง", f"กลุ่มนาน ๆ ครั้งแต่รุนแรง {int(_lo['n_prov'])} จังหวัด",
      f"ไม่ได้ท่วมทุกปีแต่รับผลกระทบ {ui.num(_lo['share_people'], 0)}% ถ้าดูแค่ความถี่จะพลาดกลุ่มนี้ · "
      "เกณฑ์แบ่งกลุ่มเป็นของทีม", "ค่าผิดปกติ"),
     ("ควรทำ", "แบ่งงบตามส่วนแบ่งผลกระทบ",
      (f"ตั้งคลังและกำลังสำรองระดับเขตในภาค{_rk.iloc[0]['region']}ก่อน แล้วเลือกจังหวัดกลุ่มเสี่ยงภายในภาค"
       if len(_rk) else "จัดสรรตามส่วนแบ่งผลกระทบ ไม่ใช่ตามจำนวนจังหวัด"), "ข้อเสนอจัดสรรงบ")],
    tag="คำนวณ")

# ====================================================================== ก) กลุ่มเสี่ยง
st.markdown("## ก) กลุ่มเสี่ยง 4 กลุ่ม: เกิดบ่อยแค่ไหน x หนักแค่ไหน")
top_g = GS.loc["ซ้ำซากและรุนแรง"]
ui.kpis([
    dict(label="จังหวัดในการวิเคราะห์", value=ui.num(len(S)), unit="จังหวัด", tag="คำนวณ", color="water"),
    dict(label="เกณฑ์ เกิดบ่อย", value=f"≥ {freq_cut}", unit=f"ปี จาก {n_years} ปี", tag="เกณฑ์ที่ทีมตั้งเอง",
         color="violet"),
    dict(label="เกณฑ์ รุนแรง", value=ui.num(cut), unit="คน (ค่ากลางต่อปี)", tag="เกณฑ์ที่ทีมตั้งเอง",
         compare=f"เปอร์เซ็นไทล์ที่ {int(M.SEV_Q * 100)} ของจังหวัด", color="violet"),
    dict(label="กลุ่มซ้ำซากและรุนแรง", value=ui.num(top_g["n_prov"]), unit="จังหวัด", tag="คำนวณ",
         compare=f"รับผลกระทบ {ui.num(top_g['share_people'], 1)}%", color="danger"),
])

ui.question("จังหวัดไหนท่วมทั้งบ่อยและหนัก",
            f"มี {int(top_g['n_prov'])} จังหวัดอยู่มุมขวาบน (เกิดอย่างน้อย {freq_cut} ปี และ{ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบ "
            f"ตั้งแต่ {ui.num(cut)} คนต่อปี)")
if len(S) >= 2:
    C.show(C.matrix4(S.assign(group=S["group"].astype(str)), "years", "median_people", "province", "group",
                     vline=freq_cut - 0.5, hline=cut,
                     xlab="จำนวนปีที่มีบันทึกน้ำท่วม (ปี)", ylab="ค่ากลางผู้ได้รับผลกระทบต่อปี (คน)"))
else:
    st.info("เลือกไว้จังหวัดเดียว จึงไม่วาดเมทริกซ์ (ต้องมีหลายจังหวัดจึงจะเทียบกันได้) ดูตารางกลุ่มด้านล่างแทน")
ui.explain(
    what=f"เส้นประแนวตั้งคือเกณฑ์ เกิดบ่อย ({freq_cut} ปีขึ้นไป) เส้นประแนวนอนคือเกณฑ์ รุนแรง ({ui.num(cut)} คน) "
         f"มุมขวาบนมี {int(top_g['n_prov'])} จังหวัด",
    so_what="จังหวัดมุมขวาบนต้องการทั้งงานป้องกันระยะยาวและความพร้อมรับมือทุกปี ส่วนมุมซ้ายบน (นาน ๆ ครั้งแต่หนัก) "
            "ต้องการแผนฉุกเฉินมากกว่าโครงสร้างถาวร",
    now_what="ใช้มุมขวาบนเป็นรายชื่อเป้าหมายแรก แล้วตรวจความไวของเกณฑ์ด้านล่างก่อนสรุป",
    n=len(S), period=period,
    limit=f"เกณฑ์ทั้งสองเส้นเป็นเกณฑ์ที่ทีมตั้งเอง · {ui.term('ค่ากลาง')}คิดจากปีที่มีตัวเลข (ปีที่ว่างไม่นับเป็นศูนย์)")
ui.how("วิธีแบ่งกลุ่ม", f"""
- **ความถี่** = จำนวนปีที่จังหวัดมีบันทึกน้ำท่วมในช่วงที่เลือก ({n_years} ปี) เกณฑ์ เกิดบ่อย = ตั้งแต่ {freq_cut} ปี
  (เกณฑ์เดิมของทีม {M.FREQ_CUT} จาก 7 ปี ถ้าเลือกช่วงสั้นลงจะปรับตามสัดส่วน)
- **ความรุนแรง** = {ui.term('ค่ากลาง')} ของผู้ได้รับผลกระทบต่อปี เกณฑ์ รุนแรง = อยู่ในกลุ่มบน
  {100 - int(M.SEV_Q * 100)}% ของจังหวัด (เปอร์เซ็นไทล์ที่ {int(M.SEV_Q * 100)} = {ui.num(cut)} คน)
- ใช้ค่ากลางแทนค่าเฉลี่ย เพราะปีที่ท่วมใหญ่ปีเดียวไม่ทำให้จังหวัดดูรุนแรงเกินจริง
""")

# ---------------------------------------------------------------- ส่วนแบ่งของแต่ละกลุ่ม
ui.question("แต่ละกลุ่มมีจังหวัดกี่ % แต่รับความเสียหายกี่ %",
            f"กลุ่มซ้ำซากและรุนแรงมี {ui.num(top_g['share_prov'], 0)}% ของจังหวัด แต่รับผู้ได้รับผลกระทบ "
            f"{ui.num(top_g['share_people'], 0)}% และพื้นที่เกษตรเสียหาย {ui.num(top_g['share_agri'], 0)}%")
C.show(C.grouped_bars(
    GORDER,
    {"ส่วนแบ่งจำนวนจังหวัด (%)": GS["share_prov"].fillna(0).tolist(),
     "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": GS["share_people"].fillna(0).tolist(),
     "ส่วนแบ่งพื้นที่เกษตรเสียหาย (%)": GS["share_agri"].fillna(0).tolist()},
    "ร้อยละของทั้งหมดในช่วงที่เลือก (%)", xlab="กลุ่มจังหวัด", height=380))
gs_tbl = pd.DataFrame({
    "กลุ่ม": GORDER, "จำนวนจังหวัด": GS["n_prov"].values,
    "ส่วนแบ่งจังหวัด (%)": GS["share_prov"].values,
    "ผู้ได้รับผลกระทบ (คน-ครั้ง)": GS["people"].values, "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": GS["share_people"].values,
    "ผู้เสียชีวิต (คน)": GS["deaths"].values, "ส่วนแบ่งผู้เสียชีวิต (%)": GS["share_deaths"].values,
    "พื้นที่เกษตรเสียหาย (ไร่)": GS["agri"].values, "ส่วนแบ่งพื้นที่เกษตร (%)": GS["share_agri"].values,
})
f1 = {k: "{:,.1f}" for k in gs_tbl.columns if "(%)" in k}
ui.table(gs_tbl, height=230, fmt=f1)
ui.download(gs_tbl, "สรุปกลุ่มเสี่ยง")
ratio = (top_g["share_people"] / top_g["share_prov"]) if top_g["share_prov"] else np.nan
ui.explain(
    what=f"กลุ่มซ้ำซากและรุนแรงรับผลกระทบมากกว่าส่วนแบ่งจำนวนจังหวัดของตัวเองราว {ui.num(ratio, 1)} เท่า "
         f"และมีผู้เสียชีวิต {ui.num(top_g['share_deaths'], 0)}% ของทั้งหมด",
    so_what="ถ้าแบ่งทรัพยากรเท่ากันทุกจังหวัด กลุ่มนี้จะได้น้อยกว่าความเสียหายที่เกิดจริงมาก",
    now_what="จัดสรรตามส่วนแบ่งผลกระทบ ไม่ใช่ตามจำนวนจังหวัด (ดูหน้า ข้อเสนอจัดสรรงบ)",
    n=len(S), period=period,
    limit="ยอดรวมของกลุ่มรวมเฉพาะปีที่มีตัวเลข · ผู้ได้รับผลกระทบนับเป็นคน-ครั้ง (คนเดิมท่วมหลายปีนับซ้ำ)")

# ---------------------------------------------------------------- รายชื่อจังหวัดในแต่ละกลุ่ม
st.markdown("### รายชื่อจังหวัดในแต่ละกลุ่ม")
cols = st.columns(4)
for col, g in zip(cols, GORDER):
    sub = S[S["group"] == g].sort_values("median_people", ascending=False)
    names = " · ".join(sub["province"]) if len(sub) else "ไม่มี"
    col.markdown(
        f'<div class="fd-stat" style="--accent:{GCOL[g]}"><div class="lab">{g}</div>'
        f'<div class="val">{len(sub)}</div><div class="unit">จังหวัด</div>'
        f'<div class="cmp" style="line-height:1.6">{names}</div></div>', unsafe_allow_html=True)
st.caption("เรียงจากค่ากลางผู้ได้รับผลกระทบต่อปีมากไปน้อย")
plist = S[["province", "group", "years", "median_people", "total_people", "total_deaths", "total_agri"]].copy()
plist = plist.sort_values(["group", "median_people"], ascending=[True, False])
plist.columns = ["จังหวัด", "กลุ่ม", "จำนวนปีที่มีบันทึก", "ค่ากลางผู้ได้รับผลกระทบต่อปี (คน)",
                 "ผู้ได้รับผลกระทบรวม (คน-ครั้ง)", "ผู้เสียชีวิตรวม (คน)", "พื้นที่เกษตรเสียหายรวม (ไร่)"]
plist["กลุ่ม"] = plist["กลุ่ม"].astype(str)
with st.expander("ตารางรายจังหวัดทั้งหมดพร้อมกลุ่ม"):
    ui.table(plist, height=420)
ui.download(plist, "จังหวัดตามกลุ่มเสี่ยง", label="ดาวน์โหลดรายชื่อจังหวัดตามกลุ่ม (CSV)")

# ---------------------------------------------------------------- ความไวต่อเกณฑ์ (ใช้ข้อมูลครบ 7 ปี)
st.markdown("### ถ้าเปลี่ยนเกณฑ์ จำนวนจังหวัดในแต่ละกลุ่มเปลี่ยนแค่ไหน")
st.caption("ส่วนนี้ใช้ข้อมูลครบ 7 ปีทุกจังหวัดเสมอ เพื่อให้เทียบกับเกณฑ์เดิมของทีมได้ตรง ๆ "
           "· เกณฑ์ทั้งหมดเป็นเกณฑ์ที่ทีมตั้งเอง")
full = D.master()
s1, s2 = st.columns(2)
fc = s1.slider("เกณฑ์ เกิดบ่อย: อย่างน้อยกี่ปีจาก 7 ปี (เกณฑ์ที่ทีมตั้งเอง)", 5, 7, M.FREQ_CUT, 1, key="g17_fc")
sq = s2.slider("เกณฑ์ รุนแรง: เปอร์เซ็นไทล์ของค่ากลางผู้ได้รับผลกระทบ (เกณฑ์ที่ทีมตั้งเอง)", 0.60, 0.90,
               float(M.SEV_Q), 0.05, key="g17_sq", format="%.2f")
S_base, cut_base = M.groups(full)
S_new, cut_new = M.groups(full, freq_cut=fc, sev_q=sq)
cnt_base = S_base["group"].value_counts().reindex(GORDER).fillna(0).astype(int)
cnt_new = S_new["group"].value_counts().reindex(GORDER).fillna(0).astype(int)
C.show(C.grouped_bars(GORDER, {f"เกณฑ์เดิม ({M.FREQ_CUT} ปี, P{int(M.SEV_Q * 100)})": cnt_base.tolist(),
                               f"เกณฑ์ที่เลือก ({fc} ปี, P{int(round(sq * 100))})": cnt_new.tolist()},
                      "จำนวนจังหวัด (จังหวัด)", xlab="กลุ่มจังหวัด", height=340))
core_base = set(S_base[S_base["group"] == "ซ้ำซากและรุนแรง"]["province"])
core_new = set(S_new[S_new["group"] == "ซ้ำซากและรุนแรง"]["province"])
stay = core_base & core_new

# ตารางทุกชุดเกณฑ์
grid = []
for f_ in (5, 6, 7):
    for q_ in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
        s_, k_ = M.groups(full, freq_cut=f_, sev_q=q_)
        top = s_[s_["group"] == "ซ้ำซากและรุนแรง"]
        grid.append({"เกิดบ่อย (ปี)": f_, "เปอร์เซ็นไทล์รุนแรง": q_, "เส้นรุนแรง (คน)": k_,
                     "ซ้ำซากและรุนแรง (จังหวัด)": len(top),
                     "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": top["total_people"].sum() / s_["total_people"].sum() * 100,
                     "อยู่ในกลุ่มเดิมด้วย (จังหวัด)": len(set(top["province"]) & core_base)})
grid = pd.DataFrame(grid)
always_core = set(S_base["province"])
for f_ in (5, 6, 7):
    for q_ in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
        s_, _ = M.groups(full, freq_cut=f_, sev_q=q_)
        always_core &= set(s_[s_["group"] == "ซ้ำซากและรุนแรง"]["province"])
hm = grid.pivot(index="เกิดบ่อย (ปี)", columns="เปอร์เซ็นไทล์รุนแรง", values="ซ้ำซากและรุนแรง (จังหวัด)")
fig = C.heat(hm.values, [f"P{int(round(q * 100))}" for q in hm.columns], [f"{i} ปีขึ้นไป" for i in hm.index],
             "จำนวนจังหวัด", height=260, text=hm.values,
             hover="เกิดบ่อย %{y}<br>รุนแรง %{x}<br>%{z} จังหวัด<extra></extra>")
fig.update_xaxes(title_text="เกณฑ์รุนแรง (เปอร์เซ็นไทล์)")
fig.update_yaxes(title_text="เกณฑ์เกิดบ่อย")
st.markdown("**จำนวนจังหวัดกลุ่มซ้ำซากและรุนแรง ในทุกชุดเกณฑ์ (21 ชุด)**")
C.show(fig)
ui.explain(
    what=f"เกณฑ์ที่เลือกได้กลุ่มซ้ำซากและรุนแรง {cnt_new.iloc[0]} จังหวัด (เกณฑ์เดิม {cnt_base.iloc[0]}) "
         f"และ {len(stay)} จังหวัดยังอยู่ทั้งสองแบบ · ทั้ง 21 ชุดเกณฑ์ ขนาดกลุ่มอยู่ระหว่าง "
         f"{grid['ซ้ำซากและรุนแรง (จังหวัด)'].min()}-{grid['ซ้ำซากและรุนแรง (จังหวัด)'].max()} จังหวัด",
    so_what=(f"มี {len(always_core)} จังหวัดที่อยู่กลุ่มนี้ทุกชุดเกณฑ์ ({' · '.join(sorted(always_core))}) "
             "รายชื่อนี้จึงไม่ขึ้นกับเกณฑ์ที่ทีมเลือก" if always_core else
             "ไม่มีจังหวัดใดอยู่กลุ่มนี้ทุกชุดเกณฑ์ ขนาดกลุ่มจึงขึ้นกับเกณฑ์มาก"),
    now_what="จังหวัดที่อยู่ทุกชุดเกณฑ์คือกลุ่มที่จัดว่าซ้ำซากและรุนแรงแน่นอน ส่วนจังหวัดที่หลุดเข้าออกตามเกณฑ์ให้ทบทวนรายปี "
             "(รายชื่อนี้ต่างจาก \"จังหวัดแกนกลาง\" ในหน้าข้อเสนอจัดสรรงบ ซึ่งวัดจากการติด 10 อันดับแรกทุกชุดน้ำหนัก คนละเกณฑ์กัน)",
    n=len(S_base), period=D.PERIOD,
    limit="เกณฑ์ทุกชุดเป็นเกณฑ์ที่ทีมตั้งเอง ไม่ใช่มาตรฐานทางการ")
with st.expander("ตารางผลทุกชุดเกณฑ์"):
    ui.table(grid, height=360, fmt={"เปอร์เซ็นไทล์รุนแรง": "{:.2f}", "เส้นรุนแรง (คน)": "{:,.0f}",
                                    "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": "{:,.1f}"})
    ui.download(grid, "ความไวของเกณฑ์กลุ่ม")

# ====================================================================== ข) ภาค
st.markdown("## ข) ภาค: ภาคไหนโดนหนัก")
if reg.empty:
    st.warning("ไม่พบไฟล์ภาค (final/province_region.csv) จึงแสดงส่วนภาคไม่ได้")
    st.stop()
dr = M.with_region(df, reg)
dr["region"] = dr["region"].fillna(NO_REG)
RS = M.region_summary(df, reg)
RS["region"] = RS["region"].fillna(NO_REG)
RSk = RS[RS["region"] != NO_REG].reset_index(drop=True)
if RSk.empty:
    RSk = RS
t1 = RSk.iloc[0]
per_top = RSk.sort_values("people_per_prov", ascending=False).iloc[0]

ui.question("ภาคไหนรับผลกระทบมากที่สุด และถ้าคิดต่อจังหวัดยังเป็นภาคเดิมไหม",
            f"รวมทั้งภาค: ภาค{t1['region']} ({t1['share_people']:.0f}%) · เฉลี่ยต่อจังหวัด: ภาค{per_top['region']} "
            f"({ui.num(per_top['people_per_prov'])} คน-ครั้งต่อจังหวัด)")
r1, r2 = st.columns(2)
with r1:
    st.markdown("**ส่วนแบ่งจังหวัด เทียบส่วนแบ่งผู้ได้รับผลกระทบ (%)**")
    C.show(C.grouped_bars(RS["region"].tolist(),
                          {"ส่วนแบ่งจังหวัด (%)": RS["share_prov"].tolist(),
                           "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": RS["share_people"].tolist()},
                          "ร้อยละ (%)", xlab="ภาค", height=360))
with r2:
    st.markdown("**ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (คน-ครั้ง)**")
    rp = RS.sort_values("people_per_prov", ascending=False)
    C.show(C.barh(rp["region"].tolist(), rp["people_per_prov"].tolist(),
                  "ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (คน-ครั้ง)", height=360))
ui.explain(
    what=f"ภาค{t1['region']}มีจังหวัด {t1['share_prov']:.0f}% แต่รับผลกระทบ {t1['share_people']:.0f}% "
         f"ส่วนเมื่อหารด้วยจำนวนจังหวัด ภาค{per_top['region']}สูงสุด",
    so_what=(f"ภาค{t1['region']}หนักทั้งยอดรวมและค่าต่อจังหวัด แปลว่าไม่ได้หนักเพียงเพราะมีจังหวัดมาก แต่จังหวัดในภาคนี้โดนหนักจริง"
             if per_top["region"] == t1["region"] else
             f"ยอดรวมของภาค{t1['region']}ส่วนหนึ่งมาจากการมีจังหวัดมาก ส่วนภาค{per_top['region']}แต่ละจังหวัดโดนหนักกว่า"),
    now_what="ใช้ยอดรวมวางคลังและกำลังระดับเขต และใช้ค่าต่อจังหวัดเลือกว่าภาคไหนควรเสริมกำลังรายจังหวัด",
    n=int(RS["n_prov"].sum()), period=period,
    limit=f"ภาคตามไฟล์ปี 2567-2568 ของกรม ปภ. · '{NO_REG}' คือจังหวัดที่ไม่มีในไฟล์นั้น · ยอดรวมรวมเฉพาะปีที่มีตัวเลข")
rs_tbl = RS[["region", "n_prov", "share_prov", "people", "share_people", "people_per_prov", "deaths", "agri_rai"]].copy()
rs_tbl.columns = ["ภาค", "จำนวนจังหวัด", "ส่วนแบ่งจังหวัด (%)", "ผู้ได้รับผลกระทบ (คน-ครั้ง)",
                  "ส่วนแบ่งผู้ได้รับผลกระทบ (%)", "เฉลี่ยต่อจังหวัด (คน-ครั้ง)", "ผู้เสียชีวิต (คน)", "พื้นที่เกษตรเสียหาย (ไร่)"]
ui.table(rs_tbl, height=280, fmt={"ส่วนแบ่งจังหวัด (%)": "{:,.1f}", "ส่วนแบ่งผู้ได้รับผลกระทบ (%)": "{:,.1f}",
                                  "เฉลี่ยต่อจังหวัด (คน-ครั้ง)": "{:,.0f}"})
ui.download(rs_tbl, "สรุปรายภาค")

# ---------------------------------------------------------------- ภาค x ปี
ry = dr.groupby(["region", "year"])["people"].sum(min_count=1).unstack("year")
ry = ry.reindex(columns=[y for y in D.YEARS if years[0] <= y <= years[1]])
ry = ry.loc[ry.sum(axis=1, min_count=1).sort_values(ascending=False).index]
peak = ry.stack().idxmax() if ry.notna().any().any() else None
ui.question("แต่ละภาคหนักปีไหน",
            f"ช่องที่เข้มที่สุดคือภาค{peak[0]} ปี {peak[1]}" if peak else "ไม่มีตัวเลขผู้ได้รับผลกระทบในช่วงที่เลือก")
txt = np.where(ry.isna().values, "ว่าง", np.vectorize(lambda v: f"{v / 1000:,.0f}k" if v >= 1000 else f"{v:,.0f}",
                                                       otypes=[str])(ry.fillna(0).values))
C.show(C.heat(ry.values, [str(y) for y in ry.columns], ry.index.tolist(), "ผู้ได้รับผลกระทบ (คน)",
              height=max(260, 46 * len(ry) + 90), text=txt,
              hover="ภาค%{y} ปี %{x}<br>%{z:,.0f} คน<extra></extra>"))
_pk = ry.dropna(how="all").idxmax(axis=1) if ry.notna().any().any() else pd.Series(dtype=object)
peak_txt = " · ".join(f"{r_} {int(y_)}" for r_, y_ in _pk.items())
n_peak_years = int(_pk.nunique())
ui.explain(
    what="แต่ละช่องคือผู้ได้รับผลกระทบรวมของภาคในปีนั้น (k = พันคน) ช่องที่เขียนว่า ว่าง คือไม่มีตัวเลข ไม่ใช่ศูนย์",
    so_what=(f"ปีที่หนักที่สุดของแต่ละภาคไม่ตรงกัน ({peak_txt}) แปลว่าเหตุการณ์ใหญ่มักเป็นระดับภาค ไม่ได้ท่วมพร้อมกันทั้งประเทศ"
             if n_peak_years > 1 else
             f"ทุกภาคหนักที่สุดในปีเดียวกัน ({peak_txt}) แปลว่าปีนั้นเป็นเหตุการณ์ระดับประเทศ"),
    now_what="วางแผนกำลังเสริมข้ามภาคได้ เพราะภาคที่ปีนั้นไม่หนักส่งคนและเครื่องมือไปช่วยภาคที่หนักได้",
    n=len(dr), period=period,
    limit="ปี 2567 มีจังหวัดที่ไม่มีตัวเลขผู้ได้รับผลกระทบ ยอดปีนั้นจึงต่ำกว่าจริง")

# ---------------------------------------------------------------- อัตราเสียชีวิตต่อ 1 แสน และ box plot
d1, d2 = st.columns(2)
with d1:
    both = dr.dropna(subset=["people", "deaths"]).groupby("region")[["people", "deaths"]].sum()
    both["rate"] = np.where(both["people"] > 0, both["deaths"] / both["people"] * 100_000, np.nan)
    both = both.dropna(subset=["rate"]).sort_values("rate", ascending=False)
    st.markdown("**ผู้เสียชีวิตต่อผู้ได้รับผลกระทบ 100,000 คน แยกภาค**")
    if len(both):
        C.show(C.barh(both.index.tolist(), both["rate"].round(2).tolist(),
                      "ผู้เสียชีวิตต่อผู้ได้รับผลกระทบ 100,000 คน (คน)", color=c["danger"], height=340))
    else:
        st.info("ไม่มีคู่ตัวเลขผู้ได้รับผลกระทบกับผู้เสียชีวิตในช่วงที่เลือก")
with d2:
    pv = dr.groupby(["region", "province"])["people"].sum(min_count=1).dropna().reset_index()
    st.markdown("**การกระจายผู้ได้รับผลกระทบรวมรายจังหวัด แยกภาค**")
    figb = go.Figure()
    for i, (rg, sub) in enumerate(pv.groupby("region")):
        figb.add_trace(go.Box(y=sub["people"], name=rg, boxpoints="all", jitter=0.4, pointpos=0,
                              marker=dict(size=6, color=c["water"], opacity=0.6),
                              line=dict(color=c["deep2"] if c["name"] == "light" else c["water"]),
                              fillcolor="rgba(0,0,0,0)", customdata=sub[["province"]],
                              hovertemplate="%{customdata[0]}<br>%{y:,.0f} คน-ครั้ง<extra></extra>"))
    figb.update_layout(**plotly_layout(height=340, showlegend=False))
    figb.update_yaxes(title_text="ผู้ได้รับผลกระทบรวมต่อจังหวัด (คน-ครั้ง)", rangemode="tozero")
    figb.update_xaxes(title_text="ภาค")
    C.show(figb)
r_top = both.index[0] if len(both) else "-"
spread = pv.groupby("region")["people"].agg(["median", "max"]) if len(pv) else pd.DataFrame()
wide = (spread["max"] / spread["median"].replace(0, np.nan)).idxmax() if len(spread) and spread["median"].gt(0).any() else "-"
ui.explain(
    what=f"อัตราเสียชีวิตต่อผู้ได้รับผลกระทบสูงสุดอยู่ที่ภาค{r_top} · กล่องแสดงว่าภายในภาคเดียวกันจังหวัดต่างกันมาก "
         f"ภาค{wide}มีจังหวัดสูงสุดห่างจาก{ui.term('ค่ากลาง')}ของภาคมากที่สุด",
    so_what="ภาคที่คนเดือดร้อนมากไม่จำเป็นต้องเป็นภาคที่อันตรายต่อชีวิตที่สุด และค่าเฉลี่ยภาคซ่อนจังหวัดที่หนักมากไว้",
    now_what="ภาคที่อัตราเสียชีวิตสูงควรเน้นระบบเตือนภัยและอพยพ ส่วนจังหวัดที่อยู่สูงกว่ากล่องมากให้ดูรายจังหวัด",
    n=len(pv), period=period,
    limit="อัตราเสียชีวิตคิดเฉพาะจังหวัด-ปีที่มีตัวเลขทั้งสองค่า · จุดคือจังหวัด ขีดกลางกล่องคือค่ากลาง")
ui.how("สูตรอัตราเสียชีวิต", "ผู้เสียชีวิตรวม ÷ ผู้ได้รับผลกระทบรวม × 100,000 คิดเฉพาะจังหวัด-ปีที่มีตัวเลขทั้งสองค่า "
       "(ไม่ใช่ต่อประชากรทั้งจังหวัด เพราะชุดข้อมูลไม่มีจำนวนประชากร)")

# ====================================================================== ค) ตารางไขว้ กลุ่ม x ภาค
st.markdown("## ค) กลุ่มเสี่ยง x ภาค: กลุ่มเสี่ยงอยู่ภาคไหน")
X = S.assign(group=S["group"].astype(str)).merge(reg[["province", "region"]], on="province", how="left")
X["region"] = X["region"].fillna(NO_REG)
ct_n = pd.crosstab(X["group"], X["region"]).reindex(index=GORDER).fillna(0).astype(int)
ct_n = ct_n[[r for r in RS["region"] if r in ct_n.columns]]
ct_p = X.pivot_table(index="group", columns="region", values="total_people", aggfunc="sum").reindex(
    index=GORDER, columns=ct_n.columns)
tot_p = X["total_people"].sum()
share_cell = ct_p / tot_p * 100 if tot_p else ct_p * np.nan
best = share_cell.stack().idxmax() if share_cell.notna().any().any() else None
ui.question("กลุ่มซ้ำซากและรุนแรงกระจุกอยู่ภาคไหน",
            f"ช่องที่รับผลกระทบมากที่สุดคือกลุ่ม{best[0]}ในภาค{best[1]} ({share_cell.loc[best]:.0f}% ของทั้งหมด)"
            if best else "ไม่มีข้อมูลพอ")
txt2 = np.array([[f"{int(n_)} จว.<br>{s_:.0f}%" if n_ else "-" for n_, s_ in zip(rn, rs_)]
                 for rn, rs_ in zip(ct_n.values, share_cell.fillna(0).values)])
fig2 = C.heat(share_cell.fillna(0).values, ct_n.columns.tolist(), GORDER,
              "ส่วนแบ่งผู้ได้รับผลกระทบ (%)", height=320, text=txt2,
              hover="%{y}<br>ภาค%{x}<br>%{z:.1f}% ของผู้ได้รับผลกระทบ<extra></extra>")
fig2.update_xaxes(title_text="ภาค")
C.show(fig2)
g_reg = ct_n.loc["ซ้ำซากและรุนแรง"]
ui.explain(
    what=f"แต่ละช่องบอกจำนวนจังหวัด (จว.) และส่วนแบ่งผู้ได้รับผลกระทบ · กลุ่มซ้ำซากและรุนแรงอยู่ในภาค"
         f"{g_reg.idxmax()}มากที่สุด ({int(g_reg.max())} จังหวัด)" if g_reg.sum() else
         "แต่ละช่องบอกจำนวนจังหวัด (จว.) และส่วนแบ่งผู้ได้รับผลกระทบ · ช่วงที่เลือกไม่มีจังหวัดกลุ่มซ้ำซากและรุนแรง",
    so_what="การแยกดูสองมิติพร้อมกันบอกได้ว่าปัญหาเป็นเรื่องของภาคทั้งภาค หรือเป็นเรื่องของบางจังหวัดที่กระจายหลายภาค",
    now_what="ภาคที่มีจังหวัดกลุ่มเสี่ยงหลายจังหวัดควรมีแผนร่วมระดับลุ่มน้ำ ส่วนภาคที่มีจังหวัดเดียวให้ทำแผนรายจังหวัด",
    n=len(X), period=period, limit="กลุ่มใช้เกณฑ์ที่ทีมตั้งเอง · ร้อยละคิดจากผู้ได้รับผลกระทบรวมของทุกจังหวัดในช่วงที่เลือก")
xt = ct_n.copy()
xt.insert(0, "กลุ่ม", xt.index)
xt["รวม"] = ct_n.sum(axis=1)
xt = xt.reset_index(drop=True)
st.markdown("**จำนวนจังหวัด กลุ่ม x ภาค**")
ui.table(xt, height=230)
ui.download(xt, "ตารางไขว้กลุ่มกับภาค")

ui.findings(F.build(["region", "concentration"]))
