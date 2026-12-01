"""หน้า 10: ข้อเสนอจัดสรรงบ (ใช้ข้อมูลครบ 7 ปีเสมอ)"""
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "ข้อเสนอจัดสรรงบ"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# ข้อเสนอจัดสรรงบ")
ui.filters(PAGE)

m = D.master()
groups = D.table("eda4_province_groups")
robust = D.table("eda4_weight_robustness")
insights = D.table("eda4_insights")
actions = D.table("eda4_problems_actions")
n = D.headline_numbers()
always_top = n.get("always_top", [])

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้ (ข้อมูลครบ 7 ปี)
_ctx = F.context()
_al = _ctx["always"]
_al_people = _ctx["P"]["share"].reindex(_al).fillna(0).sum() if _al else 0.0
ui.brief(
    "ควรให้งบป้องกันน้ำท่วมกับจังหวัดไหนก่อน",
    (f"เริ่มที่ {len(_al)} จังหวัดที่ติด 10 อันดับแรกไม่ว่าจะตั้งน้ำหนักแบบไหน "
     f"รวมกันเป็น {_al_people:.0f}% ของผู้ได้รับผลกระทบ และ {_ctx['always_money_share']:.0f}% ของเงินช่วยเหลือภาคเกษตร"),
    [("เด่น", f"รายชื่อแกนกลาง {len(_al)} จังหวัดไม่เปลี่ยนตามน้ำหนัก",
      (" · ".join(_al[:5]) + (" ..." if len(_al) > 5 else "")) if _al else "ยังไม่มีผลทดสอบน้ำหนัก", "จังหวัดที่โดนหนักสุด"),
     ("ต้องระวัง", "สัดส่วนนี้ยังไม่ใช่จำนวนเงิน",
      "น้ำหนักเป็นเกณฑ์ที่ทีมตั้งเอง และจังหวัดที่คนเดือดร้อนมากไม่ใช่จังหวัดเดียวกับที่เกษตรเสียหายมาก", "คิดเป็นเงิน"),
     ("ควรทำ", f"งบโครงสร้างถาวรให้ {_ctx['g_n']} จังหวัดซ้ำซากและรุนแรง",
      f"กลุ่มนี้รวม {_ctx['g_share']:.0f}% ของผู้ได้รับผลกระทบ ที่เหลือใช้งบฉุกเฉินและเตือนภัย", "น่าลงทุนไหม")],
    tag="ข้อเสนอของทีม")

st.markdown("ปรับน้ำหนักได้เอง แล้วดูว่าลำดับเปลี่ยนไหม ตัวเลขทั้งหมดเป็น **ข้อเสนอของทีม** "
            "และยังไม่ได้แปลงเป็นจำนวนเงิน")

c1, c2, c3 = st.columns(3)
w_impact = c1.slider("ผลกระทบสะสม", 0.1, 0.8, 0.5, 0.1, key="w_i")
w_freq = c2.slider("ความถี่การเกิด", 0.1, 0.8, 0.3, 0.1, key="w_f")
w_death = c3.slider("ผู้เสียชีวิต", 0.1, 0.8, 0.2, 0.1, key="w_d")
tot_w = w_impact + w_freq + w_death
st.caption(f"น้ำหนักรวม {tot_w:.1f} ระบบจะปรับให้รวมเป็น 1 โดยอัตโนมัติ "
           "· น้ำหนักแต่ละตัวต้องไม่ต่ำกว่า 0.1 เพราะถ้าใช้ความถี่ 100% จังหวัดที่เกิดครบ 7 ปี "
           "จะเสมอกันหลายสิบจังหวัดจนลำดับไม่มีความหมาย")

g = m.groupby("province").agg(years=("year", "nunique"), total_people=("people", "sum"),
                              total_deaths=("deaths", "sum")).reset_index()
g["s_impact"] = g["total_people"] / g["total_people"].sum()
g["s_freq"] = g["years"] / g["years"].sum()
g["s_death"] = g["total_deaths"] / g["total_deaths"].sum() if g["total_deaths"].sum() else 0
wi, wf, wd = w_impact / tot_w, w_freq / tot_w, w_death / tot_w
g["สัดส่วนงบที่เสนอ (%)"] = 100 * (wi * g["s_impact"] + wf * g["s_freq"] + wd * g["s_death"])
g = g.sort_values("สัดส่วนงบที่เสนอ (%)", ascending=False).reset_index(drop=True)
top15 = g.head(15)

ui.question("ควรให้งบจังหวัดไหนก่อน",
            f"ด้วยน้ำหนักที่เลือก 15 จังหวัดแรกรวมกันเป็น "
            f"{top15['สัดส่วนงบที่เสนอ (%)'].sum():.1f}% ของงบที่เสนอ")

