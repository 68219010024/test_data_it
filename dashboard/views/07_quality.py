"""หน้า: คุณภาพข้อมูล — ข้อมูลนี้เชื่อได้แค่ไหน (6 แท็บ: คะแนนรายปี ครบถ้วน ถูกต้อง สอดคล้อง ทันสมัย ก่อน-หลัง)"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current, plotly_layout
import plotly.graph_objects as go

PAGE = "คุณภาพข้อมูล"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)
st.markdown("# คุณภาพข้อมูล")
st.markdown("ตรวจ 4 ด้านตามหลักคุณภาพข้อมูล คือ ครบถ้วน ถูกต้อง สอดคล้อง ทันสมัย พร้อมตัวชี้วัดรายปีและรายไฟล์")
ui.filters(PAGE)

qual = D.table("data_quality_summary", "final")
blank = D.table("missing_province_level", "clean")
mz = D.table("missing_zero_report", "clean")
money_col = D.table("money_column_check", "clean")
ba = D.table("before_after", "clean")
si = D.table("structure_issues", "clean")
grid = D.table("reconciliation_grid", "clean")
meta = D.table("sheet_meta", "clean")
cons = D.table("consistency_report", "clean")
tconv = D.table("type_conversion_before_after", "clean")
rng = D.table("range_check", "clean")
drc = D.table("domain_rule_check", "clean")
rawf = D.table("raw_files", "clean")
clog = D.table("cleaning_log", "clean")
sub66 = D.table("agri_2566_subcategories", "clean")
agri_lim = D.table("agri_definition_limit", "clean")
m = D.master()
Y = M.yearly(m)
c = current()
ctx = F.context()

b67 = blank[blank["ปี พ.ศ."] == 2567]
n_blank = int(b67["จังหวัดที่ไม่มีตัวเลขผู้ได้รับผลกระทบเลย"].iloc[0]) if len(b67) else 0
n_prov67 = int(b67["จังหวัดที่มีบันทึก"].iloc[0]) if len(b67) else 0
row_blank = mz[(mz["ปี พ.ศ."] == 2567) & (mz["ตัวชี้วัด"] == "ผู้ได้รับผลกระทบ (คน)")]
pct_row = float(row_blank["ค่าว่าง (%)"].iloc[0]) if len(row_blank) else 0.0

# ---------------------------------------------------------------- คำถาม-คำตอบสั้น + การ์ดตัวเลขหลัก (คำนวณจากตาราง clean_output)
def _int(x) -> int:
    try:
        return int(str(x).replace(",", "").strip())
    except ValueError:
        return 0


_struct_cols = ["แถวรวมที่ต้องตัด", "แถวหัวคอลัมน์ซ้ำ", "แถวหมายเหตุ/ว่าง", "แถวข้อมูลซ้ำทั้งแถว",
                "เซลล์ตัวเลขที่เก็บเป็นข้อความ", "เซลล์ที่แปลงเป็นตัวเลขไม่ได้", "ช่องจังหวัดเป็นช่องว่างตัวอักษร"]
_n_struct = int(sum(1 for k in _struct_cols if k in si.columns and si[k].sum() > 0)) if len(si) else 0
_n_rule = int((drc["แถวที่เข้าข่าย"] > 0).sum()) if len(drc) else 0
_n_miss = 1 if n_blank > 0 else 0
_n_def = 1 if len(sub66) else 0
_n_issue = _n_struct + _n_rule + _n_miss + _n_def
if len(clog):
    _raw_rows = int(clog["rows_before"].iloc[0])
    _used_rows = int(clog[clog["step"].str.startswith("ขั้น 3")]["rows_after"].iloc[0])         if clog["step"].str.startswith("ขั้น 3").any() else int(clog["rows_after"].iloc[0])
    _cut_rows = int(clog["rows_changed"].iloc[0])
else:
    _raw_rows, _used_rows, _cut_rows = 0, 0, 0
# แถวซ้ำทุกคอลัมน์ในไฟล์ดิบที่ตัดออก (นับเฉพาะส่วนที่เป็นแถวข้อมูล ไม่รวมแถวรวม/หมายเหตุ)
_deleted = int(si["แถวข้อมูลซ้ำทั้งแถว"].sum()) if len(si) and "แถวข้อมูลซ้ำทั้งแถว" in si.columns else 0
_cells = grid.drop(columns="ปี พ.ศ.").values.ravel().tolist() if len(grid) else []
_n_cmp = sum(1 for v in _cells if not str(v).startswith("ไม่มี"))
_n_ok = sum(1 for v in _cells if str(v).startswith("ตรง"))   # ตรงทันที + ตรงหลังบวกแถวซ้ำที่ตัดคืน
_recon_ok = _n_cmp > 0 and _n_ok == _n_cmp
ui.brief(
    "ข้อมูลพร้อมใช้แค่ไหน ตรวจพบอะไร จัดการอย่างไร",
    (f"<b>พร้อมใช้</b>: พบปัญหา {_n_issue} ข้อ แก้ด้วยการ{ui.term('ติดธง')} และแปลงชนิดข้อมูล "
     f"ตัด {_cut_rows:,} แถวที่ไม่ใช่ข้อมูลจริงหรือซ้ำ (รวมแถวซ้ำทุกคอลัมน์ {_deleted:,} แถว) มีรายการทุกแถวในหน้า ก่อน-หลังทำความสะอาด "
     f"ยอดรวมก่อน-หลังตรงกัน {_n_ok} จาก {_n_cmp} ช่องที่เทียบได้"
     f"{'' if _recon_ok else ' (มีช่องที่ไม่ตรง ต้องตรวจ)'} "
     f"ยกเว้นปี 2567 ที่ {n_blank} จังหวัดไม่มีตัวเลข จึงใช้พร้อมป้ายข้อจำกัด"),
    [("เด่น", "ตัดเฉพาะแถวที่ไม่ใช่ข้อมูลจริง",
      f"อ่านครบ {_raw_rows:,} แถวจากไฟล์ดิบ ตัดแถวรวม หมายเหตุ และแถวซ้ำทุกคอลัมน์ {_cut_rows:,} แถว "
      f"ค่าที่น่าสงสัยใช้วิธี{ui.term('ติดธง')} แทนการลบ", "ตรวจความถูกต้อง"),
     ("ต้องระวัง", f"ปี 2567 ขาด {n_blank} จังหวัด / นิยามเกษตรเปลี่ยน",
      f"{n_blank} จาก {n_prov67} จังหวัดไม่มีตัวเลขผู้ได้รับผลกระทบ และพื้นที่เกษตรปี 2566 เป็นต้นไปรวมหมวด อื่น ๆ "
      "เทียบกับปีก่อนหน้าตรง ๆ ไม่ได้", "ข้อมูลที่ไม่มี"),
     ("ควรทำ", "รันการทดสอบสอดคล้องทุกครั้งที่อัปเดต",
      f"{ui.term('กระทบยอด')}ทุกปีที่มีแถวรวม และตรวจกฎความสมเหตุสมผลก่อนเผยแพร่ตัวเลขชุดใหม่", "ปัญหาและแนวทาง")],
    tag="คำนวณ")
ui.kpis([
    dict(label="แถวในไฟล์ดิบ", value=ui.num(_raw_rows), unit="แถว", tag="คำนวณ",
         compare=f"จาก {len(rawf) if len(rawf) else 7} ไฟล์ Excel ปี 2562-2568", color="water"),
    dict(label="แถวที่ใช้วิเคราะห์", value=ui.num(len(m)), unit=f"{ui.term('จังหวัด-ปี')}", tag="คำนวณ",
         compare=f"ยุบจากแถวรายละเอียด {_used_rows:,} แถว", color="teal"),
    dict(label="ปัญหาที่พบ", value=ui.num(_n_issue), unit="ข้อ", tag="คำนวณ",
         compare=f"โครงสร้างไฟล์ {_n_struct} · กฎความสมเหตุสมผล {_n_rule} · ค่าว่าง {_n_miss} · นิยามเปลี่ยน {_n_def}",
         color="amber"),
    dict(label="แถวที่ตัดทิ้ง", value=ui.num(_cut_rows), unit="แถว", tag="คำนวณ",
         compare=f"รวมแถวซ้ำทุกคอลัมน์ {_deleted:,} แถว · ที่เหลือคือแถวรวมและหมายเหตุ", color="danger" if _cut_rows else "violet"),
], per_row=4)

ui.question("ข้อมูลชุดนี้เชื่อได้แค่ไหน",
            f"ปี 2567 แถวรายหมู่บ้านไม่มีตัวเลขผู้ได้รับผลกระทบ {pct_row}% "
            f"และระดับจังหวัด {n_blank} จาก {n_prov67} จังหวัดไม่มีตัวเลขเลย ส่วนปีอื่นมีตัวเลขครบทุกจังหวัด "
            f"และยอดที่นับตรงกับแถวรวมของไฟล์ทุกช่องที่เทียบได้")


def verdict(v: float) -> str:
    """เกณฑ์ผ่าน/ระวัง/ไม่ผ่านของร้อยละความครบถ้วน (เกณฑ์ที่ทีมตั้งเอง)"""
    return "ผ่าน" if v >= 95 else "ระวัง" if v >= 70 else "ไม่ผ่าน"


tabs = st.tabs(["ภาพรวมคะแนนรายปี", "ครบถ้วน", "ถูกต้อง", "สอดคล้อง", "ทันสมัยและที่มา", "ก่อนและหลังทำความสะอาด",
                "การกระจายของข้อมูล"])

# ======================================================================== แท็บ 0: ภาพรวมคะแนนรายปี
with tabs[0]:
    st.markdown("## คุณภาพข้อมูล 4 ด้าน (สรุป)")
    ui.table(qual, height=330)
    ui.download(qual, "คุณภาพข้อมูล4ด้าน")
    st.caption("ความครบถ้วนรายงาน 2 ระดับ เพราะหนึ่งจังหวัดมีหลายแถวในไฟล์ดิบ "
               "ขอแค่แถวใดแถวหนึ่งมีตัวเลขก็รวมยอดของจังหวัดนั้นได้")

    st.markdown("## ตารางตัวชี้วัดรายปี")
    rows = []
    for y in D.YEARS:
        fill_row = 100 - mz[mz["ปี พ.ศ."] == y]["ค่าว่าง (%)"].mean()
        fill_prov = Y.loc[y, "n_people"] / Y.loc[y, "n_rec"] * 100
        g = grid[grid["ปี พ.ศ."] == y].drop(columns="ปี พ.ศ.").iloc[0].tolist() if len(grid) else []
        ok = sum(1 for v in g if v == "ตรง")
        recon = f"ตรง {ok} จาก 4 ช่อง ผ่าน" if g and all(v == "ตรง" for v in g) else (
            "ไม่มียอดรวมให้เทียบ" if g and all(str(v).startswith("ไม่มี") for v in g) else "ตรวจไม่ครบ ระวัง")
        s = si[si["ปี พ.ศ."] == y].iloc[0] if len(si) else None
        flagged = int(m[m["year"] == y]["flag_domain"].sum())
        src = int(m[m["year"] == y]["rows_src"].sum())
        rows.append({
            "ปี พ.ศ.": y,
            "ครบถ้วน ระดับแถวดิบ": f"{fill_row:.1f}% {verdict(fill_row)}",
            "ครบถ้วน ระดับจังหวัด": f"{fill_prov:.1f}% {verdict(fill_prov)}",
            "กระทบยอดกับแถวรวมของไฟล์": recon,
            "แถวรวมที่ต้องตัด": int(s["แถวรวมที่ต้องตัด"]) if s is not None else 0,
            "ตัวเลขเก็บเป็นข้อความ (เซลล์)": int(s["เซลล์ตัวเลขที่เก็บเป็นข้อความ"]) if s is not None else 0,
            "แถวติดธงกฎความสมเหตุสมผล": f"{flagged:,} ({flagged / src * 100:.1f}%)" if src else "-",
        })
    sc = pd.DataFrame(rows)
    ui.table(sc, height=330)
    ui.download(sc, "ตัวชี้วัดคุณภาพรายปี")
    st.caption("เกณฑ์ผ่าน ≥ 95% · ระวัง 70-95% · ไม่ผ่าน < 70% เป็นเกณฑ์ที่ทีมตั้งเอง ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ "
               "· ทีมไม่รวมเป็นคะแนนเดียว เพราะน้ำหนักจะเป็นการตั้งเองที่อธิบายไม่ได้")

    fp = [Y.loc[y, "n_people"] / Y.loc[y, "n_rec"] * 100 for y in D.YEARS]
    ui.explain(
        what=f"ปี 2567 เป็นปีเดียวที่ระดับจังหวัดไม่ผ่าน ({fp[5]:.1f}%) ส่วนปีอื่นครบ 100% ทุกปี "
             f"และ{ui.term('กระทบยอด')}ตรงทุกช่องที่เทียบได้ ปี 2567 ไม่มียอดรวมให้เทียบ",
        so_what="ข้อมูลโดยรวมเชื่อได้ ยกเว้นปี 2567 ที่ต้องอ่านคู่กับคำเตือนเสมอ",
        now_what="ใช้ปี 2567 พร้อมป้ายข้อจำกัด ไม่เติมตัวเลขเอง และเสนอให้เจ้าของข้อมูลกรอก 0 แทนการเว้นว่าง",
        n=len(m), period=D.PERIOD,
        limit="ครบถ้วนระดับแถวดิบต่ำในปี 2567 เพราะข้อมูลเป็นรายหมู่บ้านที่ว่างจำนวนมาก ไม่ได้แปลว่าข้อมูลปีอื่นดีกว่าในทุกมิติ",
    )

# ======================================================================== แท็บ 1: ครบถ้วน
with tabs[1]:
    st.markdown("## ค่าว่าง ค่า 0 และค่ามากกว่า 0 แยกตามปี")
    lab = st.radio("ตัวชี้วัด", list(mz["ตัวชี้วัด"].unique()), horizontal=True, key="q_metric")  # ใช้ชื่อตามตาราง missing_zero_report (ชื่อเกษตรต่างจาก METRIC_TH)
    sel = mz[mz["ตัวชี้วัด"] == lab].sort_values("ปี พ.ศ.")
    st.markdown("**สัดส่วนของแถวต้นทางในแต่ละปี (%)**")
    pct_blank = sel["ค่าว่าง (%)"].tolist()
    pct_zero = sel["ค่าเป็น 0 (%)"].tolist()
    pct_pos = [round(100 - a - b, 1) for a, b in zip(pct_blank, pct_zero)]
    C.show(C.stacked_bars([str(y) for y in sel["ปี พ.ศ."]],
                          {"ค่าว่าง (ไม่ได้รายงาน)": pct_blank, "ค่า 0 (ค่าจริง)": pct_zero, "มากกว่า 0": pct_pos},
                          "ร้อยละของแถวต้นทาง", height=340, colors=[c["muted"], c["water"], c["teal"]]))
    ui.explain(
        what=f"{lab} ปี {int(sel.loc[sel['ค่าว่าง (%)'].idxmax(), 'ปี พ.ศ.'])} ว่างมากที่สุด {sel['ค่าว่าง (%)'].max():.1f}% "
             f"และค่า 0 มากสุด {sel['ค่าเป็น 0 (%)'].max():.1f}% (ปี {int(sel.loc[sel['ค่าเป็น 0 (%)'].idxmax(), 'ปี พ.ศ.'])})",
        so_what="ค่า 0 จำนวนมากเป็นเรื่องปกติของข้อมูลระดับหมู่บ้านและอำเภอ (บางแห่งท่วมแต่ไม่มีผู้เสียชีวิต) ส่วนค่าว่างคือข้อมูลที่ขาด",
        now_what="อ่านค่า 0 เป็นค่าจริง ห้ามตัดทิ้ง และรายงานสัดส่วนค่าว่างกำกับทุกครั้งที่ใช้ยอดรวมของปีที่ว่างมาก",
        n=int(sel["แถวข้อมูล"].sum()), period=D.PERIOD,
        limit="หน่วยเป็นแถวต้นทาง ซึ่งระดับละเอียดต่างกันตามปี (จังหวัด อำเภอ หมู่บ้าน) จึงเทียบ % ข้ามปีตรง ๆ ต้องระวัง",
    )

    st.markdown("## จังหวัดไหนไม่มีตัวเลขในปีไหน")
    z2, t2 = M.presence_matrix(m, D.YEARS)
    t2 = pd.DataFrame(t2, index=z2.index, columns=z2.columns)
    z2 = z2.loc[(z2 < 2).sum(axis=1).sort_values(ascending=False).index]
    t2 = t2.reindex(z2.index)
    only_gap = st.checkbox("แสดงเฉพาะจังหวัดที่ขาดตัวเลขหรือไม่มีบันทึกอย่างน้อย 1 ปี", value=True, key="q_gap_only")
    keep = z2.index[(z2 < 2).any(axis=1)] if only_gap else z2.index
    zz, tt = z2.loc[keep], t2.loc[keep]
    if len(zz):
        C.show(C.heat(zz.values, [str(x) for x in zz.columns], zz.index.tolist(),
                      "2 = มีตัวเลข · 1 = ว่าง · 0 = ไม่มีบันทึก", text=tt.values, height=max(300, 24 * len(zz) + 90),
                      hover="%{y} ปี %{x}<extra></extra>"))
    n_norec = int((z2 == 0).sum().sum()); n_empty = int((z2 == 1).sum().sum())
    st.caption(f"3 สถานะ: ช่องว่าง = จังหวัดมีแถวบันทึกในปีนั้นแต่ไม่มีตัวเลขผู้ได้รับผลกระทบเลย ({n_empty} ช่อง) "
               f"· ช่อง ไม่มีบันทึก = ไฟล์ปีนั้นไม่มีแถวของจังหวัดนี้เลย ({n_norec} ช่อง) "
               "· สองกรณีนี้ต่างกัน ไม่มีบันทึกอาจแปลว่าไม่เกิดเหตุหรือไม่ได้รายงาน ข้อมูลบอกไม่ได้")
    if n_blank:
        names = m[(m["year"] == 2567) & (m["people"].isna())]["province"].tolist()
        st.markdown(f"**{n_blank} จังหวัดที่ไม่มีตัวเลขในปี 2567:** " + " · ".join(names))
    ui.explain(
        what=f"ปี 2567 ขาดมากที่สุด: แถวรายหมู่บ้านว่าง {pct_row}% และ {n_blank} จาก {n_prov67} จังหวัดไม่มีตัวเลขเลย",
        so_what="ยอดรวมปี 2567 ต่ำกว่าความจริง เทียบกับปีอื่นตรง ๆ ไม่ได้",
        now_what="รายงานสัดส่วนค่าว่างกำกับทุกกราฟของปีนั้น และเสนอให้เจ้าของข้อมูลกรอก 0 แทนการเว้นว่าง",
        n=len(m), period=D.PERIOD,
        limit="ค่าว่างแปลว่าไม่ได้กรอก ไม่ได้แปลว่าไม่มีความเสียหาย ส่วนค่า 0 เป็นค่าจริง",
    )

    st.markdown("## ตารางค่าว่างกับค่า 0 ฉบับเต็ม")
    ui.table(mz, height=330)
    ui.download(mz, "ค่าว่างและค่าศูนย์")
    st.caption("ค่า 0 คือค่าจริง เช่นจังหวัดที่ท่วมแต่ไม่มีผู้เสียชีวิต ส่วนค่าว่างคือไม่ได้รายงาน ทีมนับสองอย่างนี้แยกกันทุกปี")

    st.markdown("## ทำไมไม่ใช้คอลัมน์มูลค่าเป็นบาทในไฟล์")
    ui.table(money_col)
    st.caption("ปี 2562 มีจังหวัดกรอกมูลค่าเพียง 23 จาก 60 จังหวัด ปี 2563 เป็น 0 ทั้งคอลัมน์ "
               "และปี 2564-2568 ไม่มีคอลัมน์นี้เลย จึงนำไปขยายผลไม่ได้ "
               "ทีมใช้พื้นที่เสียหายเป็นไร่คูณอัตราเงินช่วยเหลือแทน (ดูหน้า คิดเป็นเงิน)")

# ======================================================================== แท็บ 2: ถูกต้อง
with tabs[2]:
    st.markdown("## กฎความสมเหตุสมผล (ตรวจแล้วติดธง ไม่ลบแถว)")
    ui.table(drc, height=250)
    st.caption(f"แถวที่เข้าข่ายอาจเกิดจากนับแต่ละช่องด้วยนิยามต่างกัน จึงไม่ตัดสินว่าผิดโดยไม่มีหลักฐาน ทีม{ui.term('ติดธง')}และเก็บไว้")
    fl = m.groupby("year").agg(flagged=("flag_domain", "sum"), src=("rows_src", "sum")).reset_index()
    fl["pct"] = fl["flagged"] / fl["src"] * 100
    st.markdown("**แถวต้นทางที่ติดธง แยกตามปี (%)**")
    C.show(C.bars([str(y) for y in fl["year"]], fl["pct"].round(2).tolist(), "ร้อยละของแถวต้นทาง", height=300,
                  color=c["amber"], text_fmt="{:,.1f}%"))
    ui.explain(
        what=f"ปี {int(fl.loc[fl['pct'].idxmax(), 'year'])} มีสัดส่วนแถวติดธงสูงสุด {fl['pct'].max():.1f}% "
             f"รวมทุกปีมีแถวติดธง {int(fl['flagged'].sum()):,} แถว",
        so_what="กฎที่เข้าข่ายมากที่สุดคือครัวเรือนมากกว่าจำนวนคน ซึ่งเกิดได้เมื่อนับด้วยนิยามต่างกัน ไม่ใช่ความผิดพลาดแน่นอน",
        now_what="เก็บค่าเดิมทุกค่า และเสนอเจ้าของข้อมูลกำหนดนิยามการนับแต่ละช่องให้ตรงกัน",
        n=int(fl["src"].sum()), period=D.PERIOD,
        limit="หนึ่งแถวติดธงได้หลายกฎ จึงนับเป็นแถวที่ติดธงอย่างน้อย 1 กฎ ไม่ใช่ผลบวกของกฎ",
    )
    st.markdown("## ช่วงค่าของแต่ละตัวชี้วัด")
    ui.table(rng, height=240)
    st.caption("ไม่พบค่าติดลบ ส่วนค่าสูงผิดปกติดูรายละเอียดที่หน้า ค่าผิดปกติ")
    ui.link("ค่าผิดปกติ", f"ไปหน้าค่าผิดปกติ ({ui.term('IQR')} และผลทดสอบตัดค่าสูง)")
    ui.link("ตรวจความถูกต้อง", "ไปหน้าตรวจความถูกต้อง (กระทบยอด 28 ช่อง)")

# ======================================================================== แท็บ 3: สอดคล้อง
with tabs[3]:
    st.markdown("## ระดับความละเอียดของข้อมูลต่างกันทุกปี")
    ui.table(meta, height=290)
    st.caption("ทีมยุบทุกปีให้เป็นระดับจังหวัดก่อนเทียบกัน แถวรวมของไฟล์ถูกตัดก่อนบวกเพื่อไม่ให้นับซ้ำ")
    st.markdown("## จำนวนจังหวัดที่นับได้ เทียบกับที่ไฟล์เขียนไว้")
    ui.table(cons, height=290)
    st.markdown("## นิยามพื้นที่การเกษตรเปลี่ยนในปี 2566")
    ui.table(agri_lim, height=170)
    if len(sub66):
        st.markdown("**ปี 2566 หมวดย่อยของพื้นที่เกษตร (ไร่) จากชีตรายละเอียดของไฟล์เอง**")
        C.show(C.barh(sub66["หมวดย่อย"].tolist(), sub66["ไร่"].tolist(), "ไร่", height=250,
                      highlight=["อื่น ๆ"], color=c["water"]))
    ui.explain(
        what=f"หมวด อื่น ๆ คิดเป็น {ctx['other_pct']:.1f}% ของพื้นที่เกษตรปี 2566 (แท่งสีเขียว) "
             f"ซึ่งปี 2562-2565 ไม่มีหมวดนี้",
        so_what="ตัวเลขเกษตรตั้งแต่ปี 2566 สูงกว่าโดยนิยาม เทียบกับปี 2562-2565 ตรง ๆ จะเข้าใจผิดว่าเสียหายเพิ่มขึ้น",
        now_what="แยกช่วงปีเวลานำเสนอ ใช้ปี 2562-2566 (นา พืชไร่ พืชสวน) เทียบกัน และติดป้ายกำกับปี 2567-2568",
        n=len(sub66), period="พ.ศ. 2566",
        limit="ปี 2567-2568 ไม่มีชีตรายละเอียด จึงแยกหมวด อื่น ๆ ออกไม่ได้",
    )
    st.markdown("## ตัวเลขเก็บเป็นข้อความ (ปี 2564) ถ้าไม่แปลงจะหายทั้งปี")
    ui.table(tconv, height=290)
    ui.link("ตรวจความถูกต้อง", "ดูแผนผังคอลัมน์ต้นทางถึงมาตรฐานรายปี")

# ======================================================================== แท็บ 4: ทันสมัยและที่มา
with tabs[4]:
    st.markdown("## ที่มาของไฟล์ดิบ 7 ไฟล์")
    ui.table(rawf, height=290)
    st.caption("รหัสตรวจสอบ (SHA256 16 ตัวแรก) ใช้พิสูจน์ว่าไฟล์ที่ใช้คือไฟล์เดียวกับที่ผู้จัดแจก และไฟล์ดิบไม่ถูกแก้ไข")
    asof = qual[qual["ด้าน"].str.contains("ทันสมัย")]
    if len(asof):
        st.markdown("**ความทันสมัย:** " + str(asof["ค่าที่วัดได้"].iloc[0]))
    st.markdown("""
