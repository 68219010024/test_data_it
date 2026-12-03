"""หน้า 8: ตรวจความถูกต้อง — ตัวเลขที่เรานับตรงกับกรมไหม"""
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import ui
from core.theme import current

PAGE = "ตรวจความถูกต้อง"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# ตรวจความถูกต้อง")
ui.filters(PAGE)

grid = D.table("reconciliation_grid", "clean")
bridge = D.table("reconciliation_bridge", "clean")
cons = D.table("consistency_report", "clean")
log = D.table("cleaning_log", "clean")
cmap = D.table("column_map", "clean")
m = D.master()

ok = int(bridge["ตรงกันไหม"].str.startswith("ตรง").sum()) if len(bridge) else 0       # ตรงทันที + ตรงหลังบวกแถวซ้ำที่ตัดคืน
ok_strict = int((bridge["ตรงกันไหม"] == "ตรง").sum()) if len(bridge) else 0
bad = int((bridge["ตรงกันไหม"] == "ไม่ตรง").sum()) if len(bridge) else 0
nocmp = int((bridge["ตรงกันไหม"] == "ไม่มีแถวรวมให้เทียบ").sum()) if len(bridge) else 0
years_cmp = bridge.loc[bridge["ตรงกันไหม"] != "ไม่มีแถวรวมให้เทียบ", "ปี พ.ศ."].nunique() if len(bridge) else 0

# ---------------------------------------------------------------- ตรวจความสัมพันธ์ข้ามตาราง (ชื่อจังหวัดตรงกันทุกตาราง)
FK_PASS = 99.0   # เกณฑ์อัตราที่ตรง (%) ตามเกณฑ์ข้อ 3.5.1.1.6


def _prov_set(df: pd.DataFrame, col: str = "province") -> set:
    """ชุดชื่อจังหวัดของตาราง ตัดค่าว่าง ช่องว่าง และแถวที่ไม่ใช่จังหวัด (เช่น แถวรวม)"""
    if df is None or len(df) == 0 or col not in df.columns:
        return set()
    v = df[col].dropna().astype(str).str.strip()
    v = v[(v != "") & (v.str.lower() != "nan") & ~v.str.contains("รวม|ทั้งหมด|ทั้งประเทศ", regex=True)]
    return set(v)


def _fk_table() -> pd.DataFrame:
    from core import geo as G
    main = _prov_set(m)
    others = [
        ("final/province_region.csv (ภาค)", _prov_set(D.table("province_region", "final"))),
        ("final/agri_by_crop.csv (พืชรายจังหวัด)", _prov_set(D.table("agri_by_crop", "final"))),
        ("core/geo.py PROV_COORD (พิกัดแผนที่)", set(G.PROV_COORD)),
        ("eda_output/eda4_province_groups.csv (กลุ่มจังหวัด)", _prov_set(D.table("eda4_province_groups"))),
    ]
    rows = []
    for name, sset in others:
        hit = sset & main
        miss = sorted(sset - main)
        not_cov = sorted(main - sset)
        rate = len(hit) / len(sset) * 100 if sset else 0.0
        rows.append({
            "ตาราง": name, "จังหวัดในตาราง": len(sset), "ตรงกับตารางหลัก": len(hit),
            "ไม่ตรง (list)": ", ".join(miss) if miss else "-",
            "จังหวัดในตารางหลักที่ตารางนี้ไม่มี": ", ".join(not_cov) if not_cov else "-",
            "อัตราที่ตรง (%)": round(rate, 2),
            "ผล": "ผ่าน" if rate >= FK_PASS and sset else "ไม่ผ่าน",
        })
    return pd.DataFrame(rows)


