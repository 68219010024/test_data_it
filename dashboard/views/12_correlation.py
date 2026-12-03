"""หน้า 12: ความสัมพันธ์ (คำนวณสดตามตัวกรองปี/จังหวัด)

ตัวชี้วัด 4 ตัวไปด้วยกันแค่ไหน: ตารางสี r, จุดกระจายรายคู่, r รายปี, Pearson เทียบ Spearman
หน่วยวิเคราะห์ = จังหวัด-ปี ตัดค่าว่างทีละคู่ (pairwise) ไม่เติม 0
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

PAGE = "ความสัมพันธ์"
ui.setup(PAGE)
ui.topbar(st.session_state["_pages"], PAGE)

MET = D.METRICS
SHORT = {"people": "ผู้ได้รับผลกระทบ", "households": "ครัวเรือน", "deaths": "ผู้เสียชีวิต",
         "agri_rai": "พื้นที่เกษตร"}
PAIRS = [(a, b) for i, a in enumerate(MET) for b in MET[i + 1:]]
WEAK, STRONG = F.R_WEAK, F.R_STRONG   # เกณฑ์ที่ทีมตั้งเอง ใช้ชุดเดียวกับกล่องข้อค้นพบ (core/findings.py)


def band(r: float) -> str:
    if r is None or pd.isna(r):
        return "คำนวณไม่ได้"
    a = abs(r)
    return "ไปด้วยกันมาก" if a >= STRONG else "ไปด้วยกันปานกลาง" if a >= WEAK else "ไปด้วยกันน้อย"


def pair_r(d: pd.DataFrame, a: str, b: str, method: str = "pearson") -> tuple:
    x = d.dropna(subset=[a, b])
    if len(x) < 3 or x[a].nunique() < 2 or x[b].nunique() < 2:
        return np.nan, len(x)
    if method == "spearman":
        # สหสัมพันธ์แบบลำดับ = Pearson ของอันดับ (ค่าเท่ากันใช้อันดับเฉลี่ย) ได้ค่าเดียวกับ scipy แต่ไม่ต้องติดตั้ง scipy
        return float(x[a].rank().corr(x[b].rank())), len(x)
    return float(x[a].corr(x[b], method=method)), len(x)


def plabel(a, b):
    return f"{SHORT[a]} - {SHORT[b]}"


# ---------------------------------------------------------------- ข้อมูลหลังกรอง
years, provs = (min(D.YEARS), max(D.YEARS)), []
# hero ต้องมาก่อนตัวกรองตามโครงหน้า จึงอ่านค่าตัวกรองล่าสุดจาก session ก่อน แล้วค่อยวาดตัวกรอง
# (อ่านค่าวิดเจ็ตโดยตรงถ้ามี เพราะ st.session_state["flt"] จะอัปเดตตอนเรียก ui.filters ซึ่งอยู่หลัง hero)
_flt = st.session_state.get("flt", {"years": years, "provinces": []})
_ver = st.session_state.get("flt_ver", 0)
_y0 = st.session_state.get(f"w_years_{_ver}", _flt["years"])
_p0 = st.session_state.get(f"w_provs_{_ver}", _flt["provinces"])
df0 = D.filtered(tuple(_y0), list(_p0))
rows0 = {(a, b): pair_r(df0, a, b) for a, b in PAIRS}
valid0 = {k: v for k, v in rows0.items() if not pd.isna(v[0])}
if valid0:
    hi_k = max(valid0, key=lambda k: abs(valid0[k][0]))
    lo_k = min(valid0, key=lambda k: abs(valid0[k][0]))
    lead = (f"{plabel(*hi_k)} ไปด้วยกันมากที่สุด (r = {valid0[hi_k][0]:.2f}) "
            f"ส่วน {plabel(*lo_k)} ไปด้วยกันน้อยที่สุด (r = {valid0[lo_k][0]:.2f})")
else:
    lead = "ข้อมูลตามตัวกรองน้อยเกินไปที่จะคำนวณความสัมพันธ์"
ui.hero(kicker=f"ความสัมพันธ์ระหว่างตัวชี้วัด · ตามตัวกรอง",
        lead=lead,
        sub=f"{ui.term('สหสัมพันธ์ (r)')} · r ใกล้ 1 = จังหวัดที่ค่าหนึ่งสูง อีกค่ามักสูงด้วย · r ใกล้ 0 = ไม่ไปด้วยกัน · ไปด้วยกันไม่ได้แปลว่าเป็นสาเหตุ")

years, provs = ui.filters(PAGE)
df = D.filtered(years, provs)
if ui.guard_empty(df):
    st.stop()
c = current()

# ---------------------------------------------------------------- คำถาม-คำตอบสั้นของหน้านี้ (หลังกรอง)
_rows = {(a, b): pair_r(df, a, b) for a, b in PAIRS}
_valid = {k: v for k, v in _rows.items() if not pd.isna(v[0])}
if _valid:
    _hk = max(_valid, key=lambda k: abs(_valid[k][0]))
    _lk = min(_valid, key=lambda k: abs(_valid[k][0]))
    _rpd, _npd = _rows.get(("people", "deaths"), (np.nan, 0))
    _strong = sum(1 for v in _valid.values() if abs(v[0]) >= STRONG)
    ui.brief(
        "ตัวชี้วัด 4 ตัวไปด้วยกันแค่ไหน ใช้ตัวเดียวแทนตัวอื่นได้ไหม",
        (f"{plabel(*_hk)} ไปด้วยกันมากที่สุด (r = {_valid[_hk][0]:.2f}) "
         f"ส่วน {plabel(*_lk)} ไปด้วยกันน้อยที่สุด (r = {_valid[_lk][0]:.2f}) "
         f"มี {_strong} จาก {len(_valid)} คู่ที่ไปด้วยกันมาก"),
        [("เด่น", f"{plabel(*_hk)} แทนกันได้",
          f"{ui.term('สหสัมพันธ์ (r)')} = {_valid[_hk][0]:.2f} จาก {_valid[_hk][1]:,} {ui.term('จังหวัด-ปี')}",
          "วิเคราะห์ตามกลุ่มและภาค"),
         ("ต้องระวัง", ("ผู้เสียชีวิตไม่ตามจำนวนผู้ได้รับผลกระทบ" if not pd.isna(_rpd) and abs(_rpd) < STRONG
                        else "ไปด้วยกันไม่ได้แปลว่าเป็นสาเหตุ"),
          (f"r ผู้ได้รับผลกระทบ-ผู้เสียชีวิต = {_rpd:.2f} ({band(_rpd)}) จังหวัดที่คนเดือดร้อนมากไม่จำเป็นต้องมีผู้เสียชีวิตมาก"
           if not pd.isna(_rpd) else "สองตัวเลขอาจขึ้นลงพร้อมกันเพราะปัจจัยอื่น เช่น ขนาดจังหวัด"), "ค่าผิดปกติ"),
         ("ควรทำ", "ตัดสินงบด้วยหลายตัวชี้วัด",
          "ใช้ผู้ได้รับผลกระทบวางแผนเยียวยา และผู้เสียชีวิตวางแผนเตือนภัย ไม่ใช้ตัวเดียวแทนทั้งหมด", "ข้อเสนอจัดสรรงบ")],
        tag="คำนวณ")
else:
    ui.brief("ตัวชี้วัด 4 ตัวไปด้วยกันแค่ไหน ใช้ตัวเดียวแทนตัวอื่นได้ไหม",
             "ข้อมูลตามตัวกรองน้อยเกินไปที่จะคำนวณความสัมพันธ์ ลองขยายช่วงปีหรือเลือกจังหวัดเพิ่ม", None, tag="คำนวณ")
period = f"พ.ศ. {years[0]}-{years[1]}" if years[0] != years[1] else f"พ.ศ. {years[0]}"
scope = f"{len(provs)} จังหวัดที่เลือก" if provs else "ทุกจังหวัด"

# ---------------------------------------------------------------- 1) ตารางสี r 4x4
st.markdown("## 1. ตัวชี้วัดคู่ไหนไปด้วยกัน")
pear = pd.DataFrame(index=MET, columns=MET, dtype=float)
npair = pd.DataFrame(index=MET, columns=MET, dtype=float)
for a in MET:
    for b in MET:
        r, n = pair_r(df, a, b)
        pear.loc[a, b] = 1.0 if a == b and n >= 3 else r
        npair.loc[a, b] = n
rows = [{"คู่ตัวชี้วัด": plabel(a, b), "r (Pearson)": pear.loc[a, b], "จำนวนจังหวัด-ปีที่ใช้": int(npair.loc[a, b]),
         "ระดับ": band(pear.loc[a, b])} for a, b in PAIRS]
rt = pd.DataFrame(rows).sort_values("r (Pearson)", ascending=False, key=lambda s: s.abs())
vr = rt.dropna(subset=["r (Pearson)"])

ans = (f"คู่ที่ไปด้วยกันมากสุดคือ {vr.iloc[0]['คู่ตัวชี้วัด']} (r = {vr.iloc[0]['r (Pearson)']:.2f}) "
       f"คู่ที่น้อยสุดคือ {vr.iloc[-1]['คู่ตัวชี้วัด']} (r = {vr.iloc[-1]['r (Pearson)']:.2f})") if len(vr) else \
    "ข้อมูลตามตัวกรองน้อยเกินไปที่จะคำนวณ"
ui.question("ถ้าจังหวัดหนึ่งมีผู้ได้รับผลกระทบมาก ตัวชี้วัดอื่นมากตามด้วยไหม", ans)

labels = [SHORT[k] for k in MET]
z = pear.values.astype(float)
txt = [[("-" if pd.isna(z[i][j]) else f"{z[i][j]:.2f}") for j in range(4)] for i in range(4)]
scale = [[0, c["danger"]], [0.5, c["surface2"]], [1, c["water"]]]
fig = go.Figure(go.Heatmap(
    z=z, x=labels, y=labels, zmin=-1, zmax=1, colorscale=scale, text=txt, texttemplate="%{text}",
    textfont=dict(size=16, color=c["text"]),
    customdata=npair.values,
    hovertemplate="%{y} กับ %{x}<br>r = %{z:.2f}<br>ใช้ %{customdata:,.0f} จังหวัด-ปี<extra></extra>",
    colorbar=dict(title=dict(text="r (-1 ถึง 1)", side="right", font=dict(color=c["text"])),
                  tickfont=dict(color=c["text"]), thickness=12)))
fig.update_layout(**plotly_layout(height=420, margin=dict(l=10, r=10, t=10, b=10)))
fig.update_xaxes(title_text="ตัวชี้วัด (แกนนอน)", side="bottom")
fig.update_yaxes(title_text="ตัวชี้วัด (แกนตั้ง)", autorange="reversed")
C.show(fig)
n_rows = len(df)
ui.explain(
    what=(f"ช่องสีน้ำเงินเข้ม = ไปด้วยกันมาก · {len(rt[rt['ระดับ'] == 'ไปด้วยกันมาก'])} จาก {len(rt)} คู่อยู่ระดับ ไปด้วยกันมาก "
          f"และ {len(rt[rt['ระดับ'] == 'ไปด้วยกันน้อย'])} คู่อยู่ระดับ ไปด้วยกันน้อย"),
    so_what="คู่ที่ไปด้วยกันมาก (เช่น คนกับครัวเรือน) ใช้แทนกันได้คร่าว ๆ ส่วนคู่ที่ไปด้วยกันน้อยบอกเรื่องคนละมิติ "
            "เช่น จังหวัดที่คนเดือดร้อนมากไม่จำเป็นต้องมีผู้เสียชีวิตหรือนาเสียหายมาก",
    now_what="ไม่ควรใช้ตัวชี้วัดเดียวตัดสินทุกเรื่อง: ใช้คน/ครัวเรือนวางแผนเยียวยา ใช้ผู้เสียชีวิตวางแผนเตือนภัย "
             "และใช้พื้นที่เกษตรวางแผนช่วยเกษตรกร",
    n=n_rows, period=f"{period} · {scope}",
    limit="ตัดค่าว่างทีละคู่ (คู่ต่างกันจึงใช้จำนวนแถวต่างกันเล็กน้อย) ไม่เติมค่าว่างเป็น 0",
)
ui.table(rt, height=280, fmt={"r (Pearson)": "{:.2f}"})
ui.download(rt, "ความสัมพันธ์รายคู่")

ui.how("อ่านค่า r อย่างไร (เกณฑ์ที่ทีมตั้งเอง)", f"""
- **r** (สัมประสิทธิ์สหสัมพันธ์) มีค่าตั้งแต่ -1 ถึง 1 บอกว่าสองตัวเลข **ขึ้นลงไปด้วยกันเป็นเส้นตรง** แค่ไหน
- ค่าบวก = ค่าหนึ่งสูง อีกค่ามักสูงด้วย · ค่าลบ = ค่าหนึ่งสูง อีกค่ามักต่ำ · ใกล้ 0 = ไม่ไปด้วยกัน
- แบ่งระดับด้วยค่าสัมบูรณ์ |r| (**เกณฑ์ที่ทีมตั้งเอง** ตามหลักที่ใช้กันทั่วไป ไม่ใช่มาตรฐานทางการ):
    - |r| น้อยกว่า {WEAK} = **ไปด้วยกันน้อย**
    - |r| ตั้งแต่ {WEAK} ถึงน้อยกว่า {STRONG} = **ไปด้วยกันปานกลาง**
    - |r| ตั้งแต่ {STRONG} ขึ้นไป = **ไปด้วยกันมาก**