- ไฟล์แต่ละปีเป็นสถิติสรุปรายปี ไม่ใช่ข้อมูลเรียลไทม์ ปีล่าสุดคือ พ.ศ. 2568
- ไฟล์ปี 2562 ระบุวันที่ของข้อมูลไว้ ส่วนไฟล์ปีอื่นไม่ระบุ ทีมจึงรายงานวันที่ข้อมูลเฉพาะที่ไฟล์เขียนไว้
- ข้อเสนอต่อเจ้าของข้อมูล: ระบุวันที่ปรับปรุงข้อมูลในทุกไฟล์
""")
    with st.expander("รายการชีตทั้งหมดในไฟล์ดิบ (30 ชีต)", expanded=not ui.easy()):
        ui.table(D.table("profile_raw", "clean"), height=330)

# ======================================================================== แท็บ 5: ก่อนและหลัง
with tabs[5]:
    st.markdown("## ก่อนและหลังทำความสะอาด")
    ui.table(ba)
    if len(si):
        st.markdown("**แถวที่ตัดออกจากแต่ละปี (ไม่ใช่การลบข้อมูลจริง)**")
        C.show(C.stacked_bars([str(y) for y in si["ปี พ.ศ."]],
                              {"แถวรวมของไฟล์": si["แถวรวมที่ต้องตัด"].tolist(),
                               "แถวหมายเหตุ/ว่าง": si["แถวหมายเหตุ/ว่าง"].tolist(),
                               "แถวซ้ำทุกคอลัมน์": si["แถวข้อมูลซ้ำทั้งแถว"].tolist()},
                              "จำนวนแถวที่ตัด", height=320, colors=[c["amber"], c["muted"], c["danger"]]))
        ui.explain(
            what=f"ตัดแถวรวม แถวหมายเหตุ และแถวซ้ำทุกคอลัมน์รวม {int(si['แถวรวมที่ต้องตัด'].sum() + si['แถวหมายเหตุ/ว่าง'].sum() + si['แถวข้อมูลซ้ำทั้งแถว'].sum()):,} แถว "
                 f"ปี {int(si.loc[si['แถวรวมที่ต้องตัด'].idxmax(), 'ปี พ.ศ.'])} มากสุด",
            so_what="แถวรวมคือตัวเลขเดียวกับที่รวมอยู่ในแถวย่อยแล้ว ถ้าไม่ตัดยอดจะนับซ้ำ",
            now_what="ใช้สะพานกระทบยอดพิสูจน์ว่าการตัดไม่ทำให้ตัวเลขเพี้ยน (หน้า ตรวจความถูกต้อง)",
            n=int(si[["แถวรวมที่ต้องตัด", "แถวหมายเหตุ/ว่าง", "แถวข้อมูลซ้ำทั้งแถว"]].sum().sum()), period=D.PERIOD,
            limit="แถวซ้ำตีความจากการเหมือนกันทุกคอลัมน์ในไฟล์ดิบ ถ้าหน่วยงานรายงานเหตุการณ์เหมือนกันจริงสองครั้ง ยอดจะต่ำไปเล็กน้อย",
        )
    st.markdown("## ประวัติการทำความสะอาด")
    ui.table(clog, height=260)

    ui.how("ทีมทำอะไรกับข้อมูลบ้าง", """