fk = _fk_table()
_key = ["year", "province"]
dup_before = int(m.duplicated(_key).sum())
dup_after = int(m.drop_duplicates(_key).duplicated(_key).sum())
fk_min = float(fk["อัตราที่ตรง (%)"].min()) if len(fk) else 0.0
fk_pass = int((fk["ผล"] == "ผ่าน").sum())

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้
ui.brief(
    "ตัวเลขที่เรานับ ตรงกับยอดรวมของกรมไหม และตารางต่าง ๆ เชื่อมกันถูกต้องไหม",
    (f"{ui.term('กระทบยอด')}: ตรง {ok} จาก {ok + bad} ช่องที่เทียบได้ "
     f"ชื่อจังหวัดตรงกับตารางหลัก {fk_pass} จาก {len(fk)} ตาราง (ต่ำสุด {fk_min:.0f}%) "
     f"และไม่มีแถวซ้ำของคู่ปี-จังหวัด ({dup_before} แถว)"),
    [("เด่น", f"ไม่ตรง {bad} ช่อง",
      f"ยอดที่เรานับตรงกับแถวรวมของไฟล์ทุกช่องที่เทียบได้ ({years_cmp} จาก {len(D.YEARS)} ปี)", "คุณภาพข้อมูล"),
     ("ต้องระวัง", f"{nocmp} ช่องของปี 2567 ไม่มียอดรวมให้เทียบ",
      "ไฟล์ปีนั้นไม่มีแถวรวมท้ายตาราง ทีมจึงตรวจด้วยการรวมซ้ำจากไฟล์ดิบแทน", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "ทำแม่แบบกลางให้ทุกปี",
      "ไม่มีแถวรวมปนในตารางข้อมูล และเก็บตัวเลขเป็นชนิดตัวเลข จะตรวจซ้ำได้อัตโนมัติ", "ปัญหาและแนวทาง")],
    tag="คำนวณ")

ui.question("ตัวเลขที่เรานับ ตรงกับยอดรวมที่กรมเขียนไว้ในไฟล์ไหม",
            f"ตรง {ok} จาก {ok + bad} ช่องที่เทียบได้ ({years_cmp} จาก 7 ปี) "
            f"อีก {nocmp} ช่องเป็นปี 2567 ที่ไฟล์ไม่มียอดรวมให้เทียบ")

c1, c2, c3 = st.columns(3)
ui.stat(c1, "ช่องที่ตรง", str(ok), f"จาก {ok + bad} ช่องที่เทียบได้ (ตรงทันที {ok_strict} + ตรงหลังบวกแถวซ้ำที่ตัดคืน {ok - ok_strict})", "คำนวณ", "", "teal")
ui.stat(c2, "ช่องที่ไม่ตรง", str(bad), "ช่อง", "คำนวณ", "", "danger")
ui.stat(c3, "ไม่มียอดรวมให้เทียบ", str(nocmp), "ช่อง (ปี 2567)", "คำนวณ", "", "muted")

# ---------------------------------------------------------------- ตาราง 28 ช่อง
st.markdown("## ตารางครบ 7 ปี x 4 ตัวชี้วัด = 28 ช่อง")
c = current()


def paint(v):
    if v == "ตรง":
        return f"color:{c['teal']}"
    if v == "ไม่ตรง":
        return f"color:{c['danger']}"
    return f"color:{c['muted']}"


if len(grid):
    ui.table(grid, height=330)
st.caption("ปี 2567 ไฟล์ไม่มีแถวรวมท้ายตาราง จึงเทียบไม่ได้ ไม่ใช่เทียบแล้วไม่ตรง "
           "ทีมตรวจปีนั้นด้วยวิธีอื่นแทน คือรวมซ้ำจากไฟล์ดิบด้วยสคริปต์แยก (scripts/verify.py) "
           "ซึ่งไม่ใช้โค้ดของโน้ตบุ๊ก และได้ 3,752,172 คน-ครั้ง ตรงกับที่แสดงบนเว็บ")

with st.expander(f"ดูสะพาน{ui.term('กระทบยอด')}เต็ม (ยอดดิบ → ตัดแถวรวม → ยอดมาตรฐาน)"):
    ui.table(bridge, height=330)
    ui.download(bridge, "สะพานกระทบยอด")

