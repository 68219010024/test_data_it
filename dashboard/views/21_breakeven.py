"""หน้า 21: น่าลงทุนไหม — ตรวจความคุ้มค่าแบบสถานการณ์สมมติ (ใช้ข้อมูลครบ 7 ปีเสมอ)

ฐานความเสียหาย = เงินช่วยเหลือภาคเกษตรโดยประมาณต่อจังหวัดต่อปี (อัตราเดิม ปี 2562-2566) เป็นค่าประมาณขั้นสูง
ค่าโครงการ / % ที่ลดได้ / จำนวนปี / อัตราคิดลด เป็นค่าที่ผู้ใช้กรอกเองทั้งหมด ไม่ใช่ข้อมูลจริง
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

PAGE = "น่าลงทุนไหม"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
c = current()

GORDER = ["ซ้ำซากและรุนแรง", "ซ้ำซากแต่ความรุนแรงต่ำ", "นาน ๆ ครั้งแต่รุนแรง", "ความเสี่ยงต่ำ"]
NY = len(M.COMPARABLE_AGRI)

# ---------------------------------------------------------------- ฐานความเสียหายต่อจังหวัดต่อปี (ค่าประมาณขั้นสูง)
crop = D.table("agri_by_crop", "final")
crop = crop[crop["province"].isin(D.province_list())]          # ตัดแถวหมายเหตุที่หลุดมาในคอลัมน์จังหวัด
base = (M.money_by_province(M.RATE_OLD, crop) / NY / 1e6).rename("base")   # ล้านบาท/ปี
S, _cut = M.groups(D.master())
P = pd.DataFrame({"province": D.province_list()}).merge(base.reset_index(), on="province", how="left")
P = P.merge(S[["province", "group"]], on="province", how="left")
P["group"] = P["group"].fillna("ความเสี่ยงต่ำ")
P = P.sort_values("base", ascending=False, na_position="last").reset_index(drop=True)
P["rank"] = np.arange(1, len(P) + 1)
n_base = int(P["base"].gt(0).sum())

# ค่าที่ผู้ใช้กรอก (อ่านค่าล่าสุดก่อนสร้างวิดเจ็ต เพื่อให้ประโยคหัวหน้าตรงกับค่าที่เลือก)
DEF = {"be_cost": 100.0, "be_red": 20, "be_years": 10, "be_rate": 0.0, "be_topn": 15}
v = {k: st.session_state.get(k, d) for k, d in DEF.items()}


def annuity(rate_pct: float, years: int) -> float:
    """ตัวคูณมูลค่าปัจจุบันของเงินก้อนเท่ากันทุกปี (อัตราคิดลด 0% = จำนวนปี)"""
    r = rate_pct / 100
    return float(years) if r == 0 else float(sum(1 / (1 + r) ** t for t in range(1, years + 1)))


def evaluate(df: pd.DataFrame, cost: float, red: float, years: int, rate: float) -> pd.DataFrame:
    a = annuity(rate, years)
    o = df.copy()
    o["benefit_y"] = o["base"] * red / 100
    o["pv"] = o["benefit_y"] * a
    o["net"] = o["pv"] - cost
    o["payback"] = np.where(o["benefit_y"] > 0, cost / o["benefit_y"], np.nan)
    o["be_red"] = np.where(o["base"] > 0, cost / (o["base"] * a) * 100, np.nan)
    o["pass"] = o["net"] >= 0
    return o


E0 = evaluate(P, v["be_cost"], v["be_red"], v["be_years"], v["be_rate"])
n_pass0 = int(E0["pass"].sum())
ui.hero(
    kicker="ตรวจความคุ้มค่า · สถานการณ์สมมติ ไม่ใช่ข้อเท็จจริง",
    lead=(f"ถ้าลงทุนจังหวัดละ {ui.num(v['be_cost'])} ล้านบาท แล้วลดความเสียหายภาคเกษตรได้ {v['be_red']}% "
          f"นาน {v['be_years']} ปี จะคุ้มทุนเพียง {n_pass0} จาก {len(P)} จังหวัด"),
    sub="ฐานความเสียหายคือเงินช่วยเหลือเกษตรโดยประมาณ (ค่าประมาณขั้นสูง) · ค่าโครงการและ % ที่ลดได้เป็นค่าที่ผู้ใช้สมมติเอง",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (ตามค่าสมมติที่กรอกอยู่)
_t1 = E0.iloc[0]
_g19 = E0[E0["group"] == "ซ้ำซากและรุนแรง"]
_pass_names = E0[E0["pass"]]["province"].tolist()
ui.brief(
    "ถ้าลงทุนป้องกันน้ำท่วม จังหวัดไหนคุ้มทุน",
    f"ด้วยค่าสมมติปัจจุบัน (จังหวัดละ {ui.num(v['be_cost'])} ล้านบาท ลดได้ {v['be_red']}% นาน {v['be_years']} ปี) "
    f"คุ้มทุน {n_pass0} จาก {len(P)} จังหวัด · {_t1['province']} เสียหายเกษตรสูงสุดราว {ui.num(_t1['base'], 1)} ล้านบาท/ปี",
    [("เด่น", f"{_t1['province']} คุ้มง่ายที่สุด",
      f"ต้องลดความเสียหายได้เพียง {ui.num(_t1['be_red'], 1)}% ก็คุ้มทุน"
      + (f" · ที่คุ้ม: {', '.join(_pass_names[:5])}" if _pass_names else ""), "คิดเป็นเงิน"),
     ("ต้องระวัง", "ค่าโครงการและ % ที่ลดได้เป็นค่าสมมติ",
      f"ฐานความเสียหายเป็น{ui.term('ค่าประมาณขั้นสูง')} นับเฉพาะภาคเกษตร ไม่รวมบ้าน ถนน และชีวิต", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "ศึกษาความเป็นไปได้เฉพาะจังหวัดที่ผ่าน",
      f"กลุ่มซ้ำซากและรุนแรง {len(_g19)} จังหวัด ผ่าน {int(_g19['pass'].sum())} จังหวัดตามค่าสมมตินี้ "
      "จังหวัดที่ไม่ผ่านใช้มาตรการราคาถูก เช่น เตือนภัย", "ข้อเสนอจัดสรรงบ")],
    tag="ค่าประมาณ")

st.markdown(
    '<div class="fd-note"><b>อ่านก่อน:</b> หน้านี้เป็น<b>เครื่องคิดเลขสถานการณ์สมมติ</b> ชุดข้อมูลไม่มีค่าโครงการ '
    'และไม่มีผลจริงว่าโครงการลดความเสียหายได้กี่ % ตัวเลขที่ได้จึงใช้คัดกรองว่า <b>จังหวัดไหนควรศึกษาความเป็นไปได้ต่อ</b> '
    'ไม่ใช่คำตอบว่าคุ้มจริง · นับเฉพาะเงินช่วยเหลือภาคเกษตร ไม่รวมบ้าน ถนน ชีวิต และรายได้ที่เสียไป</div>',
    unsafe_allow_html=True)

# ---------------------------------------------------------------- ค่าที่ผู้ใช้กรอก
st.markdown("## 1) กรอกสมมติฐาน (ทีมกรอกเอง/สมมติ)")
i1, i2, i3, i4 = st.columns(4)
cost = i1.number_input("ค่าโครงการต่อจังหวัด (ล้านบาท) — สมมติ", min_value=1.0, max_value=100_000.0,
                       value=float(DEF["be_cost"]), step=10.0, key="be_cost",
                       help="ค่าก่อสร้าง/ระบบป้องกันต่อจังหวัด ชุดข้อมูลไม่มีค่านี้ ผู้ใช้กรอกเอง")
red = i2.slider("ลดความเสียหายได้ (%) — สมมติ", 1, 100, DEF["be_red"], 1, key="be_red",
                help="โครงการลดเงินช่วยเหลือเกษตรได้กี่ % ต่อปี (ยังไม่มีผลทดลองรองรับ)")
years_b = i3.slider("ได้ประโยชน์กี่ปี — สมมติ", 1, 30, DEF["be_years"], 1, key="be_years",
                    help="อายุใช้งานของโครงการ")
rate = i4.slider("อัตราคิดลด (%/ปี) — สมมติ", 0.0, 10.0, DEF["be_rate"], 0.5, key="be_rate",
                 help="เงินในอนาคตมีค่าน้อยกว่าเงินวันนี้ ใส่ 0 ถ้าไม่ต้องการคิด")

E = evaluate(P, cost, red, years_b, rate)
A = annuity(rate, years_b)
nat_base = float(P["base"].sum())
n_pass = int(E["pass"].sum())
top1 = E.iloc[0]
med_base = float(P.loc[P["base"] > 0, "base"].median())

ui.kpis([
    dict(label="ค่าเสียหายเกษตรทั้งประเทศ", value=ui.num(nat_base), unit="ล้านบาท/ปี", tag="ค่าประมาณ",
         compare=f"เฉลี่ยปี {M.COMPARABLE_AGRI[0]}-{M.COMPARABLE_AGRI[-1]} {ui.term('ค่าประมาณขั้นสูง')}", color="amber"),
    dict(label=f"สูงสุด: {top1['province']}", value=ui.num(top1["base"], 1), unit="ล้านบาท/ปี", tag="ค่าประมาณ",
         compare=f"{ui.term('ค่ากลาง')}ของจังหวัด {ui.num(med_base, 1)} ล้านบาท/ปี", color="water"),
    dict(label="จังหวัดที่คุ้มทุนตามสมมติฐาน", value=f"{n_pass}", unit=f"จาก {len(P)} จังหวัด", tag="ค่าประมาณ",
         compare=f"ภายใน {years_b} ปี ที่ลด {red}%", color="teal" if n_pass else "danger"),
    dict(label=f"ต้องลดได้อย่างน้อย ({top1['province']})", value=f"{ui.num(top1['be_red'], 1)}%",
         unit="จึงจะคุ้มทุน", tag="ค่าประมาณ", color="violet"),
])

st.markdown("**สูตรที่ใช้**")
ui.formula([("ประโยชน์ต่อปี", "ล้านบาท/ปี"), ("ค่าเสียหายเกษตรต่อปี", "ค่าประมาณขั้นสูง"),
            ("% ที่ลดได้", "สมมติ")], ["=", "x"])
ui.formula([("ปีคืนทุน", "ปี"), ("ค่าโครงการ", "ล้านบาท สมมติ"), ("ประโยชน์ต่อปี", "ล้านบาท/ปี")], ["=", "÷"])
ui.formula([("% ที่ต้องลดจึงคุ้มทุน", "จุดคุ้มทุน"), ("ค่าโครงการ", "ล้านบาท"),
            ("ค่าเสียหายต่อปี x ตัวคูณจำนวนปี", f"= {A:,.2f} ที่ {years_b} ปี คิดลด {rate:g}%")], ["=", "÷"])
ui.how("ฐานความเสียหายมาจากไหน และทำไมเป็นค่าประมาณขั้นสูง", f"""
- พื้นที่เกษตรเสียหายแยกประเภทพืช (นาข้าว / พืชไร่และพืชผัก / ไม้ผลและไม้ยืนต้น) ปี {M.COMPARABLE_AGRI[0]}-{M.COMPARABLE_AGRI[-1]}
  คูณอัตราเงินช่วยเหลือต่อไร่ (อัตราเดิม {M.RATE_OLD[0]:,} / {M.RATE_OLD[1]:,} / {M.RATE_OLD[2]:,} บาท) แล้วหารด้วย {NY} ปี
