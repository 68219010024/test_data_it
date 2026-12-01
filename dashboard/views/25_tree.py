"""หน้า 25: แผนผังความเสียหาย (ต้นไม้แนวนอน ตามชุดออกแบบ หน้า "ต้นไม้กำไร")

ต้นไม้ 3 แบบ ตัวเลขทุกตัวคำนวณจากตารางมาตรฐานตอนเปิดหน้า
  1) ความเสียหายสะสม แตกเป็น ภาค -> จังหวัดที่หนักสุดของภาค (เลือกตัวชี้วัดได้)
  2) ทำไมปีนั้นหนัก: ยอดรวม = จำนวนจังหวัดที่มีตัวเลข x เฉลี่ยต่อจังหวัด (เทียบปีอ้างอิง)
  3) เงินช่วยเหลือภาคเกษตร (ค่าประมาณ) แตกตามชนิดพืช = ไร่ x อัตรา
"""
import numpy as np
import pandas as pd
import streamlit as st

from core import data as D
from core import findings as F
from core import metrics as M
from core import ui

PAGE = "แผนผังความเสียหาย"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

ctx = F.context()
m, Y, P = ctx["M"], ctx["Y"], ctx["P"]
reg = D.table("province_region", "final")
S, _cut = M.groups(m)
GROUP_OF = dict(zip(S["province"], S["group"]))
GCOL = {"ซ้ำซากและรุนแรง": "danger", "ซ้ำซากแต่ความรุนแรงต่ำ": "amber",
        "นาน ๆ ครั้งแต่รุนแรง": "water", "ความเสี่ยงต่ำ": "muted"}

