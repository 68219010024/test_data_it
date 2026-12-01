"""หน้า 11: ตารางข้อมูล พจนานุกรม ข้อจำกัด คำถามกรรมการ และคู่มือย่อ"""
import io

import numpy as np
import pandas as pd
import streamlit as st

from core import data as D
from core import ui

PAGE = "ตารางข้อมูล"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# ข้อมูลและคู่มือ")
ui.filters(PAGE)

m = D.master()
STD_TH = {"year": "ปี พ.ศ.", "province": "จังหวัด", "people": "ผู้ได้รับผลกระทบ (คน)",
          "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)", "deaths": "ผู้เสียชีวิต (คน)",
          "agri_rai": "พื้นที่การเกษตรเสียหายรวม (ไร่)"}

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้ (ตารางมาตรฐานทั้งชุด)
_cells = m[list(D.METRIC_TH)].size
_blank = int(m[list(D.METRIC_TH)].isna().sum().sum())
_blank_by = m[list(D.METRIC_TH)].isna().groupby(m["year"]).sum().sum(axis=1)
_worst = int(_blank_by.idxmax()) if _blank_by.max() > 0 else None
_per_y = m.groupby("year")["province"].nunique()
ui.brief(
    "ตารางที่ใช้วิเคราะห์หน้าตาเป็นอย่างไร และเอาไปใช้ต่อได้อย่างไร",
    (f"ตารางมาตรฐาน {len(m):,} แถว ({ui.term('จังหวัด-ปี')}) {len(STD_TH)} คอลัมน์ "
     f"{m['province'].nunique()} จังหวัด ช่องตัวเลข {_cells:,} ช่อง เป็น{ui.term('ค่าว่าง')} {_blank:,} ช่อง "
     f"({_blank / _cells * 100:.1f}%)"),
    [("เด่น", "หนึ่งจังหวัดหนึ่งปีมีแถวเดียว",
      f"ปีละ {int(_per_y.min())}-{int(_per_y.max())} จังหวัด ไม่มีคู่ปี-จังหวัดซ้ำ ดาวน์โหลดไปใช้ต่อได้ทันที", "ตรวจความถูกต้อง"),
     ("ต้องระวัง", (f"ค่าว่างกระจุกที่ปี {_worst}" if _worst else "ไม่มีค่าว่าง"),
      (f"ปี {_worst} มีช่องว่าง {int(_blank_by.max()):,} ช่อง ค่าว่างไม่ใช่ 0 อย่าเติม 0 เองตอนนำไปใช้"
       if _worst else "ทุกช่องมีตัวเลข"), "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "อ่านพจนานุกรมก่อนใช้ตัวเลข",
      "หน่วยเป็นคน-ครั้ง (คนเดิมท่วมหลายปีนับซ้ำ) และพื้นที่เกษตรปี 2566 เป็นต้นไปรวมหมวด อื่น ๆ", "ส่งออก")],
    tag="คำนวณ")

tabs = st.tabs(["ตารางมาตรฐาน", "พจนานุกรมข้อมูล", "ข้อมูลที่ไม่มีและข้อจำกัด",
                "คำถามกรรมการ", "คู่มือย่อ"])