- สูตร Pearson: r = ผลรวมของ (x - ค่าเฉลี่ย x)(y - ค่าเฉลี่ย y) หารด้วย รากของ [ผลรวม (x - ค่าเฉลี่ย x)² x ผลรวม (y - ค่าเฉลี่ย y)²]
- หนึ่งจุด = หนึ่งจังหวัดในหนึ่งปี (จังหวัด-ปี) ตามตัวกรองที่เลือก
""")

# ---------------------------------------------------------------- 2) จุดกระจายรายคู่
st.markdown("## 2. ดูทีละคู่: จุดกระจายพร้อมเส้นแนวโน้ม")
opts = {plabel(a, b): (a, b) for a, b in PAIRS}
cc1, cc2 = st.columns([3, 1])
sel = cc1.selectbox("เลือกคู่ตัวชี้วัด", list(opts), index=0, key="corr_pair")
logs = cc2.checkbox("ใช้สเกล log (ดูจังหวัดเล็กชัดขึ้น)", value=False, key="corr_log")
a, b = opts[sel]
d2 = df.dropna(subset=[a, b]).copy()
r_p, n_p = pair_r(df, a, b)
ui.question(f"{SHORT[a]} กับ {SHORT[b]} ไปด้วยกันแค่ไหน",
            f"r = {r_p:.2f} ({band(r_p)}) จาก {n_p:,} จังหวัด-ปี" if not pd.isna(r_p) else "ข้อมูลไม่พอคำนวณ")
if len(d2):
    d2["ปี"] = d2["year"].astype(str)
    fig2 = C.scatter_color(d2, a, b, "ปี", D.METRIC_TH[a], D.METRIC_TH[b], height=440, trend=not logs)
    if logs:
        fig2.update_xaxes(type="log", rangemode="normal", title_text=D.METRIC_TH[a] + " สเกล log")
        fig2.update_yaxes(type="log", rangemode="normal", title_text=D.METRIC_TH[b] + " สเกล log")
    fig2.add_annotation(xref="paper", yref="paper", x=0.01, y=0.98, showarrow=False, xanchor="left",
                        text=f"r = {r_p:.2f} · n = {n_p:,}" if not pd.isna(r_p) else "r คำนวณไม่ได้",
                        font=dict(size=15, color=c["text"]), bgcolor=c["surface"], bordercolor=c["border"])
    C.show(fig2)
    top = d2.nlargest(3, a)
    n_zero = int(((d2[a] <= 0) | (d2[b] <= 0)).sum())
    ui.explain(
        what=(f"แต่ละจุดคือหนึ่งจังหวัด-ปี (สีตามปี) จุดที่อยู่ขวาสุดคือ "
              + ", ".join(f"{r_['province']} ปี {int(r_['year'])}" for _, r_ in top.iterrows())
              + (" · เส้นประคือเส้นแนวโน้มรวม" if not logs else "")),
        so_what=(f"ระดับ {band(r_p)}: " + ("จุดเรียงตัวใกล้เส้นตรง ค่าหนึ่งช่วยเดาอีกค่าได้ค่อนข้างดี"
                                         if abs(r_p) >= STRONG else
                                         "จุดกระจายกว้าง ค่าหนึ่งเดาอีกค่าได้ไม่แม่น"
                                         if abs(r_p) < WEAK else
                                         "พอเห็นทิศทางร่วมกัน แต่มีจังหวัดที่ไม่เป็นไปตามแนวโน้มจำนวนมาก")
                 if not pd.isna(r_p) else "ข้อมูลไม่พอ"),
        now_what="ดูจุดที่อยู่ห่างเส้นมาก ๆ เป็นรายจังหวัด (ชี้เมาส์ดูชื่อ) เพราะเป็นกรณีพิเศษที่ควรตรวจสาเหตุ "
                 "เช่น คนเดือดร้อนน้อยแต่มีผู้เสียชีวิตมาก",
        n=n_p, period=f"{period} · {scope}",
        limit=("สเกล log ซ่อนจุดที่มีค่า 0 " + f"({n_zero:,} จุด) และไม่วาดเส้นแนวโน้ม · " if logs else "")
              + "จุดไม่กี่จุดที่ค่าสูงมากดึงค่า r ได้มาก (ดูข้อ 4)",
    )

# ---------------------------------------------------------------- 3) r รายปี
st.markdown("## 3. ความสัมพันธ์คงที่ทุกปีไหม")
ct = M.corr_table(df)
ycols = [col for col in ct.columns if col.isdigit()]
series = {r_["คู่ตัวชี้วัด"]: [r_[y] for y in ycols] for _, r_ in ct.iterrows()}
dth = ct[ct["คู่ตัวชี้วัด"] == "ผู้ได้รับผลกระทบ - ผู้เสียชีวิต"]
if len(dth) and len(ycols):
    dv = dth[ycols].iloc[0].astype(float)
    ans3 = (f"ไม่คงที่: ผู้ได้รับผลกระทบ-ผู้เสียชีวิต แกว่งจาก {dv.min():.2f} (ปี {dv.idxmin()}) "
            f"ถึง {dv.max():.2f} (ปี {dv.idxmax()})") if dv.notna().any() else "ข้อมูลไม่พอ"
else:
    ans3 = "ข้อมูลไม่พอ"
ui.question("ความสัมพันธ์แต่ละคู่เหมือนเดิมทุกปีไหม", ans3)
if len(ycols):
    figy = C.multi_line(ycols, series, "r (Pearson) ของปีนั้น", height=380)
    figy.update_yaxes(range=[-1, 1.05], rangemode="normal")
    figy.add_hline(y=STRONG, line_dash="dot", line_color=c["muted"], annotation_text=f"{STRONG} ไปด้วยกันมาก",
                   annotation_position="right")
    figy.add_hline(y=WEAK, line_dash="dot", line_color=c["muted"], annotation_text=f"{WEAK}",
                   annotation_position="right")
    C.show(figy)
    hh = ct[ct["คู่ตัวชี้วัด"] == "ผู้ได้รับผลกระทบ - ครัวเรือน"]
    hv = hh[ycols].iloc[0].astype(float) if len(hh) else pd.Series(dtype=float)
    ui.explain(
        what=(f"คน-ครัวเรือน อยู่สูงเกือบทุกปี (ต่ำสุด {hv.min():.2f}) " if hv.notna().any() else "")
             + "ส่วนเส้นของผู้เสียชีวิตและพื้นที่เกษตรขึ้นลงมากระหว่างปี",
        so_what="ความสัมพันธ์ที่แกว่งแปลว่าขึ้นกับลักษณะน้ำท่วมของแต่ละปี (เช่น น้ำป่าไหลหลากกับน้ำท่วมขัง) "
                "ค่ารวมทุกปีจึงซ่อนความต่างนี้ไว้",
        now_what="เวลาอ้างค่า r ให้บอกปีหรือช่วงปีกำกับเสมอ และอย่าใช้ค่า r ปีเดียวเป็นข้อสรุปถาวร",
        n=len(df), period=f"{period} · {scope}",
        limit="แต่ละปีมีเพียง 60-76 จังหวัด ค่า r รายปีจึงแกว่งง่ายเมื่อมีจังหวัดค่าสูงมากเพียงไม่กี่จังหวัด",
    )
    ctd = ct.copy()
    ui.table(ctd, height=230, fmt={k: "{:.2f}" for k in ["รวมทุกปี"] + ycols})
    ui.download(ctd, "ความสัมพันธ์รายปี")

# ---------------------------------------------------------------- 4) Pearson เทียบ Spearman
st.markdown("## 4. ค่าสูงผิดปกติดึงค่า r มากแค่ไหน (Pearson เทียบ Spearman)")
cmp_rows = []
for a_, b_ in PAIRS:
    rp, n_ = pair_r(df, a_, b_, "pearson")
    rs, _ = pair_r(df, a_, b_, "spearman")
    cmp_rows.append({"คู่ตัวชี้วัด": plabel(a_, b_), "Pearson (ใช้ค่าจริง)": rp, "Spearman (ใช้ลำดับ)": rs,
                     "ส่วนต่าง": (rp - rs) if not (pd.isna(rp) or pd.isna(rs)) else np.nan, "n": n_})
cmp = pd.DataFrame(cmp_rows)
cv = cmp.dropna(subset=["ส่วนต่าง"])
if len(cv):
    big = cv.loc[cv["ส่วนต่าง"].abs().idxmax()]
    ui.question("ถ้าดูแค่ลำดับ (ไม่สนว่าสูงกว่ากันกี่เท่า) ผลเปลี่ยนไหม",
                f"เปลี่ยนมากสุดที่ {big['คู่ตัวชี้วัด']}: Pearson {big['Pearson (ใช้ค่าจริง)']:.2f} "
                f"แต่ Spearman {big['Spearman (ใช้ลำดับ)']:.2f}")
    figc = go.Figure()
    for col, colr in [("Pearson (ใช้ค่าจริง)", c["water"]), ("Spearman (ใช้ลำดับ)", c["amber"])]:
        figc.add_trace(go.Bar(name=col, y=cmp["คู่ตัวชี้วัด"], x=cmp[col], orientation="h", marker_color=colr,
                              text=[("-" if pd.isna(v) else f"{v:.2f}") for v in cmp[col]], textposition="outside",
                              textfont=dict(color=c["muted"]),
                              hovertemplate="%{y}<br>" + col + " = %{x:.2f}<extra></extra>"))
    figc.update_layout(**plotly_layout(height=420, barmode="group", showlegend=True,
                                       margin=dict(l=10, r=50, t=10, b=30)))
    figc.update_xaxes(title_text="ค่า r (-1 ถึง 1)", range=[min(-0.05, float(cmp[["Pearson (ใช้ค่าจริง)", "Spearman (ใช้ลำดับ)"]].min().min()) - 0.1), 1.1])
    figc.update_yaxes(title_text="", autorange="reversed")
    C.show(figc)
    n_up = int((cv["ส่วนต่าง"] < -0.1).sum())
    n_dn = int((cv["ส่วนต่าง"] > 0.1).sum())
    ui.explain(
        what=f"{n_dn} คู่ที่ Pearson สูงกว่า Spearman เกิน 0.1 และ {n_up} คู่ที่ Spearman สูงกว่า Pearson เกิน 0.1",
        so_what="Pearson สูงกว่า = ความสัมพันธ์มาจากจังหวัดค่าสูงมากไม่กี่จังหวัดเป็นหลัก · "
                "Spearman สูงกว่า = ในภาพรวมจังหวัดเรียงลำดับไปด้วยกัน แต่มีค่าสุดโต่งบางจุดทำให้ Pearson ต่ำลง",
        now_what="ถ้าสองค่าต่างกันมาก ให้รายงานทั้งสองค่า และดูรายชื่อจังหวัดค่าสูงที่หน้า ค่าผิดปกติ ก่อนสรุป",
        n=len(df), period=f"{period} · {scope}",
        limit="ส่วนต่างเกิน 0.1 เป็นเกณฑ์ที่ทีมตั้งเอง ใช้ชี้จุดที่ควรระวัง ไม่ใช่การทดสอบทางสถิติ",
    )
    ui.table(cmp, height=280, fmt={"Pearson (ใช้ค่าจริง)": "{:.2f}", "Spearman (ใช้ลำดับ)": "{:.2f}", "ส่วนต่าง": "{:+.2f}"})
    ui.download(cmp, "เทียบ_pearson_spearman")
    ui.how("Pearson กับ Spearman ต่างกันอย่างไร", """
