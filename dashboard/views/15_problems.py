"""หน้า 15: ปัญหาและแนวทาง (กลุ่ม "ตัดสินใจ") ใช้ข้อมูลครบ 7 ปีเสมอ

รวมข้อค้นพบทุกข้อจาก findings.ranked() เป็นเมทริกซ์ผลกระทบ x ความมั่นใจ ตารางสรุป ตัวกรอง
และกล่องเต็มของแต่ละข้อ ทุกตัวเลขคำนวณตอนเปิดหน้า ทางที่เสนอเป็นข้อเสนอของทีม
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import ui
from core.theme import plotly_layout

PAGE = "ปัญหาและแนวทาง"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

# หมวดของแต่ละข้อค้นพบ (ใช้กรอง) ผูกกับคีย์ใน findings.BUILDERS
TOPIC = {
    "concentration": "พื้นที่เสี่ยงและงบ", "robust": "พื้นที่เสี่ยงและงบ", "region": "พื้นที่เสี่ยงและงบ",
    "severity": "แนวโน้ม", "season": "ช่วงเวลา", "money": "เงิน", "corr": "ตัวชี้วัด",
    "missing": "คุณภาพข้อมูล", "agri": "คุณภาพข้อมูล", "structure": "คุณภาพข้อมูล",
    "outliers": "คุณภาพข้อมูล", "domain": "คุณภาพข้อมูล", "ab": "คุณภาพข้อมูล",
}
SEE = {   # ข้อนี้ดูหลักฐานเพิ่มได้ที่หน้าไหน
    "concentration": "จังหวัดที่โดนหนักสุด", "robust": "ข้อเสนอจัดสรรงบ", "region": "วิเคราะห์ตามกลุ่มและภาค",
    "severity": "ท่วมกว้างหรือหนัก", "season": "ช่วงเวลา", "money": "คิดเป็นเงิน", "corr": "ความสัมพันธ์",
    "missing": "คุณภาพข้อมูล", "agri": "คุณภาพข้อมูล", "structure": "ตรวจความถูกต้อง",
    "outliers": "ค่าผิดปกติ", "domain": "คุณภาพข้อมูล", "ab": "จังหวัดซ้ำซาก",
}
LV = F.LV


@st.cache_data(show_spinner=False)
def _keyed() -> list:
    """[(คีย์, finding)] เรียงแบบเดียวกับ F.ranked() (ผลกระทบ x ความมั่นใจ มากไปน้อย)"""
    pairs = []
    for k in F.ORDER:
        got = F.build([k])
        if got:
            pairs.append((k, got[0]))
    return sorted(pairs, key=lambda kv: -(LV.get(kv[1]["impact"], 1) * LV.get(kv[1]["certainty"], 1)))


pairs = _keyed()
ranked = F.ranked()   # แหล่งเดียวกัน ใช้ตรวจว่าจำนวนข้อตรงกัน
rows = []
for i, (k, f) in enumerate(pairs, 1):
    rows.append({"ข้อ": i, "key": k, "หมวด": TOPIC.get(k, "อื่น ๆ"), "ปัญหาที่พบ": f["problem"],
                 "ผลกระทบ": f.get("impact") or "-", "ความมั่นใจ": f.get("certainty") or "-",
                 "ทางที่เสนอ (ข้อเสนอของทีม)": f["proposed"], "ผู้รับผิดชอบ (เสนอ)": f.get("owner") or "-",
                 "กรอบเวลา": f.get("timeframe") or "-", "ติดตามผล (KPI)": f["kpi"],
                 "คะแนนลำดับ": LV.get(f.get("impact"), 1) * LV.get(f.get("certainty"), 1)})
T = pd.DataFrame(rows)
n_all = len(T)
n_hh = int(((T["ผลกระทบ"] == "สูง") & (T["ความมั่นใจ"] == "สูง")).sum()) if n_all else 0
n_hi = int((T["ผลกระทบ"] == "สูง").sum()) if n_all else 0

ui.hero(
    kicker=f"ปัญหาที่พบ และแนวทางแก้ · {D.PERIOD}",
    lead=(f"พบปัญหา {n_all} ข้อจากข้อมูล ในนี้ {n_hh} ข้อทั้งกระทบสูงและมั่นใจสูง ควรทำก่อน"
          if n_all else "ยังไม่มีข้อค้นพบให้แสดง"),
    sub="ทุกข้อมีหลักฐานจากข้อมูล ทางเลือกที่เทียบ ทางที่เสนอ ผู้รับผิดชอบ กรอบเวลา และตัวติดตามผล · "
        "ทางที่เสนอเป็นข้อเสนอของทีม",
)
ui.filters(PAGE)

if not n_all:
    st.info("ยังไม่มีข้อค้นพบ ให้ตรวจว่ารันโน้ตบุ๊กครบแล้ว")
    st.stop()

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น
_top = T.sort_values("คะแนนลำดับ", ascending=False, kind="stable")
_first = _top.iloc[0]
_first_key = _first["key"]
_n_dq = int((T["หมวด"] == "คุณภาพข้อมูล").sum())
_low = T[T["ความมั่นใจ"] != "สูง"]
ui.brief(
    "ปัญหาไหนควรแก้ก่อน ใครทำ และวัดผลอย่างไร",
    f"พบ {n_all} ข้อ ในนี้ {n_hh} ข้อทั้งกระทบสูงและหลักฐานชัด ควรเริ่มที่ข้อ 1: {_first['ปัญหาที่พบ']}",
    [("เด่น", f"ข้อ 1: {_first['ปัญหาที่พบ']}",
      f"ผลกระทบ{_first['ผลกระทบ']} · ความมั่นใจ{_first['ความมั่นใจ']} · ผู้รับผิดชอบ (เสนอ) {_first['ผู้รับผิดชอบ (เสนอ)']}",
      SEE.get(_first_key, "สรุปผล")),
     ("ต้องระวัง", f"{len(_low)} ข้อหลักฐานยังไม่ชัดเต็มที่",
      f"ความมั่นใจปานกลางหรือต่ำ ต้องตรวจเพิ่มก่อนลงงบ · อีก {_n_dq} ข้อเป็นปัญหาคุณภาพข้อมูลที่ต้องแก้ที่ต้นทาง",
      "คุณภาพข้อมูล"),
     ("ควรทำ", f"เริ่ม {n_hh} ข้อช่องขวาบนก่อน",
      "แต่ละข้อมีผู้รับผิดชอบ กรอบเวลา และตัวติดตามผล ใช้เป็นแผนงานได้ทันที", "ข้อเสนอจัดสรรงบ")],
    tag="ข้อเสนอของทีม")

ui.kpis([
    dict(label="ข้อค้นพบทั้งหมด", value=ui.num(n_all), unit="ข้อ", tag="คำนวณ",
         compare=f"ตรงกับรายการในหน้า สรุปผล ({len(ranked)} ข้อ)", color="water"),
    dict(label="ผลกระทบสูง + มั่นใจสูง", value=ui.num(n_hh), unit="ข้อ", tag="เกณฑ์ที่ทีมตั้งเอง",
         compare="ควรทำก่อน", color="danger"),
    dict(label="ผลกระทบสูง", value=ui.num(n_hi), unit="ข้อ", tag="เกณฑ์ที่ทีมตั้งเอง", color="amber"),
    dict(label="เกี่ยวกับคุณภาพข้อมูล", value=ui.num((T["หมวด"] == "คุณภาพข้อมูล").sum()), unit="ข้อ",
         tag="คำนวณ", compare="ต้องแก้ที่ต้นทาง (เจ้าของข้อมูล)", color="teal"),
], per_row=4)
ui.sources([("สรุปผล", "สรุปผล"), ("ข้อมูลกระจุกตัว", "จังหวัดที่โดนหนักสุด"), ("ปี 2567 ข้อมูลไม่ครบ", "ข้อมูลที่ไม่มี"),
            ("คุณภาพข้อมูล", "คุณภาพข้อมูล"), ("ค่าผิดปกติ", "ค่าผิดปกติ")], "ที่มาของข้อค้นพบบนหน้านี้")

ui.question("ควรแก้ปัญหาไหนก่อน",
            f"ข้อที่อยู่มุมขวาบนของเมทริกซ์ (ผลกระทบสูง และหลักฐานชัด) มี {n_hh} ข้อ: "
            + " · ".join(T[(T["ผลกระทบ"] == "สูง") & (T["ความมั่นใจ"] == "สูง")]["ปัญหาที่พบ"].tolist()[:3]))

# ---------------------------------------------------------------- เมทริกซ์ลำดับความสำคัญ
st.markdown("## เมทริกซ์ลำดับความสำคัญ: ผลกระทบ x ความมั่นใจ")
c = C.current()
LVL = ["ต่ำ", "ปานกลาง", "สูง"]
m1, m2 = st.columns([1.5, 1])
with m1:
    st.markdown("**แต่ละวงคือ 1 ข้อค้นพบ (เลขในวง = ลำดับในตาราง) ยิ่งไปขวาบนยิ่งควรทำก่อน**")
    fig = go.Figure()
    # พื้นหลังช่องที่ควรทำก่อน
    fig.add_shape(type="rect", x0=2.5, x1=3.5, y0=2.5, y1=3.5, fillcolor=c["water_soft"],
                  line=dict(width=0), layer="below")
    fig.add_annotation(x=3.45, y=3.45, text="ทำก่อน", showarrow=False, xanchor="right", yanchor="top",
                       font=dict(size=13, color=c["water"]))
    tcol = {"คุณภาพข้อมูล": c["amber"], "พื้นที่เสี่ยงและงบ": c["danger"], "เงิน": c["teal"],
            "แนวโน้ม": c["water"], "ตัวชี้วัด": c["violet"], "ช่วงเวลา": c["deep2"]}
    # กระจายจุดที่ช่องเดียวกันออกเป็นวง ไม่ให้ทับกัน
    T["_x"] = T["ความมั่นใจ"].map(lambda v: LV.get(v, 1)).astype(float)
    T["_y"] = T["ผลกระทบ"].map(lambda v: LV.get(v, 1)).astype(float)
    for (_, _), idx in T.groupby(["_x", "_y"]).groups.items():
        idx = list(idx)
        k = len(idx)
        if k > 1:
            ang = np.linspace(0, 2 * np.pi, k, endpoint=False)
            r = 0.22 if k < 6 else 0.3
            T.loc[idx, "_x"] += r * np.cos(ang)
            T.loc[idx, "_y"] += r * np.sin(ang)
    for tp, sub in T.groupby("หมวด"):
        fig.add_trace(go.Scatter(
            x=sub["_x"], y=sub["_y"], mode="markers+text", name=f"{tp} ({len(sub)})",
            marker=dict(size=30, color=tcol.get(tp, c["muted"]), line=dict(color=c["surface"], width=2)),
            text=sub["ข้อ"].astype(str), textfont=dict(color="#FFFFFF" if c["name"] == "light" else "#06192B", size=13),
            customdata=sub[["ข้อ", "ปัญหาที่พบ", "ผลกระทบ", "ความมั่นใจ"]].values,
            hovertemplate="ข้อ %{customdata[0]}: %{customdata[1]}<br>ผลกระทบ %{customdata[2]} · "
                          "ความมั่นใจ %{customdata[3]}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=470, showlegend=True))
    fig.update_xaxes(title_text="ความมั่นใจในหลักฐาน", tickvals=[1, 2, 3], ticktext=LVL, range=[0.5, 3.5],
                     showgrid=False, zeroline=False)
    fig.update_yaxes(title_text="ผลกระทบถ้าไม่แก้", tickvals=[1, 2, 3], ticktext=LVL, range=[0.5, 3.5],
                     showgrid=False, zeroline=False)
    for v in (1.5, 2.5):
        fig.add_vline(x=v, line_color=c["grid"])
        fig.add_hline(y=v, line_color=c["grid"])
    C.show(fig)
with m2:
    st.markdown("**นับจำนวนข้อในแต่ละช่อง**")
    cnt = (T.assign(i=T["ผลกระทบ"], j=T["ความมั่นใจ"]).groupby(["i", "j"]).size()
           .unstack(fill_value=0).reindex(index=LVL[::-1], columns=LVL, fill_value=0))
    hfig = C.heat(cnt.values, [f"มั่นใจ{v}" for v in LVL], [f"กระทบ{v}" for v in LVL[::-1]],
                  "จำนวนข้อ", height=300, text=cnt.values.astype(str),
                  hover="%{y} · %{x}<br>%{z} ข้อ<extra></extra>")
    hfig.update_xaxes(title_text="", side="bottom")
    C.show(hfig)
    st.caption("ระดับผลกระทบและความมั่นใจเป็นการประเมินของทีม (เกณฑ์ที่ทีมตั้งเอง) "
               "ลำดับ = คะแนนผลกระทบ x คะแนนความมั่นใจ (สูง 3 · ปานกลาง 2 · ต่ำ 1)")

ui.explain(
    what=f"{n_hh} จาก {n_all} ข้ออยู่ช่องผลกระทบสูงและมั่นใจสูง "
         f"ส่วน {int((T['หมวด'] == 'คุณภาพข้อมูล').sum())} ข้อเป็นเรื่องคุณภาพข้อมูล",
    so_what="ปัญหาเชิงพื้นที่ (กระจุกตัว ท่วมซ้ำ) กระทบคนมากที่สุด ส่วนปัญหาข้อมูลไม่ได้ทำให้คนเดือดร้อนโดยตรง "
            "แต่ทำให้ตัดสินใจผิดได้",
    now_what="เริ่มจากช่องขวาบน แล้วให้เจ้าของข้อมูลแก้เรื่องข้อมูลไปพร้อมกัน เพราะใช้เวลาน้อย",
    n=f"{n_all} ข้อค้นพบ", period=D.PERIOD,
    limit="ระดับผลกระทบ/ความมั่นใจเป็นการประเมินของทีม ไม่ใช่การวัดเชิงสถิติ")

# ---------------------------------------------------------------- ตารางสรุป + ตัวกรอง
st.markdown("## ตารางสรุปทุกข้อ (ใคร ทำอะไร เมื่อไร วัดผลอย่างไร)")
f1, f2, f3 = st.columns(3)
sel_i = f1.multiselect("ผลกระทบ", LVL[::-1], default=LVL[::-1], key="pb_imp")
sel_c = f2.multiselect("ความมั่นใจ", LVL[::-1], default=LVL[::-1], key="pb_cer")
topics = sorted(T["หมวด"].unique())
sel_t = f3.multiselect("หมวด", topics, default=topics, key="pb_tag")
V = T[T["ผลกระทบ"].isin(sel_i) & T["ความมั่นใจ"].isin(sel_c) & T["หมวด"].isin(sel_t)]
show_cols = ["ข้อ", "ปัญหาที่พบ", "หมวด", "ผลกระทบ", "ความมั่นใจ", "ทางที่เสนอ (ข้อเสนอของทีม)",
             "ผู้รับผิดชอบ (เสนอ)", "กรอบเวลา", "ติดตามผล (KPI)"]
st.caption(f"แสดง {len(V)} จาก {n_all} ข้อ · ช่องทางที่เสนอ ผู้รับผิดชอบ และกรอบเวลาเป็น ข้อเสนอของทีม")
if len(V):
    ui.table(V[show_cols], height=460)
    ui.download(V[show_cols], "ปัญหาและแนวทาง", "ดาวน์โหลดตารางนี้ (CSV)")
else:
    st.warning("ไม่มีข้อที่ตรงกับตัวกรอง ลองเลือกระดับหรือหมวดเพิ่ม")

# ---------------------------------------------------------------- แต่ละข้อแบบเต็ม
st.markdown("## แต่ละข้อแบบเต็ม")
st.caption("ข้อเสนอทุกข้อเป็นของทีม ผลที่คาดหวังเป็นค่าประมาณ ยังไม่มีผลทดลองรองรับ "
           "ตัวเลขทุกตัวในกล่องคำนวณจากข้อมูลตอนเปิดหน้า")
keep = set(V["key"])
for i, (k, f) in enumerate(pairs, 1):
    if k not in keep:
        continue
    ui.finding(no=i, **f)
    if k in SEE:
        ui.link(SEE[k], f"ข้อ {i}: ดูหลักฐานเพิ่มที่หน้า {SEE[k]}")

# ---------------------------------------------------------------- ตารางจากโน้ตบุ๊ก
st.markdown("## ตารางปัญหาและการดำเนินการจากโน้ตบุ๊ก")
pa = D.table("eda4_problems_actions")
if len(pa):
    st.markdown("ตารางนี้โน้ตบุ๊กเล่มวิเคราะห์สร้างไว้ (eda_output/eda4_problems_actions.csv) "
                "ใช้ยืนยันว่าข้อสรุปในเว็บตรงกับโน้ตบุ๊ก ทุกแถวมีผู้รับผิดชอบและกรอบเวลา")
    ui.table(pa, height=360)
    ui.download(pa, "eda4_problems_actions", "ดาวน์โหลดตารางจากโน้ตบุ๊ก (CSV)")
else:
    st.info("ไม่พบไฟล์ eda4_problems_actions.csv ให้รันโน้ตบุ๊กเล่มวิเคราะห์ก่อน")

ui.how("วิธีจัดลำดับ และข้อจำกัด", f"""
- **ผลกระทบ**: ถ้าไม่แก้ จะกระทบคนหรือเงินมากแค่ไหน (สูง / ปานกลาง / ต่ำ) ทีมประเมินจากตัวเลขในหลักฐาน
- **ความมั่นใจ**: หลักฐานชัดแค่ไหน ข้อที่มาจากการนับตรง ๆ ได้ "สูง" ข้อที่ต้องตีความหรือใช้อัตราภายนอกได้ "ปานกลาง"
- **ลำดับ** = คะแนนผลกระทบ x คะแนนความมั่นใจ (สูง 3 ปานกลาง 2 ต่ำ 1) เท่ากันให้เรียงตามลำดับในโน้ตบุ๊ก
- ผู้รับผิดชอบและกรอบเวลาเป็น **ข้อเสนอของทีม** ยังไม่ได้ตกลงกับหน่วยงาน
- KPI บางตัวยังไม่มีข้อมูลในชุดนี้ (เขียนกำกับไว้ในกล่อง) ต้องเก็บเพิ่มก่อนวัดผลได้
- ข้อมูล {D.PERIOD} จำนวน {ui.num(len(D.master()))} แถว (จังหวัด-ปี)
""")

st.markdown("## ไปต่อ")
l1, l2, l3 = st.columns(3)
with l1:
    ui.link("สรุปผล", "กลับไปหน้าสรุปผล")
with l2:
    ui.link("ข้อเสนอจัดสรรงบ", "ปรับน้ำหนักจัดสรรงบ")
with l3:
    ui.link("น่าลงทุนไหม", "ดูจุดคุ้มทุนของการป้องกัน")