- เป็น **{ui.term('ค่าประมาณขั้นสูง')}** เพราะสมมติว่าทุกไร่ที่เสียหายได้รับเงินช่วยเหลือเต็มอัตรา (จริงมีเพดานต่อราย)
- ปีที่จังหวัดไม่มีตัวเลขพืชถูกนับเป็น 0 ในการรวม ค่าต่อปีของจังหวัดนั้นจึงอาจต่ำกว่าจริง
- **ตัวคูณจำนวนปี** = ผลรวมของ 1 ÷ (1 + อัตราคิดลด)^ปี ตั้งแต่ปีที่ 1 ถึงปีที่ {years_b} (ถ้าคิดลด 0% เท่ากับจำนวนปี)
- **คุ้มทุน** = ประโยชน์รวมตลอดอายุ (คิดลดแล้ว) ≥ ค่าโครงการ
""")

# ---------------------------------------------------------------- 2) ต้องลดได้กี่ % จึงคุ้ม
st.markdown("## 2) แต่ละจังหวัดต้องลดความเสียหายได้กี่ % จึงคุ้มทุน")
topn = st.slider("แสดงกี่จังหวัดแรก (เรียงตามค่าเสียหายเกษตรต่อปี)", 5, 40, DEF["be_topn"], 1, key="be_topn")
T = E.head(topn).copy()
ui.question("จังหวัดไหนผ่านจุดคุ้มทุนด้วยสมมติฐานที่กรอก",
            f"{int(T['pass'].sum())} จาก {topn} จังหวัดแรกผ่าน (ต้องลดได้ไม่เกิน {red}% ที่สมมติไว้)")
xcap = 150.0
xs = T["be_red"].clip(upper=xcap)
figb = go.Figure(go.Bar(
    x=xs[::-1], y=T["province"][::-1], orientation="h",
    marker=dict(color=[c["teal"] if p else c["danger"] for p in T["pass"][::-1]]),
    text=[(f"{v_:.0f}%" if v_ <= xcap else f">{xcap:.0f}% (เกินที่ทำได้)") for v_ in T["be_red"][::-1]],
    textposition="outside", textfont=dict(size=11, color=c["muted"]),
    customdata=np.stack([T["base"][::-1], T["payback"][::-1]], axis=-1),
    hovertemplate="%{y}<br>ต้องลดได้ %{x:.1f}%<br>ค่าเสียหาย %{customdata[0]:,.1f} ล้านบาท/ปี"
                  "<br>คืนทุนใน %{customdata[1]:,.1f} ปี<extra></extra>"))
figb.add_vline(x=red, line_dash="dash", line_color=c["text"],
               annotation_text=f"ที่สมมติ {red}%", annotation_position="top")
figb.update_layout(**plotly_layout(height=max(320, 28 * topn + 90), showlegend=False,
                                   margin=dict(l=10, r=90, t=30, b=30)))
figb.update_xaxes(title_text="% ที่ต้องลดความเสียหายได้จึงคุ้มทุน (%)", rangemode="tozero")
C.show(figb)
st.caption("สีเขียว = ผ่าน (ต้องลดได้ไม่เกินค่าที่สมมติ) · สีแดง = ไม่ผ่าน · แท่งที่ยาวเกิน 100% แปลว่าต่อให้น้ำไม่ท่วมเลยก็ไม่คุ้ม")
ui.explain(
    what=f"จังหวัดที่ค่าเสียหายสูงสุด ({top1['province']}) ต้องลดได้ {ui.num(top1['be_red'], 1)}% จึงคุ้ม "
         f"ส่วนจังหวัดที่ {topn} ({T['province'].iloc[-1]}) ต้องลดได้ {ui.num(T['be_red'].iloc[-1], 1)}%",
    so_what="โครงการราคาเท่ากันคุ้มเฉพาะจังหวัดที่เสียหายสูงมาก ถ้าลงทุนเท่ากันทุกจังหวัดเงินส่วนใหญ่จะไม่คุ้ม",
    now_what="ศึกษาความเป็นไปได้ในจังหวัดสีเขียวก่อน ส่วนจังหวัดสีแดงควรใช้มาตรการราคาถูก เช่น เตือนภัยและประกันพืชผล",
    n=len(P), period=f"ฐานความเสียหายปี {M.COMPARABLE_AGRI[0]}-{M.COMPARABLE_AGRI[-1]}",
    limit=f"ค่าโครงการและ % ที่ลดได้เป็นค่าสมมติ · ค่าเสียหายเป็น{ui.term('ค่าประมาณขั้นสูง')} เฉพาะภาคเกษตร")

# ---------------------------------------------------------------- 3) ประโยชน์สะสม vs ค่าโครงการ
st.markdown("## 3) ประโยชน์สะสมเทียบกับค่าโครงการ")
GS = E.groupby("group").agg(n=("province", "size"), base=("base", "sum")).reindex(GORDER).dropna(subset=["n"])
opts = [f"จังหวัด: {p}" for p in T["province"]] + [f"กลุ่ม: {g} ({int(r['n'])} จังหวัด)" for g, r in GS.iterrows()]
pick = st.selectbox("เลือกจังหวัดหรือกลุ่มเสี่ยง", opts, index=0, key="be_pick")
if pick.startswith("จังหวัด: "):
    nm = pick.split(": ", 1)[1]
    b_y, cst, label = float(E.loc[E["province"] == nm, "base"].iloc[0]), cost, nm
else:
    g = pick.split(": ", 1)[1].rsplit(" (", 1)[0]
    b_y, cst, label = float(GS.loc[g, "base"]), cost * int(GS.loc[g, "n"]), f"กลุ่ม{g}"
ben_y = b_y * red / 100
yrs = list(range(0, years_b + 1))
r_ = rate / 100
cum = [sum(ben_y / (1 + r_) ** t for t in range(1, k + 1)) for k in yrs]
pb = next((k for k, v_ in zip(yrs, cum) if v_ >= cst), None)
fig = go.Figure()
fig.add_trace(go.Scatter(x=yrs, y=cum, mode="lines+markers", name="ประโยชน์สะสม (คิดลดแล้ว)",
                         line=dict(color=c["teal"], width=3), marker=dict(size=7),
                         hovertemplate="ปีที่ %{x}<br>สะสม %{y:,.1f} ล้านบาท<extra></extra>"))
fig.add_trace(go.Scatter(x=yrs, y=[cst] * len(yrs), mode="lines", name="ค่าโครงการ",
                         line=dict(color=c["danger"], width=2, dash="dash"),
                         hovertemplate="ค่าโครงการ %{y:,.1f} ล้านบาท<extra></extra>"))
if pb is not None:
    fig.add_vline(x=pb, line_dash="dot", line_color=c["muted"],
                  annotation_text=f"คืนทุนปีที่ {pb}", annotation_position="top left")
fig.update_layout(**plotly_layout(height=380, showlegend=True))
fig.update_xaxes(title_text="ปีหลังเริ่มโครงการ (ปี)", dtick=1 if years_b <= 15 else 2)
fig.update_yaxes(title_text="มูลค่า (ล้านบาท)", rangemode="tozero")
ui.question(f"{label} คืนทุนเมื่อไร",
            (f"เส้นประโยชน์ตัดเส้นค่าโครงการในปีที่ {pb}" if pb is not None else
             f"ไม่คืนทุนภายใน {years_b} ปี (ประโยชน์สะสม {ui.num(cum[-1], 1)} จากค่าโครงการ {ui.num(cst, 1)} ล้านบาท)"))
C.show(fig)
ui.explain(
    what=f"{label}: ค่าเสียหายเกษตรราว {ui.num(b_y, 1)} ล้านบาท/ปี ถ้าลดได้ {red}% ได้ประโยชน์ {ui.num(ben_y, 1)} ล้านบาท/ปี "
         f"เทียบค่าโครงการ {ui.num(cst, 1)} ล้านบาท" + (" (คิดจังหวัดละเท่ากันทุกจังหวัดในกลุ่ม)" if label.startswith("กลุ่ม") else ""),
    so_what=("ภายใต้สมมติฐานนี้โครงการคืนทุนได้ภายในอายุใช้งาน" if pb is not None else
             "ภายใต้สมมติฐานนี้ประโยชน์ไม่พอคืนทุน ต้องลดค่าโครงการ เพิ่ม % ที่ลดได้ หรือยืดอายุใช้งาน"),
    now_what="ลองเลื่อนค่าสมมติด้านบนเพื่อดูว่าเงื่อนไขไหนทำให้คุ้ม แล้วนำเงื่อนไขนั้นไปตรวจกับข้อมูลโครงการจริง",
    period=f"ฐานปี {M.COMPARABLE_AGRI[0]}-{M.COMPARABLE_AGRI[-1]}",
    limit="สมมติว่าความเสียหายในอนาคตเท่ากับค่าเฉลี่ยในอดีตทุกปี จริงปีท่วมใหญ่กับปีเบาต่างกันมาก")

# ---------------------------------------------------------------- 4) ความไวต่อสมมติฐาน
st.markdown("## 4) ถ้าสมมติฐานเปลี่ยน จำนวนจังหวัดที่คุ้มทุนเปลี่ยนแค่ไหน")
COSTS = [10, 25, 50, 100, 200, 500, 1000]
REDS = [10, 20, 30, 40, 50]
grid = np.array([[int(evaluate(P, cc, rr, years_b, rate)["pass"].sum()) for cc in COSTS] for rr in REDS])
figh = C.heat(grid, [f"{x:,}" for x in COSTS], [f"ลด {r}%" for r in REDS], "จังหวัดที่คุ้มทุน",
              height=300, text=grid,
              hover="ค่าโครงการ %{x} ล้านบาท<br>%{y}<br>คุ้ม %{z} จังหวัด<extra></extra>")
figh.update_xaxes(title_text="ค่าโครงการต่อจังหวัด (ล้านบาท)")
figh.update_yaxes(title_text="% ที่ลดได้")
ui.question("ค่าโครงการและ % ที่ลดได้ แบบไหนทำให้คุ้มหลายจังหวัด",
            f"ที่อายุ {years_b} ปี ถ้าโครงการจังหวัดละ {COSTS[0]} ล้านบาทและลดได้ {REDS[-1]}% คุ้ม {grid[-1, 0]} จังหวัด "
            f"แต่ถ้าจังหวัดละ {COSTS[-1]:,} ล้านบาทและลดได้ {REDS[0]}% คุ้ม {grid[0, -1]} จังหวัด")
C.show(figh)
ui.explain(
    what="แต่ละช่องคือจำนวนจังหวัดที่คุ้มทุน (จาก " + f"{len(P)} จังหวัด) ตามค่าโครงการ (แนวนอน) และ % ที่ลดได้ (แนวตั้ง)",
    so_what="จำนวนจังหวัดที่คุ้มลดลงเร็วเมื่อค่าโครงการสูงขึ้น โครงการใหญ่จึงเหมาะกับไม่กี่จังหวัดที่เสียหายหนักที่สุดเท่านั้น",
    now_what="ใช้ตารางนี้ตั้งเพดานค่าโครงการต่อจังหวัด ก่อนเริ่มศึกษาความเป็นไปได้",
    n=len(P), period=f"อายุ {years_b} ปี คิดลด {rate:g}%", limit="ทุกช่องเป็นสถานการณ์สมมติ")

# ---------------------------------------------------------------- 5) ตารางผล
st.markdown("## 5) ตารางผลรายจังหวัด")
out = E[["rank", "province", "group", "base", "benefit_y", "pv", "net", "payback", "be_red", "pass"]].copy()
out["pass"] = np.where(out["pass"], "ผ่าน", "ไม่ผ่าน")
out.columns = ["อันดับ", "จังหวัด", "กลุ่มเสี่ยง", "ค่าเสียหายเกษตร (ล้านบาท/ปี)", "ประโยชน์ต่อปี (ล้านบาท)",
               "ประโยชน์รวมคิดลด (ล้านบาท)", "สุทธิ (ล้านบาท)", "ปีคืนทุน (ปี)", "% ที่ต้องลดจึงคุ้ม", "คุ้มทุนไหม"]
only = st.toggle("แสดงเฉพาะจังหวัดที่ผ่าน", value=False, key="be_only")
show = out[out["คุ้มทุนไหม"] == "ผ่าน"] if only else out
f1 = {k: "{:,.1f}" for k in out.columns if "ล้านบาท" in k or "ปีคืนทุน" in k or "%" in k}
ui.table(show, height=420, fmt=f1)
ui.download(out.assign(**{"ค่าโครงการต่อจังหวัด (ล้านบาท สมมติ)": cost, "% ที่ลดได้ (สมมติ)": red,
                          "อายุโครงการ (ปี สมมติ)": years_b, "อัตราคิดลด (% สมมติ)": rate}), "ความคุ้มค่ารายจังหวัด")
ui.explain(
    what=f"ผ่าน {n_pass} จังหวัด ไม่ผ่าน {len(P) - n_pass} จังหวัด · จังหวัดที่ไม่มีตัวเลขพืชเลยมีค่าเสียหายเป็น 0 จึงไม่ผ่านเสมอ",
    so_what="รายชื่อจังหวัดที่ผ่านคือผู้สมัครสำหรับการศึกษาความเป็นไปได้ ไม่ใช่รายชื่อที่ควรอนุมัติทันที",
    now_what="นำค่าโครงการจริงและผลศึกษาทางวิศวกรรมมาแทนค่าสมมติ แล้วคำนวณซ้ำด้วยเครื่องคิดเลขนี้",
    n=len(P), period=f"ฐานปี {M.COMPARABLE_AGRI[0]}-{M.COMPARABLE_AGRI[-1]}",
    limit=f"มี {n_base} จังหวัดที่มีค่าเสียหายเกษตรมากกว่า 0 · ไม่รวมความเสียหายด้านอื่นนอกจากเกษตร จึงอาจประเมินประโยชน์ต่ำไป")

# ---------------------------------------------------------------- อ้างอิง: ตารางสถานการณ์ประหยัดของทีม
sav = D.table("eda4_savings_scenarios")
if len(sav):
    with st.expander("ตารางสถานการณ์ประหยัดเงินช่วยเหลือที่ทีมคำนวณไว้ในโน้ตบุ๊ก (ค่าประมาณ)"):
        ui.table(sav, height=260)
        st.caption("ถ้าลดพื้นที่เสียหายของกลุ่มเป้าหมายได้ตาม % ที่สมมติ เงินช่วยเหลืออาจลดได้ประมาณเท่านี้ต่อปี "
                   "ใช้เป็นเพดานประโยชน์ต่อปีเทียบกับค่าโครงการรวมของกลุ่มได้")
        ui.download(sav, "สถานการณ์ประหยัดเงินช่วยเหลือ")

ui.findings(F.build(["money", "agri"]))
