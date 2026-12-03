"""หน้า 9: คิดเป็นเงิน — ความเสียหายภาคเกษตรเทียบกับอัตราเงินช่วยเหลือ"""
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "คิดเป็นเงิน"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# คิดเป็นเงิน")

st.markdown("""
ชุดข้อมูลนี้แทบไม่มีมูลค่าความเสียหายเป็นบาท (ดูหน้า คุณภาพข้อมูล)
ทีมจึงใช้ฐานที่ข้อมูลแข็งคือ **พื้นที่เสียหายเป็นไร่ แยกตามประเภทพืช**
คูณด้วย **อัตราเงินช่วยเหลือเกษตรกรผู้ประสบภัยพิบัติต่อไร่** ซึ่งเป็นอัตราจากภายนอกชุดข้อมูล
""")

years, provs = ui.filters(PAGE)
COMPARABLE = [2562, 2563, 2564, 2565, 2566]
RATE_OLD = (1340, 1980, 4048)
RATE_NEW = (2340, 3480, 6800)

crop = D.table("agri_by_crop", "final")
m = D.master()
if provs:
    crop = crop[crop["province"].isin(provs)]
    m = m[m["province"].isin(provs)]
sel_years = [y for y in D.YEARS if years[0] <= y <= years[1]]
crop = crop[crop["year"].isin(sel_years)]
m = m[m["year"].isin(sel_years)]

if len(crop) == 0 and len(m) == 0:
    ui.guard_empty(crop)
    st.stop()

with st.expander("ปรับอัตราเงินช่วยเหลือเอง (บาทต่อไร่)", expanded=False):
    c1, c2, c3 = st.columns(3)
    r_rice = c1.slider("นาข้าว", 500, 4000, RATE_OLD[0], 10, key="r_rice")
    r_field = c2.slider("พืชไร่และพืชผัก", 500, 5000, RATE_OLD[1], 10, key="r_field")
    r_orch = c3.slider("ไม้ผล ไม้ยืนต้น", 1000, 9000, RATE_OLD[2], 10, key="r_orch")
    st.caption("ค่าตั้งต้นคืออัตราเดิม 1,340 / 1,980 / 4,048 บาทต่อไร่ "
               "ซึ่งข่าวหลายแหล่งรายงานตรงกันว่าเป็นอัตราที่ใช้มาก่อนการปรับปี 2569 "
               "ทีมยังไม่ได้ตรวจกับตัวบทราชการ")
rates_main = (r_rice, r_field, r_orch)

crop_year = crop.groupby("year")[["rice_rai", "field_rai", "orchard_rai"]].sum()
# สัดส่วนประเภทพืชเฉลี่ยจากทุกปีที่แยกได้ ใช้เป็นอัตราถ่วงน้ำหนักของปี 2567-2568 เท่านั้น
mix_base = D.table("agri_by_crop", "final")[["rice_rai", "field_rai", "orchard_rai"]].sum()
mix = mix_base / mix_base.sum()
agri_year = m.groupby("year")["agri_rai"].sum(min_count=1)


def money_by_year(rates):
    blend = mix["rice_rai"] * rates[0] + mix["field_rai"] * rates[1] + mix["orchard_rai"] * rates[2]
    out = {}
    for y in sel_years:
        if y in COMPARABLE and y in crop_year.index:
            c = crop_year.loc[y]
            out[y] = (c["rice_rai"] * rates[0] + c["field_rai"] * rates[1] + c["orchard_rai"] * rates[2])
        else:
            out[y] = float(agri_year.get(y, 0) or 0) * blend
    return out