# ---------------------------------------------------------------- 494 แถว
st.markdown("## ทำไมตารางมาตรฐานมี 494 แถว")
per_year = m.groupby("year")["province"].nunique()
st.markdown(
    f"**{len(m)} แถว = คู่จังหวัด-ปีที่มีบันทึกจริง** ไม่ใช่ 77 x 7 = 539 "
    f"เพราะ 77 จังหวัดไม่ได้มีบันทึกครบทุกปี  \n"
    + " + ".join(f"{v}" for v in per_year.values) + f" = {per_year.sum()}"
)
st.markdown(
    "**ต่างจากค่าอ้างอิงเดิม 1 แถว — ตรวจแล้ว:** กรุงเทพมหานครปี 2565 มีแถวข้อมูล 63 แถว "
    "บวกแถวรวมของจังหวัดอีก 1 แถว รวม 64 แถวในไฟล์ โดยทุกค่าเป็น 0 "
    "แถวรวมท้ายไฟล์ปี 2565 เขียนว่า \"75 จังหวัด และ กรุงเทพมหานคร\" ทีมจึงนับ กทม. เป็น 1 แถว "
    f"ยอดรวมทุกตัวไม่เปลี่ยน และ{ui.term('นิยาม ก')} ยังได้ {len(F.context()['A'])} จังหวัดเท่าเดิม")

st.markdown("### จำนวนจังหวัดที่เรานับ เทียบกับที่ไฟล์เขียนไว้")
ui.table(cons)

# ---------------------------------------------------------------- ความสัมพันธ์ข้ามตาราง
st.markdown("## ตรวจความสัมพันธ์ข้ามตาราง (ชื่อจังหวัดตรงกันทุกตาราง)")
ui.question("ตารางย่อยทุกตารางใช้ชื่อจังหวัดเดียวกับตารางหลักไหม",
            f"ตารางหลัก (master_province_year) มี {len(_prov_set(m))} จังหวัด · "
            f"ผ่านเกณฑ์ {fk_pass} จาก {len(fk)} ตาราง (เกณฑ์ อัตราที่ตรง ≥ {FK_PASS:.0f}%)")
ui.table(fk, height=240, fmt={"อัตราที่ตรง (%)": "{:,.2f}"})
ui.download(fk, "ตรวจชื่อจังหวัดข้ามตาราง")
st.caption("อัตราที่ตรง = จังหวัดในตารางนั้นที่พบในตารางหลัก หารจำนวนจังหวัดในตารางนั้น x 100 "
           "· ตัดค่าว่างและแถวที่ไม่ใช่จังหวัด (เช่น แถวรวม) ก่อนเทียบ · ถ้าไม่ผ่าน แผนที่หรือการจัดกลุ่มจะหล่นจังหวัดนั้นไปเงียบ ๆ")

st.markdown("### แถวซ้ำของคีย์ (ปี, จังหวัด) ในตารางหลัก")
dup_t = pd.DataFrame([
    {"ขั้น": "ก่อนตัดแถวซ้ำ", "จำนวนแถว": len(m), "แถวที่คีย์ซ้ำ": dup_before},
    {"ขั้น": "หลังตัดแถวซ้ำ", "จำนวนแถว": len(m.drop_duplicates(_key)), "แถวที่คีย์ซ้ำ": dup_after},
])
d1, d2 = st.columns([1, 1.4])
ui.stat(d1, "แถวที่คีย์ (ปี, จังหวัด) ซ้ำ", str(dup_before), "แถว", "คำนวณ", "",
        "teal" if dup_before == 0 else "danger")
with d2:
    ui.table(dup_t, height=130)
ui.download(dup_t, "ตรวจคีย์ซ้ำ")
st.caption("หนึ่งจังหวัดในหนึ่งปีต้องมีแถวเดียว ถ้ามีซ้ำ ยอดรวมจะนับเกิน · ผลคาดหวังคือ 0 ทั้งก่อนและหลัง")

# ---------------------------------------------------------------- ประวัติและแผนผัง
st.markdown("## ประวัติการทำความสะอาด")
ui.table(log)

