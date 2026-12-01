"""หน้า 23: ข้อมูลที่ไม่มี (ใช้ข้อมูลครบ 7 ปีเสมอ)

1) ค่าว่างอยู่ตรงไหน (ตัวชี้วัด x ปี, จังหวัด x ปี 3 สถานะ)
2) ค่าว่าง ค่า 0 และไม่มีบันทึก ต่างกันอย่างไร
3) ผลต่อยอดรวม (ปี 2567)
4) ข้อมูลที่ชุดนี้ไม่มี แต่ควรมี
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import charts as C
from core import data as D
from core import findings as F
from core import metrics as M
from core import ui
from core.theme import current, plotly_layout

PAGE = "ข้อมูลที่ไม่มี"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

m = D.master()
c = current()
mz = D.table("missing_zero_report", "clean")
mpl = D.table("missing_province_level", "clean")
money_col = D.table("money_column_check", "clean")
season = D.table("season_month_year", "final")
region = D.table("province_region", "final")
crop = D.table("agri_by_crop", "final")
Y = M.yearly(m)

# ---------------------------------------------------------------- ตัวเลขหลัก
blank_cells = int(m[D.METRICS].isna().sum().sum())
all_cells = int(m[D.METRICS].size)
blank_by_year = m[D.METRICS].isna().groupby(m["year"]).sum().reindex(D.YEARS)
worst_y = int(blank_by_year.sum(axis=1).idxmax())
n_blank67 = int(Y.loc[2567, "n_rec"] - Y.loc[2567, "n_people"]) if 2567 in Y.index else 0
n_rec67 = int(Y.loc[2567, "n_rec"]) if 2567 in Y.index else 0

ui.hero(
    kicker=f"ข้อมูลที่ไม่มี · {D.PERIOD}",
    lead=(f"ระดับจังหวัดมีช่องว่าง {blank_cells} จาก {all_cells:,} ช่อง ({blank_cells / all_cells * 100:.1f}%) "
          f"แต่กระจุกอยู่ที่ปี {worst_y} ซึ่ง {n_blank67} จาก {n_rec67} จังหวัดไม่มีตัวเลขผู้ได้รับผลกระทบเลย"),
    sub="ค่าว่าง ไม่เท่ากับ 0 · ทีมไม่เติมตัวเลขเอง · ท้ายหน้ามีรายการข้อมูลที่ชุดนี้ไม่มีแต่ควรมี",
)
ui.filters(PAGE)

# ---------------------------------------------------------------- คำถามของหน้านี้ + คำตอบสั้น
_bp = m[(m["year"] == 2567) & m["people"].isna()]["province"].tolist()
_oth = m[(m["year"] != 2567) & m["province"].isin(_bp)]
_miss = float(_oth.groupby("province")["people"].median().sum(min_count=1)) if len(_oth) else float("nan")
_tot67 = float(Y.loc[2567, "people"]) if 2567 in Y.index else float("nan")
ui.brief(
    "ข้อมูลขาดตรงไหน และทำให้ตัวเลขเพี้ยนแค่ไหน",
    f"ระดับจังหวัดว่าง {blank_cells} จาก {all_cells:,} ช่อง ({blank_cells / all_cells * 100:.1f}%) "
    f"แต่กระจุกที่ปี {worst_y}: {n_blank67} จาก {n_rec67} จังหวัดไม่มีตัวเลขผู้ได้รับผลกระทบ "
    + (f"ยอดปีนั้นอาจขาดไปราว {_miss:,.0f} คน ({_miss / _tot67 * 100:.0f}% ของยอดที่นับได้ เป็นค่าประมาณ)"
       if _tot67 and _miss == _miss else ""),
    [("เด่น", "ปีอื่นข้อมูลเกือบครบ",
      f"นอกจากปี {worst_y} มีช่องว่างเพียง {int(blank_by_year.drop(worst_y).sum().sum())} ช่อง ใช้เทียบข้ามปีได้",
      "แนวโน้ม 7 ปี"),
     ("ต้องระวัง", f"{ui.term('ค่าว่าง')}",
      f"ถ้าเติม 0 ให้ {len(_bp)} จังหวัดที่ว่างในปี 2567 ยอดและค่าเฉลี่ยปีนั้นจะต่ำกว่าความจริงแบบเงียบ ๆ",
      "คุณภาพข้อมูล"),
     ("ควรทำ", "ขอข้อมูลเพิ่ม 2 เรื่องแรก",
      "ประชากรรายจังหวัด (เทียบจังหวัดได้ยุติธรรม) และปริมาณฝน (แยกว่าหนักเพราะธรรมชาติหรือการรับมือ)",
      "ปัญหาและแนวทาง")],
    tag="คำนวณ")

# ---------------------------------------------------------------- 0) สามสถานะ
st.markdown("## ว่าง ศูนย์ และไม่มีบันทึก ต่างกันอย่างไร")
z_all, _ = M.presence_matrix(m, D.YEARS)
n_norec = int((z_all.values == 0).sum())
n_empty = int((z_all.values == 1).sum())
n_zero = int((m["people"] == 0).sum())
ui.kpis([
    dict(label="ค่า 0 (ศูนย์)", value=ui.num(n_zero), unit="จังหวัด-ปีที่ผู้ได้รับผลกระทบ = 0",
         tag="ค่าจริง", compare="กรมกรอกไว้ว่าไม่มี เป็นตัวเลขจริง นำไปบวกได้", color="teal"),
    dict(label="ค่าว่าง (ไม่ได้กรอก)", value=ui.num(n_empty), unit=f"จังหวัด-ปีที่มีแถวแต่ไม่มีตัวเลข ({ui.term('ค่าว่าง')})",
         tag="คำนวณ", compare="ไม่รู้ค่าจริง ห้ามถือเป็น 0", color="amber"),
    dict(label="ไม่มีบันทึก", value=ui.num(n_norec), unit="จังหวัด-ปีที่ไฟล์ไม่มีแถวเลย",
         tag="คำนวณ", compare="อาจไม่เกิดเหตุ หรือไม่ได้รายงาน ข้อมูลบอกไม่ได้", color="muted"),
])
ui.how("ทำไมต้องแยกสามแบบ", """
- **ค่า 0** = มีคนกรอกว่าไม่มีความเสียหาย เป็นข้อมูลจริง ใช้บวกและเฉลี่ยได้
- **ค่าว่าง** = มีแถวของจังหวัดนั้นในปีนั้น แต่ช่องตัวเลขไม่ได้กรอก **ไม่รู้ว่าจริง ๆ เป็นเท่าไร** ถ้าเติม 0 ให้จะทำให้ยอดรวมต่ำกว่าความจริงแบบเงียบ ๆ
- **ไม่มีบันทึก** = ไฟล์ปีนั้นไม่มีแถวของจังหวัดนี้เลย อาจแปลว่าไม่มีน้ำท่วม หรือไม่ได้ส่งรายงาน ข้อมูลแยกสองกรณีนี้ไม่ได้
- ทีมจึงรวมยอดแบบ "ถ้าทั้งกลุ่มว่าง ผลรวมก็ว่าง" (ไม่ใช่ 0) และนับจำนวนจังหวัดเฉพาะที่มีตัวเลข
""", expanded=True)

# ---------------------------------------------------------------- 1) ตัวชี้วัด x ปี
st.markdown("## 1. ค่าว่างอยู่ที่ตัวชี้วัดไหน ปีไหน")
level = st.radio("ดูระดับ", ["แถวต้นทางในไฟล์ดิบ (หมู่บ้าน/อำเภอ/จังหวัดตามปี)", "ระดับจังหวัด (ตารางมาตรฐาน)"],
                 horizontal=True, key="miss_level")
if level.startswith("แถว"):
    piv = mz.pivot(index="ตัวชี้วัด", columns="ปี พ.ศ.", values="ค่าว่าง (%)").reindex(columns=D.YEARS)
    unit_lab = "ค่าว่าง (% ของแถวต้นทาง)"
    n_used = int(mz.groupby("ปี พ.ศ.")["แถวข้อมูล"].first().sum())
else:
    cnt = m.groupby("year")["province"].nunique().reindex(D.YEARS)
    piv = (blank_by_year.div(cnt, axis=0) * 100).T
    piv.index = [D.METRIC_TH[k] for k in piv.index]
    unit_lab = "ค่าว่าง (% ของจังหวัดที่มีบันทึก)"
    n_used = len(m)
mx_pos = np.unravel_index(np.nanargmax(piv.values), piv.shape)
mx_metric, mx_year, mx_val = piv.index[mx_pos[0]], piv.columns[mx_pos[1]], piv.values[mx_pos]
ui.question("ข้อมูลขาดมากที่สุดตรงไหน",
            f"{mx_metric} ปี {mx_year} ว่าง {mx_val:.1f}% · ปีที่ทุกช่องครบ 100%: "
            + (", ".join(str(y) for y in piv.columns if (piv[y].fillna(0) == 0).all()) or "ไม่มี"))
txt = [[("-" if pd.isna(v) else f"{v:.1f}%") for v in row] for row in piv.values]
C.show(C.heat(piv.values, [str(x) for x in piv.columns], piv.index.tolist(), unit_lab, text=txt,
              height=300, hover="%{y} ปี %{x}<br>ว่าง %{z:.1f}%<extra></extra>"))
ui.explain(
    what=f"ช่องเข้ม = ว่างมาก · ช่องที่ว่างมากที่สุดคือ {mx_metric} ปี {mx_year} ({mx_val:.1f}%)",
    so_what="ปี 2567 ข้อมูลเป็นรายหมู่บ้าน แถวจำนวนมากไม่ได้กรอกตัวเลข (ทั้งคนและพื้นที่เกษตร) ทำให้ยอดของปีนั้นต่ำกว่าความจริง "
            "ส่วนปีอื่นช่องว่างน้อยมาก",
    now_what="อ่านตัวเลขปี 2567 พร้อมป้ายเตือนทุกครั้ง และอย่าใช้ปีนั้นเป็นฐานเทียบว่าท่วมมากขึ้นหรือน้อยลง",
    n=n_used, period=D.PERIOD,
    limit="ระดับแถวต้นทางต่างกันทุกปี (จังหวัด อำเภอ หมู่บ้าน) % ข้ามปีจึงเทียบกันตรง ๆ ไม่ได้ ให้ดูระดับจังหวัดประกอบ",
)
tbl_lvl = piv.reset_index().rename(columns={"index": "ตัวชี้วัด"})
tbl_lvl.columns = [str(x) for x in tbl_lvl.columns]
ui.table(tbl_lvl, height=220, fmt={str(y): "{:.1f}" for y in D.YEARS})
ui.download(tbl_lvl, "ค่าว่างรายปี")

# ---------------------------------------------------------------- 2) จังหวัด x ปี
st.markdown("## 2. จังหวัดไหนขาดตัวเลขในปีไหน")
mlab = st.selectbox("ตัวชี้วัด", [D.METRIC_TH[k] for k in D.METRICS], key="miss_metric")
mkey = {v: k for k, v in D.METRIC_TH.items()}[mlab]
z, t = M.presence_matrix(m, D.YEARS, mkey)
gap = z.index[(z < 2).any(axis=1)]
only_gap = st.checkbox("แสดงเฉพาะจังหวัดที่ขาดอย่างน้อย 1 ปี", value=True, key="miss_only_gap")
keep = gap if only_gap else z.index
zz = z.loc[keep]
zz = zz.loc[(zz < 2).sum(axis=1).sort_values(ascending=False, kind="stable").index]
tt = pd.DataFrame(t, index=z.index, columns=z.columns).loc[zz.index]
n_e = int((z.values == 1).sum())
ui.question(f"{mlab}: จังหวัดไหนไม่มีตัวเลข",
            f"{len(gap)} จาก {len(z)} จังหวัดขาดอย่างน้อย 1 ปี · ช่องว่าง {n_e} ช่อง · ไม่มีบันทึก {int((z.values == 0).sum())} ช่อง")
if len(zz):
    scale = [[0, c["surface2"]], [0.333, c["surface2"]], [0.333, c["amber"]], [0.666, c["amber"]],
             [0.666, c["water"]], [1, c["water"]]]
    figp = go.Figure(go.Heatmap(
        z=zz.values, x=[str(x) for x in zz.columns], y=zz.index.tolist(), zmin=0, zmax=2, colorscale=scale,
        text=tt.values, texttemplate="%{text}", textfont=dict(size=10, color=c["text"]), xgap=2, ygap=2,
        hovertemplate="%{y} ปี %{x}<br>%{text}<extra></extra>",
        colorbar=dict(tickvals=[0.33, 1, 1.67], ticktext=["ไม่มีบันทึก", "ว่าง", "มีตัวเลข"],
                      tickfont=dict(color=c["text"]), thickness=12, len=0.6)))
    figp.update_layout(**plotly_layout(height=max(300, 22 * len(zz) + 90), margin=dict(l=10, r=10, t=10, b=30)))
    figp.update_xaxes(title_text="ปี พ.ศ.", type="category", side="top")
    figp.update_yaxes(title_text="จังหวัด", autorange="reversed")
    C.show(figp)
else:
    st.success("ทุกจังหวัดมีตัวเลขครบทุกปีสำหรับตัวชี้วัดนี้")
yr_empty = (z == 1).sum().reindex(D.YEARS)
ui.explain(
    what=(f"ช่องสีส้ม (ว่าง) อยู่ในปี " + ", ".join(f"{y} ({int(v)} จังหวัด)" for y, v in yr_empty.items() if v > 0)
          if yr_empty.sum() else "ไม่มีช่องว่างสำหรับตัวชี้วัดนี้")
         + " · ช่องสีจาง = ไม่มีบันทึก",
    so_what="ช่องไม่มีบันทึกส่วนใหญ่เป็นจังหวัดที่ไม่ค่อยเกิดน้ำท่วม จึงเป็นเรื่องปกติ แต่ช่องว่างคือข้อมูลที่ควรมีแต่ขาด",
    now_what="ส่งรายชื่อจังหวัด-ปีที่ว่างให้เจ้าของข้อมูลตรวจและกรอกเพิ่ม และให้กรอก 0 เมื่อไม่มีความเสียหายจริง",
    n=len(z) * len(D.YEARS), period=D.PERIOD,
    limit="ไม่มีบันทึก แยกไม่ได้ว่าไม่เกิดเหตุหรือไม่ได้รายงาน",
)
lst = pd.DataFrame([(p, int(y), "ว่าง" if z.loc[p, y] == 1 else "ไม่มีบันทึก")
                    for p in z.index for y in D.YEARS if z.loc[p, y] < 2],
                   columns=["จังหวัด", "ปี พ.ศ.", "สถานะ"])
with st.expander(f"รายการจังหวัด-ปีที่ขาด ({len(lst)} แถว)"):
    ui.table(lst, height=320)
    ui.download(lst, f"จังหวัดปีที่ขาด_{mkey}")

# ---------------------------------------------------------------- 3) ผลต่อยอดรวม
st.markdown("## 3. ค่าว่างทำให้ยอดรวมเพี้ยนไปแค่ไหน")
blank_p = m[(m["year"] == 2567) & m["people"].isna()]["province"].tolist()
other = m[(m["year"] != 2567) & m["province"].isin(blank_p)]
med_each = other.groupby("province")["people"].median()
miss_low, miss_mid, miss_hi = (other.groupby("province")["people"].min().sum(min_count=1),
                               med_each.sum(min_count=1),
                               other.groupby("province")["people"].max().sum(min_count=1))
tot67 = float(Y.loc[2567, "people"]) if 2567 in Y.index else np.nan
ui.question(f"ปี 2567 ยอดผู้ได้รับผลกระทบต่ำกว่าความจริงแค่ไหน",
            f"ยอดที่นับได้ {tot67:,.0f} คน มาจาก {int(Y.loc[2567, 'n_people'])} จังหวัด อีก {len(blank_p)} จังหวัดไม่มีตัวเลข "
            f"ถ้าปีนั้นจังหวัดเหล่านี้โดนเท่าปีปกติของตัวเอง ยอดจะหายไปราว {miss_mid:,.0f} คน (ค่าประมาณ)")
yrs = [str(y) for y in Y.index]
C.show(C.bars(yrs, Y["people"].tolist(), "ผู้ได้รับผลกระทบรวม (คน)", hatch_x=["2567"], height=340))
ui.kpis([
    dict(label="ยอดที่นับได้ปี 2567", value=ui.num(tot67), unit="คน", tag="ค่าจริง", color="water"),
    dict(label=f"ส่วนที่อาจหายไป ({ui.term('ค่ากลาง')}ของแต่ละจังหวัด)", value=ui.num(miss_mid), unit="คน",
         tag="ค่าประมาณ", compare=f"ช่วง {ui.num(miss_low)} - {ui.num(miss_hi)} คน (ต่ำสุด-สูงสุดของปีอื่น)", color="amber"),
    dict(label="คิดเป็นของยอดที่นับได้", value=f"{miss_mid / tot67 * 100:.1f}%" if tot67 else "-",
         unit="ที่อาจขาดไป", tag="ค่าประมาณ", color="amber"),
])
avg_skip = Y.loc[2567, "people"] / Y.loc[2567, "n_people"]
avg_zero = Y.loc[2567, "people"] / Y.loc[2567, "n_rec"]
ui.explain(
    what=f"แท่งลายขีดคือปี 2567 ที่ข้อมูลไม่ครบ · {len(blank_p)} จังหวัดที่ว่าง: {', '.join(blank_p)}",
    so_what=(f"ถ้าเผลอถือค่าว่างเป็น 0 ค่าเฉลี่ยต่อจังหวัดปี 2567 จะเหลือ {avg_zero:,.0f} คน "
             f"แทนที่จะเป็น {avg_skip:,.0f} คน (ต่ำลง {(1 - avg_zero / avg_skip) * 100:.0f}%) "
             "และกราฟจะดูเหมือนปีนั้นท่วมน้อยกว่าที่เป็นจริง"),
    now_what="รายงานยอดปี 2567 คู่กับจำนวนจังหวัดที่มีตัวเลขเสมอ ไม่เติมตัวเลขเอง (ค่าประมาณในการ์ดใช้เพื่อบอกขนาดของปัญหาเท่านั้น)",
    n=len(m[m["year"] == 2567]), period="พ.ศ. 2567 (ปีอื่นใช้หาค่าประมาณ)",
    limit=f"ส่วนที่อาจหายไปคิดจากค่าในปีอื่นของจังหวัดเดียวกัน ({ui.term('ค่ากลาง')} ต่ำสุด สูงสุด) ไม่ใช่ตัวเลขจริง และไม่ถูกนำไปใช้ในหน้าอื่น",
)

# ---------------------------------------------------------------- 4) ข้อมูลที่ไม่มี แต่ควรมี
st.markdown("## 4. ข้อมูลที่ชุดนี้ไม่มี แต่ควรมี")
money_years = sorted(money_col["ปี พ.ศ."].unique().tolist()) if len(money_col) else []
mt = money_col[money_col["คอลัมน์"].str.contains("รวม")] if len(money_col) else pd.DataFrame()
money_status = (f"มีคอลัมน์เฉพาะปี {', '.join(map(str, money_years))} "
                + (f"(ปี {int(mt['ปี พ.ศ.'].iloc[0])} กรอกมากกว่า 0 เพียง {mt['กรอกมากกว่า 0 (%)'].iloc[0]:.1f}% ของแถว)" if len(mt) else "")
                + f" ปีอื่นไม่มีคอลัมน์") if money_years else "ไม่มี"
date_years = sorted(season["year"].unique().tolist()) if len(season) else []
no_date = [y for y in D.YEARS if y not in date_years]
date_status = (f"มีวันที่เกิดเหตุเฉพาะปี {', '.join(map(str, date_years))} · ไม่มีปี {', '.join(map(str, no_date))} "
               "· ไม่มีวันสิ้นสุด จึงหาระยะเวลาท่วมไม่ได้")
reg_src = region["source"].value_counts() if len(region) else pd.Series(dtype=int)
reg_status = (f"มีเฉพาะในไฟล์ปี 2567-2568 · ไม่พบภาคของ {int(reg_src.filter(like='ไม่พบ').sum())} จังหวัด"
              if len(region) else "ไม่มี")
crop_years = sorted(crop["year"].unique().tolist()) if len(crop) else []
crop_status = f"แยกนา/พืชไร่/พืชสวนได้เฉพาะปี {crop_years[0]}-{crop_years[-1]}" if crop_years else "ไม่มี"
blank_status = f"ปี 2567 ว่าง {n_blank67} จาก {n_rec67} จังหวัด"
need = pd.DataFrame([
    {"ข้อมูลที่ควรมี": "ประชากรรายจังหวัดรายปี", "สถานะในชุดนี้": "ไม่มี",
     "ทำไมสำคัญ": "จังหวัดใหญ่ติดอันดับสูงได้เพียงเพราะมีคนมาก",
     "ถ้ามีจะวิเคราะห์อะไรได้": "ร้อยละของประชากรที่ได้รับผลกระทบ เทียบจังหวัดเล็กกับใหญ่อย่างยุติธรรม",
     "หาได้จาก": "กรมการปกครอง (สถิติทะเบียนราษฎร)"},
    {"ข้อมูลที่ควรมี": "มูลค่าความเสียหาย (บาท)", "สถานะในชุดนี้": money_status,
     "ทำไมสำคัญ": "งบประมาณตัดสินกันด้วยเงิน ไม่ใช่จำนวนคน",
     "ถ้ามีจะวิเคราะห์อะไรได้": "ความคุ้มค่าของการลงทุนป้องกันจากตัวเลขจริง แทนค่าประมาณจากไร่ x อัตรา",
     "หาได้จาก": "กรม ปภ. (รายงานการจ่ายเงินช่วยเหลือ), กรมส่งเสริมการเกษตร"},
    {"ข้อมูลที่ควรมี": "วันเริ่ม-วันสิ้นสุด และระยะเวลาท่วม", "สถานะในชุดนี้": date_status,
     "ทำไมสำคัญ": "ท่วม 3 วันกับ 3 เดือน ความเสียหายต่างกันมาก",
     "ถ้ามีจะวิเคราะห์อะไรได้": "ฤดูกาลครบทุกปี เตือนภัยล่วงหน้าตามเดือน แยกน้ำป่าไหลหลากกับน้ำท่วมขัง",
     "หาได้จาก": "กรม ปภ. (รายงานสถานการณ์รายวัน)"},
    {"ข้อมูลที่ควรมี": "พิกัดหรือรหัสพื้นที่ (ตำบล/อำเภอ)", "สถานะในชุดนี้": "ไม่มีพิกัด แผนที่ในเว็บใช้ตำแหน่งตัวเมืองที่ทีมใส่เอง",
     "ทำไมสำคัญ": "น้ำท่วมตามลุ่มน้ำ ไม่ได้ตามเส้นแบ่งจังหวัด",
     "ถ้ามีจะวิเคราะห์อะไรได้": "แผนที่ความเสี่ยงระดับตำบล วิเคราะห์ตามลุ่มน้ำ ซ้อนกับแผนที่ทางน้ำและที่ลุ่ม",
     "หาได้จาก": "รหัสพื้นที่ของกรมการปกครอง, GISTDA (ภาพถ่ายดาวเทียมพื้นที่น้ำท่วม)"},
    {"ข้อมูลที่ควรมี": "ปริมาณฝนรายจังหวัด/รายเดือน", "สถานะในชุดนี้": "ไม่มี",
     "ทำไมสำคัญ": "เป็นต้นเหตุหลักของน้ำท่วม ถ้าไม่มีจะแยกไม่ได้ว่าปีไหนหนักเพราะฝนหรือเพราะการรับมือ",
     "ถ้ามีจะวิเคราะห์อะไรได้": "หาความสัมพันธ์ฝน-ความเสียหาย ทำนายจังหวัดเสี่ยงล่วงหน้า วัดผลโครงการป้องกัน",
     "หาได้จาก": "กรมอุตุนิยมวิทยา, สถาบันสารสนเทศทรัพยากรน้ำ (สสน.)"},
    {"ข้อมูลที่ควรมี": "ภาคของจังหวัดทุกปี", "สถานะในชุดนี้": reg_status,
     "ทำไมสำคัญ": "วางแผนงบรายภาคต้องมีภาคครบทุกปี",
     "ถ้ามีจะวิเคราะห์อะไรได้": "แนวโน้มรายภาค 7 ปีจากข้อมูลโดยตรง", "หาได้จาก": "ตารางอ้างอิงของราชการ"},
    {"ข้อมูลที่ควรมี": "พื้นที่เกษตรแยกประเภทพืชทุกปี", "สถานะในชุดนี้": crop_status,
     "ทำไมสำคัญ": "อัตราเงินช่วยเหลือต่างกันตามประเภทพืช",
     "ถ้ามีจะวิเคราะห์อะไรได้": "มูลค่าช่วยเหลือที่แม่นขึ้นทุกปี และเทียบนิยามเดียวกันตลอด 7 ปี",
     "หาได้จาก": "กรมส่งเสริมการเกษตร"},
    {"ข้อมูลที่ควรมี": "จำนวนคนไม่ซ้ำ และตัวเลขที่กรอกครบ", "สถานะในชุดนี้": f"ยอดเป็นคน-ครั้ง · {blank_status}",
     "ทำไมสำคัญ": "คนเดิมที่ท่วมทุกปีถูกนับซ้ำ และค่าว่างทำให้ยอดต่ำกว่าความจริง",
     "ถ้ามีจะวิเคราะห์อะไรได้": "จำนวนคนที่เดือดร้อนจริง และครัวเรือนที่ท่วมซ้ำหลายปี (กลุ่มที่ควรช่วยก่อน)",
     "หาได้จาก": "ทะเบียนผู้ประสบภัยรายครัวเรือนของกรม ปภ."},
])
ui.question("ถ้าจะตอบคำถามให้ดีกว่านี้ ต้องมีข้อมูลอะไรเพิ่ม",
            f"{len(need)} เรื่อง ที่สำคัญที่สุดคือ ประชากรรายจังหวัด (ทำให้เทียบจังหวัดได้ยุติธรรม) "
            "และปริมาณฝน (ทำให้แยกได้ว่าหนักเพราะธรรมชาติหรือการรับมือ)")
ui.table(need, height=520)
ui.download(need, "ข้อมูลที่ควรมีเพิ่ม")
ui.explain(
    what=f"ข้อมูลที่ขาด {len(need)} เรื่อง บางเรื่องไม่มีเลย บางเรื่องมีแค่บางปี (สถานะคำนวณจากไฟล์ตอนเปิดหน้า)",
    so_what="ข้อสรุปในเว็บนี้จึงตอบได้ว่า ที่ไหนโดนมาก บ่อยแค่ไหน แต่ยังตอบไม่ได้ว่า ทำไมโดน และ โดนมากเมื่อเทียบกับขนาดจังหวัดแค่ไหน",
    now_what="ขั้นต่อไปควรเชื่อมข้อมูลประชากรและฝนด้วยชื่อจังหวัด-ปี (ทำได้ทันทีเพราะตารางมาตรฐานใช้คีย์นี้อยู่แล้ว)",
    n=len(need), period=D.PERIOD,
    limit="แหล่งข้อมูลที่แนะนำเป็นข้อเสนอของทีม ยังไม่ได้ตรวจว่าเปิดให้ใช้ครบทุกปีหรือไม่",
)
ui.link("ความสัมพันธ์", "ไปหน้าความสัมพันธ์ (ทำไมต้องมีประชากรและฝนก่อนสรุปสาเหตุ)")
ui.link("คุณภาพข้อมูล", "ไปหน้าคุณภาพข้อมูล")

ui.findings(F.build(["missing", "agri"]))