ui.hero(
    kicker=f"แผนผังความเสียหาย · {D.PERIOD}",
    lead=(f"ผู้ได้รับผลกระทบ {P['people'].sum() / 1e6:,.2f} ล้านคน-ครั้ง มาจากไหน: "
          f"แตกจากทั้งประเทศ → ภาค → จังหวัด ให้เห็นในภาพเดียวว่าก้อนใหญ่อยู่ตรงไหน"),
    sub="อ่านจากซ้ายไปขวา · กล่องแต่ละกล่องบอกยอดและสัดส่วนของกล่องแม่ · จุดสีบอกกลุ่มความเสี่ยงของจังหวัด",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น (ผู้ได้รับผลกระทบสะสม)
_pv = m.groupby("province")["people"].sum(min_count=1).rename("v").reset_index()
_pv = _pv.merge(reg[["province", "region"]], on="province", how="left") if len(reg) else _pv.assign(region=None)
_pv["region"] = _pv["region"].fillna("ไม่ระบุภาค")
_tot = float(_pv["v"].sum())
_rg = _pv[~_pv["region"].astype(str).str.startswith("ไม่")].groupby("region")["v"].sum().sort_values(ascending=False)
_tp = _pv.sort_values("v", ascending=False).iloc[0]
_red = _pv[_pv["province"].map(GROUP_OF) == "ซ้ำซากและรุนแรง"]["v"].sum()
_mo = ctx["money_main"]
ui.brief(
    "ผู้ได้รับผลกระทบทั้งประเทศ มาจากภาคไหนและจังหวัดไหน",
    (f"ภาค{_rg.index[0]} มีสัดส่วนมากที่สุด {_rg.iloc[0] / _tot * 100:.1f}% ของ {_tot / 1e6:,.2f} ล้านคน-ครั้ง "
     if len(_rg) and _tot else "")
    + f"จังหวัดเดียวที่ใหญ่ที่สุดคือ {_tp['province']} ({_tp['v'] / _tot * 100:.1f}%)",
    [("เด่น", f"กล่องแดง {ctx['g_n']} จังหวัด",
      f"กลุ่มซ้ำซากและรุนแรงรวมกัน {_red / _tot * 100:.1f}% ของผู้ได้รับผลกระทบทั้งประเทศ" if _tot else "",
      "จังหวัดซ้ำซาก"),
     ("ต้องระวัง", "ยอดเป็นคน-ครั้ง และยังไม่หารประชากร",
      f"ปี 2567 มี {ctx['n_blank67']} จังหวัดไม่มีตัวเลข · เงินช่วยเหลือ {_mo / 1e6:,.0f} ล้านบาท/ปี "
      f"เป็น{ui.term('ค่าประมาณขั้นสูง')}", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", f"เริ่มวางแผนจากภาค{_rg.index[0]}" if len(_rg) else "เริ่มจากจังหวัดกล่องแดง",
      "วางคลังสำรองระดับภาคก่อน แล้วไล่จังหวัดกล่องแดงตามลำดับในต้นไม้", "วิเคราะห์ตามกลุ่มและภาค")],
    tag="คำนวณ")

LEG_GROUP = [(GCOL[g], g) for g in GCOL] + [("deep2", "ภาค / ยอดรวม")]


def share_txt(v, tot):
    return f"{v / tot * 100:,.1f}%" if tot else "-"


# ================================================================ 1) ประเทศ -> ภาค -> จังหวัด
st.markdown("## 1) ความเสียหายสะสม 7 ปี มาจากภาคไหน จังหวัดไหน")
c1, c2 = st.columns([2, 1])
METRIC_LAB = {"people": ("ผู้ได้รับผลกระทบ", "คน-ครั้ง"), "households": ("ครัวเรือนที่ได้รับผลกระทบ", "ครัวเรือน-ครั้ง"),
              "deaths": ("ผู้เสียชีวิต", "คน"), "agri_rai": ("พื้นที่เกษตรเสียหาย", "ไร่")}
metric = c1.radio("ตัวชี้วัด", list(METRIC_LAB), format_func=lambda k: METRIC_LAB[k][0], horizontal=True, key="tr_metric")
top_n = c2.slider("จังหวัดที่แสดงต่อภาค", 1, 5, 3, key="tr_topn")
lab, unit = METRIC_LAB[metric]

pv = m.groupby("province")[metric].sum(min_count=1).rename("v").reset_index()
pv = pv.merge(reg[["province", "region"]], on="province", how="left")
pv["region"] = pv["region"].fillna("ไม่ระบุภาค")
tot = float(pv["v"].sum())
rg = pv.groupby("region")["v"].sum(min_count=1).sort_values(ascending=False)

kids = []
for r_name, r_val in rg.items():
    sub = pv[pv["region"] == r_name].dropna(subset=["v"]).sort_values("v", ascending=False)
    prov_nodes = []
    for _, row in sub.head(top_n).iterrows():
        g = GROUP_OF.get(row["province"], "ความเสี่ยงต่ำ")
        prov_nodes.append(dict(label=row["province"], value=f"{row['v']:,.0f} {unit} · {share_txt(row['v'], r_val)} ของภาค",
                               sub=f"{share_txt(row['v'], tot)} ของประเทศ · {g}", color=GCOL.get(g, "water")))
    rest = sub.iloc[top_n:]
    if len(rest):
        prov_nodes.append(dict(label=f"อีก {len(rest)} จังหวัด", value=f"{rest['v'].sum():,.0f} {unit} · "
                                                                       f"{share_txt(rest['v'].sum(), r_val)} ของภาค",
                               color="muted"))
    n_prov = int(pv[pv["region"] == r_name]["province"].nunique())
    kids.append(dict(label=f"ภาค{r_name}" if not r_name.startswith("ไม่") else r_name,
                     value=f"{r_val:,.0f} {unit} · {share_txt(r_val, tot)}",
                     sub=f"{n_prov} จังหวัด · เฉลี่ย {r_val / n_prov:,.0f} ต่อจังหวัด" if n_prov else "",
                     color="deep2", children=prov_nodes))
root = dict(label=f"{lab}รวมทั้งประเทศ", value=f"{tot:,.0f} {unit} · 100%",
            sub=f"{D.PERIOD} · {pv['province'].nunique()} จังหวัด", color="water", children=kids)
ui.htree(root, LEG_GROUP)

top_r = rg.index[0]
top_p = pv.sort_values("v", ascending=False).iloc[0]
ui.explain(
    what=f"ภาค{top_r} มีสัดส่วนมากที่สุด {share_txt(rg.iloc[0], tot)} ของ{lab}ทั้งประเทศ "
         f"จังหวัดที่ใหญ่ที่สุดคือ {top_p['province']} ({share_txt(top_p['v'], tot)})",
    so_what="กล่องสีแดงคือจังหวัดกลุ่มซ้ำซากและรุนแรง ถ้ากล่องแดงกองอยู่ในภาคเดียว แปลว่าวางคลังสำรองและทีมกู้ภัยระดับภาคได้คุ้ม",
    now_what=f"เริ่มวางแผนจากภาค{top_r} และจังหวัดกล่องแดงก่อน แล้วไล่ไปภาคถัดไปตามลำดับในต้นไม้",
    n=len(pv), period=D.PERIOD,
    limit="ภาคมาจากไฟล์ปี 2567-2568 ของกรม (2 จังหวัดทีมใส่เองตามจังหวัดข้างเคียง) · ยอดเป็นแบบนับซ้ำรายปี "
          "· ค่าว่างไม่นับเป็น 0",
)

# ================================================================ 2) ทำไมปีนั้นหนัก
st.markdown("## 2) ทำไมปีนั้นหนัก: ท่วมกว้างขึ้น หรือท่วมหนักขึ้น")
ui.formula([("ผู้ได้รับผลกระทบรวมทั้งปี", "ยอดของปีนั้น"),
            ("จำนวนจังหวัดที่มีตัวเลข", "ท่วมกว้างแค่ไหน"),
            ("เฉลี่ยต่อจังหวัด", "ท่วมหนักแค่ไหน")], ["=", "x"])
yrs = [int(y) for y in Y.index]
d1, d2 = st.columns(2)
y_sel = d1.selectbox("ปีที่ต้องการอธิบาย", yrs, index=len(yrs) - 1, key="tr_year")
ref_default = M.ref_complete_year(Y, y_sel) if y_sel > yrs[0] else yrs[0]
ref_opts = [y for y in yrs if y != y_sel]
y_ref = d2.selectbox("เทียบกับปี (ค่าเริ่มต้น = ปีล่าสุดที่ข้อมูลครบก่อนหน้า)", ref_opts,
                     index=ref_opts.index(ref_default) if ref_default in ref_opts else 0, key="tr_ref")


def chg(a, b):
    if not b or b != b:
        return "-"
    p = (a / b - 1) * 100
    return f"{'+' if p >= 0 else ''}{p:,.0f}% เทียบปี {y_ref}"


def col_of(a, b):
    return "danger" if (b and a > b * 1.1) else "teal" if (b and a < b * 0.9) else "muted"


ys, yr_ = Y.loc[y_sel], Y.loc[y_ref]
n_s, n_r = float(ys["n_people"]), float(yr_["n_people"])
pp_s, pp_r = float(ys["per_prov_people"]), float(yr_["per_prov_people"])
big_s, big_r = int(ys["n_over_big"]), int(yr_["n_over_big"])
g = m[(m["year"] == y_sel)].dropna(subset=["people"]).sort_values("people", ascending=False)
top5 = g.head(5)
tree2 = dict(
    label=f"ผู้ได้รับผลกระทบปี {y_sel}", value=f"{ys['people']:,.0f} คน",
    sub=chg(ys["people"], yr_["people"]), color=col_of(ys["people"], yr_["people"]),
    children=[
        dict(label="จำนวนจังหวัดที่มีตัวเลข (ท่วมกว้าง)", value=f"{n_s:,.0f} จังหวัด",
             sub=chg(n_s, n_r) + (f" · มีบันทึก {int(ys['n_rec'])} จังหวัด" if int(ys["n_rec"]) != int(n_s) else ""),
             color=col_of(n_s, n_r),
             children=[dict(label="จังหวัดที่ท่วมหนัก", value=f"{big_s} จังหวัด",
                            sub=f"เกิน {M.BIG_PEOPLE:,} คน (เกณฑ์ที่ทีมตั้งเอง) · ปี {y_ref}: {big_r}",
                            color=col_of(big_s, big_r)),
                       dict(label="จังหวัดที่เหลือ", value=f"{int(n_s) - big_s} จังหวัด", color="muted")]),
        dict(label="เฉลี่ยต่อจังหวัด (ท่วมหนัก)", value=f"{pp_s:,.0f} คน/จังหวัด", sub=chg(pp_s, pp_r),
             color=col_of(pp_s, pp_r),
             children=[dict(label=f"5 จังหวัดแรกของปี", value=f"{top5['people'].sum():,.0f} คน",
                            sub=f"{share_txt(top5['people'].sum(), ys['people'])} ของปี · " + ", ".join(top5["province"]),
                            color="amber"),
                       dict(label="จังหวัดที่เหลือ", value=f"{g['people'].iloc[5:].sum():,.0f} คน",
                            sub=f"{share_txt(g['people'].iloc[5:].sum(), ys['people'])} ของปี", color="muted")]),
    ])
ui.htree(tree2, [("danger", "เพิ่มขึ้นเกิน 10%"), ("teal", "ลดลงเกิน 10%"), ("muted", "ใกล้เคียงเดิม")])
wide = n_s / n_r - 1 if n_r else np.nan
deep = pp_s / pp_r - 1 if pp_r else np.nan
driver = "ท่วมหนักขึ้นต่อจังหวัด" if abs(deep) > abs(wide) else "ท่วมกว้างขึ้น (จังหวัดมากขึ้น)"
ui.explain(
    what=f"ปี {y_sel} เทียบปี {y_ref}: จำนวนจังหวัดเปลี่ยน {wide * 100:+.0f}% แต่เฉลี่ยต่อจังหวัดเปลี่ยน {deep * 100:+.0f}%",
    so_what=f"ยอดรวมเปลี่ยนเพราะ{driver}เป็นหลัก",
    now_what="ถ้าหนักขึ้นต่อจังหวัด ควรลงทุนโครงสร้างในจังหวัดหลัก ถ้ากว้างขึ้น ควรขยายระบบเตือนภัยให้ครอบคลุมจังหวัดใหม่",
    n=int(ys["n_rec"]), period=f"ปี {y_ref} และ {y_sel}",
    limit="ปี 2567 มี 17 จังหวัดที่มีบันทึกแต่ไม่มีตัวเลข จำนวนจังหวัดปีนั้นจึงต่ำกว่าความจริง "
          "ค่าเริ่มต้นจึงเทียบกับปีล่าสุดที่ข้อมูลครบ",
)

# ================================================================ 3) เงินช่วยเหลือภาคเกษตร
st.markdown("## 3) เงินช่วยเหลือภาคเกษตร (ค่าประมาณ) แตกตามชนิดพืช")
crop = D.table("agri_by_crop", "final")
crop = crop[crop["province"].isin(D.province_list()) & crop["year"].isin(M.COMPARABLE_AGRI)]
yrs_c = M.COMPARABLE_AGRI
cy = crop.groupby("year")[["rice_rai", "field_rai", "orchard_rai"]].sum(min_count=1)
avg_rai = cy.mean()
names = [("rice_rai", "นาข้าว", 0), ("field_rai", "พืชไร่และพืชผัก", 1), ("orchard_rai", "ไม้ผลและไม้ยืนต้น", 2)]
baht = {k: float(avg_rai[k]) * M.RATE_OLD[i] for k, _, i in names}
tot_b = sum(baht.values())
mp = M.money_by_province(M.RATE_OLD, crop) / len(yrs_c)
top3 = mp.sort_values(ascending=False).head(3)
tree3 = dict(
    label="เงินช่วยเหลือเกษตรเฉลี่ยต่อปี", value=f"{tot_b / 1e6:,.0f} ล้านบาท",
    sub=f"{ui.term('ค่าประมาณขั้นสูง')} · เฉลี่ยปี {yrs_c[0]}-{yrs_c[-1]} · อัตราเดิม", color="amber",
    children=[dict(label=nm, value=f"{baht[k] / 1e6:,.0f} ล้านบาท · {share_txt(baht[k], tot_b)}",
                   sub=f"{avg_rai[k]:,.0f} ไร่/ปี x {M.RATE_OLD[i]:,} บาท/ไร่", color="amber" if i == 0 else "water",
                   children=[]) for k, nm, i in names]
    + [dict(label="จังหวัดที่เงินสูงสุด 3 อันดับ", value=f"{top3.sum() / 1e6:,.0f} ล้านบาท/ปี",
            sub=f"{share_txt(top3.sum(), mp.sum())} ของทั้งหมด", color="danger",
            children=[dict(label=p, value=f"{v / 1e6:,.0f} ล้านบาท/ปี",
                           sub=GROUP_OF.get(p, ""), color=GCOL.get(GROUP_OF.get(p, ""), "water"))
                      for p, v in top3.items()])])
ui.htree(tree3, [("amber", "ค่าประมาณ (ไม่ใช่ยอดจ่ายจริง)"), ("danger", "ซ้ำซากและรุนแรง")])
big_k = max(baht, key=baht.get)
ui.explain(
    what=f"{dict((k, n) for k, n, _ in names)[big_k]} คิดเป็น {share_txt(baht[big_k], tot_b)} ของเงินช่วยเหลือโดยประมาณ "
         f"และ 3 จังหวัดแรก ({', '.join(top3.index)}) รวมกัน {share_txt(top3.sum(), mp.sum())}",
    so_what="ถ้าลดพื้นที่นาข้าวที่ถูกน้ำท่วมซ้ำได้ จะลดเงินช่วยเหลือได้มากที่สุดต่อไร่ที่ป้องกัน",
    now_what="จับคู่โครงการป้องกัน (คันกั้นน้ำ แก้มลิง ปรับปฏิทินปลูก) กับจังหวัดที่นาข้าวเสียหายซ้ำ",
    n=len(crop), period=f"ปี {yrs_c[0]}-{yrs_c[-1]}",
    limit=f"อัตราบาทต่อไร่อ้างตามข่าว ไม่มีเพดานต่อราย จึงเป็น{ui.term('ค่าประมาณขั้นสูง')} · ปี 2567-2568 ไฟล์ไม่แยกชนิดพืชจึงไม่นำมาคิด",
)

ui.how("วิธีอ่านและสร้างแผนผังนี้", """
- ราก (ซ้ายสุด) คือยอดรวม แตกกิ่งไปทางขวา ผลรวมของกล่องลูกเท่ากับกล่องแม่ (ยกเว้นต้นไม้ที่ 2 ซึ่งเป็นการคูณ)
- ตัวเลขทุกกล่องคำนวณจาก `final/master_province_year.csv`, `province_region.csv` และ `agri_by_crop.csv` ตอนเปิดหน้า
- สีของจุด: จังหวัดใช้สีกลุ่มความเสี่ยง (ความถี่ x ความรุนแรง, เกณฑ์ที่ทีมตั้งเอง) ส่วนต้นไม้ที่ 2 ใช้สีตามทิศทางการเปลี่ยนแปลง
- ค่าว่างไม่นับเป็น 0 (ใช้ผลรวมที่ต้องมีค่าอย่างน้อย 1 ตัว)
""")
ui.findings(F.build(["concentration", "severity", "money"]))
