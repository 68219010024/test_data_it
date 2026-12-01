"""หน้า 6: จังหวัดที่ท่วมซ้ำซาก + เจาะรายจังหวัด (ใช้ข้อมูลครบ 7 ปีเสมอ)"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "จังหวัดซ้ำซาก"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# จังหวัดที่ท่วมซ้ำซาก")
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้ (ข้อมูลครบ 7 ปี)
_ctx = F.context()
_P6 = _ctx["P"]
_heavy4 = int((_P6["years_over_big"] >= 4).sum())
_top_heavy = _P6.sort_values(["years_over_big", "people"], ascending=False).index[0]
ui.brief(
    "จังหวัดไหนท่วมซ้ำทุกปี และควรได้งบแบบไหน",
    (f"{len(_ctx['A'])} จังหวัดมีบันทึกครบ 7 ปี แต่ที่ท่วมทั้งบ่อยและหนักมี {_ctx['g_n']} จังหวัด "
     f"รวมกันเป็น {_ctx['g_share']:.1f}% ของผู้ได้รับผลกระทบทั้งประเทศ"),
    [("เด่น", f"{_top_heavy} ท่วมหนัก {int(_P6.loc[_top_heavy, 'years_over_big'])} ปี",
      f"และมี {_heavy4} จังหวัดที่ท่วมหนักตั้งแต่ 4 ปีขึ้นไป", "เจาะลึกรายจังหวัด"),
     ("ต้องระวัง", f"สองนิยามได้คำตอบต่างกัน ({len(_ctx['A'])} กับ {len(_ctx['B'])} จังหวัด)",
      "นิยามที่นับเฉพาะปีที่มีตัวเลขมากกว่า 0 หลุดง่ายจากค่าว่างปีเดียว", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "กลุ่มซ้ำซากและรุนแรงใช้งบโครงสร้างถาวร",
      "กลุ่มนาน ๆ ครั้งแต่รุนแรงใช้งบฉุกเฉินและระบบเตือนภัย", "ข้อเสนอจัดสรรงบ")],
    tag="ข้อเสนอของทีม")

m = D.master()
groups = D.table("eda4_province_groups")
grp_sum = D.table("eda4_group_summary")
robust = D.table("eda4_weight_robustness")
reasons = D.table("eda2_def_b_reasons")
n = D.headline_numbers()
always_top = n.get("always_top", [])

tab1, tab2, tab3 = st.tabs(["ตารางสีรายจังหวัด", "เมทริกซ์ 4 กลุ่ม", "เจาะรายจังหวัด"])

# ---------------------------------------------------------------- แท็บ 1
with tab1:
    ui.question("จังหวัดไหนมีบันทึกอุทกภัยทุกปี",
                f"มี {n['def_a']} จังหวัดที่มีแถวบันทึกครบ 7 ปี ({ui.term('นิยาม ก')}) "
                f"และ {n['def_b']} จังหวัดที่ผู้ได้รับผลกระทบมากกว่า 0 ครบ 7 ปี ({ui.term('นิยาม ข')})")

    piv = m.pivot(index="province", columns="year", values="people").reindex(columns=D.YEARS)   # ไม่รวมค่า ค่าว่างต้องยังว่าง
    zst, ztx = M.presence_matrix(m, D.YEARS)
    ztx = pd.DataFrame(ztx, index=zst.index, columns=zst.columns)
    order = (m.groupby("province")
             .agg(y=("year", "nunique"), p=("people", "sum"))
             .sort_values(["y", "p"], ascending=False).index)
    piv = piv.reindex(order)
    show_all = st.checkbox("ดูทั้งหมด 77 จังหวัด", value=False, key="heat_all")
    part = piv if show_all else piv.head(25)
    txt = ztx.reindex(part.index).values
    C.show(C.heat(part.values, [str(c) for c in part.columns], part.index.tolist(),
                  "ผู้ได้รับผลกระทบ (คน)", text=txt))
    st.caption("เรียงจากจังหวัดที่มีบันทึกมากไปน้อย · ช่องเข้ม = ผู้ได้รับผลกระทบมาก "
               "· ช่อง ว่าง = มีแถวบันทึกแต่ไม่มีตัวเลข · ช่อง ไม่มีบันทึก = ไฟล์ปีนั้นไม่มีแถวของจังหวัดนี้ (สองกรณีนี้ไม่ใช่ 0)")

    ui.explain(
        what=f"{n['def_a']} จังหวัดมีแถวบันทึกครบทั้ง 7 ปี และแถบสีเข้มกระจุกอยู่ไม่กี่จังหวัด",
        so_what="น้ำท่วมของจังหวัดกลุ่มนี้เป็นเรื่องประจำปี ไม่ใช่เหตุการณ์บังเอิญ",
        now_what="ใช้กลุ่มนี้เป็นเป้าหมายของงบโครงสร้างถาวร แทนงบเยียวยาปีต่อปี",
        n=len(m), period=D.PERIOD,
        limit="จังหวัดที่ไม่มีบันทึกบางปี แปลว่าไม่มีรายงานในไฟล์ ไม่ได้ยืนยันว่าไม่เกิดเหตุเลย",
    )

    st.markdown("### ทำไมนิยาม ข ได้จังหวัดน้อยกว่า")
    ui.table(reasons)
    st.caption(f"{ui.term('นิยาม ข')} ไวต่อค่า 0 และค่าว่างเพียงปีเดียว จังหวัดอันดับต้นของผลกระทบสะสมจึงหลุดได้ "
               f"ข้อมูลบอกไม่ได้ว่าค่า 0 คือไม่มีผู้ได้รับผลกระทบจริงหรือไม่ได้รายงาน ทีมจึงใช้{ui.term('นิยาม ก')} เป็นหลัก")

    st.markdown("### จังหวัดที่ท่วมหนักบ่อยที่สุด (จำนวนปีที่เกินเกณฑ์ท่วมหนัก)")
    PP = M.provinces(m)
    freq = PP.sort_values(["years_over_big", "people"], ascending=False).head(15)
    f1, f2 = st.columns([1, 1.2])
    with f1:
        C.show(C.barh(freq.index.tolist(), freq["years_over_big"].tolist(),
                      f"จำนวนปีที่ผู้ได้รับผลกระทบเกิน {ui.num(M.BIG_PEOPLE)} คน", height=420))
    with f2:
        ft = freq[["years", "years_over_big", "years_top10", "people"]].reset_index()
        ft.columns = ["จังหวัด", "ปีที่มีบันทึก", f"ปีที่เกิน {ui.num(M.BIG_PEOPLE)} คน", "ปีที่ติด Top 10 ของปีนั้น",
                      "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)"]
        ui.table(ft, height=420)
    ui.explain(
        what=f"{freq.index[0]} ท่วมหนักถึง {int(freq['years_over_big'].iloc[0])} ปีจาก {int(freq['years'].iloc[0])} ปีที่มีบันทึก "
             f"และ {int((PP['years_over_big'] >= 4).sum())} จังหวัดท่วมหนักตั้งแต่ 4 ปีขึ้นไป",
        so_what="การท่วมหนักซ้ำหลายปีเป็นสัญญาณปัญหาเชิงโครงสร้างที่ชัดกว่าการมีบันทึกทุกปีเฉย ๆ",
        now_what="จังหวัดที่ท่วมหนักซ้ำหลายปีควรเป็นกลุ่มแรกของงบโครงสร้างถาวร",
        n=len(m), period=D.PERIOD,
        limit=f"เกณฑ์ท่วมหนัก ({ui.num(M.BIG_PEOPLE)} คน) เป็นเกณฑ์ที่ทีมตั้งเอง และปี 2567 บางจังหวัดไม่มีตัวเลข จึงอาจนับปีหนักต่ำกว่าความจริง",
    )

# ---------------------------------------------------------------- แท็บ 2
with tab2:
    if len(groups):
        cut_freq, cut_sev = 6, groups["median_people"].quantile(0.75)
        g19 = grp_sum[grp_sum["กลุ่ม"] == "ซ้ำซากและรุนแรง"]
        ans = (f"กลุ่มซ้ำซากและรุนแรงมี {int(g19['จำนวนจังหวัด'].iloc[0])} จังหวัด "
               f"รวมเป็น {g19['สัดส่วนผลกระทบ (%)'].iloc[0]}% ของผู้ได้รับผลกระทบทั้งประเทศ") if len(g19) else ""
        ui.question("จังหวัดไหนควรได้งบโครงสร้างถาวร และจังหวัดไหนควรได้งบฉุกเฉิน", ans)

        C.show(C.matrix4(groups, "years", "median_people", "province", "กลุ่ม",
                         cut_freq - 0.5, cut_sev,
                         "จำนวนปีที่มีบันทึก (จาก 7 ปี)", "ค่ากลางผู้ได้รับผลกระทบต่อปี (คน)"))
        st.caption(f"เส้นแบ่ง: มีบันทึกตั้งแต่ {cut_freq} ปีขึ้นไป และค่ากลางตั้งแต่ {ui.num(cut_sev)} คนขึ้นไป "
                   "(25% บนของประเทศ) — เกณฑ์ที่ทีมตั้งเอง ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ")

        ui.table(grp_sum)
        ui.download(groups, "จัดกลุ่มจังหวัด")

        ui.explain(
            what=ans or "แบ่งจังหวัดได้ 4 กลุ่มตามความถี่และความรุนแรง",
            so_what="จังหวัดที่เจอปัญหาเดิมทุกปี การแก้ด้วยงบเยียวยาปีต่อปีไม่ทำให้ปัญหาลดลง",
            now_what="กลุ่มซ้ำซากและรุนแรงใช้งบโครงสร้างถาวร กลุ่มนาน ๆ ครั้งแต่รุนแรงใช้งบฉุกเฉินและเตือนภัย",
            n=len(groups), period=D.PERIOD,
            limit="เส้นแบ่งความถี่และความรุนแรงเป็นเกณฑ์ที่ทีมตั้งเอง ถ้าเปลี่ยนเส้นแบ่ง จำนวนจังหวัดในแต่ละกลุ่มจะเปลี่ยน",
        )

        st.markdown("### ลองเลื่อนเส้นแบ่ง แล้วดูว่าจำนวนจังหวัดในแต่ละกลุ่มเปลี่ยนเท่าไร")
        s1, s2 = st.columns(2)
        fcut = s1.slider("เกิดบ่อย = มีบันทึกตั้งแต่กี่ปี (จาก 7 ปี)", 3, 7, M.FREQ_CUT, key="sens_freq")
        qcut = s2.slider("รุนแรง = ค่ากลางอยู่ในกี่ % บนของประเทศ", 5, 50, int(round((1 - M.SEV_Q) * 100)), 5,
                         key="sens_q")
        S2, cut2 = M.groups(m, fcut, 1 - qcut / 100)
        G2 = M.group_summary(S2)
        order_g = ["ซ้ำซากและรุนแรง", "ซ้ำซากแต่ความรุนแรงต่ำ", "นาน ๆ ครั้งแต่รุนแรง", "ความเสี่ยงต่ำ"]
        G2 = G2.set_index("group").reindex(order_g).fillna(0).reset_index()
        base = M.group_summary(M.groups(m)[0]).set_index("group")["n_prov"]
        G2["ค่าตั้งต้นของทีม (6 ปี, 25% บน)"] = G2["group"].map(base).fillna(0)
        T2 = G2[["group", "n_prov", "ค่าตั้งต้นของทีม (6 ปี, 25% บน)", "share_people", "share_agri"]].copy()
        T2.columns = ["กลุ่ม", "จำนวนจังหวัด (เส้นแบ่งที่เลือก)", "ค่าตั้งต้นของทีม (6 ปี, 25% บน)",
                      "ส่วนแบ่งผู้ได้รับผลกระทบ (%)", "ส่วนแบ่งพื้นที่เกษตร (%)"]
        ui.table(T2, height=230, fmt={"ส่วนแบ่งผู้ได้รับผลกระทบ (%)": "{:,.1f}", "ส่วนแบ่งพื้นที่เกษตร (%)": "{:,.1f}"})
        st.caption(f"{ui.term('ค่ากลาง')}ที่ใช้เป็นเส้นแบ่งความรุนแรงตอนนี้ = {ui.num(cut2)} คน "
                   "· ถ้าผลสรุปเปลี่ยนมากเมื่อขยับเส้นแบ่งเล็กน้อย แปลว่าเส้นแบ่งนั้นไวต่อการตั้งค่า ต้องบอกกรรมการตรง ๆ "
                   "· เส้นแบ่งทั้งสองเป็นเกณฑ์ที่ทีมตั้งเอง")

        ui.findings(F.build(["ab", "robust"]))

# ---------------------------------------------------------------- แท็บ 3
with tab3:
    prov = st.selectbox("เลือกจังหวัด", D.province_list(), key="drill_prov")
    sub = m[m["province"] == prov].sort_values("year")
    cum = D.table("eda2_province_cumulative")
    row = cum[cum["province"] == prov]

    c1, c2, c3, c4 = st.columns(4)
    if len(row):
        rank = int(cum.reset_index(drop=True).index[cum["province"] == prov][0]) + 1
        ui.stat(c1, "อันดับผลกระทบสะสม", f"ที่ {rank}", f"จาก {len(cum)} จังหวัด", "คำนวณ")
        ui.stat(c2, "ผู้ได้รับผลกระทบสะสม", ui.num(row["people"].iloc[0]), "คน-ครั้ง", "คำนวณ")
        ui.stat(c3, "จำนวนปีที่มีบันทึก", f"{int(row['years_with_record'].iloc[0])} / 7", "ปี", "คำนวณ")
    grp = groups[groups["province"] == prov]
    gname = grp["กลุ่ม"].iloc[0] if len(grp) else "-"
    ui.stat(c4, "กลุ่มในเมทริกซ์", gname, "", "เกณฑ์ที่ทีมตั้งเอง")

    passes_a = int(sub["year"].nunique()) == 7
    passes_b = bool((sub["people"].fillna(0) > 0).sum() == 7)
    in_robust = prov in always_top
    st.markdown(
        f"- นิยาม ก (มีแถวบันทึกครบ 7 ปี): **{'ผ่าน' if passes_a else 'ไม่ผ่าน'}**\n"
        f"- นิยาม ข (ผู้ได้รับผลกระทบมากกว่า 0 ครบ 7 ปี): **{'ผ่าน' if passes_b else 'ไม่ผ่าน'}**\n"
        f"- ติด 10 อันดับแรกทุกชุดน้ำหนักที่ทดสอบ: **{'ใช่' if in_robust else 'ไม่ใช่'}**"
    )

    cols = st.columns(2)
    for i, metric in enumerate(D.METRICS):
        with cols[i % 2]:
            st.markdown(f"**{D.METRIC_TH[metric]}**")
            y = sub.set_index("year")[metric].reindex(D.YEARS)
            C.show(C.line([str(v) for v in D.YEARS], y.fillna(0).tolist(),
                          D.METRIC_TH[metric], height=250,
                          dashed_points={str(v) for v in D.YEARS if y.isna().get(v, False)}))
    st.caption("จุดกลวง = ปีที่จังหวัดนี้ไม่มีตัวเลขของตัวชี้วัดนั้น")
    ui.download(sub, f"ข้อมูล_{prov}")
