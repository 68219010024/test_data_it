"""คลังข้อค้นพบ: ปัญหาที่พบ -> แปลว่า -> ทางเลือกที่เทียบ -> ทางที่เสนอ -> ติดตามผล

ทุกตัวเลขและชื่อจังหวัดคำนวณจากข้อมูลตอนเปิดหน้า ข้อความมีเงื่อนไข (ถ้าข้อมูลเปลี่ยน ถ้อยคำเปลี่ยนตาม)
ทางที่เสนอและตัวติดตามผลเป็นข้อเสนอของทีม ไม่ใช่ผลที่รับประกัน
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from . import data as D
from . import metrics as M

LV = {"สูง": 3, "ปานกลาง": 2, "ต่ำ": 1}


def _n(x, d=0):
    try:
        return f"{float(x):,.{d}f}"
    except (TypeError, ValueError):
        return "-"


@st.cache_data(show_spinner=False)
def context() -> dict:
    """ตัวเลขที่ข้อค้นพบทุกข้อใช้ร่วมกัน (คำนวณครั้งเดียว)"""
    m = D.master()
    c: dict = {"M": m}
    y = M.yearly(m)
    p = M.provinces(m)
    c.update(Y=y, P=p, n_rows=len(m), n_prov=int(m["province"].nunique()))
    c["n80"] = M.n_for_share(p["cum_share"])
    c["c80"] = float(p["cum_share"].iloc[c["n80"] - 1])
    s, cut = M.groups(m)
    gs = M.group_summary(s)
    g19 = gs[gs["group"] == "ซ้ำซากและรุนแรง"].iloc[0]
    c.update(S=s, cut=cut, GS=gs, g_n=int(g19["n_prov"]), g_share=float(g19["share_people"]),
             g_agri=float(g19["share_agri"]), g_list=list(s[s["group"] == "ซ้ำซากและรุนแรง"]["province"]))
    a, b = M.definitions_ab(m)
    c.update(A=a, B=b)
    # ปีล่าสุดเทียบปีก่อนหน้า
    yrs = sorted(y.index)
    last, prev = yrs[-1], yrs[-2]
    ref = M.ref_complete_year(y, last)
    c.update(last=last, prev=prev, ref=ref)
    # ค่าว่างปี 2567 สองระดับ
    mz = D.table("missing_zero_report", "clean")
    r = mz[(mz["ปี พ.ศ."] == 2567) & (mz["ตัวชี้วัด"] == "ผู้ได้รับผลกระทบ (คน)")]
    c["blank_row_pct"] = float(r["ค่าว่าง (%)"].iloc[0]) if len(r) else float("nan")
    c["n_blank67"] = int(y.loc[2567, "n_rec"] - y.loc[2567, "n_people"])
    c["n_rec67"] = int(y.loc[2567, "n_rec"])
    # เงิน
    crop = D.table("agri_by_crop", "final")
    cy = M.crop_year(crop)
    mix = cy.sum() / cy.sum().sum()
    ag = m.groupby("year")["agri_rai"].sum(min_count=1)
    mo = M.money_by_year(M.RATE_OLD, cy, ag, mix, D.YEARS)
    mn = M.money_by_year(M.RATE_NEW, cy, ag, mix, D.YEARS)
    c["mo"], c["mn"] = mo, mn
    c["money_main"] = float(np.mean([mo[k] for k in M.COMPARABLE_AGRI]))
    c["money_new"] = float(np.mean([mn[k] for k in M.COMPARABLE_AGRI]))
    c["money_by_prov"] = M.money_by_province(M.RATE_OLD, crop)
    # จังหวัดที่ติดทุกชุดน้ำหนัก
    rb = D.table("eda4_weight_robustness")
    c["always"] = rb[rb["ติด 10 อันดับแรก (ชุด)"] == rb["จากทั้งหมด (ชุด)"]]["จังหวัด"].tolist() if len(rb) else []
    tot_money = c["money_by_prov"].sum()
    c["always_money_share"] = float(c["money_by_prov"].reindex(c["always"]).fillna(0).sum() / tot_money * 100) if tot_money else 0.0
    c["g_money_share"] = float(c["money_by_prov"].reindex(c["g_list"]).fillna(0).sum() / tot_money * 100) if tot_money else 0.0
    # ความสัมพันธ์
    ct = M.corr_table(m)
    ph = ct[ct["คู่ตัวชี้วัด"].str.contains("ครัวเรือน") & ct["คู่ตัวชี้วัด"].str.startswith("ผู้ได้รับผลกระทบ")].iloc[0]
    pdth = ct[ct["คู่ตัวชี้วัด"].str.contains("ผู้เสียชีวิต") & ct["คู่ตัวชี้วัด"].str.startswith("ผู้ได้รับผลกระทบ")].iloc[0]
    yr_cols = [str(k) for k in D.YEARS]
    c.update(r_hh=float(ph["รวมทุกปี"]), r_death=float(pdth["รวมทุกปี"]),
             r_death_min=float(pdth[yr_cols].min()), r_death_max=float(pdth[yr_cols].max()),
             r_death_min_y=int(pdth[yr_cols].astype(float).idxmin()), r_death_max_y=int(pdth[yr_cols].astype(float).idxmax()),
             r_death_first=float(pdth["2562"]), r_death_last=float(pdth["2568"]))
    # ค่าผิดปกติ และกฎโดเมน
    out = D.table("eda3_outliers")
    c["n_out"] = len(out)
    c["out_max"] = out.sort_values("สูงกว่าขอบบนกี่เท่า", ascending=False).iloc[0].to_dict() if len(out) else {}
    ot = D.table("outlier_top10_test", "clean")
    c["top10_diff"] = int((ot["อันดับเหมือนกันไหม"] == "ต่าง").sum()) if len(ot) else 0
    if len(ot):
        c["top10_keep"] = len(set(ot.iloc[:, 1]) & set(ot.iloc[:, 2]))
        c["top10_out"] = [p for p in ot.iloc[:, 1] if p not in set(ot.iloc[:, 2])]
    prof = D.table("profile_raw", "clean")
    c["colname_years"] = int(prof[prof["ชีต"] == "Column_Name"]["ปี พ.ศ."].nunique()) if len(prof) else 0
    dr = D.table("domain_rule_check", "clean")
    c["rules"] = {r["กฎที่ตรวจ"]: (int(r["แถวที่เข้าข่าย"]), float(r["คิดเป็น (%)"])) for _, r in dr.iterrows()}
    # โครงสร้างไฟล์
    si = D.table("structure_issues", "clean")
    sm = D.table("sheet_meta", "clean")
    c["rows_cut"] = int(si["แถวรวมที่ต้องตัด"].sum() + si["แถวหมายเหตุ/ว่าง"].sum()) if len(si) else 0
    c["text_cells"] = int(si["เซลล์ตัวเลขที่เก็บเป็นข้อความ"].sum()) if len(si) else 0
    c["n_levels"] = int(sm["ระดับความละเอียด"].nunique()) if len(sm) else 0
    sub = D.table("agri_2566_subcategories", "clean")
    o = sub[sub["หมวดย่อย"] == "อื่น ๆ"]
    c["other_rai"] = float(o["ไร่"].iloc[0]) if len(o) else 0.0
    c["other_pct"] = float(o["สัดส่วน (%)"].iloc[0]) if len(o) else 0.0
    c["agri66_total"] = float(sub["ไร่"].sum()) if len(sub) else 0.0
    # ภาค
    reg = D.table("province_region", "final")
    if len(reg):
        rs = M.region_summary(m, reg)
        rs_k = rs[~rs["region"].str.startswith("ไม่มี")]
        c["REG"] = rs
        c["reg_top"] = rs_k.iloc[0].to_dict()
        c["reg_top2"] = rs_k.iloc[1].to_dict()
        c["reg_no"] = reg[reg["region"].str.startswith("ไม่มี")]["province"].tolist()
        c["reg_team"] = reg[reg["source"].str.startswith("ทีมใส่เอง")]["province"].tolist() if "source" in reg else []
    # รายเดือน
    se = D.table("season_month_year", "final")
    if len(se):
        sh = M.season_share(se)
        mon = sh.groupby("month")["share"].mean().sort_values(ascending=False)
        c["SEASON"] = sh
        c["top_months"] = [int(k) for k in mon.head(3).index]
        c["top_months_share"] = float(mon.head(3).sum())
        c["n_season_years"] = int(se["year"].nunique())
    return c


def _f_concentration(c):
    return dict(
        problem="ความเสียหายกระจุกอยู่ที่จังหวัดส่วนน้อย",
        evidence=f"{c['n80']} จาก {c['n_prov']} จังหวัดรวมกันเป็น {c['c80']:.1f}% ของผู้ได้รับผลกระทบ "
                 f"และกลุ่มซ้ำซากและรุนแรง {c['g_n']} จังหวัดรวมเป็น {c['g_share']:.1f}%",
        meaning="ถ้าแบ่งงบเท่ากันทุกจังหวัด เงินส่วนใหญ่จะไปอยู่ที่ที่เสียหายน้อย",
        options=["แบ่งเท่ากันทุกจังหวัด (ง่าย แต่ไม่ตรงเป้า)",
                 "ให้ตามความเสียหายของปีล่าสุด (แกว่งตามปีเดียว ปีที่ข้อมูลไม่ครบจะเพี้ยน)",
                 "ให้ตามผลกระทบสะสม ความถี่ และผู้เสียชีวิต (ใช้ข้อมูล 7 ปี)"],
        proposed=f"ทางที่ 3 แบ่งสองชั้น: ชั้นเร่งด่วนสำหรับ {c['n80']} จังหวัดแรก ชั้นเฝ้าระวังสำหรับที่เหลือ",
        kpi=f"ส่วนแบ่งผู้ได้รับผลกระทบของ {c['g_n']} จังหวัดกลุ่มเสี่ยง ควรลดลงจาก {c['g_share']:.1f}% "
            "(เทียบทุกปี) และผู้ได้รับผลกระทบเฉลี่ยต่อปีของกลุ่มนี้ควรลด",
        impact="สูง", certainty="สูง", owner="กรม ปภ. ร่วมกับจังหวัด", timeframe="ปีงบประมาณถัดไป")


def _f_severity(c):
    y, last, prev, ref = c["Y"], c["last"], c["prev"], c["ref"]
    nl, nr = y.loc[last, "n_people"], y.loc[ref, "n_people"]
    pl, pr = y.loc[last, "per_prov_people"], y.loc[ref, "per_prov_people"]
    wpct, spct = (nl / nr - 1) * 100, (pl / pr - 1) * 100
    caveat = ""
    if prev != ref:
        caveat = (f" (ไม่เทียบกับปี {prev} ตรง ๆ เพราะปีนั้น {c['n_blank67']} จังหวัดไม่มีตัวเลข "
                  f"จำนวนจังหวัดจึงต่ำกว่าความจริง ปี {prev} คนต่อจังหวัด {_n(y.loc[prev, 'per_prov_people'])} คน)")
    if spct > 0 and spct > 2 * abs(wpct):
        meaning = f"เทียบกับปี {ref} ซึ่งข้อมูลครบ ปีล่าสุดไม่ได้ท่วมกว้างขึ้น แต่ท่วมหนักขึ้นมากในจังหวัดที่มีตัวเลข"
        proposed = "ทางที่ 2 ลงทุนป้องกันในจังหวัดที่โดนหนักซ้ำ มากกว่าขยายพื้นที่เฝ้าระวังอย่างเดียว"
    elif wpct > 0 and wpct >= abs(spct):
        meaning = f"เทียบกับปี {ref} ปีล่าสุดท่วมกว้างขึ้นเป็นหลัก ความหนักต่อจังหวัดเปลี่ยนไม่มาก"
        proposed = "ทางที่ 1 ขยายพื้นที่เฝ้าระวังและเตือนภัยไปยังจังหวัดที่เพิ่งถูกท่วม"
    else:
        meaning = f"เทียบกับปี {ref} ทั้งความกว้างและความหนักเปลี่ยนไม่ชัดเจน"
        proposed = "ทางที่ 3 ติดตามอีก 1-2 ปี ก่อนปรับงบ"
    return dict(
        problem=f"ปี {last} ความเสียหายต่อจังหวัดเปลี่ยนไปเท่าไร และเพราะกว้างขึ้นหรือหนักขึ้น",
        evidence=f"เทียบกับปี {ref} (ปีล่าสุดที่ข้อมูลครบ): จังหวัดที่มีตัวเลขเปลี่ยนจาก {int(nr)} เป็น {int(nl)} จังหวัด ({wpct:+.0f}%) "
                 f"แต่ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัดเปลี่ยนจาก {_n(pr)} เป็น {_n(pl)} คน ({spct:+.0f}%)" + caveat,
        meaning=meaning,
        options=["ขยายพื้นที่เฝ้าระวังออกไป (เหมาะถ้าท่วมกว้างขึ้น)",
                 "ลงทุนป้องกันในจังหวัดที่โดนซ้ำ (เหมาะถ้าท่วมหนักขึ้น)",
                 "รอดูอีก 1-2 ปี (เสี่ยงที่ปัญหาซ้ำ)"],
        proposed=proposed,
        kpi="ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัดควรลด และจำนวนจังหวัด-ปีที่เกิน 100,000 คนควรลด",
        impact="สูง", certainty="ปานกลาง", owner="กรม ปภ.", timeframe="1-2 ปี")


def _f_missing(c):
    return dict(
        problem=f"ข้อมูลปี 2567 ขาดหายจนเทียบกับปีอื่นตรง ๆ ไม่ได้",
        evidence=f"แถวรายหมู่บ้านปี 2567 ไม่มีตัวเลขผู้ได้รับผลกระทบ {c['blank_row_pct']:.1f}% "
                 f"และระดับจังหวัด {c['n_blank67']} จาก {c['n_rec67']} จังหวัดไม่มีตัวเลขเลย "
                 "ส่วนปีอื่นทุกจังหวัดที่มีบันทึกมีตัวเลขครบ",
        meaning="ยอดรวมปี 2567 ต่ำกว่าความจริง และจำนวนจังหวัดของปีนั้นต่ำกว่าความเป็นจริง",
        options=["ตัดปี 2567 ทิ้ง (เสียข้อมูลที่มีอยู่)", "เติมค่าประมาณ (สร้างตัวเลขที่ไม่มีในรายงานราชการ)",
                 "คงไว้และติดป้ายข้อจำกัดทุกจุด"],
        proposed="ทางที่ 3 คงไว้ ติดป้ายและวาดเป็นจุดกลวงในกราฟ ไม่เติมตัวเลขเอง",
        kpi="สัดส่วนจังหวัดที่ไม่มีตัวเลขในไฟล์ปีถัดไปควรเหลือ 0 (ลดลงจาก "
            f"{c['n_blank67']} จังหวัด)",
        impact="ปานกลาง", certainty="สูง", owner="ศูนย์ข้อมูลสาธารณภัย", timeframe="3 เดือน")


def _f_agri(c):
    return dict(
        problem="นิยามพื้นที่การเกษตรเปลี่ยนกลางชุดข้อมูล",
        evidence=f"ปี 2566 หมวด อื่น ๆ = {_n(c['other_rai'])} จาก {_n(c['agri66_total'])} ไร่ ({c['other_pct']:.1f}%) "
                 "ซึ่งปี 2562-2565 ไม่มีหมวดนี้ ปี 2567-2568 แยกหมวดไม่ได้",
        meaning="ตัวเลขเกษตรปี 2566 เป็นต้นไปสูงกว่าโดยนิยาม ถ้านำไปเทียบข้ามช่วงจะเข้าใจผิดว่าเสียหายเพิ่มขึ้น",
        options=["ใช้ตัวเลขตามไฟล์ทั้งหมด (เทียบข้ามช่วงผิด)", "ปรับทุกปีให้เท่ากัน (ทำไม่ได้ ปี 2567-2568 ไม่มีรายละเอียด)",
                 "แยกช่วงปีและติดป้าย (ทีมเลือก)"],
        proposed="ทางที่ 3 ใช้เฉพาะปี 2562-2566 (นา พืชไร่ พืชสวน) เทียบกัน และแสดงปี 2567-2568 แยกด้วยแท่งลายขีด",
        kpi=f"ชีตคำอธิบายนิยามควรมีครบทุกคอลัมน์ในไฟล์ปีถัดไป (ตอนนี้มีเพียง {c['colname_years']} จาก 7 ปีที่มีชีตอธิบายคอลัมน์)",
        impact="ปานกลาง", certainty="สูง", owner="กรม ปภ.", timeframe="ก่อนเผยแพร่ชุดข้อมูลถัดไป")


def _f_structure(c):
    return dict(
        problem="ไฟล์แต่ละปีมีโครงสร้างและระดับข้อมูลไม่เหมือนกัน",
        evidence=f"ระดับข้อมูลต่างกัน {c['n_levels']} แบบ (จังหวัด อำเภอ หมู่บ้าน) ต้องตัดแถวรวมและแถวหมายเหตุ "
                 f"{_n(c['rows_cut'])} แถว และมีตัวเลขเก็บเป็นข้อความ {_n(c['text_cells'])} เซลล์ (ปี 2564)",
        meaning="ถ้านำไปรวมโดยไม่ตรวจ ยอดจะนับซ้ำหรือหาย ผู้ใช้ข้อมูลรายอื่นเสี่ยงสรุปผิด",
        options=["ให้ผู้ใช้แต่ละรายแปลงเอง", "ทำแม่แบบคอลัมน์กลางเดียวกันทุกปี"],
        proposed="ทางที่ 2 เสนอแม่แบบกลาง และทีมแนบสะพานกระทบยอดเป็นต้นแบบ",
        kpi="เวลาที่ใช้รวมข้อมูล 7 ปีควรลดเหลือไม่เกิน 10 นาที และจำนวนแถวรวมที่ต้องตัดควรเป็น 0",
        impact="ปานกลาง", certainty="สูง", owner="กรม ปภ.", timeframe="1 ปี")


def _f_money(c):
    inc = (c["money_new"] / c["money_main"] - 1) * 100 if c["money_main"] else 0
    return dict(
        problem="ความเสียหายภาคเกษตรคิดเป็นเงินช่วยเหลือจำนวนมากทุกปี",
        evidence=f"ตามอัตราเดิมเฉลี่ยปีละ {_n(c['money_main'] / 1e6)} ล้านบาท (ปี 2562-2566) "
                 f"ถ้าภัยขนาดเดิมเกิดภายใต้อัตราใหม่จะเป็น {_n(c['money_new'] / 1e6)} ล้านบาท (+{inc:.0f}%) "
                 "เป็นค่าประมาณขั้นสูง ไม่ใช่ยอดจ่ายจริง",
        meaning="อัตราใหม่ทำให้ภัยขนาดเดิมใช้เงินมากขึ้น การป้องกันจึงมีค่าเป็นตัวเงินมากขึ้น",
        options=["จ่ายหลังเกิดเหตุเท่าเดิม", "ลงทุนป้องกันเพื่อลดพื้นที่เสียหาย "
                 "(ชุดข้อมูลไม่มีต้นทุนป้องกัน จึงเทียบความคุ้มตรง ๆ ไม่ได้ ใช้เครื่องคิดจุดคุ้มทุนแทน)",
                 "ตั้งงบสำรองเท่าค่าเฉลี่ย"],
        proposed="ใช้ค่าประมาณเป็นกรอบบนเทียบกับงบป้องกัน และดูจุดคุ้มทุนในหน้า น่าลงทุนไหม",
        kpi="พื้นที่เกษตรเสียหายต่อปีของกลุ่มเป้าหมายควรลด และเงินช่วยเหลือเฉลี่ยต่อปีควรลดตาม",
        impact="สูง", certainty="ปานกลาง", owner="กรม ปภ. และกระทรวงเกษตรฯ", timeframe="ปีงบประมาณถัดไป")


def _f_outliers(c):
    mx = c.get("out_max", {})
    top = (f"สูงสุดคือ {mx.get('จังหวัด', '-')} ปี {mx.get('ปี พ.ศ.', '-')} "
           f"สูงกว่าขอบบน {mx.get('สูงกว่าขอบบนกี่เท่า', '-')} เท่า") if mx else ""
    keep = c.get("top10_keep")
    test = (f"ถ้ากันค่าสูงเหล่านี้ออกในการทดสอบ จังหวัดที่ยังอยู่ใน Top 10 เหลือ {keep} จาก 10 "
            f"(หลุด: {', '.join(c.get('top10_out', []))}) และลำดับต่างกัน {c['top10_diff']} จาก 10 ตำแหน่ง") if keep is not None else ""
    return dict(
        problem="มีจังหวัด-ปีที่ผู้ได้รับผลกระทบสูงกว่าจังหวัดอื่นในปีเดียวกันมาก",
        evidence=f"พบ {c['n_out']} จังหวัด-ปีที่เกินเกณฑ์ IQR ของปีนั้น {top} {test}",
        meaning="ไม่มีหลักฐานว่าค่าสูงเหล่านี้เป็นข้อผิดพลาด (ยอดรวมตรงกับแถวรวมของไฟล์) จึงเก็บไว้ แต่ทีมยืนยันกับเจ้าของข้อมูลไม่ได้ "
                "และผลจัดอันดับพึ่งค่าสูงเหล่านี้มาก จึงต้องอ่านอันดับพร้อมคำเตือนนี้",
        options=["ลบค่าสูง (อาจลบเหตุการณ์ใหญ่จริงทิ้ง)", "ปรับค่าให้เท่าขอบบน (สร้างตัวเลขที่ไม่มีในรายงาน)",
                 "เก็บไว้และติดธง (ทีมเลือก)"],
        proposed="ทางที่ 3 เก็บค่าเดิมทุกค่า ติดธง และแสดงผลทดสอบว่าอันดับเปลี่ยนอย่างไรถ้ากันออก (ไม่แก้ข้อมูลจริง)",
        kpi="จำนวนค่าสูงที่เจ้าของข้อมูลยืนยันว่าเป็นข้อผิดพลาดควรเป็น 0 (ขอให้ยืนยันรายการนี้)",
        impact="ปานกลาง", certainty="ปานกลาง", owner="ทีมวิเคราะห์ร่วมกับเจ้าของข้อมูล", timeframe="ก่อนเผยแพร่ผล")


def _f_domain(c):
    r = c["rules"]
    hh = r.get("ครัวเรือนมากกว่าจำนวนคน", (0, 0))
    dp = r.get("ผู้เสียชีวิตมากกว่าผู้ได้รับผลกระทบ", (0, 0))
    d0 = r.get("มีผู้เสียชีวิตแต่ไม่มีผู้ได้รับผลกระทบ", (0, 0))
    neg = r.get("ค่าติดลบ", (0, 0))
    return dict(
        problem="มีแถวที่ตัวเลขขัดกับสามัญสำนึก",
        evidence=f"ครัวเรือนมากกว่าจำนวนคน {_n(hh[0])} แถว ({hh[1]:.2f}%) · ผู้เสียชีวิตมากกว่าผู้ได้รับผลกระทบ "
                 f"{_n(dp[0])} แถว · มีผู้เสียชีวิตแต่ไม่มีผู้ได้รับผลกระทบ {_n(d0[0])} แถว · ค่าติดลบ {_n(neg[0])} แถว",
        meaning="เกิดได้เมื่อแต่ละช่องถูกนับด้วยนิยามต่างกัน เช่น นับครัวเรือนจากทะเบียน แต่นับคนเฉพาะผู้อยู่ในเหตุการณ์ "
                "จึงไม่ตัดสินว่าผิดโดยไม่มีหลักฐาน",
        options=["ลบแถวเหล่านี้ (เสียข้อมูล)", "แก้ให้สมเหตุสมผล (สร้างตัวเลขเอง)", "ติดธงและเก็บไว้ (ทีมเลือก)"],
        proposed="ทางที่ 3 ติดธงและเสนอเจ้าของข้อมูลกำหนดนิยามการนับแต่ละช่องให้ตรงกัน",
        kpi="จำนวนแถวที่ติดธงควรลดลงในไฟล์ปีถัดไป และควรมีคำอธิบายนิยามของทุกช่อง",
        impact="ต่ำ", certainty="สูง", owner="กรม ปภ.", timeframe="1 ปี")


R_WEAK, R_STRONG = 0.3, 0.7     # เกณฑ์ที่ทีมตั้งเอง ใช้ชุดเดียวกับหน้า "ความสัมพันธ์"


def _band_r(r):
    a = abs(r)
    return "ไปด้วยกันมาก" if a >= R_STRONG else "ไปด้วยกันปานกลาง" if a >= R_WEAK else "ไปด้วยกันน้อย"


def _f_corr(c):
    return dict(
        problem="คนเดือดร้อนมากไม่ได้ไปด้วยกับผู้เสียชีวิตเท่ากับที่ไปด้วยกับครัวเรือน",
        evidence=f"รวมทุกปี ผู้ได้รับผลกระทบ-ครัวเรือน r = {c['r_hh']:.2f} ({_band_r(c['r_hh'])}) "
                 f"แต่ ผู้ได้รับผลกระทบ-ผู้เสียชีวิต r = {c['r_death']:.2f} ({_band_r(c['r_death'])}) "
                 f"และรายปีแกว่งตั้งแต่ {c['r_death_min']:.2f} (ปี {c['r_death_min_y']}) ถึง {c['r_death_max']:.2f} (ปี {c['r_death_max_y']})",
        meaning="พบความสัมพันธ์ ไม่ใช่เป็นสาเหตุ ความเดือดร้อนกับความอันตรายถึงชีวิตเป็นคนละมิติ "
                "และความสัมพันธ์ของผู้เสียชีวิตเปลี่ยนไปตามปี",
        options=["ใช้ตัวชี้วัดเดียว (ผู้ได้รับผลกระทบ) ตัดสินทุกเรื่อง", "แยกตัวชี้วัดเยียวยากับตัวชี้วัดเตือนภัย"],
        proposed="ทางที่ 2 ใช้ผู้ได้รับผลกระทบและครัวเรือนวางแผนเยียวยา ใช้ผู้เสียชีวิตวางแผนเตือนภัยและกู้ภัย",
        kpi="ผู้เสียชีวิตต่อ 100,000 ผู้ได้รับผลกระทบ ควรลดลง",
        impact="ปานกลาง", certainty="ปานกลาง", owner="กรม ปภ.", timeframe="1 ปี")


def _f_ab(c):
    only_a = sorted(c["A"] - c["B"])
    top_lost = [p for p in c["P"].index[:10] if p in only_a]
    return dict(
        problem="นิยาม \"เกิดครบทุกปี\" ให้ผลต่างกันมาก",
        evidence=f"นิยาม ก (มีแถวบันทึกครบ 7 ปี) ได้ {len(c['A'])} จังหวัด นิยาม ข (ผู้ได้รับผลกระทบ > 0 ครบ 7 ปี) ได้ "
                 f"{len(c['B'])} จังหวัด" + (f" จังหวัดใน Top 10 ที่หลุดนิยาม ข: {', '.join(top_lost)}" if top_lost else ""),
        meaning="นิยาม ข ไวต่อค่า 0 และค่าว่างเพียงปีเดียว ข้อมูลบอกไม่ได้ว่าค่า 0 คือไม่มีผู้ได้รับผลกระทบจริงหรือไม่ได้รายงาน",
        options=["ใช้นิยาม ก", "ใช้นิยาม ข", "แสดงทั้งสองนิยามเทียบกัน"],
        proposed="ทางที่ 3 ใช้ ก เป็นหลัก แสดง ข ประกอบพร้อมเหตุผลรายจังหวัด",
        kpi="ไฟล์ปีถัดไปควรแยกค่า 0 ที่แท้จริงออกจากค่าว่างให้ชัด (ลดจังหวัดที่ตีความไม่ได้)",
        impact="ปานกลาง", certainty="สูง", owner="กรม ปภ.", timeframe="1 ปี")


def _f_robust(c):
    al = c["always"]
    return dict(
        problem="จังหวัดที่ควรได้งบก่อน ขึ้นกับว่าตั้งเป้าลดอะไร",
        evidence=f"{len(al)} จังหวัดติด 10 อันดับแรกทุกชุดน้ำหนักที่ทดสอบ ({', '.join(al)}) "
                 f"แต่มีส่วนในความเสียหายภาคเกษตรเพียง {c['always_money_share']:.1f}% ส่วนกลุ่มซ้ำซากและรุนแรง "
                 f"{c['g_n']} จังหวัดมี {c['g_money_share']:.1f}%",
        meaning="จังหวัดที่คนเดือดร้อนมากที่สุด ไม่ใช่กลุ่มเดียวกับที่พื้นที่เกษตรเสียหายมากที่สุด",
        options=["ใช้ชุดน้ำหนักชุดเดียวทั้งประเทศ", "แยกเป้าหมาย: ลดคนเดือดร้อน กับ ลดเงินช่วยเหลือเกษตร"],
        proposed=f"ทางที่ 2 ใช้ {len(al)} จังหวัดแกนกลางเป็นเป้าลดคนเดือดร้อน และใช้กลุ่ม {c['g_n']} จังหวัดเป็นกรอบเป้าลดเงินช่วยเหลือเกษตร",
        kpi="ผู้ได้รับผลกระทบเฉลี่ยต่อปีของกลุ่มแกนกลางควรลด และพื้นที่เกษตรเสียหายของกลุ่มซ้ำซากควรลด",
        impact="สูง", certainty="ปานกลาง", owner="กรม ปภ. ร่วมกับจังหวัด", timeframe="ปีงบประมาณถัดไป")


def _f_region(c):
    if "reg_top" not in c:
        return None
    t, t2 = c["reg_top"], c["reg_top2"]
    return dict(
        problem=f"ผลกระทบกระจุกอยู่ที่ภาค{t['region']}",
        evidence=f"ภาค{t['region']} มี {int(t['n_prov'])} จังหวัด ({t['share_prov']:.1f}% ของจังหวัด) "
                 f"แต่รับผลกระทบ {t['share_people']:.1f}% ตามด้วยภาค{t2['region']} {t2['share_people']:.1f}% "
                 f"(ภาคตามการแบ่งของกรม ปภ. ในไฟล์ปี 2567-2568 "
                 + (f" {len(c['reg_team'])} จังหวัดที่ไฟล์ไม่ระบุภาค ทีมใส่เองตามจังหวัดข้างเคียง: {', '.join(c['reg_team'])}" if c.get('reg_team') else "")
                 + (f" ไม่รวม {len(c['reg_no'])} จังหวัดที่ไม่มีภาค: {', '.join(c['reg_no'])}" if c['reg_no'] else "") + ")",
        meaning="ภาพรวมระดับภาคช่วยวางกำลังและคลังสำรองระดับเขต แต่ภายในภาคเดียวกันจังหวัดยังต่างกันมาก",
        options=["กระจายทรัพยากรตามจำนวนจังหวัดของแต่ละภาค", "กระจายตามสัดส่วนผลกระทบสะสมของแต่ละภาค"],
        proposed="ทางที่ 2 ตั้งคลังและกำลังสำรองระดับเขตตามสัดส่วนผลกระทบ แล้วใช้ตารางจังหวัดเลือกจุดภายในภาค",
        kpi="ส่วนแบ่งผลกระทบของภาคที่สูงสุดควรลดลง และเวลาตอบสนองระดับเขตควรสั้นลง (ยังไม่มีข้อมูลเวลาตอบสนองในชุดนี้)",
        impact="ปานกลาง", certainty="ปานกลาง", owner="ศูนย์ ปภ. เขต", timeframe="1-2 ปี")


def _f_season(c):
    if "top_months" not in c:
        return None
    mons = " ".join(M.MONTHS_TH[m - 1] for m in sorted(c["top_months"]))
    return dict(
        problem="เหตุการณ์น้ำท่วมกระจุกอยู่ในบางเดือน",
        evidence=f"เฉลี่ยจาก {c['n_season_years']} ปีที่มีวันที่เกิดเหตุ 3 เดือนที่มีสัดส่วนเหตุการณ์สูงสุดคือ {mons} "
                 f"รวมกัน {c['top_months_share']:.0f}% ของเหตุการณ์ (ระดับของแถวต่างกันตามปี จึงเทียบเป็นสัดส่วนภายในปี)",
        meaning="งานเตรียมความพร้อมควรทำเสร็จก่อนช่วงนี้ ไม่ใช่เริ่มหลังเกิดเหตุ",
        options=["กระจายความพร้อมตลอดปี", "เร่งความพร้อมก่อนเดือนที่เกิดถี่"],
        proposed=f"ทางที่ 2 ตรวจเครื่องสูบน้ำ ระบบเตือนภัย และจัดคลังสำรองให้เสร็จก่อนเดือน {mons.split()[0]} (ภาพรวมทั้งประเทศ) แต่ภาคใต้ปี 2567 ท่วมช่วง พ.ย.–ธ.ค. จึงต้องกำหนดเวลาตามภาค",
        kpi="สัดส่วนอุปกรณ์ที่พร้อมใช้ก่อนเข้าฤดูควรเพิ่ม (ยังไม่มีข้อมูลนี้ในชุดข้อมูล)",
        impact="ปานกลาง", certainty="ปานกลาง", owner="ศูนย์ ปภ. เขต", timeframe="ก่อนฤดูฝนทุกปี")


BUILDERS = {
    "concentration": _f_concentration, "severity": _f_severity, "missing": _f_missing, "agri": _f_agri,
    "structure": _f_structure, "money": _f_money, "outliers": _f_outliers, "domain": _f_domain,
    "corr": _f_corr, "ab": _f_ab, "robust": _f_robust, "region": _f_region, "season": _f_season,
}
ORDER = list(BUILDERS)


def build(keys: list) -> list:
    """คืนรายการ finding (dict พร้อมส่งให้ ui.findings) ตามคีย์ที่ขอ ข้ามข้อที่ข้อมูลไม่รองรับ"""
    c = context()
    out = []
    for k in keys:
        f = BUILDERS[k](c)
        if f:
            out.append(f)
    return out


def ranked() -> list:
    """ทุกข้อค้นพบ เรียงตามผลกระทบ x ความมั่นใจ (มากไปน้อย) ใช้ในหน้า ปัญหาและแนวทาง"""
    items = build(ORDER)
    return sorted(items, key=lambda f: -(LV.get(f["impact"], 1) * LV.get(f["certainty"], 1)))
