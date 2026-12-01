"""หน้าแรก: ภาพรวม ตัวเลขหลัก คำตอบโจทย์ 3 ข้อ กราฟรวม เทียบจังหวัดแบบย่อ และปัญหา-แนวทางแก้"""
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "หน้าแรก"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

n = D.headline_numbers()
ctx = F.context()
m, Y, P = ctx["M"], ctx["Y"], ctx["P"]
last, ref = ctx["last"], ctx["ref"]
YS = [str(y) for y in Y.index]

ui.hero(
    kicker=f"น้ำท่วมไทย 7 ปีที่ผ่านมาเป็นอย่างไร · {D.PERIOD}",
    lead=D.headline() or "สรุปสถานการณ์อุทกภัยของประเทศไทย",
    sub="ข้อมูล: กรมป้องกันและบรรเทาสาธารณภัย · ทุกตัวเลขคำนวณจากตารางมาตรฐานตอนเปิดหน้า",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้
_yr_hi = int(Y["people"].idxmax())
ui.brief(
    "น้ำท่วมไทย 7 ปีหนักแค่ไหน ใครโดนมากที่สุด และควรเริ่มแก้ที่ไหน",
    (f"ผู้ได้รับผลกระทบรวม {ui.num(n['people'] / 1e6, 2)} ล้านคน-ครั้ง หนักสุดปี {_yr_hi} "
     f"และแค่ {ctx['n80']} จาก {ctx['n_prov']} จังหวัด รับความเสียหาย {ctx['c80']:.0f}% ของทั้งประเทศ"),
    [("เด่น", f"{ctx['g_n']} จังหวัดท่วมทั้งบ่อยและหนัก",
      f"รวมกันเป็น {ctx['g_share']:.1f}% ของผู้ได้รับผลกระทบทั้งประเทศ", "จังหวัดซ้ำซาก"),
     ("ต้องระวัง", f"ปี 2567 มี {ctx['n_blank67']} จังหวัดไม่มีตัวเลข",
      f"จาก {ctx['n_rec67']} จังหวัดที่มีบันทึก เป็นค่าว่าง ไม่ใช่ 0 ยอดปีนั้นจึงต่ำกว่าความจริง", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", f"เริ่มที่ {len(ctx['always'])} จังหวัดที่ติดอันดับทุกชุดน้ำหนัก",
      "ใช้เป็นกลุ่มแรกของการจัดสรรงบป้องกันน้ำท่วม", "ข้อเสนอจัดสรรงบ")],
    tag="คำนวณ")

# ---------------------------------------------------------------- ตัวเลขหลัก ชุดที่ 1
ui.kpis([
    dict(label="ผู้ได้รับผลกระทบรวม", value=ui.num(n["people"] / 1e6, 2), unit="ล้านคน-ครั้ง", tag="คำนวณ",
         compare="คนเดิมที่ท่วมหลายปีถูกนับซ้ำ", color="water"),
    dict(label="ผู้เสียชีวิตรวม", value=ui.num(n["deaths"]), unit="คน", tag="คำนวณ", color="danger"),
    dict(label="เงินช่วยเหลือภาคเกษตร", value=ui.num(n.get("money_main", 0) / 1e6), unit="ล้านบาท/ปี",
         tag="ค่าประมาณ", compare="เฉลี่ยปี 2562-2566 อัตราเดิม", color="amber"),
    dict(label="กลุ่มซ้ำซากและรุนแรง", value=ui.num(n.get("g19_n", 0)), unit="จังหวัด", tag="เกณฑ์ที่ทีมตั้งเอง",
         compare=f"รวมเป็น {ui.num(n.get('g19_share', 0), 1)}% ของผู้ได้รับผลกระทบ", color="violet"),
    dict(label="เกิดครบ 7 ปี (นิยาม ก)", value=ui.num(n["def_a"]), unit="จังหวัด", tag="คำนวณ",
         compare=f"นิยาม ข ได้ {n['def_b']} จังหวัด", color="teal"),
])
st.caption(f"ซ้ำซากและรุนแรง = มีบันทึกตั้งแต่ 6 ปีขึ้นไป และ{ui.term('ค่ากลาง')}ผู้ได้รับผลกระทบอยู่ใน 25% บนของประเทศ "
           f"· เงินเป็น{ui.term('ค่าประมาณขั้นสูง')}ตามอัตราช่วยเหลือ ไม่ใช่ยอดจ่ายจริง")

# ---------------------------------------------------------------- ตัวเลขหลัก ชุดที่ 2 (ตัวชี้วัดต่อยอด)
both_d = m.dropna(subset=["people", "deaths"])
both_h = m.dropna(subset=["people", "households"])
d100k = both_d["deaths"].sum() / both_d["people"].sum() * 100_000
pph = both_h["people"].sum() / both_h["households"].sum()
hi, lo = int(Y["people"].idxmax()), int(Y["people"].idxmin())
ui.kpis([
    dict(label="ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ", value=ui.num(d100k, 1), unit="คนต่อแสน", tag="คำนวณ",
         compare=f"ปี {last}: {ui.num(Y.loc[last, 'death_per_100k'], 1)}", color="danger"),
    dict(label="คนต่อครัวเรือนที่ได้รับผลกระทบ", value=ui.num(pph, 2), unit="คนต่อครัวเรือน", tag="คำนวณ",
         compare="ใช้เฉพาะแถวที่มีทั้งสองตัวเลข", color="water"),
    dict(label=f"จังหวัดที่ท่วมหนักในปี {last}", value=ui.num(Y.loc[last, "n_over_big"]), unit="จังหวัด",
         tag="เกณฑ์ที่ทีมตั้งเอง", compare=f"หนัก = เกิน {ui.num(M.BIG_PEOPLE)} คน · ปี {ref}: "
                                           f"{ui.num(Y.loc[ref, 'n_over_big'])}", color="violet"),
    dict(label="ปีที่หนักที่สุด", value=f"พ.ศ. {hi}", unit=f"{ui.num(Y['people'].max())} คน-ครั้ง", tag="คำนวณ",
         compare=f"ปีที่เบาที่สุด: {lo} ({ui.num(Y['people'].min())})", color="amber"),
], per_row=4)

# ---------------------------------------------------------------- ค้นหาจังหวัด -> หน้าเจาะลึก
def _go_drill():
    v = st.session_state.get("home_search")
    if v:
        st.session_state["drill_prov"] = v       # หน้าเจาะลึกอ่านจังหวัดจาก key นี้
        st.session_state["_home_go_drill"] = True


_plist = list(P.index)
st.selectbox("ค้นหาจังหวัด", _plist, index=None, placeholder="พิมพ์ชื่อจังหวัด แล้วระบบจะพาไปหน้าเจาะลึก",
             format_func=lambda x: f"{x} (อันดับ {int(P.loc[x, 'rank'])})", key="home_search",
             on_change=_go_drill)
if st.session_state.pop("_home_go_drill", False):
    _sel = st.session_state.get("home_search")
    _pg = st.session_state.get("_pages", {}).get("เจาะลึกรายจังหวัด")
    if _pg is not None:
        st.session_state["drill_prov"] = _sel
        st.switch_page(_pg)
    elif _sel in P.index:
        _r = P.loc[_sel]
        _grp = ctx["S"].set_index("province")["group"].get(_sel, "-")
        st.info(f"{_sel}: อันดับ {int(_r['rank'])} จาก {len(P)} จังหวัด · ผู้ได้รับผลกระทบรวม "
                f"{ui.num(_r['people'])} คน-ครั้ง · มีบันทึก {int(_r['years'])} ปี · กลุ่ม {_grp}")

# ---------------------------------------------------------------- แผนที่ความเสี่ยงน้ำท่วม (เล่นย้อนหลัง 7 ปี)
st.markdown("## แผนที่ความเสี่ยงน้ำท่วมรายจังหวัด")
_heavy = m[m["people"] > M.BIG_PEOPLE]
_hv_last = _heavy[_heavy["year"] == last]["province"].nunique()
ui.question("ปีไหนจังหวัดไหนเสี่ยง และน้ำท่วมย้ายที่ไปอย่างไร",
            f"กดปุ่ม ▶ เพื่อดูย้อนหลังทีละปี · ปี {last} มี {_hv_last} จังหวัดที่ผู้ได้รับผลกระทบเกิน "
            f"{ui.num(M.BIG_PEOPLE)} คน · ⚠ คือจังหวัดที่หนักที่สุดของช่วงที่เลือก")
C.show(C.risk_map(m, height=760))
st.caption("จุดแต่ละจุดคือตัวเมืองจังหวัดโดยประมาณ (ทีมใส่เอง ไม่ใช่ข้อมูลของกรม ปภ.) · สีตามผู้ได้รับผลกระทบของปีนั้น "
           "เส้นแบ่ง 10,000 และ 100,000 คนเป็นเกณฑ์ที่ทีมตั้งเอง · เฟรม 'รวม 7 ปี' ระบายตามจำนวนปีที่ท่วมหนัก "
           "· สีเทาคือมีบันทึกแต่ไม่มีตัวเลข (ว่าง ไม่ใช่ 0) · ขอบประเทศต้องใช้อินเทอร์เน็ตตอนเปิด")
ui.link("แผนที่", "เปิดหน้าแผนที่แบบละเอียด (เลือกตัวชี้วัด ปี และสีตามกลุ่มหรือภาค)")

# ---------------------------------------------------------------- คำตอบโจทย์ 3 ข้อ
st.markdown("## คำตอบโจทย์ 3 ข้อ")
top = D.table("eda2_top10_people")
q1, q2, q3 = st.columns(3)
with q1:
    with st.container(border=True):
        st.markdown(f"**1 · ตารางมาตรฐาน**  \n{ui.num(n['rows'])} แถว = คู่จังหวัด-ปีที่มีบันทึก "
                    f"({n['provinces']} จังหวัดไม่ได้มีบันทึกครบทุกปี) 6 คอลัมน์ตามโจทย์")
        ui.link("ตารางข้อมูล", "ดูตารางและดาวน์โหลด")
with q2:
    with st.container(border=True):
        st.markdown(f"**2 · แนวโน้ม 7 ปี**  \nสูงสุดปี {hi} ({ui.num(Y['people'].max())} คน-ครั้ง) "
                    f"ต่ำสุดปี {lo} ({ui.num(Y['people'].min())} คน-ครั้ง)")
        ui.link("แนวโน้ม 7 ปี", "ดูแนวโน้มทั้ง 4 ตัวชี้วัด")
with q3:
    with st.container(border=True):
        first = top["จังหวัด"].iloc[0] if len(top) else "-"
        st.markdown(f"**3 · พื้นที่เสี่ยงซ้ำซาก**  \nอันดับ 1 คือ {first} · เกิดครบ 7 ปี "
                    f"{ui.term('นิยาม ก')} {n['def_a']} จังหวัด · {ui.term('นิยาม ข')} {n['def_b']} จังหวัด")
        ui.link("จังหวัดที่โดนหนักสุด", "ดู Top 10 และจังหวัดซ้ำซาก")

# ---------------------------------------------------------------- กราฟรวม: แนวโน้ม
st.markdown("## 1) แนวโน้มรายปี ทั้ง 4 ตัวชี้วัด")
ui.question("แต่ละปีหนักขึ้นหรือเบาลง",
            f"ปี {hi} หนักที่สุดใน 7 ปี และปี 2568 สูงกว่าปี 2562 "
            f"{Y.loc[2568, 'people'] / Y.loc[2562, 'people']:.1f} เท่า")
a1, a2 = st.columns(2)
with a1:
    st.markdown("**ผู้ได้รับผลกระทบ (ล้านคน-ครั้ง)**")
    C.show(C.line(YS, (Y["people"] / 1e6).tolist(), "ล้านคน-ครั้ง", dashed_points={"2567"}, height=290))
with a2:
    st.markdown("**ครัวเรือนที่ได้รับผลกระทบ (ล้านครัวเรือน-ครั้ง)**")
    C.show(C.line(YS, (Y["households"] / 1e6).tolist(), "ล้านครัวเรือน-ครั้ง", dashed_points={"2567"},
                  height=290, color=C.current()["teal"]))
a3, a4 = st.columns(2)
with a3:
    st.markdown("**ผู้เสียชีวิต (คน)**")
    C.show(C.line(YS, Y["deaths"].tolist(), "คน", dashed_points={"2567"}, height=290,
                  color=C.current()["danger"]))
with a4:
    st.markdown("**พื้นที่การเกษตรเสียหาย (ล้านไร่) — ปี 2566-2568 รวมหมวดอื่น ๆ**")
    C.show(C.bars(YS, (Y["agri_rai"] / 1e6).tolist(), "ล้านไร่", height=290, hatch_x=["2566", "2567", "2568"],
                  color=C.current()["amber"], text_fmt="{:,.2f}"))
ui.explain(
    what=f"ปี {hi} สูงสุด ปี {lo} ต่ำสุด เส้นขึ้นลงสลับกัน ผู้เสียชีวิตของปี {int(Y['deaths'].idxmax())} สูงสุดที่ "
         f"{ui.num(Y['deaths'].max())} คน แท่งลายขีดของเกษตรคือปีที่นิยามกว้างกว่า",
    so_what="ความเสียหายแต่ละปีต่างกันมาก ตั้งงบตามปีที่แล้วปีเดียวจึงเสี่ยง และเกษตรปี 2566 เป็นต้นไปเทียบกับก่อนหน้าตรง ๆ ไม่ได้",
    now_what="วางงบป้องกันแบบหลายปี โดยดูจังหวัดที่เกิดซ้ำเป็นหลัก",
    n=len(m), period=D.PERIOD,
    limit="จุดกลวงคือปี 2567 ซึ่งมี 17 จาก 72 จังหวัดที่ไม่มีตัวเลข ยอดรวมปีนั้นจึงต่ำกว่าความจริง",
)

# ---------------------------------------------------------------- กราฟรวม: ใครโดนหนัก
st.markdown("## 2) ใครโดนหนักที่สุด และกี่จังหวัดครอบคลุมส่วนใหญ่")
n80, c80 = ctx["n80"], ctx["c80"]
ui.question("10 จังหวัดใดโดนหนักสุด และกี่จังหวัดครอบคลุม 80%",
            f"อันดับ 1 คือ {P.index[0]} ({P['share'].iloc[0]:.1f}% ของทั้งประเทศ) และ {n80} จังหวัดแรกรวมกัน {c80:.1f}%")
b1, b2 = st.columns(2)
top10 = P.head(10)
with b1:
    st.markdown("**10 อันดับแรก (คน-ครั้ง สะสม 7 ปี)**")
    C.show(C.barh(top10.index.tolist(), top10["people"].tolist(), "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)",
                  highlight=ctx["always"]))
with b2:
    st.markdown("**ต้องดูแลกี่จังหวัดจึงครอบคลุม 80%**")
    k = 20
    C.show(C.pareto(P.index[:k].tolist(), P["share"].iloc[:k].tolist(), P["cum_share"].iloc[:k].tolist(),
                    height=420))
ui.explain(
    what=f"10 จังหวัดแรกรวมกัน {P['share'].head(10).sum():.1f}% ของทั้งประเทศ แท่งเขียวคือ {len(ctx['always'])} จังหวัด "
         f"ที่ติด 10 อันดับแรกทุกชุดน้ำหนักที่ทดสอบ",
    so_what=f"ความเสียหายกระจุกตัวสูง จังหวัดที่เหลืออีก {len(P) - n80} จังหวัดรวมกันไม่ถึง 20%",
    now_what=f"แบ่งงบสองชั้น: เร่งด่วนสำหรับ {n80} จังหวัดแรก เฝ้าระวังสำหรับที่เหลือ",
    n=len(P), period=D.PERIOD,
    limit="ยอดสะสมเป็นคน-ครั้ง ไม่ใช่คนไม่ซ้ำ และยังไม่ได้หารด้วยประชากร จังหวัดใหญ่จึงอาจติดอันดับสูงเพราะมีคนมาก",
)

# ---------------------------------------------------------------- กราฟรวม: ซ้ำซากหรือไม่
st.markdown("## 3) จังหวัดไหนท่วมซ้ำซาก")
GS = ctx["GS"].set_index("group")
order_g = ["ซ้ำซากและรุนแรง", "ซ้ำซากแต่ความรุนแรงต่ำ", "นาน ๆ ครั้งแต่รุนแรง", "ความเสี่ยงต่ำ"]
GS = GS.reindex([g for g in order_g if g in GS.index])
ui.question("จังหวัดกลุ่มไหนควรได้งบโครงสร้างถาวร",
            f"กลุ่มซ้ำซากและรุนแรงมี {ctx['g_n']} จังหวัด แต่รวมเป็น {ctx['g_share']:.1f}% ของผู้ได้รับผลกระทบ "
            f"และ {ctx['g_agri']:.1f}% ของพื้นที่เกษตรเสียหาย")
c1_, c2_ = st.columns([1, 1.25])
with c1_:
    st.markdown("**จำนวนจังหวัด ส่วนแบ่งผลกระทบ และส่วนแบ่งพื้นที่เกษตรของแต่ละกลุ่ม**")
    C.show(C.grouped_bars(GS.index.tolist(),
                          {"ส่วนแบ่งผู้ได้รับผลกระทบ (%)": GS["share_people"].tolist(),
                           "ส่วนแบ่งพื้นที่เกษตร (%)": GS["share_agri"].tolist(),
                           "ส่วนแบ่งจำนวนจังหวัด (%)": (GS["n_prov"] / GS["n_prov"].sum() * 100).tolist()},
                          "ร้อยละของทั้งประเทศ", xlab="กลุ่มจังหวัด", height=400))
with c2_:
    st.markdown("**15 จังหวัดบนสุด x 7 ปี (ยิ่งเข้มยิ่งโดนหนัก)**")
    piv = m.pivot(index="province", columns="year", values="people").reindex(columns=D.YEARS).reindex(P.index[:15])
    C.show(C.heat(piv.values, [str(c) for c in piv.columns], piv.index.tolist(), "ผู้ได้รับผลกระทบ (คน)",
                  height=400))
ui.explain(
    what=f"กลุ่มซ้ำซากและรุนแรงมี {int(GS.loc['ซ้ำซากและรุนแรง', 'n_prov'])} จังหวัดแต่รับ {ctx['g_share']:.1f}% ของผลกระทบ "
         f"ส่วนตารางสีแสดงว่าสีเข้มกระจุกอยู่ไม่กี่จังหวัดและไม่กี่ปี",
    so_what="จังหวัดกลุ่มนี้เจอปัญหาเดิมซ้ำ การเยียวยาปีต่อปีไม่ทำให้ปัญหาลดลง",
    now_what="กลุ่มซ้ำซากและรุนแรงใช้งบโครงสร้างถาวร กลุ่มนาน ๆ ครั้งแต่รุนแรงใช้งบฉุกเฉินและเตือนภัย",
    n=len(ctx["S"]), period=D.PERIOD,
    limit="เส้นแบ่งความถี่ (6 ปีจาก 7) และความรุนแรง (25% บน) เป็นเกณฑ์ที่ทีมตั้งเอง",
)

# ---------------------------------------------------------------- กราฟรวม: ภาค
st.markdown("## 4) ภาคไหนรับผลกระทบมาก")
REG = ctx.get("REG")
if REG is not None and len(REG):
    RK = REG[~REG["region"].str.startswith("ไม่มี")]
    ui.question("ผลกระทบกระจุกอยู่ที่ภาคไหน",
                f"ภาค{RK['region'].iloc[0]} มี {RK['share_prov'].iloc[0]:.1f}% ของจังหวัด แต่รับผลกระทบ {RK['share_people'].iloc[0]:.1f}%")
    r1_, r2_ = st.columns(2)
    with r1_:
        st.markdown("**ส่วนแบ่งผู้ได้รับผลกระทบ เทียบกับส่วนแบ่งจำนวนจังหวัด**")
        C.show(C.grouped_bars(RK["region"].tolist(),
                              {"ส่วนแบ่งผู้ได้รับผลกระทบ (%)": RK["share_people"].tolist(),
                               "ส่วนแบ่งจำนวนจังหวัด (%)": RK["share_prov"].tolist()},
                              "ร้อยละของทั้งประเทศ", xlab="ภาค (ตามไฟล์กรม ปภ.)", height=360))
    with r2_:
        st.markdown("**ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัดของแต่ละภาค (พันคน-ครั้ง สะสม 7 ปี)**")
        C.show(C.bars(RK["region"].tolist(), (RK["people_per_prov"] / 1e3).tolist(), "พันคน-ครั้งต่อจังหวัด",
                      height=360, xlab="ภาค (ตามไฟล์กรม ปภ.)", color=C.current()["violet"]))
    ui.explain(
        what=f"ภาค{RK['region'].iloc[0]} รับ {RK['share_people'].iloc[0]:.1f}% และภาค{RK['region'].iloc[1]} {RK['share_people'].iloc[1]:.1f}% "
             f"รวมกันเกินครึ่งของทั้งประเทศ",
        so_what="ภาพรวมระดับภาคช่วยวางคลังและกำลังสำรองระดับเขต ส่วนการเลือกจุดภายในภาคต้องดูรายจังหวัด",
        now_what="ตั้งคลังสำรองระดับเขตตามสัดส่วนผลกระทบ แล้วใช้หน้า เทียบจังหวัด เลือกจุดภายในภาค",
        n=int(RK["n_prov"].sum()), period=D.PERIOD,
        limit=f"ภาคมาจากไฟล์ปี 2567-2568 ของกรม ({', '.join(ctx.get('reg_team', []))} ไฟล์ไม่ระบุภาค ทีมใส่เองตามจังหวัดข้างเคียง) "
              "และการแบ่งภาคของกรมต่างจากการแบ่ง 6 ภาคของราชบัณฑิตยสภา",
    )
    ui.link("วิเคราะห์ตามกลุ่มและภาค", "ดูวิเคราะห์ตามกลุ่มและภาคแบบเต็ม")

# ---------------------------------------------------------------- กราฟรวม: เงินและความครบถ้วน
st.markdown("## 5) คิดเป็นเงิน และข้อมูลครบแค่ไหน")
mo, mn = ctx["mo"], ctx["mn"]
d1, d2 = st.columns(2)
with d1:
    st.markdown(f"**{ui.term('ค่าประมาณขั้นสูง')} ของเงินช่วยเหลือภาคเกษตร (ล้านบาท)**")
    hatch = [str(y) for y in D.YEARS if y not in M.COMPARABLE_AGRI]
    C.show(C.grouped_bars(YS, {"อัตราเดิม": [mo[y] / 1e6 for y in Y.index],
                               "อัตราใหม่ (เทียบ)": [mn[y] / 1e6 for y in Y.index]},
                          "ค่าประมาณขั้นสูง (ล้านบาท)", hatch_x=hatch, height=380))
with d2:
    st.markdown("**จำนวนจังหวัดที่มีแถวบันทึก เทียบกับที่มีตัวเลขผู้ได้รับผลกระทบ**")
    C.show(C.grouped_bars(YS, {"มีแถวบันทึก": Y["n_rec"].tolist(), "มีตัวเลขผู้ได้รับผลกระทบ": Y["n_people"].tolist()},
                          "จำนวนจังหวัด", height=380))
ui.explain(
    what=f"เงินเฉลี่ยปีละ {ui.num(ctx['money_main'] / 1e6)} ล้านบาท (อัตราเดิม 2562-2566) และ {ui.num(ctx['money_new'] / 1e6)} "
         f"ล้านบาทถ้าใช้อัตราใหม่ ส่วนปี 2567 มีจังหวัดมีตัวเลขเพียง {int(Y.loc[2567, 'n_people'])} จาก {int(Y.loc[2567, 'n_rec'])}",
    so_what="ภัยขนาดเดิมภายใต้อัตราใหม่ใช้เงินมากขึ้น และข้อมูลปี 2567 ไม่ครบจึงอ่านยอดปีนั้นต่ำกว่าความจริง",
    now_what="ใช้เงินเป็นกรอบบนเทียบกับงบป้องกัน และเสนอให้เจ้าของข้อมูลกรอก 0 แทนการเว้นว่าง",
    n=len(m), period=D.PERIOD,
    limit="ค่าประมาณขั้นสูงตามอัตรา ไม่ใช่ยอดจ่ายจริง (เพดาน 30 ไร่/ครัวเรือน จ่ายเฉพาะเสียหายสิ้นเชิง) "
          "แท่งลายขีด = ปี 2567-2568 ที่รวมหมวดอื่น ๆ เทียบกับปีอื่นไม่ได้ · อัตราอ้างตามข่าว ยังไม่ตรวจกับตัวบทราชการ",
)

# ---------------------------------------------------------------- เทียบจังหวัดแบบย่อ
st.markdown("## 6) เทียบจังหวัดอย่างย่อ")
st.caption("เลือก 2-4 จังหวัดเพื่อเทียบเส้น 7 ปี หน้าเทียบจังหวัดฉบับเต็มมีทั้ง 4 ตัวชี้วัดและตารางเทียบ")
cc1, cc2 = st.columns([3, 1])
sel = cc1.multiselect("เลือกจังหวัด (2-4 จังหวัด)", D.province_list(), default=P.index[:3].tolist(),
                      max_selections=4, key="home_cmp_provs")
mlabel = cc2.selectbox("ตัวชี้วัด", [D.METRIC_TH[k] for k in D.METRICS], key="home_cmp_metric")
mkey = D.METRICS[[D.METRIC_TH[k] for k in D.METRICS].index(mlabel)]
if len(sel) < 2:
    st.info("เลือกอย่างน้อย 2 จังหวัดเพื่อเทียบ")
else:
    pv = m.pivot(index="year", columns="province", values=mkey)   # ไม่รวมค่า: ปีที่ไม่มีตัวเลขเป็นช่องว่างในเส้น ไม่ใช่ 0
    series = {p: pv[p].reindex(D.YEARS).tolist() for p in sel}
    med = m.groupby("year")[mkey].median().reindex(D.YEARS).fillna(0).tolist()
    C.show(C.multi_line([str(y) for y in D.YEARS], series, mlabel, ref={"ค่ากลางของทุกจังหวัดในปีนั้น": med},
                        dashed_x=["2567"], height=380))
    tb = P.loc[sel, ["rank", "people", "share", "years", "years_over_big"]].reset_index()
    tb.columns = ["จังหวัด", "อันดับสะสม", "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)", "ส่วนแบ่งของประเทศ (%)",
                  "ปีที่มีบันทึก", "ปีที่ท่วมหนัก"]
    tb["นิยาม ก"] = ["ผ่าน" if p in ctx["A"] else "ไม่ผ่าน" for p in sel]
    tb["นิยาม ข"] = ["ผ่าน" if p in ctx["B"] else "ไม่ผ่าน" for p in sel]
    ui.table(tb, height=240, fmt={"ส่วนแบ่งของประเทศ (%)": "{:,.1f}"})
    ui.explain(
        what=f"เส้นประสีเทาคือ{ui.term('ค่ากลาง')}ของทุกจังหวัดในปีนั้น จังหวัดที่เลือกอยู่เหนือเส้นนี้ในปีที่เส้นของมันสูงกว่า",
        so_what="จังหวัดที่เส้นสูงกว่าค่ากลางเกือบทุกปี คือจังหวัดที่ต้องใช้มาตรการประจำ ไม่ใช่เฉพาะกิจ",
        now_what="เปิดหน้า เทียบจังหวัด เพื่อดูครบ 4 ตัวชี้วัดและเทียบกับภาคของตัวเอง",
        n=len(m[m["province"].isin(sel)]), period=D.PERIOD,
        limit="ปีที่จังหวัดไม่มีตัวเลขจะเป็นช่องว่างในเส้น (ไม่ใช่ 0) และจุดกลวงคือปี 2567 ยังไม่ได้หารด้วยประชากร",
    )
    ui.link("เทียบจังหวัด", "เปิดหน้าเทียบจังหวัดฉบับเต็ม")

# ---------------------------------------------------------------- การ์ดไฮไลต์
st.markdown("## สิ่งที่ควรรู้ก่อนตัดสินใจ")
ui.marks_legend()
h1, h2 = st.columns(2)
h3, h4 = st.columns(2)
save = D.table("eda4_savings_scenarios")

ui.highlight(h1, "เด่น", f"{ctx['g_n']} จังหวัดกลุ่มซ้ำซากและรุนแรง "
                         f"รวมเป็น {ctx['g_share']:.1f}% ของผู้ได้รับผลกระทบทั้งประเทศ")
yl, yr_ = Y.loc[last], Y.loc[ref]
ui.highlight(h2, "ระวัง", f"เทียบปี {ref} (ปีล่าสุดที่ข้อมูลครบ) ปี {last} จังหวัดที่มีตัวเลขเปลี่ยนจาก "
                          f"{int(yr_['n_people'])} เป็น {int(yl['n_people'])} แต่ผู้ได้รับผลกระทบต่อจังหวัดเพิ่มจาก "
                          f"{ui.num(yr_['per_prov_people'])} เป็น {ui.num(yl['per_prov_people'])} คน")
if len(save):
    row = save[(save["ถ้าลดพื้นที่เสียหายของกลุ่มได้"] == "20%")
               & save["กลุ่มเป้าหมายของมาตรการ"].str.contains("ซ้ำซาก")]
    if len(row):
        ui.highlight(h3, "ทำ", f"ถ้ามาตรการลดพื้นที่เสียหายของกลุ่มซ้ำซากได้ 20% "
                               f"อาจลดเงินช่วยเหลือได้ราว "
                               f"{ui.num(row['อาจลดเงินช่วยเหลือได้ประมาณ (ล้านบาท/ปี)'].iloc[0])} ล้านบาทต่อปี "
                               f"(ค่าประมาณ ระดับการลดเป็นสมมติฐานของทีม)")
ui.highlight(h4, "จำกัด", f"ปี 2567 มี {ctx['n_blank67']} จาก {ctx['n_rec67']} จังหวัดที่ไม่มีตัวเลขเลย "
                          f"(แถวรายหมู่บ้านว่าง {ctx['blank_row_pct']:.1f}%)")

# ---------------------------------------------------------------- ปัญหาที่พบและแนวทางแก้
ui.findings(F.build(["concentration", "severity", "missing"]), title="ปัญหาหลักที่พบ และแนวทางแก้")
ui.link("ปัญหาและแนวทาง", "ดูปัญหาและแนวทางครบทุกข้อ เรียงตามผลกระทบ x ความมั่นใจ")

# ---------------------------------------------------------------- Executive Summary
st.markdown("## บทสรุปสำหรับผู้บริหาร")
with st.expander("อ่านบทสรุป 8 บรรทัด", expanded=False):
    for line in D.exec_summary():
        st.markdown(f"- {line}")

ui.how("วิธีคิดและที่มาของตัวเลขบนหน้านี้", """
- ตัวเลขทุกตัวอ่านจาก `final/master_province_year.csv` ตอนเปิดหน้า ไม่มีการพิมพ์ค้าง
- ไฟล์ที่ดาวน์โหลดได้ในหน้า "ตารางข้อมูล" คือตารางเดียวกับที่หน้านี้ใช้ นับแถวแล้วต้องได้เท่ากัน
- ยอดสะสมเป็นหน่วย **คน-ครั้ง** ไม่ใช่จำนวนคนไม่ซ้ำ คนเดิมที่ถูกท่วมหลายปีถูกนับซ้ำตามจำนวนปี
- เงินเป็น **ค่าประมาณขั้นสูง** จากพื้นที่เสียหาย (ไร่) คูณอัตราเงินช่วยเหลือเกษตรกร
  ไม่ใช่ยอดที่รัฐจ่ายจริง และไม่รวมความเสียหายด้านอื่น เช่น บ้าน ถนน ปศุสัตว์
- การเทียบ "ท่วมกว้างหรือหนักขึ้น" ใช้ปีล่าสุดที่ข้อมูลครบเป็นฐาน เพราะปี 2567 จำนวนจังหวัดต่ำกว่าความจริง
""")

# ---------------------------------------------------------------- สำรวจต่อ: แผนผังเว็บทุกกลุ่ม (ตามชุดออกแบบ หน้าแผนผังเว็บ)
st.markdown("## สำรวจต่อ: ทุกหน้าในเว็บนี้")
st.caption("จัดเป็น 6 กลุ่มเหมือนเมนูด้านบน กดชื่อหน้าเพื่อไปดูรายละเอียด (ภาพรวม → รายละเอียด)")
_pages = st.session_state.get("_pages", {})
_groups = [(g, [p for p in ps if p in _pages and p != "หน้าแรก"]) for g, ps in ui.GROUPS]
_groups = [(g, ps) for g, ps in _groups if ps]
for i in range(0, len(_groups), 3):
    cols = st.columns(3)
    for col, (g, ps) in zip(cols, _groups[i:i + 3]):
        icon, hint = ui.GROUP_META[g]
        with col:
            with st.container(border=True):
                st.markdown(f"**{g}**  \n<span style='color:var(--muted);font-size:14.5px'>{hint}</span>",
                            unsafe_allow_html=True)
                for p in ps:
                    st.page_link(_pages[p], label=p, icon=":material/arrow_forward:")