C.show(C.barh(top15["province"].tolist(), top15["สัดส่วนงบที่เสนอ (%)"].tolist(),
              "สัดส่วนงบที่เสนอ (%)", highlight=always_top))

st.markdown(f"**จังหวัดที่ติด 10 อันดับแรกทุกชุดน้ำหนักที่ทดสอบ ({len(always_top)} จังหวัด)**  \n"
            + " · ".join(always_top) if always_top else "")
st.caption("ทดสอบน้ำหนักทุกแบบที่ขั้นละ 0.1 โดยให้แต่ละตัวอย่างน้อย 0.1 รวม 36 ชุด "
           "จังหวัดกลุ่มนี้ติด 10 อันดับแรกทุกชุด รายชื่อจึงไม่ขึ้นกับน้ำหนักที่ทีมเลือก "
           "(แท่งสีเขียวในกราฟด้านบน)")
with st.expander("ดูผลทดสอบความทนทานของอันดับเต็ม"):
    ui.table(robust)
    ui.download(robust, "ทดสอบน้ำหนัก")

ui.explain(
    what=f"อันดับ 1 คือ {g['province'].iloc[0]} ({g['สัดส่วนงบที่เสนอ (%)'].iloc[0]:.2f}%) "
         f"และมี {len(always_top)} จังหวัดที่ติด 10 อันดับแรกไม่ว่าจะตั้งน้ำหนักแบบไหน",
    so_what="รายชื่อแกนกลางไม่เปลี่ยนตามน้ำหนัก จึงใช้เป็นกลุ่มเป้าหมายแรกได้อย่างมั่นใจ",
    now_what="เริ่มจากกลุ่มที่ติดทุกชุดน้ำหนักก่อน แล้วค่อยขยายตามลำดับที่เหลือ",
    n=len(g), period=D.PERIOD,
    limit="น้ำหนักเป็นเกณฑ์ที่ทีมตั้งเอง และสัดส่วนนี้ยังไม่ได้แปลงเป็นจำนวนเงิน "
          "· จังหวัดที่คนเดือดร้อนมากที่สุดไม่ใช่จังหวัดเดียวกับที่พื้นที่เกษตรเสียหายมากที่สุด",
)
ui.download(g, "สัดส่วนงบที่เสนอ")

# ---------------------------------------------------------------- ชุดน้ำหนักสำเร็จรูป 3 แบบ
st.markdown("## เปรียบเทียบชุดน้ำหนักสำเร็จรูป 3 แบบ")
PRESETS = {"เน้นผลกระทบ": (0.7, 0.15, 0.15), "สมดุล": (0.5, 0.3, 0.2), "เน้นความถี่": (0.2, 0.6, 0.2)}
st.caption("น้ำหนักเรียงเป็น ผลกระทบสะสม / ความถี่การเกิด / ผู้เสียชีวิต: เน้นผลกระทบ 70/15/15 · สมดุล 50/30/20 · เน้นความถี่ 20/60/20 "
           "(ชุดน้ำหนักเป็นเกณฑ์ที่ทีมตั้งเอง)")
tops = {}
for name, (a, b_, c_) in PRESETS.items():
    sc = a * g["s_impact"] + b_ * g["s_freq"] + c_ * g["s_death"]
    tops[name] = g.assign(score=sc).nlargest(10, "score")["province"].tolist()
cmp = pd.DataFrame({"อันดับ": range(1, 11), **{k: v for k, v in tops.items()}})
common = set.intersection(*[set(v) for v in tops.values()])
cmp_show = cmp.copy()
for k in PRESETS:
    cmp_show[k] = [f"{p} *" if p in common else p for p in cmp[k]]
ui.table(cmp_show, height=400)
st.caption(f"เครื่องหมาย * = จังหวัดที่ติด 10 อันดับแรกครบทั้ง 3 ชุดสำเร็จรูป ({len(common)} จังหวัด) "
           "ส่วนรายชื่อที่ติดทุกชุดน้ำหนักที่ทดสอบ 36 ชุดอยู่ด้านบน")

# ---------------------------------------------------------------- งบแยกตามกลุ่มจังหวัด
st.markdown("## งบที่เสนอ แบ่งตามกลุ่มจังหวัด")
S_, _cut = M.groups(m)
gb = g.merge(S_[["province", "group"]], left_on="province", right_on="province", how="left")
by_g = gb.groupby("group")["สัดส่วนงบที่เสนอ (%)"].sum().reindex(
    ["ซ้ำซากและรุนแรง", "ซ้ำซากแต่ความรุนแรงต่ำ", "นาน ๆ ครั้งแต่รุนแรง", "ความเสี่ยงต่ำ"]).fillna(0)