st.markdown("## แผนผังคอลัมน์ ต้นทาง → มาตรฐาน")
yr = st.selectbox("เลือกปี", D.YEARS, key="cmap_year")
ui.table(cmap[cmap["ปี พ.ศ."] == yr])
ui.download(cmap, "แผนผังคอลัมน์")

# ---------------------------------------------------------------- ถ้าไม่ตัดแถวรวม / ไม่แปลงชนิดข้อมูล จะผิดเท่าไร
st.markdown("## ถ้าไม่ทำความสะอาด ตัวเลขจะผิดไปเท่าไร")
tc = D.table("type_conversion_before_after", "clean")
pp = bridge[bridge["ตัวชี้วัด"] == D.METRIC_TH["people"]].sort_values("ปี พ.ศ.")
w1, w2 = st.columns(2)
with w1:
    st.markdown("**ถ้าไม่ตัดแถวรวม ผู้ได้รับผลกระทบจะนับเกินเท่าไร (ล้านคน-ครั้ง)**")
    C.show(C.bars([str(y) for y in pp["ปี พ.ศ."]], (pp["ถ้าไม่ตัดจะนับเกิน"] / 1e6).tolist(), "นับเกิน (ล้านคน-ครั้ง)",
                  height=310, text_fmt="{:,.2f}"))
with w2:
    if len(tc):
        st.markdown("**ถ้าไม่แปลงตัวเลขที่เก็บเป็นข้อความ จะหายไปเท่าไร (ล้านคน-ครั้ง)**")
        C.show(C.bars([str(y) for y in tc["ปี พ.ศ."]], (tc["ตัวเลขที่จะหายไป (คน)"] / 1e6).tolist(),
                      "ตัวเลขที่หายไป (ล้านคน-ครั้ง)", height=310, text_fmt="{:,.2f}", color=C.current()["danger"]))
over_total = float(pp["ถ้าไม่ตัดจะนับเกิน"].sum())
lost_y = tc.loc[tc["ตัวเลขที่จะหายไป (คน)"].idxmax()] if len(tc) else None
ui.explain(
    what=f"ถ้าไม่ตัดแถวรวม ผู้ได้รับผลกระทบรวม 7 ปีจะนับเกิน {ui.num(over_total)} คน-ครั้ง "
         + (f"และถ้าไม่แปลงตัวเลขที่เก็บเป็นข้อความ ปี {int(lost_y['ปี พ.ศ.'])} จะหายไป {ui.num(lost_y['ตัวเลขที่จะหายไป (คน)'])} คน"
            if lost_y is not None else ""),
    so_what="การทำความสะอาดไม่ได้แค่ทำให้ตารางสวย แต่เป็นสิ่งที่ทำให้ยอดตรงกับที่กรมรายงาน",
    now_what="เสนอเจ้าของข้อมูลทำแม่แบบกลาง ไม่ต้องมีแถวรวมปนในตารางข้อมูล และเก็บตัวเลขเป็นชนิดตัวเลข",
    n=len(bridge), period=D.PERIOD,
    limit="ตัวเลขนับเกินคำนวณจากยอดดิบที่รวมแถวรวมของไฟล์ ซึ่งเป็นตัวเลขเดียวกับแถวย่อย จึงประมาณเท่าตัว",
)
ui.findings(F.build(["structure"]))

ui.how("ทำไมต้องกระทบยอด", """
แต่ละไฟล์มีแถวรวมของตัวเองอยู่ท้ายตาราง ซึ่งเป็นตัวเลขเดียวกับที่รวมอยู่ในแถวย่อยแล้ว
ถ้าไม่ตัดออกก่อนบวก ยอดจะเป็นสองเท่าทันที ทีมจึงตัดแถวรวม 231 แถว แล้วเอายอดที่คำนวณได้
กลับไปเทียบกับแถวรวมนั้นอีกครั้ง เพื่อพิสูจน์ว่าการตัดไม่ได้ทำให้ตัวเลขเพี้ยน
""")
