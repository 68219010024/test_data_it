"""หน้า: จังหวัดที่โดนหนักที่สุด (จัดอันดับ) และต้องดูแลกี่จังหวัดถึงครอบคลุม 80%"""
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current

PAGE = "จังหวัดที่โดนหนักสุด"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# จังหวัดที่โดนหนักที่สุด")
st.markdown("จัดอันดับจังหวัดด้วย 4 ตัวชี้วัด ดูว่ากี่จังหวัดครอบคลุมส่วนใหญ่ และอันดับเปลี่ยนไหมเมื่อเปลี่ยนตัวชี้วัด")
years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)

if not ui.guard_empty(df):
    # ------------------------------------------------------------ คำถาม-คำตอบสั้นของหน้านี้ (ผู้ได้รับผลกระทบ หลังกรอง)
    _cum = df.groupby("province")["people"].sum(min_count=1).sort_values(ascending=False).dropna()
    if _cum.sum() > 0:
        _sh = _cum / _cum.sum() * 100
        _n80 = M.n_for_share(_sh.cumsum())
        _P = M.provinces(df)
        _nyr = df["year"].nunique()
        _steady = int((_P["years_top10"] == _nyr).sum())
        ui.brief(
            "10 จังหวัดใดโดนหนักที่สุด และต้องดูแลกี่จังหวัดถึงครอบคลุม 80%",
            (f"อันดับ 1 คือ {_cum.index[0]} ({_sh.iloc[0]:.1f}% ของทั้งหมด) "
             f"และแค่ {_n80} จาก {len(_cum)} จังหวัด รวมกันได้ {_sh.cumsum().iloc[_n80 - 1]:.0f}% ของผู้ได้รับผลกระทบ"),
            [("เด่น", f"{_steady} จังหวัดติด Top 10 ครบทุกปีที่เลือก",
              "เป็นกลุ่มที่โดนหนักสม่ำเสมอ ไม่ใช่โดนปีเดียว", "จังหวัดซ้ำซาก"),
             ("ต้องระวัง", "ยอดเป็นคน-ครั้ง ไม่ได้หารประชากร",
              "จังหวัดใหญ่อาจติดอันดับเพราะมีคนมาก และปี 2567 บางจังหวัดไม่มีตัวเลข", "ข้อมูลที่ไม่มี"),
             ("ควรทำ", f"แบ่งงบสองชั้น: เร่งด่วน {_n80} จังหวัดแรก",
              "ที่เหลือเป็นชั้นเฝ้าระวัง", "ข้อเสนอจัดสรรงบ")],
            tag="คำนวณ")

    metric = st.radio("จัดอันดับด้วย", [D.METRIC_TH[m] for m in D.METRICS],
                      horizontal=True, key="rank_metric")
    key = D.METRICS[[D.METRIC_TH[m] for m in D.METRICS].index(metric)]
    c = current()

    cum = df.groupby("province")[key].sum(min_count=1).sort_values(ascending=False).dropna()
    if cum.sum() == 0:
        st.warning("ตัวชี้วัดนี้เป็น 0 ทั้งหมดในช่วงที่เลือก ลองเปลี่ยนตัวชี้วัดหรือขยายช่วงปี")
    else:
        share = cum / cum.sum() * 100
        cumshare = share.cumsum()
        n80 = int((cumshare < 80).sum() + 1)
        top10 = cum.head(10)
        P = M.provinces(df)

        ui.question("10 จังหวัดใดโดนหนักที่สุด และกี่จังหวัดครอบคลุม 80%",
                    f"อันดับ 1 คือ {top10.index[0]} ({ui.num(top10.iloc[0])}) "
                    f"และ {n80} จังหวัดแรกรวมกันได้ {cumshare.iloc[n80 - 1]:.1f}% ของทั้งหมด")

        if key == "deaths":
            st.info("ผู้เสียชีวิตมีจำนวนน้อยและแกว่งได้มากจากเหตุการณ์ปีเดียว อันดับจึงเปลี่ยนง่าย "
                    "ควรอ่านคู่กับตัวชี้วัดอื่น")

        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("**10 อันดับแรก**")
            C.show(C.barh(top10.index.tolist(), top10.values.tolist(), metric))
        with c2:
            st.markdown(f"**ต้องดูแลกี่จังหวัดจึงครอบคลุม 80%** · {ui.term('พาเรโต')}")
            k = min(20, len(share))
            C.show(C.pareto(share.index[:k].tolist(), share.values[:k].tolist(),
                            cumshare.values[:k].tolist(), height=max(300, 30 * k // 2 + 180)))

        ui.explain(
            what=f"อันดับ 1 คือ {top10.index[0]} คิดเป็น {share.iloc[0]:.1f}% ของทั้งประเทศ "
                 f"และ {n80} จังหวัดแรกรวมกันได้ {cumshare.iloc[n80 - 1]:.1f}%",
            so_what=f"ความเสียหายกระจุกตัวสูง จังหวัดที่เหลืออีก {len(cum) - n80} จังหวัดรวมกันไม่ถึง 20%",
            now_what=f"แบ่งงบสองชั้น: ชั้นเร่งด่วนสำหรับ {n80} จังหวัดแรก และชั้นเฝ้าระวังสำหรับที่เหลือ",
            n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
            limit="ยอดสะสมเป็นคน-ครั้ง ไม่ใช่คนไม่ซ้ำ และยังไม่ได้หารด้วยจำนวนประชากรของจังหวัด "
                  "จังหวัดใหญ่จึงอาจติดอันดับสูงเพราะมีคนมาก",
        )

        # -------------------------------------------------------- รายละเอียดของ 10 อันดับแรก
        st.markdown("## ตัวชี้วัดประกอบของ 10 อันดับแรก")
        t10 = P.loc[top10.index, ["people", "households", "deaths", "agri_rai", "years_over_big", "years_top10",
                                  "death_per_100k"]].reset_index()
        t10.insert(0, "อันดับ", range(1, len(t10) + 1))
        t10.columns = ["อันดับ", "จังหวัด", "ผู้ได้รับผลกระทบ (คน-ครั้ง)", "ครัวเรือน", "ผู้เสียชีวิต (คน)",
                       "พื้นที่เกษตร (ไร่)", f"ปีที่เกิน {ui.num(M.BIG_PEOPLE)} คน", "ปีที่ติด Top 10 ของปีนั้น",
                       "เสียชีวิตต่อ 100,000"]
        ui.table(t10, height=380, fmt={"เสียชีวิตต่อ 100,000": "{:,.1f}"})
        ui.download(t10, "สิบอันดับแรก")
        st.caption("ปีที่ติด Top 10 ของปีนั้น = จังหวัดอยู่ใน 10 อันดับแรกของประเทศในปีนั้นกี่ปี (ยิ่งมากยิ่งสม่ำเสมอ) "
                   "· ตารางนี้จัดอันดับตามตัวชี้วัดที่เลือกด้านบน แสดงตัวชี้วัดอื่นประกอบ")

        # -------------------------------------------------------- ผู้นำของแต่ละปี และความสม่ำเสมอ
        st.markdown("## ใครอยู่อันดับต้นของแต่ละปี และใครอยู่ในกลุ่มบนสม่ำเสมอ")
        L = M.per_year_leaders(df, key, 3)
        # reindex ให้มีครบ 3 อันดับเสมอ (ตัวกรองที่เหลือจังหวัดน้อยกว่า 3 จะได้ช่องว่าง ไม่ใช่หน้าล่ม)
        lw = (L.pivot(index="year", columns="rank", values="province")
              .reindex(columns=[1, 2, 3]).reset_index())
        lw.columns = ["ปี พ.ศ.", "อันดับ 1", "อันดับ 2", "อันดับ 3"]
        sh = L[L["rank"] == 1].set_index("year")["share"]
        lw["ส่วนแบ่งของอันดับ 1 ในปีนั้น (%)"] = lw["ปี พ.ศ."].map(sh)
        d1, d2 = st.columns([1.15, 1])
        with d1:
            st.markdown("**อันดับ 1-3 ของแต่ละปี**")
            ui.table(lw, height=300, fmt={"ส่วนแบ่งของอันดับ 1 ในปีนั้น (%)": "{:,.1f}"})
        with d2:
            st.markdown("**จังหวัดที่ติด Top 10 ของปีนั้นบ่อยที่สุด (จำนวนปี)**")
            cons = P.sort_values(["years_top10", "people"], ascending=False).head(12)
            C.show(C.barh(cons.index.tolist(), cons["years_top10"].tolist(), "จำนวนปีที่ติด Top 10", height=360,
                          color=c["violet"]))
        win = L[L["rank"] == 1]["province"].value_counts()
        ui.explain(
            what=f"อันดับ 1 ของแต่ละปีมี {win.size} จังหวัดที่ผลัดกันขึ้นมา ({', '.join(win.index[:4])}) "
                 f"และ {int((P['years_top10'] == len(L['year'].unique())).sum())} จังหวัดติด Top 10 ครบทุกปี",
            so_what="อันดับ 1 เปลี่ยนตามเหตุการณ์ของปีนั้น แต่มีกลุ่มจังหวัดที่อยู่บนสุดสม่ำเสมอ",
            now_what="ใช้กลุ่มที่ติด Top 10 สม่ำเสมอเป็นเป้าหมายงบถาวร ส่วนอันดับ 1 รายปีใช้ดูเหตุการณ์ใหญ่ของปีนั้น",
            n=len(df), period=f"พ.ศ. {years[0]}-{years[1]}",
            limit="ปี 2567 มี 17 จังหวัดไม่มีตัวเลข อาจทำให้บางจังหวัดหลุดอันดับเพราะข้อมูลขาด ไม่ใช่เพราะเสียหายน้อย",
        )

        # -------------------------------------------------------- อัตราเสียชีวิต
        st.markdown("## อัตราเสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ")
        big = P[P["people"] > P["people"].median()]
        dr = big["death_per_100k"].dropna().sort_values(ascending=False).head(10)
        if len(dr):
            ui.question("จังหวัดไหนอันตรายถึงชีวิตสูงเมื่อเทียบกับจำนวนคนที่ได้รับผลกระทบ",
                        f"{dr.index[0]} สูงสุดที่ {dr.iloc[0]:.1f} คนต่อ 100,000 "
                        f"เทียบกับค่ารวมของประเทศ {M.provinces(df)['deaths'].sum() / max(M.provinces(df)['people'].sum(), 1) * 1e5:.1f}")
            C.show(C.barh(dr.index.tolist(), dr.values.tolist(), "เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ",
                          color=c["danger"], height=360))
            ui.explain(
                what=f"10 จังหวัดนี้มีอัตราตั้งแต่ {dr.iloc[-1]:.1f} ถึง {dr.iloc[0]:.1f} คนต่อ 100,000",
                so_what="อันดับตามอัตราไม่ตรงกับอันดับตามจำนวนผู้ได้รับผลกระทบ สองเรื่องนี้ต้องใช้มาตรการต่างกัน",
                now_what="จังหวัดที่อัตราสูงควรตรวจระบบเตือนภัยและการอพยพ แม้ยอดผู้ได้รับผลกระทบไม่สูงที่สุด",
                n=len(big), period=f"พ.ศ. {years[0]}-{years[1]}",
                limit=f"เลือกเฉพาะจังหวัดที่ผู้ได้รับผลกระทบสูงกว่า{ui.term('ค่ากลาง')}ของจังหวัดทั้งหมด เพื่อกันอัตราที่ผันผวนจากฐานเล็ก "
                      f"· เกณฑ์ค่ากลางเป็นเกณฑ์ที่ทีมตั้งเอง · ผู้เสียชีวิตมีจำนวนน้อย อัตราจึงแกว่งง่าย",
            )

        # -------------------------------------------------------- อันดับเปลี่ยนไหมถ้าใช้ตัวชี้วัดอื่น
        st.markdown("## อันดับเปลี่ยนไหมถ้าใช้ตัวชี้วัดอื่น")
        sets = {D.METRIC_TH[m]: set(M.rank_by(df, m).head(10).index) for m in D.METRICS}
        names = list(sets)
        ov = [[len(sets[a] & sets[b]) for b in names] for a in names]
        import pandas as pd
        mat = pd.DataFrame(ov, index=names, columns=names).reset_index()
        mat.columns = ["จำนวนจังหวัดที่ติด Top 10 ร่วมกัน"] + names
        ui.table(mat, height=240)
        core_set = set.intersection(*sets.values())
        st.markdown(f"**ติด Top 10 ทั้ง 4 ตัวชี้วัด ({len(core_set)} จังหวัด):** "
                    + (" · ".join(sorted(core_set)) if core_set else "ไม่มี"))
        st.caption("แต่ละช่องคือจำนวนจังหวัดที่ติด Top 10 ทั้งของตัวชี้วัดแถวและตัวชี้วัดคอลัมน์ (ช่องทแยงคือ 10) "
                   "ตัวเลขน้อยแปลว่าอันดับต่างกันมาก ใช้ตัวชี้วัดเดียวตัดสินงบจะพลาดบางจังหวัด")
        rank = D.table("eda2_rank_by_metric")
        with st.expander("ตารางอันดับของแต่ละตัวชี้วัด (ข้อมูลครบ 7 ปี ไม่ขึ้นกับตัวกรอง)"):
            ui.table(rank)
            ui.download(rank, "อันดับแยกตามตัวชี้วัด")

        ui.findings(F.build(["concentration", "ab"]))

        ui.how("วิธีคิดและข้อจำกัด", """
- **สะสม** = ผลบวกของทุกปีในช่วงที่เลือก หน่วยเป็น คน-ครั้ง
- **80%** = จุดที่ผลรวมสะสมตั้งแต่อันดับ 1 ถึงจังหวัดนั้นถึง 80% ของทั้งหมด
- **ติด Top 10 ของปีนั้น** = อยู่ใน 10 อันดับแรกของผู้ได้รับผลกระทบในปีนั้นปีเดียว แล้วนับจำนวนปี
- **เสียชีวิตต่อ 100,000** = ผู้เสียชีวิตสะสม หารผู้ได้รับผลกระทบสะสม คูณ 100,000
- ชุดข้อมูลไม่มีจำนวนประชากรรายจังหวัด จึงคิดเป็นร้อยละของประชากรไม่ได้
""")
