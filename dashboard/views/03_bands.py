"""หน้า: ระดับความเสียหาย (สถิติเบื้องต้น) — จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน"""
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current

PAGE = "ระดับความเสียหาย"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน")
st.markdown("แบ่งจังหวัด-ปีเป็น 3 ระดับด้วยคำพูดธรรมดา เลือกดูได้ทั้ง 4 ตัวชี้วัด "
            "เส้นแบ่งแต่ละระดับเป็น **เกณฑ์ที่ทีมตั้งเอง** ใช้แบ่งกลุ่มให้อ่านง่าย ไม่ใช่มาตรฐานทางการ")
years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)

if not ui.guard_empty(df):
    # ------------------------------------------------------------ คำถาม-คำตอบสั้นของหน้านี้ (ผู้ได้รับผลกระทบ หลังกรอง)
    _b = M.bands(df, "people")
    _tot_b = int(_b["n"].sum())
    _low, _top = _b.iloc[0], _b.iloc[2]
    _top_rows = df[df["people"] > M.BIG_PEOPLE]
    _top_share = _top_rows["people"].sum() / df["people"].sum() * 100 if df["people"].sum() else 0
    _blank = int(df["people"].isna().sum())
    ui.brief(
        "จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน",
        (f"ส่วนใหญ่อยู่ระดับต่ำสุด: {int(_low['n'])} จาก {_tot_b} จังหวัด-ปี ({_low['pct']:.0f}%) "
         f"ระดับสูงสุดมีเพียง {int(_top['n'])} จังหวัด-ปี ({_top['pct']:.0f}%)"),
        [("เด่น", f"ระดับสูงสุดรับ {_top_share:.0f}% ของผู้ได้รับผลกระทบ",
          f"จังหวัด-ปีที่เกิน {ui.num(M.BIG_PEOPLE)} คน มีไม่มาก แต่รวมกันเป็นส่วนใหญ่ของความเสียหาย", "จังหวัดที่โดนหนักสุด"),
         ("ต้องระวัง", f"{_blank} จังหวัด-ปีไม่มีตัวเลข",
          "เป็นค่าว่าง ไม่ใช่ 0 จึงนับแยกในช่อง ไม่มีตัวเลข ไม่ปนกับระดับต่ำ", "ข้อมูลที่ไม่มี"),
         ("ควรทำ", "จัดงบตามระดับความรุนแรง",
          "ไม่จัดเท่ากันทุกจังหวัด และกันงบสำรองไว้สำหรับปีที่ระดับสูงสุดมีมาก", "ข้อเสนอจัดสรรงบ")],
        tag="คำนวณ")

    label = st.radio("ดูตัวชี้วัดไหน", [D.METRIC_TH[m] for m in D.METRICS], horizontal=True, key="band_metric")
    key = D.METRICS[[D.METRIC_TH[m] for m in D.METRICS].index(label)]
    c = current()
    b = M.bands(df, key)
    total = int(b["n"].sum())
    big = b.iloc[2]
    colors = [c["teal"], c["water"], c["danger"], c["muted"]]

    ui.question(f"ในแต่ละปี จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน ({label})",
                f"ระดับสูงสุดมี {int(big['n'])} จังหวัด-ปี ({big['pct']:.1f}%) ส่วนระดับต่ำสุดมี "
                f"{int(b.iloc[0]['n'])} จังหวัด-ปี ({b.iloc[0]['pct']:.1f}%)")

    col1, col2 = st.columns([1, 1.2])
    with col1:
        st.markdown("**จำนวนจังหวัด-ปีในแต่ละระดับ**")
        fig = C.barh(b["band"].tolist(), b["n"].tolist(), "จำนวนจังหวัด-ปี", height=300)
        fig.data[0].marker.color = colors[:len(b)][::-1]
        C.show(fig)
    with col2:
        st.markdown("**แต่ละปีมีกี่จังหวัดอยู่ในแต่ละระดับ**")
        by = M.bands_by_year(df, key)
        piv = by.pivot(index="year", columns="band", values="n").fillna(0)
        order = [x for x in b["band"].tolist() if x in piv.columns]
        C.show(C.stacked_bars([str(y) for y in piv.index], {k: piv[k].tolist() for k in order},
                              "จำนวนจังหวัด", height=300, colors=colors))
    ui.explain(
        what=f"ส่วนใหญ่อยู่ระดับต่ำสุด ({b.iloc[0]['pct']:.1f}%) ส่วนระดับสูงสุดมีเพียง {big['pct']:.1f}% "
             f"แต่ละปีมีจังหวัดระดับสูงสุดตั้งแต่ {int(piv[order[2]].min()) if len(order) > 2 else 0} "
             f"ถึง {int(piv[order[2]].max()) if len(order) > 2 else 0} จังหวัด",
        so_what="ความเสียหายหนักเกิดกับจังหวัดส่วนน้อย ไม่ได้กระจายทั่วประเทศเท่ากัน และจำนวนจังหวัดที่หนักต่างกันมากในแต่ละปี",
        now_what="จัดงบตามกลุ่มความรุนแรง ไม่จัดเท่ากันทุกจังหวัด และเตรียมงบสำรองสำหรับปีที่จังหวัดระดับสูงสุดมีมาก",
        n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
        limit="เส้นแบ่งแต่ละระดับเป็นเกณฑ์ที่ทีมตั้งเอง · หน่วยนับคือจังหวัด-ปี เพราะจำนวนจังหวัดที่มีบันทึกไม่เท่ากันทุกปี "
              "· ปี 2567 มี 17 จังหวัดที่ไม่มีตัวเลข (นับในช่อง ไม่มีตัวเลข)",
    )

    st.markdown("### ตารางระดับ x ปี")
    t = by.pivot(index="band", columns="year", values="n").reindex(b["band"].tolist()).reset_index()
    t.columns = ["ระดับ"] + [str(x) for x in t.columns[1:]]
    ui.table(t, height=220)
    ui.download(t, f"ระดับความเสียหาย_{key}")

    st.markdown("## ตัวเลขสถิติเบื้องต้นของแต่ละตัวชี้วัด")
    st.markdown(f"อ่านเป็นภาษาง่าย: **{ui.term('ค่ากลาง')}** กับ **{ui.term('ค่าเฉลี่ย')}** "
                f"ถ้าสองค่านี้ห่างกันมาก แปลว่ามีจังหวัดที่หนักผิดปกติไม่กี่แห่งดึงค่าเฉลี่ยขึ้น")
    stats = D.table("eda1_descriptive_stats")
    sub = stats[(stats["กลุ่ม"] == "รวม 7 ปี")]
    ui.table(sub, height=260, fmt={"ค่าเฉลี่ย": "{:,.0f}", "ค่ากลาง": "{:,.0f}", "ส่วนเบี่ยงเบนมาตรฐาน": "{:,.0f}",
                                   "Q1": "{:,.0f}", "Q3": "{:,.0f}", "IQR": "{:,.0f}", "ต่ำสุด": "{:,.0f}",
                                   "สูงสุด": "{:,.0f}", "CV": "{:,.2f}"})
    ratio = sub.set_index("ตัวชี้วัด")
    r_people = ratio.loc[D.METRIC_TH["people"], "ค่าเฉลี่ย"] / max(ratio.loc[D.METRIC_TH["people"], "ค่ากลาง"], 1)
    st.caption(f"ผู้ได้รับผลกระทบ: ค่าเฉลี่ยสูงกว่า{ui.term('ค่ากลาง')} {r_people:.1f} เท่า (ยิ่งห่างยิ่งเบ้ไปทางจังหวัดที่เสียหายหนัก) "
               "· ตารางนี้ใช้ข้อมูลครบ 7 ปี ไม่ขึ้นกับตัวกรอง")

    with st.expander("ตารางสถิติรายปี (n mean median std Q1 Q3 IQR min max CV)", expanded=not ui.easy()):
        ui.table(stats, height=360, fmt={"ค่าเฉลี่ย": "{:,.0f}", "ค่ากลาง": "{:,.0f}",
                                         "ส่วนเบี่ยงเบนมาตรฐาน": "{:,.0f}", "Q1": "{:,.0f}", "Q3": "{:,.0f}",
                                         "IQR": "{:,.0f}", "ต่ำสุด": "{:,.0f}", "สูงสุด": "{:,.0f}", "CV": "{:,.2f}"})
        ui.download(stats, "สถิติพรรณนา")
        st.caption(f"n = {ui.term('จังหวัด-ปี')} · {ui.term('IQR')} · {ui.term('CV')}")

    ui.findings(F.build(["concentration"]))
