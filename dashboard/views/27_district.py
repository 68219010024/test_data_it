"""หน้า: เจาะลึกรายอำเภอ — ในจังหวัดหนึ่ง อำเภอไหนหนักและท่วมซ้ำ เงินควรลงอำเภอไหน
ข้อมูลรายอำเภอมีเฉพาะปี 2563, 2564, 2565, 2567 (ปี 2562, 2566, 2568 ไฟล์ดิบมีแค่ระดับจังหวัด)
สร้างจาก final/district_year.csv (scripts/build_district.py)"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import ui

PAGE = "เจาะลึกรายอำเภอ"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# เจาะลึกรายอำเภอ")

dist = D.table("district_year", "final")
if dist.empty:
    st.warning("ยังไม่พบ final/district_year.csv ให้รัน python scripts/build_before_after.py แล้วตามด้วย python scripts/build_district.py")
    st.stop()

YRS = sorted(dist["year"].unique().astype(int).tolist())
tp = dist.groupby("province")["people"].sum().sort_values(ascending=False)
provs = tp.index.tolist()

st.markdown(f"ดูว่าภายในจังหวัดเดียวกัน อำเภอไหนโดนหนักและท่วมซ้ำ  ·  มีข้อมูลรายอำเภอ **{len(YRS)} ปี** คือ "
            + ", ".join(str(y) for y in YRS) + " (ปีอื่นไฟล์ดิบมีแค่ระดับจังหวัด)")

prov = st.selectbox("เลือกจังหวัด (เรียงตามผลกระทบสะสม)", provs, key="dist_prov")
d = dist[dist["province"] == prov]

piv = d.pivot_table(index="district", columns="year", values="people", aggfunc="sum").reindex(columns=YRS)
tab = pd.DataFrame({
    "ผู้ได้รับผลกระทบรวม (คน-ครั้ง)": piv.sum(axis=1, min_count=1),
    "ผู้เสียชีวิตรวม (คน)": d.groupby("district")["deaths"].sum(),
    "เกษตรเสียหายรวม (ไร่)": d.groupby("district")["agri_rai"].sum(),
    "ปีที่มีบันทึก": d.groupby("district")["year"].nunique(),
}).fillna(0)
tab["สัดส่วนของจังหวัด (%)"] = tab["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"] / max(tab["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"].sum(), 1) * 100
for y in YRS:
    tab[f"ปี {y}"] = piv[y]
tab = tab.sort_values("ผู้ได้รับผลกระทบรวม (คน-ครั้ง)", ascending=False)
n_d = len(tab)
top = tab.index[0]
med = tab["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"].median()
chronic = tab["ปีที่มีบันทึก"] >= max(3, len(YRS) - 1)

ui.question(f"ใน{prov} อำเภอไหนโดนหนักและท่วมซ้ำ เงินควรลงที่ไหนก่อน",
            f"{prov}มี {n_d} อำเภอที่มีบันทึก อำเภอ{top}หนักสุด ({tab.iloc[0, 0]:,.0f} คน-ครั้ง หรือ {tab['สัดส่วนของจังหวัด (%)'].iloc[0]:.0f}% ของจังหวัด) "
            f"และมี {int(chronic.sum())} อำเภอที่ท่วมซ้ำเกือบทุกปีที่มีข้อมูล")

ui.kpis([
    dict(label="อำเภอที่มีบันทึก", value=f"{n_d:,}", unit="อำเภอ", tag="จริง"),
    dict(label="ผู้ได้รับผลกระทบรวม", value=f"{tab['ผู้ได้รับผลกระทบรวม (คน-ครั้ง)'].sum():,.0f}", unit="คน-ครั้ง", tag="จริง"),
    dict(label="อำเภอที่ท่วมซ้ำ", value=f"{int(chronic.sum())}", unit=f"อำเภอ (≥{max(3, len(YRS) - 1)} จาก {len(YRS)} ปี)", tag="คำนวณ"),
])

# ------------------------------------------------------------ อันดับ
ui.section("อำเภอที่โดนหนักสุด")
t10 = tab.head(10)
C.show(C.barh(t10.index.tolist()[::-1], t10["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"].tolist()[::-1], "คน-ครั้ง"))

ui.section("ตารางรายอำเภอ", "ปีที่ว่าง = ไม่มีบันทึกของอำเภอนั้นในปีนั้น (ไม่ใช่ศูนย์)")
show = tab.reset_index().rename(columns={"district": "อำเภอ"})
ui.table(show, height=420, fmt={"สัดส่วนของจังหวัด (%)": "{:.1f}", "ปีที่มีบันทึก": "{:.0f}",
                                **{f"ปี {y}": "{:,.0f}" for y in YRS}}, max_rows=300)
ui.download(show, f"district_{prov}")

# ------------------------------------------------------------ แบ่งงบ
ui.section("เงินควรลงอำเภอไหน และใช้แบบไหน",
           "ข้อเสนอของทีม: แบ่งตามน้ำหนักผู้ได้รับผลกระทบ 50% จำนวนปีที่ท่วม 30% ผู้เสียชีวิต 20% (น้ำหนักเดียวกับหน้า \"ข้อเสนอจัดสรรงบ\" ระดับจังหวัด) แต่ถ้าทั้งจังหวัดมีผู้เสียชีวิตน้อยกว่า 20 คนจะไม่คิดน้ำหนักผู้เสียชีวิต เพราะตัวเลขรายอำเภอเล็กเกินไป")
budget = st.number_input(f"งบของ{prov} (บาท) ใส่ 0 ถ้ายังไม่ทราบ จะแสดงเป็นเปอร์เซ็นต์", min_value=0.0, value=0.0, step=100000.0, key="dist_budget")

w_p = tab["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"] / max(tab["ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"].sum(), 1)
w_y = tab["ปีที่มีบันทึก"] / max(tab["ปีที่มีบันทึก"].sum(), 1)
deaths_total = float(tab["ผู้เสียชีวิตรวม (คน)"].sum())
DEATH_MIN = 20     # ผู้เสียชีวิตทั้งจังหวัดน้อยกว่านี้ ตัวเลขรายอำเภอแกว่งมาก (1-2 คนเปลี่ยนสัดส่วนหลายเท่า) จึงไม่นำมาคิดน้ำหนัก
if deaths_total >= DEATH_MIN:
    W = (0.5, 0.3, 0.2)
    w_d = tab["ผู้เสียชีวิตรวม (คน)"] / deaths_total
else:
    W = (0.625, 0.375, 0.0)
    w_d = w_p * 0
share = (W[0] * w_p + W[1] * w_y + W[2] * w_d)
share = share / share.sum() * 100
if W[2] == 0:
    st.caption(f"{prov}มีผู้เสียชีวิตรวมแค่ {deaths_total:,.0f} คน (น้อยกว่า {DEATH_MIN}) ตัวเลขรายอำเภอจึงแกว่งมากและไม่ถูกนำมาคิดน้ำหนัก "
               "น้ำหนักที่ใช้คือผู้ได้รับผลกระทบ 62.5% และจำนวนปีที่ท่วม 37.5% (สัดส่วนเดิมที่ตัดผู้เสียชีวิตออกแล้วปรับให้รวมเป็น 100%) "
               "ส่วนจำนวนผู้เสียชีวิตของแต่ละอำเภอยังแสดงในตารางด้านบน")


def kind(i):
    big = tab.loc[i, "ผู้ได้รับผลกระทบรวม (คน-ครั้ง)"] >= med
    rep = bool(chronic.loc[i])
    if rep and big:
        return "ซ้ำซากและหนัก", 70
    if rep:
        return "ซ้ำซากแต่เบา", 50
    if big:
        return "นานๆ ครั้งแต่หนัก", 30
    return "เสี่ยงต่ำ", 20


k = pd.DataFrame([kind(i) for i in tab.index], index=tab.index, columns=["ประเภท", "เชิงรุก %"])
plan = pd.DataFrame({"อำเภอ": tab.index, "ประเภท": k["ประเภท"].values,
                     "สัดส่วนงบที่เสนอ (%)": share.values.round(2),
                     "เชิงรุก : เชิงรับ": [f"{a} : {100 - a}" for a in k["เชิงรุก %"]]})
if budget > 0:
    plan["งบที่เสนอ (บาท)"] = (share.values / 100 * budget).round(0)
    plan["เชิงรุก (บาท)"] = (plan["งบที่เสนอ (บาท)"] * k["เชิงรุก %"].values / 100).round(0)
    plan["เชิงรับ (บาท)"] = (plan["งบที่เสนอ (บาท)"] - plan["เชิงรุก (บาท)"]).round(0)
ui.table(plan, height=380, max_rows=300, fmt={"สัดส่วนงบที่เสนอ (%)": "{:.2f}", "งบที่เสนอ (บาท)": "{:,.0f}",
                                              "เชิงรุก (บาท)": "{:,.0f}", "เชิงรับ (บาท)": "{:,.0f}"})
ui.download(plan, f"district_budget_{prov}")

ui.explain(
    f"อำเภอ{top}ได้สัดส่วนสูงสุด {share.iloc[0]:.1f}% และจังหวัดมี {int(chronic.sum())} อำเภอที่ท่วมซ้ำ ควรให้เงินเชิงรุกก่อน",
    "เชิงรุก = ก่อนน้ำมา เช่น ขุดลอก ระบายน้ำ ซ้อมอพยพ ระบบเตือนภัย  เชิงรับ = ตอนน้ำมาและหลังน้ำลด เช่น ถุงยังชีพ ศูนย์พักพิง ฟื้นฟูเกษตร",
    "ตรวจกับอำเภอที่ท่วมซ้ำก่อน แล้วใส่งบจริงของจังหวัดในช่องด้านบนเพื่อดูยอดเป็นบาท",
    n=int(len(d)), period=f"พ.ศ. {', '.join(str(y) for y in YRS)}",
    limit="มีข้อมูลรายอำเภอ 4 ปีจาก 7 ปี เปอร์เซ็นต์เป็นข้อเสนอของทีม ไม่มีข้อมูลงบจริง ประชากรรายอำเภอ หรือยอดจ่ายจริง "
          "ปี 2567 ข้อมูลรายหมู่บ้านถูกรวมเป็นอำเภอ ตัวเลข \"ปีที่มีบันทึก\" นับปีที่มีแถวของอำเภอนั้น ไม่ใช่จำนวนครั้งที่ท่วม")
