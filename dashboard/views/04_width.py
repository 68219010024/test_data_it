"""หน้า: ท่วมกว้างขึ้น หรือท่วมหนักขึ้น + ต้นไม้ตัวชี้วัด"""
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current

PAGE = "ท่วมกว้างหรือหนัก"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# ท่วมกว้างขึ้น หรือท่วมหนักขึ้น")
st.markdown("ยอดรวมของปีหนึ่ง ๆ แตกเป็น 2 ปัจจัยที่ดูแยกกันได้ แล้วดูว่าเส้นไหนขึ้นเร็วกว่า ยอดรวมก็ขึ้นเพราะเส้นนั้น")
ui.formula([("ผู้ได้รับผลกระทบรวมทั้งปี", "ยอดรวมของประเทศ"),
            ("จำนวนจังหวัดที่มีตัวเลข", "ท่วมกว้างแค่ไหน"),
            ("ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด", "ท่วมหนักแค่ไหน")], ops=["=", "x"])

years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)

if not ui.guard_empty(df, need="people"):
    Y = M.yearly(df)
    c = current()
    idx = [str(i) for i in Y.index]
    dashed = {"2567"} if 2567 in Y.index else set()
    complete = (Y["n_people"] == Y["n_rec"])

    if len(Y) >= 2:
        last = int(Y.index[-1])
        ref = M.ref_complete_year(Y, last)
        if ref not in Y.index:
            ref = int(Y.index[-2])
        nl, nr = Y.loc[last, "n_people"], Y.loc[ref, "n_people"]
        pl, pr = Y.loc[last, "per_prov_people"], Y.loc[ref, "per_prov_people"]
        wpct, spct = (nl / nr - 1) * 100, (pl / pr - 1) * 100
        ans = (f"เทียบปี {ref} (ปีล่าสุดที่ข้อมูลครบ): ปี {last} จังหวัดที่มีตัวเลขเปลี่ยน {wpct:+.0f}% "
               f"แต่คนต่อจังหวัดเปลี่ยน {spct:+.0f}%")
    else:
        last = ref = int(Y.index[0])
        ans = "เลือกอย่างน้อย 2 ปีเพื่อเทียบ"
    # ------------------------------------------------------------ คำถาม-คำตอบสั้นของหน้านี้ (หลังกรอง)
    if len(Y) >= 2:
        _driver = "ท่วมหนักขึ้น (คนต่อจังหวัด)" if abs(spct) > abs(wpct) else "ท่วมกว้างขึ้น (จำนวนจังหวัด)"
        _ans = (f"ปี {last} เทียบปี {ref}: จังหวัดที่มีตัวเลข {wpct:+.0f}% แต่คนต่อจังหวัด {spct:+.0f}% "
                f"ตัวที่เปลี่ยนมากกว่าคือ{_driver}")
    else:
        _ans = "ช่วงที่เลือกมีปีเดียว เลือกอย่างน้อย 2 ปีเพื่อเทียบว่ากว้างขึ้นหรือหนักขึ้น"
    _inc = [int(i) for i in Y.index if Y.loc[i, "n_people"] < Y.loc[i, "n_rec"]]
    _bigy = int(Y["per_prov_people"].idxmax())
    ui.brief(
        "ปีที่ความเสียหายพุ่งขึ้น เป็นเพราะท่วมกว้างขึ้นหรือท่วมหนักขึ้น",
        _ans,
        [("เด่น", f"ปี {_bigy} หนักต่อจังหวัดมากที่สุด",
          f"เฉลี่ย {ui.num(Y.loc[_bigy, 'per_prov_people'])} คนต่อจังหวัดที่มีตัวเลข", "จังหวัดที่โดนหนักสุด"),
         ("ต้องระวัง", (f"ปี {', '.join(map(str, _inc))} ข้อมูลไม่ครบ" if _inc else "ทุกปีที่เลือกข้อมูลครบ"),
          ("จำนวนจังหวัดปีนั้นต่ำกว่าความจริง จึงไม่ใช้เป็นฐานเทียบความกว้าง" if _inc
           else "เทียบจำนวนจังหวัดระหว่างปีได้ตรง ๆ"), "ข้อมูลที่ไม่มี"),
         ("ควรทำ", "ลงทุนในจังหวัดที่โดนหนักซ้ำ",
          "ถ้าความหนักต่อจังหวัดเป็นตัวขับ การป้องกันเฉพาะจุดคุ้มกว่าการขยายพื้นที่เฝ้าระวัง", "จังหวัดซ้ำซาก")],
        tag="คำนวณ")
    ui.question("ปีที่ความเสียหายพุ่งขึ้น เป็นเพราะท่วมกว้างขึ้นหรือท่วมหนักขึ้น", ans)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**จำนวนจังหวัดที่มีตัวเลข (ท่วมกว้างแค่ไหน)**")
        C.show(C.line(idx, Y["n_people"].fillna(0).tolist(), "จำนวนจังหวัด",
                      dashed_points=dashed, height=300, color=c["water"]))
    with c2:
        st.markdown("**ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (ท่วมหนักแค่ไหน)**")
        C.show(C.line(idx, Y["per_prov_people"].fillna(0).tolist(), "คนต่อจังหวัด",
                      dashed_points=dashed, height=300, color=c["danger"]))

    if len(Y) >= 2:
        ui.explain(
            what=f"ปี {ref} ถึง {last} จังหวัดที่มีตัวเลขเปลี่ยนจาก {int(nr)} เป็น {int(nl)} จังหวัด แต่คนต่อจังหวัดเปลี่ยนจาก "
                 f"{ui.num(pr)} เป็น {ui.num(pl)} คน ({spct:+.0f}%)",
            so_what="ถ้าเส้นขวาชันกว่าเส้นซ้าย แปลว่าปีนั้นท่วมหนักขึ้นในจังหวัดกลุ่มเดิม ไม่ได้ท่วมกว้างขึ้น",
            now_what="ลงทุนป้องกันในจังหวัดที่โดนหนักซ้ำ มากกว่าการขยายพื้นที่เฝ้าระวังออกไปเรื่อย ๆ",
            n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
            limit="จุดกลวงคือปี 2567 ซึ่งมี 17 จังหวัดไม่มีตัวเลข จำนวนจังหวัดปีนั้นจึงต่ำกว่าความจริง "
                  "จึงไม่ใช้ปี 2567 เป็นฐานเทียบความกว้าง · ค่าเฉลี่ยต่อจังหวัดได้รับผลจากจังหวัดใหญ่ไม่กี่แห่ง",
        )

    # ------------------------------------------------------------ ต้นไม้ตัวชี้วัด 2 ปีเทียบกัน
    st.markdown("## ต้นไม้ตัวชี้วัด: เทียบสองปี")
    cA, cB = st.columns(2)
    yr_a = cA.selectbox("ปีฐาน", list(Y.index), index=list(Y.index).index(ref) if ref in Y.index else 0, key="tree_a")
    yr_b = cB.selectbox("ปีที่ต้องการเทียบ", list(Y.index), index=len(Y) - 1, key="tree_b")
    ta, tb = st.columns(2)
    for col, yr in [(ta, yr_a), (tb, yr_b)]:
        with col:
            st.markdown(f"**ปี {yr}**" + ("" if complete.loc[yr] else "  (ข้อมูลไม่ครบ)"))
            ui.tree([[("ผู้ได้รับผลกระทบรวม", ui.num(Y.loc[yr, "people"]), "คน-ครั้ง", "water")],
                     [("จังหวัดที่มีตัวเลข", ui.num(Y.loc[yr, "n_people"]), "จังหวัด (ท่วมกว้างแค่ไหน)", "teal"),
                      ("เฉลี่ยต่อจังหวัด", ui.num(Y.loc[yr, "per_prov_people"]), "คนต่อจังหวัด (ท่วมหนักแค่ไหน)", "danger")]])
    if yr_a != yr_b:
        dw = (Y.loc[yr_b, "n_people"] / Y.loc[yr_a, "n_people"] - 1) * 100
        dh = (Y.loc[yr_b, "per_prov_people"] / Y.loc[yr_a, "per_prov_people"] - 1) * 100
        dt = (Y.loc[yr_b, "people"] / Y.loc[yr_a, "people"] - 1) * 100
        st.markdown(f"**จากปี {yr_a} ไปปี {yr_b}:** ยอดรวม {dt:+.0f}% = จังหวัดที่มีตัวเลข {dw:+.0f}% "
                    f"และคนต่อจังหวัด {dh:+.0f}%")
        if not (complete.loc[yr_a] and complete.loc[yr_b]):
            st.caption("มีปีที่ข้อมูลไม่ครบในคู่ที่เลือก การเปลี่ยนของ จำนวนจังหวัด อาจเกิดจากข้อมูลที่ขาด ไม่ใช่การท่วมกว้างขึ้นจริง")

    st.markdown("### ตารางประกอบ (ใช้ข้อมูลของช่วงที่เลือก)")
    t = Y[["n_rec", "n_people", "people", "per_prov_people", "n_over_big", "top5_share"]].copy()
    t["ข้อมูลครบไหม"] = ["ครบ" if complete.loc[i] else "ไม่ครบ" for i in t.index]
    t = t.reset_index()
    t.columns = ["ปี พ.ศ.", "จังหวัดที่มีแถวบันทึก", "จังหวัดที่มีตัวเลข", "ผู้ได้รับผลกระทบ (คน-ครั้ง)",
                 "เฉลี่ยต่อจังหวัด (คน)", f"จังหวัดที่เกิน {ui.num(M.BIG_PEOPLE)} คน", "ส่วนแบ่ง Top 5 (%)", "ข้อมูลครบไหม"]
    ui.table(t, height=300, fmt={"ส่วนแบ่ง Top 5 (%)": "{:,.1f}"})
    ui.download(t, "ท่วมกว้างหรือหนัก")
    tree = D.table("eda4_metric_tree")
    with st.expander("ตารางต้นไม้ตัวชี้วัดฉบับครบ 7 ปี (ไม่ขึ้นกับตัวกรอง)"):
        ui.table(tree, height=280)

    ui.findings(F.build(["severity", "missing"]))

    ui.how("ทำไมต้องใช้ปีล่าสุดที่ข้อมูลครบเป็นฐานเทียบ", """
ปี 2567 มี 72 จังหวัดที่มีแถวบันทึก แต่ 17 จังหวัดไม่มีตัวเลขผู้ได้รับผลกระทบเลย
ถ้าเทียบปี 2568 กับ 2567 จังหวัดที่มีตัวเลขจะ "เพิ่มขึ้น" (55 เป็น 74) ทั้งที่ส่วนใหญ่เป็นเพราะข้อมูลที่ขาด ไม่ใช่การท่วมกว้างขึ้น
ทีมจึงเทียบกับปีล่าสุดที่ทุกจังหวัดที่มีบันทึกมีตัวเลขครบ (ปัจจุบันคือปี 2566) ส่วนค่าเฉลี่ยต่อจังหวัดของปี 2567 หารด้วย 55 จังหวัดที่มีตัวเลขจริง
""")