- **ตัดเฉพาะแถวที่ไม่ใช่ข้อมูลจริง** คือแถวรวมของไฟล์ แถวหัวคอลัมน์ซ้ำ แถวหมายเหตุ และแถวที่ซ้ำกันทุกคอลัมน์ในไฟล์ดิบ (เก็บแถวแรก) ทุกแถวที่ตัดมีรายการและเหตุผลในหน้า ก่อน-หลังทำความสะอาด
- แถวรวมของไฟล์คือตัวเลขเดียวกับที่รวมอยู่ในแถวย่อยแล้ว ถ้าไม่ตัดจะนับซ้ำ
- ค่าผิดปกติ **ติดธงไว้ ไม่ลบ** เพราะไม่มีหลักฐานว่าเป็นข้อผิดพลาด (ยอดรวมตรงกับแถวรวมของไฟล์) แต่ทีมยืนยันกับเจ้าของข้อมูลไม่ได้
- ตรวจแล้วว่าชื่อจังหวัดสะกดตรงกันทุกปี จังหวัดที่ขาดบางปีคือไม่มีบันทึกจริง ไม่ใช่สะกดต่าง
""")

# ======================================================================== แท็บ 6: การกระจายของข้อมูล
with tabs[6]:
    st.markdown("## ตัวเลขแต่ละตัวชี้วัดกระจายตัวอย่างไร")
    st.caption("หนึ่งค่า = หนึ่งจังหวัดในหนึ่งปี (จังหวัด-ปี) จากตารางมาตรฐาน ไม่รวมช่องว่าง (ไม่ถือค่าว่างเป็น 0)")
    dist_rows = []
    for k in D.METRICS:
        s_ = m[k]
        v_ = s_.dropna()
        dist_rows.append({
            "ตัวชี้วัด": D.METRIC_TH[k], "มีตัวเลข (จังหวัด-ปี)": int(v_.size), "ว่าง": int(s_.isna().sum()),
            "ค่า 0": int((v_ == 0).sum()), "ต่ำสุด": v_.min(), "Q1": v_.quantile(0.25), "ค่ากลาง": v_.median(),
            "Q3": v_.quantile(0.75), "สูงสุด": v_.max(), "ค่าเฉลี่ย": v_.mean(),
            "ค่าเฉลี่ย / ค่ากลาง (เท่า)": (v_.mean() / v_.median()) if v_.median() else np.nan,
            "ความเบ้ (skewness)": v_.skew(),
        })
    dist = pd.DataFrame(dist_rows)
    ui.table(dist, height=230, fmt={"ค่าเฉลี่ย / ค่ากลาง (เท่า)": "{:.1f}", "ความเบ้ (skewness)": "{:.1f}",
                                    "ค่าเฉลี่ย": "{:,.0f}", "Q1": "{:,.0f}", "Q3": "{:,.0f}", "ค่ากลาง": "{:,.0f}"})
    ui.download(dist, "สถิติการกระจาย")

    dkey = {D.METRIC_TH["people"]: "people", D.METRIC_TH["agri_rai"]: "agri_rai",
            D.METRIC_TH["households"]: "households", D.METRIC_TH["deaths"]: "deaths"}
    dlab = st.radio("เลือกตัวชี้วัด", list(dkey), horizontal=True, key="q_dist_metric")
    dk = dkey[dlab]
    dlog = st.checkbox("ใช้สเกล log (ดูจังหวัดค่าน้อยชัดขึ้น)", value=True, key="q_dist_log")
    vv = m[dk].dropna()
    n_z = int((vv == 0).sum())
    med_, mean_ = float(vv.median()), float(vv.mean())
    ratio = mean_ / med_ if med_ else np.nan
    ui.question(f"{dlab}: จังหวัด-ปีส่วนใหญ่อยู่ระดับไหน",
                f"ค่ากลาง {med_:,.0f} ค่าเฉลี่ย {mean_:,.0f}"
                + (f" (ค่าเฉลี่ยสูงกว่าค่ากลาง {ratio:.1f} เท่า ข้อมูลเบ้ขวา)" if ratio == ratio and ratio > 1.5 else ""))

    # ฮิสโตแกรม
    st.markdown(f"**ฮิสโตแกรม: จำนวนจังหวัด-ปีในแต่ละช่วงค่า ({dlab})**")
    fh = go.Figure()
    if dlog:
        lv_ = np.log10(vv[vv > 0])
        fh.add_trace(go.Histogram(x=lv_, nbinsx=30, marker=dict(color=c["water"], line=dict(color=c["surface"], width=1)),
                                  hovertemplate="%{y} จังหวัด-ปี<extra></extra>"))
        tk = list(range(0, int(np.ceil(lv_.max())) + 1)) if len(lv_) else [0]
        fh.update_xaxes(tickvals=tk, ticktext=[f"{10 ** t:,}" for t in tk], title_text=f"{dlab} สเกล log")
        for val, lab_, col_ in [(med_, "ค่ากลาง", c["teal"]), (mean_, "ค่าเฉลี่ย", c["danger"])]:
            if val > 0:
                fh.add_vline(x=np.log10(val), line_dash="dash", line_color=col_,
                             annotation_text=f"{lab_} {val:,.0f}", annotation_position="top")
    else:
        fh.add_trace(go.Histogram(x=vv, nbinsx=40, marker=dict(color=c["water"], line=dict(color=c["surface"], width=1)),
                                  hovertemplate="%{x}<br>%{y} จังหวัด-ปี<extra></extra>"))
        fh.update_xaxes(title_text=dlab)
        for val, lab_, col_ in [(med_, "ค่ากลาง", c["teal"]), (mean_, "ค่าเฉลี่ย", c["danger"])]:
            fh.add_vline(x=val, line_dash="dash", line_color=col_, annotation_text=f"{lab_} {val:,.0f}",
                         annotation_position="top right")
    fh.update_layout(**plotly_layout(height=360, showlegend=False, margin=dict(l=10, r=10, t=30, b=10)))
    fh.update_yaxes(title_text="จำนวนจังหวัด-ปี")
    C.show(fh)
    ui.explain(
        what=f"กราฟหางยาวไปทางขวา {ui.term('ค่ากลาง')} {med_:,.0f} แต่สูงสุด {vv.max():,.0f} · มีค่า 0 อยู่ {n_z} จังหวัด-ปี",
        so_what="จังหวัดส่วนใหญ่เสียหายไม่มาก มีไม่กี่จังหวัดที่เสียหายมากเป็นพิเศษ ค่าเฉลี่ยจึงสูงกว่าจังหวัดทั่วไป",
        now_what="ใช้ค่ากลางบอกระดับของจังหวัดทั่วไป ใช้ยอดรวมบอกภาระทั้งประเทศ และตรวจค่าสูงที่หน้า ค่าผิดปกติ",
        n=int(vv.size), period=D.PERIOD,
        limit=(f"สเกล log ไม่แสดงค่า 0 ({n_z} จังหวัด-ปี) · " if dlog else "")
              + ("นิยามพื้นที่เกษตรเปลี่ยนตั้งแต่ปี 2566 ค่าปี 2566-2568 สูงกว่าโดยนิยาม" if dk == "agri_rai" else
                 "ปี 2567 มีจังหวัดที่ไม่มีตัวเลข จึงไม่อยู่ในกราฟ"),
    )

    # กล่องรายปี
    st.markdown(f"**กล่องรายปี: การกระจายของ{dlab}ในแต่ละปี**")
    fb = go.Figure()
    new_def = {2566, 2567, 2568} if dk == "agri_rai" else set()
    for y in D.YEARS:
        g_ = m[(m["year"] == y)].dropna(subset=[dk])
        yy_ = g_[dk].where(g_[dk] > 0) if dlog else g_[dk]
        col_ = c["amber"] if y in new_def else c["water"]
        fb.add_trace(go.Box(y=yy_, name=str(y), boxpoints="outliers", customdata=g_["province"],
                            marker=dict(color=col_, size=6), line=dict(color=col_),
                            hovertemplate="%{customdata}<br>%{y:,.0f}<extra>ปี " + str(y) + "</extra>"))
    fb.update_layout(**plotly_layout(height=400, showlegend=False))
    fb.update_xaxes(title_text="ปี พ.ศ.", type="category")
    fb.update_yaxes(title_text=dlab + (" สเกล log" if dlog else ""), type="log" if dlog else "linear")
    C.show(fb)
    med_y = m.groupby("year")[dk].median().reindex(D.YEARS)
    ui.explain(
        what=f"ค่ากลางรายปีสูงสุดปี {int(med_y.idxmax())} ({med_y.max():,.0f}) ต่ำสุดปี {int(med_y.idxmin())} ({med_y.min():,.0f}) "
             "จุดเหนือหนวดคือจังหวัดที่สูงกว่าจังหวัดอื่นในปีเดียวกันมาก"
             + (" · กล่องสีส้มคือปี 2566-2568 ที่นิยามพื้นที่เกษตรเปลี่ยน" if new_def else ""),
        so_what="ทุกปีมีจังหวัดที่สูงโดดออกมา และความกว้างของกล่องต่างกันมากในแต่ละปี "
                "แปลว่าความรุนแรงของน้ำท่วมแต่ละปีไม่เท่ากัน ไม่ใช่ข้อมูลผิดพลาด",
        now_what="เทียบข้ามปีด้วยค่ากลางและกล่อง ไม่ใช่ค่าเฉลี่ยอย่างเดียว"
                 + (" และไม่เทียบพื้นที่เกษตรข้ามช่วงนิยาม" if new_def else ""),
        n=int(m[dk].notna().sum()), period=D.PERIOD,
        limit=("สเกล log ไม่แสดงค่า 0 · " if dlog else "") + "แต่ละปีมีจำนวนจังหวัดที่มีบันทึกไม่เท่ากัน (60-76 จังหวัด)",
    )
    ui.how("อ่านกล่อง (boxplot) อย่างไร", """
- **เส้นกลางกล่อง** = ค่ากลาง (ครึ่งหนึ่งของจังหวัดต่ำกว่านี้)
- **ขอบล่าง-ขอบบนของกล่อง** = Q1 ถึง Q3 คือช่วงที่ครึ่งกลางของจังหวัดอยู่ (IQR)
- **หนวด** ยืดไปถึงค่าที่ยังไม่เกิน 1.5 x IQR จากขอบกล่อง · **จุด** ที่อยู่นอกหนวด = ค่าผิดปกติตามเกณฑ์ IQR
- **ความเบ้ (skewness)** มากกว่า 1 = หางยาวไปทางขวามาก (ค่าสูงไม่กี่ค่าดึงค่าเฉลี่ย)
""")
    ui.link("ค่าผิดปกติ", "ไปหน้าค่าผิดปกติ (รายชื่อจังหวัดที่อยู่นอกหนวด)")

ui.findings(F.build(["missing", "structure", "agri", "domain"]))