# ---------------------------------------------------------------- ตารางมาตรฐาน
with tabs[0]:
    st.markdown(f"**{len(m)} แถว = คู่จังหวัด-ปีที่มีบันทึก** ({m['province'].nunique()} จังหวัด x 7 ปี "
                "แต่ไม่ใช่ทุกจังหวัดมีบันทึกครบทุกปี)")
    c1, c2 = st.columns([1, 2])
    yr = c1.selectbox("กรองปี (เฉพาะตารางนี้)", ["ทุกปี"] + D.YEARS, key="tbl_year")
    q = c2.text_input("ค้นหาชื่อจังหวัด", key="tbl_q")
    c3, c4, c5, c6 = st.columns([1.4, 1.4, 1.6, 1])
    met = c3.selectbox("ตัวชี้วัด", list(D.METRIC_TH), format_func=lambda k: D.METRIC_TH[k], key="tbl_met")
    has = c4.selectbox("แถวที่แสดง", ["ทุกแถว", "มีตัวเลข", "ว่าง (ไม่มีตัวเลข)", "มากกว่า 0"],
                       key="tbl_has", help="ว่าง = ไม่มีตัวเลขในไฟล์ ไม่ใช่ 0")
    sort_opts = {"ปี แล้วจังหวัด": None, **{f"{STD_TH[k]}": k for k in STD_TH if k not in ("year", "province")},
                 "จังหวัด (ก-ฮ)": "province"}
    sort_by = c5.selectbox("เรียงตาม", list(sort_opts), key="tbl_sort")
    desc = c6.toggle("มากไปน้อย", value=True, key="tbl_desc")
    view = m.copy()
    if yr != "ทุกปี":
        view = view[view["year"] == yr]
    if q.strip():
        view = view[view["province"].str.contains(q.strip(), na=False)]
    if has == "มีตัวเลข":
        view = view[view[met].notna()]
    elif has == "ว่าง (ไม่มีตัวเลข)":
        view = view[view[met].isna()]
    elif has == "มากกว่า 0":
        view = view[view[met] > 0]
    sk = sort_opts[sort_by]
    if sk is None:
        view = view.sort_values(["year", "province"])
    else:
        # ค่าว่างไว้ท้ายเสมอ ไม่ถูกมองเป็น 0
        view = view.sort_values(sk, ascending=(not desc) if sk != "province" else True, na_position="last")
    show = view[list(STD_TH)].rename(columns=STD_TH)
    ui.table(show, height=420)
    st.caption(f"แสดง {len(show):,} แถว จากทั้งหมด {len(m):,} แถว · "
               f"ในที่แสดง {D.METRIC_TH[met]} มีตัวเลข {int(view[met].notna().sum()):,} แถว "
               f"ว่าง {int(view[met].isna().sum()):,} แถว")
    if len(show):
        st.download_button("ดาวน์โหลดเฉพาะแถวที่แสดง (CSV)", show.to_csv(index=False).encode("utf-8-sig"),
                           file_name="master_filtered.csv", mime="text/csv", key="dl_tbl_filtered")

    st.markdown("### ภาพรวมแต่ละคอลัมน์ของตารางมาตรฐาน")
    prof = []
    for col in m.columns:
        s = m[col]
        isnum = pd.api.types.is_numeric_dtype(s)
        prof.append({
            "คอลัมน์": col, "ชื่อไทย": STD_TH.get(col, "-"),
            "ชนิดข้อมูล": "ตัวเลข" if isnum else "ข้อความ",
            "ค่าไม่ซ้ำ": int(s.nunique()),
            "ค่าว่าง (แถว)": int(s.isna().sum()),
            "ค่าว่าง (%)": round(float(s.isna().mean() * 100), 1),
            "ต่ำสุด": float(s.min()) if isnum and s.notna().any() else np.nan,
            "ค่ากลาง": float(s.median()) if isnum and s.notna().any() else np.nan,
            "สูงสุด": float(s.max()) if isnum and s.notna().any() else np.nan,
        })
    ui.table(pd.DataFrame(prof), height=440, fmt={"ค่าว่าง (%)": "{:.1f}"})
    st.caption(f"คำนวณจากตารางทั้งชุดตอนเปิดหน้า {ui.term('ค่าว่าง')} ไม่นับเป็น 0 · ต่ำสุด/{ui.term('ค่ากลาง')}/สูงสุดคิดเฉพาะแถวที่มีตัวเลข "
               "· คอลัมน์ blank_* คือจำนวนแถวต้นทางที่ว่างของจังหวัด-ปีนั้น")

    d1, d2 = st.columns(2)
    with d1:
        st.download_button("ดาวน์โหลดตารางมาตรฐาน (CSV)",
                           m[list(STD_TH)].rename(columns=STD_TH).to_csv(index=False).encode("utf-8-sig"),
                           file_name="master_province_year.csv", mime="text/csv",
                           width="stretch")
    with d2:
        buf = io.BytesIO()
        try:
            with __import__("pandas").ExcelWriter(buf, engine="xlsxwriter") as xw:
                m[list(STD_TH)].rename(columns=STD_TH).to_excel(xw, sheet_name="ตารางมาตรฐาน", index=False)
                D.table("data_dictionary", "final").to_excel(xw, sheet_name="พจนานุกรม", index=False)
                D.table("eda4_limitations").to_excel(xw, sheet_name="ข้อจำกัด", index=False)
            st.download_button("ดาวน์โหลดเป็น Excel (3 ชีต)", buf.getvalue(),
                               file_name="flood_dashboard.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               width="stretch")
        except Exception:
            st.caption("สร้างไฟล์ Excel ไม่ได้บนเครื่องนี้ ใช้ปุ่ม CSV แทนได้")
    st.caption("ไฟล์ที่ดาวน์โหลดคือตารางเดียวกับที่ทุกหน้าในเว็บใช้ นับแถวแล้วต้องตรงกับตัวเลขบนหน้าแรก")
    st.markdown('<div class="fd-note">ต้องการไฟล์ครบทุกตาราง (ยอดรายปี สะสมรายจังหวัด Top 10 กลุ่มเสี่ยง '
                'คุณภาพข้อมูล ข้อค้นพบ) หรือสรุปแบบพิมพ์เป็น PDF ไปที่หน้า ส่งออก</div>', unsafe_allow_html=True)
    ui.link("ส่งออก", "ไปหน้าส่งออก (Excel ทุกชีต, CSV, สรุปแบบพิมพ์)")

# ---------------------------------------------------------------- พจนานุกรม
with tabs[1]:
    dd = D.table("data_dictionary", "final")
    ui.table(dd)
    ui.download(dd, "พจนานุกรมข้อมูล")
    st.markdown("### คำที่ใช้บ่อยในเว็บนี้")
    st.markdown("""
| คำ | ความหมายอย่างง่าย |
|---|---|
| คน-ครั้ง | คนเดิมที่ถูกน้ำท่วมหลายปี ถูกนับซ้ำตามจำนวนปี ไม่ใช่จำนวนคนไม่ซ้ำ |
| จังหวัด-ปี | หนึ่งจังหวัดในหนึ่งปี นับเป็น 1 หน่วย |
| ค่ากลาง | ค่าของจังหวัดที่อยู่ตรงกลางเมื่อเรียงจากน้อยไปมาก |
| ค่าเฉลี่ย | ผลรวมหารจำนวนจังหวัด ถูกดึงขึ้นได้ง่ายด้วยจังหวัดที่เสียหายหนักไม่กี่แห่ง |
| ค่าว่าง | ไม่ได้กรอกตัวเลข ไม่เท่ากับ 0 |
| ค่า 0 | ค่าจริง เช่น ท่วมแต่ไม่มีผู้เสียชีวิต |
| กระทบยอด | ตรวจว่ายอดที่เรานับ ตรงกับยอดรวมที่กรมเขียนไว้ในไฟล์ |
| ค่าประมาณขั้นสูง | คิดตามอัตราเต็มโดยไม่มีเพดาน ตัวเลขจริงจะต่ำกว่านี้ |
""")
    st.markdown("### ป้ายข้อมูล 5 แบบที่ใช้ทั้งเว็บ")
    st.markdown("""
- **ค่าจริง** ตัวเลขที่อยู่ในไฟล์ของกรม ปภ. โดยตรง
- **คำนวณ** ทีมคำนวณจากข้อมูลในไฟล์
- **ค่าประมาณ** ประมาณจากอัตราภายนอกชุดข้อมูล ไม่ใช่ยอดจริง
- **ข้อเสนอของทีม** ความเห็นของทีม ไม่ใช่ข้อมูล
- **เกณฑ์ที่ทีมตั้งเอง** เส้นแบ่งที่ทีมกำหนด ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ
""")

# ---------------------------------------------------------------- ข้อจำกัด
with tabs[2]:
    lim = D.table("eda4_limitations")
    ui.table(lim)
    ui.download(lim, "ข้อจำกัด")
    st.markdown("""
### สองเรื่องที่ต้องย้ำทุกครั้งก่อนใช้ตัดสินใจ
1. **ยอดสะสมเป็นคน-ครั้ง** คนคนเดียวที่โดนหลายปีถูกนับหลายครั้ง ห้ามตีความว่าเป็นจำนวนประชากรที่เดือดร้อน
2. **ไม่มีจำนวนประชากรรายจังหวัด** จึงคิดเป็นร้อยละของประชากรไม่ได้ จังหวัดใหญ่อาจติดอันดับสูงเพราะมีคนมาก
""")

# ---------------------------------------------------------------- คำถามกรรมการ
with tabs[3]:
    qa = D.table("eda4_judge_qa")
    for _, r in qa.iterrows():
        with st.expander(r["คำถาม"]):
            st.write(r["คำตอบ"])
    ui.download(qa, "คำถามกรรมการ")

# ---------------------------------------------------------------- คู่มือย่อ
with tabs[4]:
    st.markdown("""
### เว็บนี้มีอะไรบ้าง (6 กลุ่ม 11 หน้า)
| กลุ่ม | หน้า | ตอบคำถามอะไร |
|---|---|---|
| ภาพรวม | หน้าแรก | 7 ปีที่ผ่านมาเป็นอย่างไร และคำตอบโจทย์ 3 ข้อ |
| แนวโน้ม | แนวโน้ม 7 ปี | แต่ละปีหนักขึ้นหรือเบาลง |
| แนวโน้ม | ระดับความเสียหาย | จังหวัดส่วนใหญ่โดนมากแค่ไหน |
| แนวโน้ม | ท่วมกว้างหรือหนัก | ปีที่พุ่งขึ้นเพราะอะไร |
| พื้นที่เสี่ยง | จังหวัดที่โดนหนักสุด | Top 10 และกี่จังหวัดครอบคลุม 80% |
| พื้นที่เสี่ยง | จังหวัดซ้ำซาก | จังหวัดไหนท่วมซ้ำทุกปี และเจาะรายจังหวัด |
| คุณภาพข้อมูล | คุณภาพข้อมูล | ข้อมูลนี้เชื่อได้แค่ไหน |
| คุณภาพข้อมูล | ตรวจความถูกต้อง | ตัวเลขตรงกับกรมไหม |
| เงินและงบ | คิดเป็นเงิน | ความเสียหายภาคเกษตรคิดเป็นเงินเท่าไร |
| เงินและงบ | ข้อเสนอจัดสรรงบ | ควรให้งบจังหวัดไหนก่อน |
| ข้อมูลและคู่มือ | ข้อมูลและคู่มือ | ตาราง พจนานุกรม ข้อจำกัด คำถามกรรมการ |

### วิธีใช้
1. เริ่มที่หน้าแรก อ่านประโยคสรุปและการ์ด 5 ตัวเลข
2. กดกล่อง "คำตอบโจทย์ 3 ข้อ" เพื่อไปหน้ารายละเอียด
3. หน้าที่มีตัวกรอง: แนวโน้ม 7 ปี · ระดับความเสียหาย · ท่วมกว้างหรือหนัก · จังหวัดที่โดนหนักสุด · คิดเป็นเงิน
   ค่าตัวกรองจะคงอยู่เมื่อสลับไปหน้าอื่นในกลุ่มเดียวกัน
4. หน้าอื่นใช้ข้อมูลครบ 7 ปีเสมอ และมีแถบบอกไว้บนหน้า
5. สลับโหมดสว่าง/มืดได้ที่ปุ่มมุมขวาบนของเมนู

### ที่มาของข้อมูล
GD027_Flood_Stat2562-2568 (7 ไฟล์) กรมป้องกันและบรรเทาสาธารณภัย
ทีมรวมเป็นตารางเดียวระดับจังหวัด 6 คอลัมน์ และกระทบยอดกับแถวรวมของไฟล์เองทุกปีที่มี
""")
    man = D.table("manifest", "final")
    with st.expander("บัญชีไฟล์ทั้งหมดที่โปรเจกต์สร้าง"):
        ui.table(man, height=300)