main = money_by_year(rates_main)
new = money_by_year(RATE_NEW)
cmp_years = [y for y in sel_years if y in COMPARABLE]
avg_main = sum(main[y] for y in cmp_years) / len(cmp_years) if cmp_years else 0
avg_new = sum(new[y] for y in cmp_years) / len(cmp_years) if cmp_years else 0

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้ (หลังกรอง)
_cy = [y for y in cmp_years if y in crop_year.index]
if _cy:
    _pb = M.money_by_province(rates_main, crop)
    _pb = _pb[_pb > 0].sort_values(ascending=False)
    _top_y = max(_cy, key=lambda y: main[y])
    _n10 = min(10, len(_pb))
    _sh10 = _pb.head(_n10).sum() / _pb.sum() * 100 if _pb.sum() else 0
    _ans9 = (f"ถ้าจ่ายตามอัตราที่เลือก ความเสียหายภาคเกษตรเฉลี่ยปีละ {ui.num(avg_main / 1e6)} ล้านบาท "
             f"(ปี {_cy[0]}-{_cy[-1]}) และถ้าใช้อัตราใหม่จะเป็น {ui.num(avg_new / 1e6)} ล้านบาท "
             f"({(avg_new / avg_main - 1) * 100:+.0f}%)" if avg_main else
             "ช่วงที่เลือกไม่มีพื้นที่เกษตรเสียหายที่แยกประเภทพืชได้")
    ui.brief(
        "ความเสียหายภาคเกษตรคิดเป็นเงินช่วยเหลือได้ปีละเท่าไร",
        _ans9,
        [("เด่น", f"ปี {_top_y} สูงสุด {ui.num(main[_top_y] / 1e6)} ล้านบาท",
          (f"และ {_n10} จังหวัดแรกรวมกัน {_sh10:.0f}% ของเงินทั้งหมดในช่วงที่เลือก" if len(_pb) else
           "ไม่มีจังหวัดที่มีพื้นที่เสียหายในช่วงที่เลือก"), "ข้อเสนอจัดสรรงบ"),
         ("ต้องระวัง", f"เป็น{ui.term('ค่าประมาณขั้นสูง')}",
          "ไม่ใช่ยอดจ่ายจริง หลักเกณฑ์จ่ายเฉพาะเสียหายสิ้นเชิงและมีเพดาน 30 ไร่ต่อครัวเรือน "
          "ปี 2567-2568 แยกประเภทพืชไม่ได้", "ข้อมูลที่ไม่มี"),
         ("ควรทำ", "ใช้เป็นกรอบบนเทียบงบป้องกัน",
          "ถ้างบป้องกันต่ำกว่าเงินช่วยเหลือที่ลดได้ แปลว่าน่าลงทุน", "น่าลงทุนไหม")],
        tag="ค่าประมาณ")
else:
    ui.brief("ความเสียหายภาคเกษตรคิดเป็นเงินช่วยเหลือได้ปีละเท่าไร",
             "ช่วงปีที่เลือกไม่มีปี 2562-2566 ที่แยกประเภทพืชได้ จึงยังคิดค่าเฉลี่ยที่เทียบกันได้ไม่ได้ "
             "ลองขยายช่วงปีในตัวกรอง", None, tag="ค่าประมาณ")

ui.question("ถ้าคิดตามอัตราเงินช่วยเหลือ ความเสียหายภาคเกษตรแต่ละปีเทียบเป็นเงินได้เท่าไร",
            f"เฉลี่ยปีละ {ui.num(avg_main / 1e6)} ล้านบาท (เฉพาะปีที่เทียบกันได้ 2562-2566) "
            + (f"ถ้าใช้อัตราใหม่จะเป็น {ui.num(avg_new / 1e6)} ล้านบาท" if avg_new else ""))

c1, c2, c3 = st.columns(3)
ui.stat(c1, "เฉลี่ยต่อปี อัตราที่เลือก", ui.num(avg_main / 1e6), "ล้านบาท/ปี", "ค่าประมาณ",
        "เฉพาะปี 2562-2566", "amber")
ui.stat(c2, "เฉลี่ยต่อปี อัตราใหม่", ui.num(avg_new / 1e6), "ล้านบาท/ปี", "ค่าประมาณ",
        "อัตราที่มีผลตั้งแต่ 21 ส.ค. 2569", "water")
ui.stat(c3, "ต้องใช้เงินเพิ่ม", f"{(avg_new / avg_main - 1) * 100:.0f}%" if avg_main else "-",
        "ถ้าภัยขนาดเดิมเกิดอีก", "คำนวณ", "", "danger")

hatch = [str(y) for y in sel_years if y not in COMPARABLE]
fig = C.grouped_bars([str(y) for y in sel_years],
                     {"อัตราที่เลือก": [main[y] / 1e6 for y in sel_years],
                      "อัตราใหม่ (เทียบ)": [new[y] / 1e6 for y in sel_years]},
                     "ค่าประมาณขั้นสูง (ล้านบาท)", hatch_x=hatch)
C.show(fig)
st.caption("แท่งลายขีด = ปี 2567-2568 ซึ่งไฟล์ไม่ได้แยกประเภทพืชและคอลัมน์เกษตรรวมหมวด \"อื่น ๆ\" ด้วย "
           "จึงเทียบกับปีอื่นไม่ได้ และไม่ถูกนำมาคิดค่าเฉลี่ย")