n_by = S_.groupby("group").size().reindex(by_g.index).fillna(0)
d1, d2 = st.columns([1.2, 1])
with d1:
    st.markdown("**ส่วนแบ่งงบของแต่ละกลุ่ม (%) เทียบกับส่วนแบ่งจำนวนจังหวัด (%)**")
    C.show(C.grouped_bars(by_g.index.tolist(),
                          {"ส่วนแบ่งงบที่เสนอ (%)": by_g.tolist(),
                           "ส่วนแบ่งจำนวนจังหวัด (%)": (n_by / n_by.sum() * 100).tolist()},
                          "ร้อยละ", xlab="กลุ่มจังหวัด", height=350))
with d2:
    tbl = pd.DataFrame({"กลุ่ม": by_g.index, "จำนวนจังหวัด": n_by.values, "ส่วนแบ่งงบที่เสนอ (%)": by_g.values})
    ui.table(tbl, height=250, fmt={"ส่วนแบ่งงบที่เสนอ (%)": "{:,.1f}"})
ui.explain(
    what=f"กลุ่มซ้ำซากและรุนแรงมี {int(n_by.iloc[0])} จังหวัด ({n_by.iloc[0] / n_by.sum() * 100:.0f}% ของจังหวัด) "
         f"แต่ได้ส่วนแบ่งงบที่เสนอ {by_g.iloc[0]:.1f}% ตามน้ำหนักที่เลือก",
    so_what="การแบ่งตามน้ำหนักทำให้งบไปกระจุกที่กลุ่มเสี่ยง ไม่ใช่เฉลี่ยตามจำนวนจังหวัด",
    now_what="ตั้งงบสองชั้นตามส่วนแบ่งนี้ และทบทวนทุกปีเมื่อมีข้อมูลใหม่",
    n=len(g), period=D.PERIOD,
    limit="ส่วนแบ่งที่เสนอเป็นร้อยละ ไม่ใช่จำนวนเงิน และน้ำหนักเป็นเกณฑ์ที่ทีมตั้งเอง",
)

# ---------------------------------------------------------------- แปลงเป็นเงินเมื่อทีมกรอกงบรวม
st.markdown("## แปลงเป็นจำนวนเงิน (ถ้ามีงบรวมให้แบ่ง)")
bud = st.number_input("งบรวมที่ต้องการแบ่ง (ล้านบาท) — ทีมกรอกเอง", min_value=0, max_value=1_000_000, value=0,
                      step=100, key="bud_total",
                      help="ชุดข้อมูลไม่มีงบประมาณ ผู้ใช้กรอกเองเพื่อดูว่าสัดส่วนที่เสนอเท่ากับกี่ล้านบาท")
if bud > 0:
    top = g.head(15)[["province", "สัดส่วนงบที่เสนอ (%)"]].copy()
    top["จำนวนเงินโดยประมาณ (ล้านบาท)"] = top["สัดส่วนงบที่เสนอ (%)"] / 100 * bud
    top.columns = ["จังหวัด", "สัดส่วนงบที่เสนอ (%)", "จำนวนเงินโดยประมาณ (ล้านบาท)"]
    ui.table(top, height=420, fmt={"สัดส่วนงบที่เสนอ (%)": "{:,.2f}", "จำนวนเงินโดยประมาณ (ล้านบาท)": "{:,.1f}"})
    st.caption(f"ค่าประมาณจากงบรวม {ui.num(bud)} ล้านบาท ที่ทีมกรอกเอง ไม่ใช่ตัวเลขของกรม ปภ. · 15 จังหวัดแรกรวมกัน "
               f"{ui.num(top['จำนวนเงินโดยประมาณ (ล้านบาท)'].sum(), 1)} ล้านบาท")
else:
    st.caption("ยังไม่ได้กรอกงบรวม จึงแสดงเป็นสัดส่วนเท่านั้น (ทีมไม่สร้างตัวเลขเงินเอง)")

ui.findings(F.build(["robust", "concentration"]))


# ---------------------------------------------------------------- Insight
st.markdown("## Insight")
for _, r in insights.iterrows():
    with st.container(border=True):
        st.markdown(f"**{int(r['ข้อ'])}. {r['Insight']}**")
        st.markdown(f"- หลักฐาน: {r['หลักฐานตัวเลข']}\n"
                    f"- ตัวเทียบ: {r['ตัวเทียบ']}\n"
                    f"- แปลว่า: {r['ความหมาย']}\n"
                    f"- ความมั่นใจ: {r['ความมั่นใจ']} · ป้ายข้อมูล: {r['ป้ายข้อมูล']} "
                    f"· ขั้นต่อไป: {r['ขั้นต่อไป']}")

# ---------------------------------------------------------------- ปัญหาและแนวทาง
st.markdown("## ตารางปัญหาและแนวทางแก้")
ui.table(actions)
ui.download(actions, "ปัญหาและแนวทาง")

st.markdown("## บทสรุปสำหรับผู้บริหาร")
for line in D.exec_summary():
    st.markdown(f"- {line}")