- **Pearson** ใช้ตัวเลขจริง จังหวัดที่ค่าสูงมาก (เช่น ผู้ได้รับผลกระทบหลักล้านคน) มีน้ำหนักมากกว่าจังหวัดอื่นหลายเท่า
- **Spearman** เปลี่ยนตัวเลขเป็นลำดับก่อน (มากสุด = 1, รองลงมา = 2, ...) แล้วจึงคำนวณ r จึงไม่สนว่าสูงกว่ากันกี่เท่า
- ข้อมูลน้ำท่วมเบ้มาก (จังหวัดส่วนใหญ่ค่าน้อย มีไม่กี่จังหวัดค่าสูงมาก) Spearman จึงทนต่อค่าสุดโต่งกว่า
""")
    ui.link("ค่าผิดปกติ", "ไปหน้าค่าผิดปกติ (จังหวัด-ปีที่สูงกว่าจังหวัดอื่นมาก)")

# ---------------------------------------------------------------- 5) นิยามพื้นที่เกษตรเปลี่ยน
st.markdown("## 5. ข้อควรระวัง: นิยามพื้นที่เกษตรเปลี่ยนตั้งแต่ปี 2566")
seg = []
for lab, yy in [("ปี 2562-2565 (นิยามเดิม)", [2562, 2563, 2564, 2565]), ("ปี 2566-2568 (นิยามใหม่ มีหมวด อื่น ๆ)", [2566, 2567, 2568])]:
    dd = df[df["year"].isin(yy)]
    rp, n_ = pair_r(dd, "people", "agri_rai")
    seg.append({"ช่วงปี": lab, "r ผู้ได้รับผลกระทบ - พื้นที่เกษตร": rp, "ระดับ": band(rp), "n (จังหวัด-ปี)": n_})
seg = pd.DataFrame(seg)
ui.table(seg, height=150, fmt={"r ผู้ได้รับผลกระทบ - พื้นที่เกษตร": "{:.2f}"})
s0, s1 = seg["r ผู้ได้รับผลกระทบ - พื้นที่เกษตร"].tolist()
ui.explain(
    what=(f"ความสัมพันธ์คน-พื้นที่เกษตร ช่วงนิยามเดิม r = {s0:.2f} ช่วงนิยามใหม่ r = {s1:.2f}"
          if not (pd.isna(s0) or pd.isna(s1)) else "ช่วงปีที่เลือกไม่ครอบคลุมทั้งสองช่วงนิยาม"),
    so_what="ตั้งแต่ปี 2566 ไฟล์นับพื้นที่หมวด อื่น ๆ รวมด้วย ตัวเลขเกษตรจึงไม่ได้วัดสิ่งเดียวกันตลอด 7 ปี "
            "ค่า r ที่รวมทุกปีจึงปนสองนิยามเข้าด้วยกัน",
    now_what="ถ้าจะใช้ความสัมพันธ์กับพื้นที่เกษตร ให้แยกคำนวณตามช่วงนิยาม และไม่สรุปว่าคนเดือดร้อนทำให้นาเสียหาย",
    n=int(seg["n (จังหวัด-ปี)"].sum()), period=f"{period} · {scope}",
    limit="ปี 2566-2567 มีจังหวัดที่ช่องพื้นที่เกษตรว่างหลายจังหวัด จึงถูกตัดออกจากการคำนวณคู่นี้",
)

st.markdown("### ไปด้วยกัน ไม่ได้แปลว่าเป็นสาเหตุ")
cc = st.columns(2)
ui.highlight(cc[0], "ระวัง", "r สูงบอกแค่ว่า <b>ตัวเลขขึ้นลงพร้อมกัน</b> ไม่ได้บอกว่าอันหนึ่ง <b>ทำให้</b> อีกอันเกิด "
             "เช่น คนกับครัวเรือนไปด้วยกันเพราะนับจากเหตุการณ์เดียวกัน ไม่ใช่เพราะคนทำให้เกิดครัวเรือน")
ui.highlight(cc[1], "จำกัด", "ข้อมูลไม่มีปัจจัยที่อาจเป็นต้นเหตุร่วม เช่น ปริมาณฝน จำนวนประชากร ความหนาแน่นของบ้าน "
             "จังหวัดใหญ่อาจมีทุกค่าสูงพร้อมกันเพียงเพราะมีคนมาก")
ui.link("ข้อมูลที่ไม่มี", "ดูข้อมูลที่ชุดนี้ไม่มีแต่ควรมี (ประชากร ฝน พิกัด)")

ui.findings(F.build(["corr", "agri"]))