ui.explain(
    what=f"ปี 2562-2566 ตามอัตราที่เลือก เฉลี่ยปีละ {ui.num(avg_main / 1e6)} ล้านบาท",
    so_what="นี่คือเงินที่ต้องเตรียมจ่ายหลังเกิดเหตุทุกปี ถ้าลดพื้นที่เสียหายได้ จะเห็นผลเป็นตัวเงิน",
    now_what="ใช้ช่วงตัวเลขนี้เป็นกรอบบนเทียบกับงบป้องกันที่เสนอ ไม่ใช้เป็นยอดงบจริง",
    n=len(crop), period=f"พ.ศ. {years[0]}-{years[1]}",
    limit=f"{ui.term('ค่าประมาณขั้นสูง')} ตามอัตรา ไม่ใช่ยอดจ่ายจริง: หลักเกณฑ์จ่ายเฉพาะพื้นที่เสียหายสิ้นเชิง "
          "และไม่เกินครัวเรือนละ 30 ไร่ ซึ่งชุดข้อมูลไม่มีรายครัวเรือน · ไม่รวมความเสียหายด้านอื่น "
          "เช่น บ้าน ถนน ปศุสัตว์ ประมง · คิดด้วยอัตราเดียวทุกปี ปีก่อน 2564 อาจใช้อัตราต่างจากนี้ "
          "· อัตราอ้างตามข่าว ยังไม่ได้ตรวจกับเอกสารราชการ",
)

# ---------------------------------------------------------------- ถ้าลดได้
st.markdown("## ถ้าลดพื้นที่เสียหายได้ อาจลดเงินช่วยเหลือเท่าไร")
save = D.table("eda4_savings_scenarios")
ui.table(save)
ui.download(save, "งบที่อาจประหยัดได้")
st.caption("ส่วนของกลุ่มเป้าหมายในความเสียหายคำนวณจากข้อมูลจริง (ปี 2562-2566 อัตราเดิม) "
           "ส่วนระดับการลด 10/20/30% เป็นสมมติฐานของทีม ยังไม่มีผลทดลองว่ามาตรการทำได้จริงกี่เปอร์เซ็นต์ "
           "และสมมติว่าเงินลดตามพื้นที่เสียหายตรง ๆ")

