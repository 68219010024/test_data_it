"""หน้า: แนวโน้ม 7 ปี ของ 4 ตัวชี้วัด + ตัวชี้วัดต่อยอด + กรอบอ้างอิงปีหน้า"""
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current

PAGE = "แนวโน้ม 7 ปี"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# แนวโน้ม 7 ปี")
st.markdown("ความเสียหายของประเทศแต่ละปีหนักขึ้นหรือเบาลง ดูได้ทั้งยอดรวม และค่าเฉลี่ยต่อจังหวัดที่มีตัวเลข")
years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)
if not ui.guard_empty(df, need="people"):
    Y = M.yearly(df)
    c = current()
    # ------------------------------------------------------------ คำถาม-คำตอบสั้นของหน้านี้ (คำนวณจากข้อมูลหลังกรอง)
    _p = Y["people"]
    _hi = int(_p.idxmax())
    _ch = _p.pct_change().dropna()
    _up, _down = int((_ch > 0).sum()), int((_ch < 0).sum())
    _ratio = (_p.iloc[-1] / _p.iloc[0]) if len(_p) > 1 and _p.iloc[0] else None
    _ans = (f"หนักที่สุดปี {_hi} ({ui.num(_p.max())} คน-ครั้ง) "
            + (f"ปี {int(_p.index[-1])} เป็น {_ratio:.1f} เท่าของปี {int(_p.index[0])} " if _ratio else "")
            + (f"แต่ไม่ใช่เส้นตรง: ขึ้น {_up} ครั้ง ลง {_down} ครั้ง" if len(_ch) else "ช่วงที่เลือกมีปีเดียว"))
    _caution = ("ปี 2567 ตัวเลขไม่ครบ",
                f"มี {int(Y.loc[2567, 'n_rec'] - Y.loc[2567, 'n_people'])} จังหวัดที่มีบันทึกแต่ไม่มีตัวเลข ยอดปีนั้นจึงต่ำกว่าความจริง")        if 2567 in Y.index and Y.loc[2567, "n_rec"] > Y.loc[2567, "n_people"] else         ("พื้นที่เกษตรเปลี่ยนนิยาม", "ปี 2566 เป็นต้นไปรวมหมวด อื่น ๆ จึงเทียบกับปีก่อนหน้าตรง ๆ ไม่ได้")
    ui.brief(
        "7 ปีที่ผ่านมา น้ำท่วมหนักขึ้นหรือเบาลง",
        _ans,
        [("เด่น", f"ปี {_hi} หนักที่สุด",
          f"คิดเป็น {_p.max() / _p.sum() * 100:.0f}% ของผู้ได้รับผลกระทบทั้งช่วงที่เลือก", "ระดับความเสียหาย"),
         ("ต้องระวัง", _caution[0], _caution[1], "ข้อมูลที่ไม่มี"),
         ("ควรทำ", "ตั้งงบป้องกันแบบหลายปี",
          "ความเสียหายขึ้นลงตามฝนของแต่ละปี ไม่ควรผูกงบกับปีที่แล้วปีเดียว", "ข้อเสนอจัดสรรงบ")],
        tag="คำนวณ")
    mode = st.radio("ดูแบบไหน", ["ยอดรวมทั้งประเทศ", "เฉลี่ยต่อจังหวัดที่มีตัวเลข"],
                    horizontal=True, key="trend_mode")

    def pick(metric):
        return Y[metric] if mode == "ยอดรวมทั้งประเทศ" else Y[f"per_prov_{metric}"]

    people = Y["people"]
    hi, lo = int(people.idxmax()), int(people.idxmin())
    ratio = people.iloc[-1] / people.iloc[0] if people.iloc[0] else float("nan")
    ui.question("7 ปีที่ผ่านมา ความเสียหายของประเทศเปลี่ยนไปอย่างไร",
                f"ผู้ได้รับผลกระทบสูงสุดปี {hi} ({ui.num(people.max())} คน-ครั้ง) "
                f"ต่ำสุดปี {lo} ({ui.num(people.min())} คน-ครั้ง)")

    YS = [str(i) for i in Y.index]
    dashed = {"2567"} if 2567 in Y.index else set()
    st.markdown("## ตัวชี้วัดหลัก 4 ตัว")
    cells = [st.columns(2), st.columns(2)]
    grid = [cells[0][0], cells[0][1], cells[1][0], cells[1][1]]
    for cell, metric, ck in zip(grid, D.METRICS, ["water", "teal", "danger", "amber"]):
        with cell:
            st.markdown(f"**{D.METRIC_TH[metric]}**")
            C.show(C.line(YS, pick(metric).fillna(0).tolist(), D.METRIC_TH[metric], dashed_points=dashed,
                          height=280, color=c[ck]))
    ui.explain(
        what=(f"ปีที่หนักที่สุดคือปี {hi} และปี {max(Y.index)} สูงกว่าปี {min(Y.index)} {ratio:.1f} เท่า"
              if ratio == ratio else "ช่วงปีที่เลือกมีปีเดียว"),
        so_what="แนวโน้มไม่ได้ขึ้นเป็นเส้นตรง แต่ละปีขึ้นกับพายุและฝนของปีนั้น",
        now_what="ตั้งงบป้องกันแบบหลายปี ไม่ผูกกับความเสียหายของปีที่แล้วปีเดียว",
        n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
        limit="จุดกลวงคือปี 2567 ที่มีจังหวัดไม่มีตัวเลขจำนวนมาก และพื้นที่เกษตรปี 2566 เป็นต้นไปรวมหมวดอื่น ๆ จึงเทียบกับปีก่อนหน้าตรง ๆ ไม่ได้",
    )

    # ------------------------------------------------------------ ตัวชี้วัดต่อยอด
    st.markdown("## ตัวชี้วัดต่อยอด: เปลี่ยนจากปีก่อนกี่ % และหนักแค่ไหนเมื่อเทียบกัน")
    ui.question("นอกจากยอดรวม ภาพรวมเปลี่ยนไปอย่างไรเมื่อดูเป็นสัดส่วน",
                f"ปี {max(Y.index)} ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ = {ui.num(Y['death_per_100k'].iloc[-1], 1)} "
                f"และ 5 จังหวัดแรกรวมเป็น {ui.num(Y['top5_share'].iloc[-1], 0)}% ของปีนั้น")
    e1, e2 = st.columns(2)
    with e1:
        st.markdown("**เปลี่ยนจากปีก่อน (% ของผู้ได้รับผลกระทบ)**")
        yo = Y["yoy_people"].dropna()
        if len(yo):
            C.show(C.bars([str(i) for i in yo.index], yo.tolist(), "เปลี่ยนจากปีก่อน (%)", height=300,
                          text_fmt="{:+,.0f}%", hatch_x=["2567"]))
        else:
            st.info("ต้องเลือกอย่างน้อย 2 ปีเพื่อดูการเปลี่ยนแปลงจากปีก่อน")
    with e2:
        st.markdown("**เทียบกับค่าเฉลี่ยของช่วงที่เลือก (ล้านคน-ครั้ง)**")
        avg = float(Y["people"].mean() / 1e6)
        C.show(C.multi_line(YS, {"ผู้ได้รับผลกระทบ": (Y["people"] / 1e6).tolist()},
                            "ล้านคน-ครั้ง", ref={"ค่าเฉลี่ยของช่วงที่เลือก": [avg] * len(YS)},
                            dashed_x=list(dashed), height=300))
    e3, e4 = st.columns(2)
    with e3:
        st.markdown("**ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ**")
        C.show(C.line(YS, Y["death_per_100k"].fillna(0).tolist(), "คนต่อ 100,000", dashed_points=dashed,
                      height=290, color=c["danger"]))
    with e4:
        st.markdown("**คนต่อครัวเรือนที่ได้รับผลกระทบ**")
        C.show(C.line(YS, Y["ppl_per_hh"].fillna(0).tolist(), "คนต่อครัวเรือน", dashed_points=dashed,
                      height=290, color=c["teal"]))
    e5, e6 = st.columns(2)
    with e5:
        st.markdown("**5 จังหวัดแรกรวมเป็นกี่ % ของผู้ได้รับผลกระทบแต่ละปี**")
        C.show(C.bars(YS, Y["top5_share"].fillna(0).tolist(), "ส่วนแบ่ง 5 จังหวัดแรก (%)", height=290,
                      text_fmt="{:,.0f}%", color=c["violet"], hatch_x=list(dashed)))
    with e6:
        st.markdown(f"**จังหวัดที่ท่วมหนัก (เกิน {ui.num(M.BIG_PEOPLE)} คน) ในแต่ละปี**")
        C.show(C.bars(YS, Y["n_over_big"].tolist(), "จำนวนจังหวัด", height=290, color=c["amber"],
                      hatch_x=list(dashed)))
    ui.explain(
        what=f"ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบแกว่งตั้งแต่ {ui.num(Y['death_per_100k'].min(), 1)} "
             f"ถึง {ui.num(Y['death_per_100k'].max(), 1)} และส่วนแบ่ง 5 จังหวัดแรกตั้งแต่ {ui.num(Y['top5_share'].min(), 0)}% "
             f"ถึง {ui.num(Y['top5_share'].max(), 0)}%",
        so_what="ปีที่ยอดรวมสูงไม่ได้แปลว่าอันตรายถึงชีวิตมากกว่าเสมอ และบางปีความเสียหายกระจุกในไม่กี่จังหวัด บางปีกระจายกว้าง",
        now_what="ตั้งตัวชี้วัดคู่กัน: ยอดรวมวางแผนเยียวยา อัตราเสียชีวิตวางแผนเตือนภัย ส่วนแบ่ง Top 5 ดูว่าควรลงทุนเฉพาะจุดหรือกระจาย",
        n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
        limit="อัตราเสียชีวิตและคนต่อครัวเรือนใช้เฉพาะแถวที่มีทั้งสองตัวเลข · เกณฑ์ 100,000 คนเป็นเกณฑ์ที่ทีมตั้งเอง "
              "· ปี 2567 ยอดและส่วนแบ่ง Top 5 ถูกกระทบจากจังหวัดที่ไม่มีตัวเลข",
    )

    # ------------------------------------------------------------ กรอบอ้างอิงปีหน้า
    st.markdown("## กรอบอ้างอิงสำหรับปีหน้า (ไม่ใช่การพยากรณ์)")
    st.markdown("ข้อมูลมีเพียง 7 จุด (ปีละ 1 จุด) น้อยเกินไปที่จะสร้างแบบจำลองพยากรณ์ที่อธิบายได้ "
                "ทีมจึงแสดงเพียง **กรอบที่ผ่านมา** เพื่อใช้เป็นฐานเทียบเวลาตั้งงบ")
    full_Y = M.yearly(D.master())
    ps = full_Y["people"]
    ui.kpis([
        dict(label="ปีที่เบาที่สุดที่ผ่านมา", value=ui.num(ps.min() / 1e6, 2), unit="ล้านคน-ครั้ง", tag="คำนวณ",
             compare=f"ปี {int(ps.idxmin())}", color="teal"),
        dict(label="ค่ากลางของ 7 ปี", value=ui.num(ps.median() / 1e6, 2), unit="ล้านคน-ครั้ง", tag="คำนวณ",
             compare="ปีที่อยู่ตรงกลางเมื่อเรียงจากน้อยไปมาก", color="water"),
        dict(label="ค่าเฉลี่ยของ 7 ปี", value=ui.num(ps.mean() / 1e6, 2), unit="ล้านคน-ครั้ง", tag="คำนวณ",
             compare="ถูกดึงขึ้นด้วยปีที่หนักมาก", color="amber"),
        dict(label="ปีที่หนักที่สุดที่ผ่านมา", value=ui.num(ps.max() / 1e6, 2), unit="ล้านคน-ครั้ง", tag="คำนวณ",
             compare=f"ปี {int(ps.idxmax())}", color="danger"),
    ])
    st.caption(f"ใช้ข้อมูลครบทุกปี ไม่ขึ้นกับตัวกรอง · ปีที่ข้อมูลไม่ครบ (2567) ทำให้ค่าต่ำสุดและ{ui.term('ค่ากลาง')}ต่ำกว่าความเป็นจริงเล็กน้อย")

    ui.findings(F.build(["severity", "missing", "agri"]))

    st.markdown("### ตารางยอดรวมรายปี")
    tbl = D.table("eda2_yearly_totals")
    ui.table(tbl)
    ui.download(tbl, "ยอดรวมรายปี")
    st.caption("ตารางนี้เป็นข้อมูลครบ 7 ปี ไม่ขึ้นกับตัวกรอง (ใช้เทียบกับกราฟด้านบน)")

    ui.how("วิธีคิดและข้อจำกัด", """
- **ยอดรวม** = ผลบวกของทุกจังหวัดในปีนั้น
- **เฉลี่ยต่อจังหวัดที่มีตัวเลข** = ยอดรวม หารด้วยจำนวนจังหวัดที่มีตัวเลขของตัวชี้วัดนั้นจริง
  (ปี 2567 หารด้วย 55 ไม่ใช่ 72 เพราะอีก 17 จังหวัดไม่มีตัวเลขเลย)
- **ผู้เสียชีวิตต่อ 100,000** = ผู้เสียชีวิตรวม หารผู้ได้รับผลกระทบรวม คูณ 100,000 เฉพาะแถวที่มีทั้งสองตัวเลข
- **ส่วนแบ่ง 5 จังหวัดแรก** = ผู้ได้รับผลกระทบของ 5 จังหวัดสูงสุดในปีนั้น หารยอดรวมของปีนั้น
- พื้นที่การเกษตรปี 2566-2568 รวมหมวด "อื่น ๆ" ด้วย จึงสูงกว่าปี 2562-2565 โดยนิยาม ไม่ใช่เพราะเสียหายมากขึ้นอย่างเดียว
""")