# ---------------------------------------------------------------- แยกตามประเภทพืช
st.markdown("## เงินมาจากพืชประเภทไหน")
cmp_years = [y for y in sel_years if y in COMPARABLE and y in crop_year.index]
if cmp_years:
    rr, rf, ro = rates_main
    ser = {"นาข้าว": [crop_year.loc[y, "rice_rai"] * rr / 1e6 for y in cmp_years],
           "พืชไร่และพืชผัก": [crop_year.loc[y, "field_rai"] * rf / 1e6 for y in cmp_years],
           "ไม้ผล พืชสวน": [crop_year.loc[y, "orchard_rai"] * ro / 1e6 for y in cmp_years]}
    tot_by = {k: sum(v) for k, v in ser.items()}
    top_crop = max(tot_by, key=tot_by.get)
    ui.question("ค่าประมาณเงินช่วยเหลือมาจากพืชประเภทไหนมากที่สุด",
                (f"{top_crop} คิดเป็น {tot_by[top_crop] / sum(tot_by.values()) * 100:.0f}% ของค่าประมาณปี {cmp_years[0]}-{cmp_years[-1]}"
                 if sum(tot_by.values()) > 0 else "ช่วงที่เลือกไม่มีพื้นที่เกษตรเสียหาย จึงไม่มีค่าประมาณ"))
    k1, k2 = st.columns(2)
    with k1:
        st.markdown(f"**{ui.term('ค่าประมาณขั้นสูง')} แยกตามประเภทพืช (ล้านบาท ตามอัตราที่เลือก)**")
        C.show(C.stacked_bars([str(y) for y in cmp_years], ser, "ล้านบาท", height=360))
    with k2:
        pb = M.money_by_province(rates_main, crop).sort_values(ascending=False).head(10)
        st.markdown("**10 จังหวัดที่ค่าประมาณสูงสุด (ล้านบาท รวมปี 2562-2566)**")
        C.show(C.barh(pb.index.tolist(), (pb / 1e6).tolist(), "ล้านบาท (ค่าประมาณขั้นสูง)", height=360,
                      color=C.current()["amber"]))
    ui.explain(
        what=f"{top_crop} เป็นสัดส่วนสูงสุดของค่าประมาณ และ 10 จังหวัดแรกรวมกัน "
             f"{pb.sum() / max(M.money_by_province(rates_main, crop).sum(), 1) * 100:.0f}% ของทั้งประเทศ",
        so_what="เงินช่วยเหลือกระจุกที่พืชบางประเภทและจังหวัดบางกลุ่ม การป้องกันจึงควรเลือกจุดที่ลดพื้นที่นา/พืชไร่ได้มากที่สุดก่อน",
        now_what="ใช้ตารางนี้เลือกจังหวัดและประเภทพืชที่ควรได้มาตรการป้องกันเป็นอันดับแรก แล้วดูเทียบกับหน้า ข้อเสนอจัดสรรงบ",
        n=len(crop), period=f"พ.ศ. {years[0]}-{years[1]}",
        limit="เฉพาะปี 2562-2566 ที่แยกประเภทพืชได้ · ค่าประมาณขั้นสูงตามอัตรา ไม่ใช่ยอดจ่ายจริง · ไม่รวมความเสียหายด้านอื่น",
    )

    st.markdown("## ถ้าอัตราไม่ใช่ค่านี้ ตัวเลขเปลี่ยนเท่าไร (ความไวต่ออัตรา)")
    rows = []
    for name, base in [("อัตราที่เลือก", rates_main), ("อัตราใหม่ (เทียบ)", RATE_NEW)]:
        for mult in [0.8, 1.0, 1.2]:
            r2 = tuple(x * mult for x in base)
            v = sum(crop_year.loc[y, "rice_rai"] * r2[0] + crop_year.loc[y, "field_rai"] * r2[1]
                    + crop_year.loc[y, "orchard_rai"] * r2[2] for y in cmp_years) / len(cmp_years)
            rows.append({"ชุดอัตรา": name, "ปรับอัตรา": f"{int(mult * 100)}%", "เฉลี่ยต่อปี (ล้านบาท)": v / 1e6})
    ui.table(pd.DataFrame(rows), height=290, fmt={"เฉลี่ยต่อปี (ล้านบาท)": "{:,.0f}"})
    st.caption("ใช้ดูว่าถ้าอัตราจริงต่างจากที่อ้างตามข่าว 20% ค่าเฉลี่ยต่อปีเปลี่ยนเท่าไร ก่อนนำตัวเลขไปเทียบกับงบป้องกัน")

ui.findings(F.build(["money", "agri"]))

ui.how("ที่มาของอัตราเงินช่วยเหลือ และทำไมทำสองอัตรา", """
- **อัตราเดิม (ใช้เป็นหลัก)** ข้าว 1,340 / พืชไร่และพืชผัก 1,980 / ไม้ผล ไม้ยืนต้น 4,048 บาทต่อไร่
  เป็นอัตราจากหลักเกณฑ์ของกระทรวงเกษตรและสหกรณ์ ภายใต้ระเบียบกระทรวงการคลังว่าด้วยเงินทดรองราชการ
  เพื่อช่วยเหลือผู้ประสบภัยพิบัติกรณีฉุกเฉิน พ.ศ. 2562 (อ้างตามข่าว ทีมยังไม่ได้ตรวจกับตัวบทราชการ)
- **อัตราใหม่ (ใช้เป็นตัวเทียบ)** 2,340 / 3,480 / 6,800 บาทต่อไร่ มีผลกับภัยที่เกิดตั้งแต่ 21 ส.ค. 2569
  จึงไม่ครอบคลุมปีในชุดข้อมูลนี้ ใช้ตอบว่า "ถ้าภัยขนาดเดิมเกิดอีกภายใต้อัตราใหม่ ต้องใช้เงินเท่าไร"
- มีข่าวบางแหล่งรายงานอัตราเป็น 2,240 / 3,180 ซึ่งไม่ตรงกับแหล่งอื่น ทีมจึงไม่ใช้
- **ปี 2566** ใช้ชีต "รายละเอียดความเสียหาย" ที่แยกเป็น นา / พืชไร่ / พืชสวน เท่านั้น ไม่รวมหมวด "อื่น ๆ"
  จึงเทียบกับปี 2562-2565 ได้ตรง
""")
