# %% [markdown]
# # เล่ม 2: สำรวจและวิเคราะห์ข้อมูล 4 ขั้น
# ## รายงานวิเคราะห์สถานการณ์และพื้นที่เสี่ยงภัยน้ำท่วมของประเทศไทย
#
# ใช้ตารางมาตรฐานที่ได้จากเล่ม 1 (`final/master_province_year.csv`)
#
# | ขั้น | เรื่อง |
# |---|---|
# | 6 | สถิติพรรณนา การกระจายตัว |
# | 7 | แนวโน้ม 7 ปี จัดอันดับ ความสัมพันธ์ |
# | 8 | ค่าผิดปกติและค่าว่างเชิงสำรวจ |
# | 9 | ตอบโจทย์ Insight ข้อเสนอจัดสรรงบ |
#
# **คำเตือนการอ่านตัวเลขทั้งเล่ม**
# - ยอดสะสม 7 ปีเป็นหน่วย **คน-ครั้ง** ไม่ใช่จำนวนคนไม่ซ้ำ คนเดิมที่ถูกน้ำท่วม 5 ปี จะถูกนับ 5 ครั้ง
# - จำนวนจังหวัดที่มีบันทึกไม่เท่ากันทุกปี จึงต้องดูค่าเฉลี่ยต่อจังหวัดควบคู่กับยอดรวม
# - ใช้คำว่า "พบความสัมพันธ์" ไม่ใช่ "เป็นสาเหตุ"

# %%
import sys
from pathlib import Path

_here = Path.cwd()
ROOT = _here.parent if _here.name == "notebooks" else _here
sys.path.insert(0, str(ROOT / "src"))

from common import *  # noqa: F403,F401

# ตัวเลขการทำความสะอาดอ่านจากไฟล์ที่เล่ม 1 สร้างไว้ (ไม่พิมพ์ค้าง)
_si = pd.read_csv(CLEAN / "structure_issues.csv", encoding="utf-8-sig")
_br = pd.read_csv(CLEAN / "reconciliation_bridge.csv", encoding="utf-8-sig")
_N_TOTAL = int(_si["แถวรวมที่ต้องตัด"].sum())
_N_DUP = int(_si["แถวข้อมูลซ้ำทั้งแถว"].sum())
_N_OK = int(_br["ตรงกันไหม"].str.startswith("ตรง").sum())
_N_OK_STRICT = int((_br["ตรงกันไหม"] == "ตรง").sum())
_N_CMP = int((_br["ตรงกันไหม"] != "ไม่มีแถวรวมให้เทียบ").sum())

FONT_USED = setup_thai_font()
print("ฟอนต์ไทยที่ใช้วาดกราฟ:", FONT_USED)
master = pd.read_csv(FINAL / "master_province_year.csv", encoding="utf-8-sig")
missing_zero = pd.read_csv(CLEAN / "missing_zero_report.csv", encoding="utf-8-sig")
agri_sub = pd.read_csv(CLEAN / "agri_2566_subcategories.csv", encoding="utf-8-sig")
PERIOD = f"พ.ศ. {min(YEARS)}-{max(YEARS)}"

print("ตารางมาตรฐาน:", f"{len(master):,} แถว")
print("ช่วงปี:", PERIOD, "| จังหวัดที่ปรากฏอย่างน้อย 1 ปี:", master["province"].nunique())
show(master.head(5))

# %% [markdown]
# # ขั้นที่ 6/9 สถิติพรรณนา
#
# ## 6.1 จำนวนจังหวัดที่มีบันทึกในแต่ละปี (หน่วยวิเคราะห์จริง)
# ตัวเลขนี้สำคัญกว่าที่คิด เพราะยอดรวมของแต่ละปีมาจากจำนวนจังหวัดที่ไม่เท่ากัน

# %%
cover = (master.groupby("year")
         .agg(จังหวัดที่มีบันทึก=("province", "nunique"),
              แถวในไฟล์ดิบที่ถูกรวม=("rows_src", "sum"))
         .reset_index().rename(columns={"year": "ปี พ.ศ."}))
cover["จังหวัดที่ไม่มีบันทึก (จาก 77)"] = 77 - cover["จังหวัดที่มีบันทึก"]
save_csv(cover, "eda1_coverage", EDA)
show(cover)

# %% [markdown]
# ## 6.2 สถิติพรรณนา 4 ตัวชี้วัด ต่อจังหวัด-ปี
# CV (ค่าสัมประสิทธิ์การกระจาย) = ส่วนเบี่ยงเบนมาตรฐาน ÷ ค่าเฉลี่ย ยิ่งสูงยิ่งกระจายตัวมาก

# %%
def describe_block(g: pd.DataFrame, label) -> list:
    rows = []
    for m in METRICS:
        s = g[m].dropna()
        if len(s) == 0:
            continue
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        rows.append({
            "กลุ่ม": label, "ตัวชี้วัด": STD_TH[m], "n (จังหวัด-ปี)": len(s),
            "ค่าเฉลี่ย": round(s.mean(), 1), "ค่ากลาง": round(s.median(), 1),
            "ส่วนเบี่ยงเบนมาตรฐาน": round(s.std(), 1),
            "Q1": round(q1, 1), "Q3": round(q3, 1), "IQR": round(q3 - q1, 1),
            "ต่ำสุด": round(s.min(), 1), "สูงสุด": round(s.max(), 1),
            "CV": round(s.std() / s.mean(), 2) if s.mean() else np.nan,
        })
    return rows


stats_rows = []
for y in YEARS:
    stats_rows += describe_block(master[master["year"] == y], f"ปี {y}")
stats_rows += describe_block(master, "รวม 7 ปี")
desc_stats = pd.DataFrame(stats_rows)
save_csv(desc_stats, "eda1_descriptive_stats", EDA)
show(desc_stats[desc_stats["กลุ่ม"] == "รวม 7 ปี"])
print()
show(desc_stats[desc_stats["ตัวชี้วัด"] == STD_TH["people"]])

# %% [markdown]
# ## 6.3 การกระจายตัว: ฮิสโทแกรมและกล่อง

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
p = master["people"].dropna() / 1000
axes[0].hist(p, bins=40, color="#2d6cdf", edgecolor="white")
axes[0].set_title("คำถาม: ผู้ได้รับผลกระทบต่อจังหวัดต่อปี กระจายตัวอย่างไร")
axes[0].set_xlabel("ผู้ได้รับผลกระทบ (พันคน) ต่อจังหวัดต่อปี")
axes[0].set_ylabel("จำนวนจังหวัด-ปี")
axes[0].axvline(p.mean(), color="#d93025", ls="--", lw=1.5, label=f"ค่าเฉลี่ย {p.mean():,.1f} พันคน")
axes[0].axvline(p.median(), color="#1e8e3e", ls="-", lw=1.5, label=f"ค่ากลาง {p.median():,.1f} พันคน")
axes[0].legend(fontsize=8)

a = master["agri_rai"].dropna() / 1000
axes[1].hist(a, bins=40, color="#7a5195", edgecolor="white")
axes[1].set_title("คำถาม: พื้นที่การเกษตรเสียหายต่อจังหวัดต่อปี กระจายตัวอย่างไร")
axes[1].set_xlabel("พื้นที่การเกษตรเสียหาย (พันไร่) ต่อจังหวัดต่อปี")
axes[1].set_ylabel("จำนวนจังหวัด-ปี")
axes[1].axvline(a.mean(), color="#d93025", ls="--", lw=1.5, label=f"ค่าเฉลี่ย {a.mean():,.1f} พันไร่")
axes[1].axvline(a.median(), color="#1e8e3e", ls="-", lw=1.5, label=f"ค่ากลาง {a.median():,.1f} พันไร่")
axes[1].legend(fontsize=8)
plt.tight_layout()
savefig(fig, "eda1_hist_people_agri")
plt.show()

ratio = p.mean() / p.median() if p.median() else np.nan
explain(
    question="ผู้ได้รับผลกระทบและพื้นที่เกษตรเสียหายต่อจังหวัดต่อปี กระจายตัวอย่างไร",
    what=f"แท่งกองอยู่ทางซ้ายเกือบทั้งหมด มีไม่กี่แท่งยื่นไปทางขวาไกลมาก ค่าเฉลี่ยผู้ได้รับผลกระทบจึงสูงกว่าค่ากลาง {ratio:.1f} เท่า",
    so_what="จังหวัดส่วนใหญ่เสียหายไม่มาก แต่มีส่วนน้อยที่เสียหายหนักจนดึงค่าเฉลี่ยขึ้น ใช้ค่าเฉลี่ยอย่างเดียวจะเข้าใจผิด "
            "(ค่ากลาง = ค่าของจังหวัดที่อยู่ตรงกลางเมื่อเรียงจากน้อยไปมาก)",
    now_what="รายงานค่ากลางคู่กับค่าเฉลี่ยเสมอ และวางแผนงบโดยดูกลุ่มจังหวัดที่เสียหายหนักแยกต่างหาก",
    n=len(master), period=PERIOD,
)

# %%
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.boxplot([master.loc[master["year"] == y, "people"].dropna() / 1000 for y in YEARS],
           tick_labels=[str(y) for y in YEARS])
ax.set_title("คำถาม: ความรุนแรงรายจังหวัดในแต่ละปีต่างกันแค่ไหน")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("ผู้ได้รับผลกระทบ (พันคน) ต่อจังหวัด")
plt.tight_layout()
savefig(fig, "eda1_box_people_year")
plt.show()

med = master.groupby("year")["people"].median()
explain(
    question="ความรุนแรงรายจังหวัดในแต่ละปีต่างกันแค่ไหน",
    what=f"วิธีอ่าน: เส้นกลางกล่องคือจังหวัดตรงกลาง จุดลอยด้านบนคือจังหวัดที่สูงกว่าจังหวัดอื่นมาก "
         f"จังหวัดตรงกลางต่ำสุดอยู่ปี {int(med.idxmin())} ({med.min():,.0f} คน) และสูงสุดปี {int(med.idxmax())} ({med.max():,.0f} คน)",
    so_what="ทุกปีมีจังหวัดที่สูงกว่ากลุ่มมาก รูปแบบนี้ซ้ำทุกปี ไม่ใช่เรื่องบังเอิญของปีใดปีหนึ่ง",
    now_what="จัดกลุ่มจังหวัดตามความรุนแรงก่อนจัดสรรงบ แทนการเฉลี่ยงบเท่ากันทุกจังหวัด",
    n=len(master), period=PERIOD,
)

# %% [markdown]
# **กราฟแบบที่คนทั่วไปอ่านง่ายกว่า (ใช้บนเว็บ):** แบ่งจังหวัด-ปีเป็น 3 ระดับด้วยคำพูด
# เส้นแบ่ง 10,000 และ 100,000 คน เป็น **เกณฑ์ที่ทีมตั้งเอง** ใช้แบ่งกลุ่มให้อ่านง่าย ไม่ใช่มาตรฐานทางการ
# หน่วยนับคือ "จังหวัด-ปี" (จังหวัดเดียวกันต่างปีนับแยกกัน) เพราะจำนวนจังหวัดที่มีบันทึกไม่เท่ากันทุกปี

# %%
BANDS = [(-1, 10_000, "น้อยกว่า 10,000 คน"), (10_000, 100_000, "10,000 - 100,000 คน"),
         (100_000, float("inf"), "มากกว่า 100,000 คน")]
band_rows = []
for lo_b, hi_b, label in BANDS:
    s = master["people"]
    band_rows.append({"ระดับ": label, "จังหวัด-ปี": int(((s > lo_b) & (s <= hi_b)).sum())})
band_rows.append({"ระดับ": "ไม่มีตัวเลข", "จังหวัด-ปี": int(master["people"].isna().sum())})
bands = pd.DataFrame(band_rows)
bands["สัดส่วน (%)"] = (100 * bands["จังหวัด-ปี"] / bands["จังหวัด-ปี"].sum()).round(1)
save_csv(bands, "eda1_people_bands", EDA)
show(bands)

fig, ax = plt.subplots(figsize=(9, 3.6))
ax.barh(bands["ระดับ"][::-1], bands["จังหวัด-ปี"][::-1],
        color=["#9aa0a6", "#d93025", "#f9ab00", "#1a73e8"])
for i, (v, pc) in enumerate(zip(bands["จังหวัด-ปี"][::-1], bands["สัดส่วน (%)"][::-1])):
    ax.text(v, i, f"  {v} ({pc}%)", va="center", fontsize=9)
ax.set_title("คำถาม: ในแต่ละปี จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน")
ax.set_xlabel("จำนวนจังหวัด-ปี")
ax.set_ylabel("ผู้ได้รับผลกระทบต่อจังหวัดต่อปี")
plt.tight_layout()
savefig(fig, "eda1_bands_people")
plt.show()

big = bands.iloc[2]
explain(
    question="ในแต่ละปี จังหวัดส่วนใหญ่ได้รับผลกระทบมากแค่ไหน",
    what=f"มีเพียง {big['จังหวัด-ปี']} จังหวัด-ปี ({big['สัดส่วน (%)']}%) ที่มีผู้ได้รับผลกระทบเกิน 100,000 คน "
         f"ส่วนใหญ่อยู่ในระดับต่ำกว่า 10,000 คน",
    so_what="ความเสียหายหนักเกิดกับจังหวัดส่วนน้อย ไม่ได้กระจายทั่วประเทศเท่ากัน",
    now_what="จัดงบตามกลุ่มความรุนแรง ไม่จัดเท่ากันทุกจังหวัด",
    n=len(master), period=PERIOD,
    limit="เส้นแบ่ง 10,000 และ 100,000 คนเป็นเกณฑ์ที่ทีมตั้งเอง และปี 2567 มี 17 จังหวัดที่ไม่มีตัวเลข",
)

# %% [markdown]
# # ขั้นที่ 7/9 แนวโน้ม จัดอันดับ ความสัมพันธ์
#
# ## 7.1 ยอดรวมรายปีและเปอร์เซ็นต์การเปลี่ยนแปลง

# %%
yearly = master.groupby("year")[METRICS].sum(min_count=1)
yearly_n = master.groupby("year")["province"].nunique()
# จังหวัดที่ "มีตัวเลข" ผู้ได้รับผลกระทบจริง (ปี 2567 มี 17 จังหวัดที่มีแถวบันทึกแต่ไม่มีตัวเลข)
yearly_n_num = master[master["people"].notna()].groupby("year")["province"].nunique()
trend = yearly.copy()
for m in METRICS:
    trend[m + "_pct"] = yearly[m].pct_change() * 100
    n_m = master[master[m].notna()].groupby("year")["province"].nunique()
    trend[m + "_per_prov"] = yearly[m] / n_m   # หารเฉพาะจังหวัดที่มีตัวเลขของตัวชี้วัดนั้น

tbl = pd.DataFrame({
    "ปี พ.ศ.": yearly.index,
    "จังหวัดที่มีบันทึก": yearly_n.values,
    "จังหวัดที่มีตัวเลขผู้ได้รับผลกระทบ": yearly_n_num.values,
    "ผู้ได้รับผลกระทบ (คน-ครั้ง)": yearly["people"].values,
    "% เปลี่ยนจากปีก่อน": trend["people_pct"].round(1).values,
    "เฉลี่ยต่อจังหวัดที่มีตัวเลข (คน)": trend["people_per_prov"].round(0).values,
    "ครัวเรือน": yearly["households"].values,
    "ผู้เสียชีวิต (คน)": yearly["deaths"].values,
    "เกษตร (ไร่)": yearly["agri_rai"].round(0).values,
})
save_csv(tbl, "eda2_yearly_totals", EDA)
show(tbl)

# %%
fig, axes = plt.subplots(2, 2, figsize=(12, 7))
titles = {
    "people": "ผู้ได้รับผลกระทบ (คน-ครั้ง)",
    "households": "ผู้ได้รับผลกระทบ (ครัวเรือน-ครั้ง)",
    "deaths": "ผู้เสียชีวิต (คน)",
    "agri_rai": "พื้นที่การเกษตรเสียหาย (ไร่)",
}
for ax, m in zip(axes.ravel(), METRICS):
    ax.plot(yearly.index, yearly[m], marker="o", color="#2d6cdf", label="ยอดรวมทั้งประเทศ")
    ax.set_title(titles[m], fontsize=11)
    ax.set_xlabel("ปี พ.ศ.")
    ax.set_ylabel(titles[m])
    ax.grid(alpha=0.3)
fig.suptitle("คำถาม: 7 ปีที่ผ่านมา ความเสียหายจากอุทกภัยของประเทศเปลี่ยนไปอย่างไร", fontsize=13)
plt.tight_layout()
savefig(fig, "eda2_trend_4metrics")
plt.show()

hi, lo = int(yearly["people"].idxmax()), int(yearly["people"].idxmin())
explain(
    question="7 ปีที่ผ่านมา ความเสียหายจากอุทกภัยของประเทศเปลี่ยนไปอย่างไร",
    what=f"ผู้ได้รับผลกระทบสูงสุดปี {hi} ({yearly['people'].max():,.0f} คน-ครั้ง) ต่ำสุดปี {lo} ({yearly['people'].min():,.0f} คน-ครั้ง) และปี {max(YEARS)} สูงกว่าปี {min(YEARS)} {yearly['people'].iloc[-1] / yearly['people'].iloc[0]:.1f} เท่า",
    so_what="แนวโน้มไม่ได้ขึ้นลงเป็นเส้นตรง แต่สองปีล่าสุดสูงกว่าช่วงต้นช่วงอย่างชัดเจน",
    now_what="วางงบป้องกันแบบหลายปี ไม่ใช่ตั้งงบตามความเสียหายของปีที่แล้วปีเดียว",
    n=len(master), period=PERIOD,
    limit="จำนวนจังหวัดที่มีบันทึกต่างกันทุกปี และปี 2567 มี 17 จาก 72 จังหวัดที่ไม่มีตัวเลขเลย ยอดรวมปีนั้นจึงต่ำกว่าความจริง",
)

# %% [markdown]
# ## 7.2 ท่วมกว้างขึ้น หรือท่วมหนักขึ้น
# ```
# ผู้ได้รับผลกระทบรวมทั้งปี = จำนวนจังหวัดที่มีตัวเลข x ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด
#                              (ท่วมกว้างแค่ไหน)          (ท่วมหนักแค่ไหน)
# ```
# ดูสองเส้นนี้คู่กัน เส้นไหนขึ้นเร็วกว่า ยอดรวมก็ขึ้นเพราะเส้นนั้น
# ปี 2567 วาดเป็นจุดกลวง เพราะมี 17 จังหวัดที่ไม่มีตัวเลข จำนวนจังหวัดปีนั้นจึงต่ำกว่าความจริง

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
ppp = trend["people_per_prov"]
for ax, series, title, ylab, color in [
        (axes[0], yearly_n_num, "จำนวนจังหวัดที่มีตัวเลข (ท่วมกว้างแค่ไหน)", "จำนวนจังหวัด", "#1a73e8"),
        (axes[1], ppp / 1000, "ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด (ท่วมหนักแค่ไหน)", "พันคนต่อจังหวัด", "#d93025")]:
    ax.plot(series.index, series.values, color=color, marker="o")
    ax.plot([2567], [series.loc[2567]], marker="o", markersize=11, mfc="white", mec=color, ls="none",
            label="ปี 2567: 17 จังหวัดไม่มีตัวเลข")
    for x, v in series.items():
        ax.annotate(f"{v:,.0f}", (x, v), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=8)
    ax.set_title(title, fontsize=11)
    ax.set_xlabel("ปี พ.ศ.")
    ax.set_ylabel(ylab)
    ax.set_ylim(0, series.max() * 1.18)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
fig.suptitle("คำถาม: ปีที่ความเสียหายพุ่งขึ้น เป็นเพราะท่วมกว้างขึ้นหรือท่วมหนักขึ้น", fontsize=13)
plt.tight_layout()
savefig(fig, "eda2_width_vs_severity")
plt.show()

y_last = max(YEARS)
# เทียบกับปีล่าสุดที่ "ทุกจังหวัดที่มีบันทึกมีตัวเลข" ไม่ใช่ปีก่อนหน้าตรง ๆ
# เพราะปี 2567 มี 17 จังหวัดไม่มีตัวเลข จำนวนจังหวัดปีนั้นจึงต่ำกว่าความจริง
_n_rec = master.groupby("year")["province"].nunique()
_complete = [y for y in YEARS if y < y_last and yearly_n_num.loc[y] == _n_rec.loc[y]]
y_prev = _complete[-1] if _complete else y_last - 1
explain(
    question="ปีที่ความเสียหายพุ่งขึ้น เป็นเพราะท่วมกว้างขึ้นหรือท่วมหนักขึ้น",
    what=f"เทียบปี {y_prev} (ปีล่าสุดที่ข้อมูลครบ) กับปี {y_last} จังหวัดที่มีตัวเลขเปลี่ยนจาก {yearly_n_num.loc[y_prev]} เป็น {yearly_n_num.loc[y_last]} จังหวัด "
         f"แต่ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัดเปลี่ยนจาก {ppp.loc[y_prev]:,.0f} เป็น {ppp.loc[y_last]:,.0f} คน "
         f"(เพิ่ม {100 * (ppp.loc[y_last] / ppp.loc[y_prev] - 1):.0f}%)",
    so_what="ปีล่าสุดความรุนแรงต่อจังหวัดเพิ่มขึ้นชัดเจน ส่วนจำนวนจังหวัดใกล้เคียงเดิม",
    now_what="ให้น้ำหนักกับการลงทุนป้องกันในจังหวัดที่โดนหนัก มากกว่าการขยายพื้นที่เฝ้าระวังอย่างเดียว",
    n=len(master), period=PERIOD,
    limit="จำนวนจังหวัดปี 2567 ต่ำกว่าความจริงเพราะมี 17 จังหวัดไม่มีตัวเลข และค่าเฉลี่ยต่อจังหวัดได้รับผลจากจังหวัดใหญ่ไม่กี่แห่ง",
)

# %% [markdown]
# ## 7.3 Top 10 จังหวัดผู้ได้รับผลกระทบสะสม 7 ปี และพาเรโต
# หน่วยเป็น **คน-ครั้ง** เพราะคนเดิมที่ถูกท่วมหลายปีถูกนับซ้ำตามจำนวนปี

# %%
cum = (master.groupby("province")
       .agg(people=("people", "sum"), households=("households", "sum"),
            deaths=("deaths", "sum"), agri_rai=("agri_rai", "sum"),
            years_with_record=("year", "nunique"))
       .sort_values("people", ascending=False))
cum["share_pct"] = 100 * cum["people"] / cum["people"].sum()
cum["cum_share_pct"] = cum["share_pct"].cumsum()
top10 = cum.head(10).reset_index()
save_csv(cum.reset_index(), "eda2_province_cumulative", EDA)

t = top10[["province", "people", "years_with_record", "share_pct", "cum_share_pct"]].copy()
t.columns = ["จังหวัด", "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)", "จำนวนปีที่มีบันทึก", "สัดส่วนของทั้งประเทศ (%)", "สะสม (%)"]
t["สัดส่วนของทั้งประเทศ (%)"] = t["สัดส่วนของทั้งประเทศ (%)"].round(1)
t["สะสม (%)"] = t["สะสม (%)"].round(1)
t.insert(0, "อันดับ", range(1, 11))
save_csv(t, "eda2_top10_people", EDA)
show(t)

# %%
fig, ax1 = plt.subplots(figsize=(11, 4.8))
d = top10.iloc[::-1]
ax1.barh(d["province"], d["people"] / 1e6, color="#2d6cdf")
ax1.set_xlabel("ผู้ได้รับผลกระทบสะสม 7 ปี (ล้านคน-ครั้ง)")
ax1.set_ylabel("จังหวัด")
ax1.set_title("คำถาม: 10 จังหวัดใดมีผู้ได้รับผลกระทบสะสมสูงที่สุดใน 7 ปี")
for i, v in enumerate(d["people"] / 1e6):
    ax1.text(v, i, f" {v:,.2f}", va="center", fontsize=9)
plt.tight_layout()
savefig(fig, "eda2_top10_bar")
plt.show()

share10 = cum.head(10)["share_pct"].sum()
explain(
    question="10 จังหวัดใดมีผู้ได้รับผลกระทบสะสมสูงที่สุดใน 7 ปี",
    what=f"อันดับ 1 คือ {top10.iloc[0]['province']} {top10.iloc[0]['people']:,.0f} คน-ครั้ง และ 10 จังหวัดแรกรวมกันคิดเป็น {share10:.1f}% ของทั้งประเทศ",
    so_what="ความเสียหายกระจุกตัวสูง การทุ่มทรัพยากรที่ไม่กี่จังหวัดจึงครอบคลุมผลกระทบส่วนใหญ่ได้",
    now_what="ใช้ 10 จังหวัดนี้เป็นกลุ่มเป้าหมายแรกของงบป้องกัน แล้วค่อยขยายตามลำดับพาเรโต",
    n=len(master), period=PERIOD,
    limit="เป็นคน-ครั้ง ไม่ใช่คนไม่ซ้ำ และยังไม่ได้หารด้วยจำนวนประชากรของจังหวัด",
)

# %%
fig, ax1 = plt.subplots(figsize=(11, 4.5))
k = 20
dd = cum.head(k).reset_index()
ax1.bar(range(k), dd["share_pct"], color="#bcd2f7")
ax1.set_xticks(range(k), dd["province"], rotation=75, fontsize=8)
ax1.set_ylabel("สัดส่วนของผู้ได้รับผลกระทบทั้งประเทศ (%)")
ax1.set_xlabel("จังหวัด (เรียงจากมากไปน้อย)")
# แท่งและเส้นเป็นหน่วย % เหมือนกัน จึงใช้แกนเดียว ไม่ต้องมีแกนคู่
ax1.plot(range(k), dd["cum_share_pct"], marker="o", color="#d93025", label="รวมสะสมตั้งแต่อันดับ 1 (%)")
ax1.axhline(80, color="#888", ls="--", lw=1)
ax1.text(k - 0.5, 81, "80%", fontsize=9, color="#555", ha="right")
ax1.set_ylabel("สัดส่วนของผู้ได้รับผลกระทบทั้งประเทศ (%)")
ax1.set_ylim(0, 105)
ax1.legend(["รวมสะสมตั้งแต่อันดับ 1 (%)", "เส้น 80%", "สัดส่วนของจังหวัดนั้น (%)"], fontsize=8, loc="center right")
ax1.set_title("คำถาม: ต้องดูแลกี่จังหวัดจึงจะครอบคลุมผู้ได้รับผลกระทบ 80%")
plt.tight_layout()
savefig(fig, "eda2_pareto")
plt.show()

n80 = int((cum["cum_share_pct"] < 80).sum() + 1)
explain(
    question="ต้องดูแลกี่จังหวัดจึงจะครอบคลุมผู้ได้รับผลกระทบ 80%",
    what=f"{n80} จังหวัดแรกรวมกันได้ {cum['cum_share_pct'].iloc[n80-1]:.1f}% ของผู้ได้รับผลกระทบทั้งหมด จากจังหวัดที่มีบันทึกทั้งหมด {len(cum)} จังหวัด",
    so_what=f"จังหวัดที่เหลืออีก {len(cum) - n80} จังหวัดรวมกันคิดเป็นไม่ถึง 20%",
    now_what=f"แบ่งงบเป็นสองชั้น: ชั้นเร่งด่วนสำหรับ {n80} จังหวัดแรก และชั้นเฝ้าระวังสำหรับที่เหลือ",
    n=len(cum), period=PERIOD,
)

# %% [markdown]
# ## 7.4 จังหวัดที่เกิดอุทกภัยครบทุกปี เทียบ 2 นิยาม
# - **นิยาม ก** มีแถวบันทึกของจังหวัดนั้นครบทั้ง 7 ปี
# - **นิยาม ข** ผู้ได้รับผลกระทบมากกว่า 0 ครบทั้ง 7 ปี

# %%
def_a = set(cum[cum["years_with_record"] == 7].index)
pos = master[master["people"].fillna(0) > 0]
def_b = set(pos.groupby("province")["year"].nunique().pipe(lambda s: s[s == 7]).index)

compare_def = pd.DataFrame([
    {"นิยาม": "ก) มีแถวบันทึกครบ 7 ปี", "จำนวนจังหวัด": len(def_a)},
    {"นิยาม": "ข) ผู้ได้รับผลกระทบ > 0 ครบ 7 ปี", "จำนวนจังหวัด": len(def_b)},
    {"นิยาม": "เข้าเกณฑ์ทั้งสองนิยาม", "จำนวนจังหวัด": len(def_a & def_b)},
])
show(compare_def)
print()
print("จังหวัดที่เข้านิยาม ก แต่ไม่เข้านิยาม ข และเหตุผลรายจังหวัด:")
why = []
for p in sorted(def_a - def_b):
    g = master[master["province"] == p].set_index("year")["people"]
    zero_y = [int(y) for y, v in g.items() if v == 0]
    blank_y = [int(y) for y, v in g.items() if pd.isna(v)]
    why.append({"จังหวัด": p,
                "ปีที่ผู้ได้รับผลกระทบเป็น 0": ", ".join(map(str, zero_y)) or "-",
                "ปีที่ไม่มีตัวเลข": ", ".join(map(str, blank_y)) or "-",
                "อันดับผลกระทบสะสม": int(list(cum.index).index(p)) + 1})
why_b = pd.DataFrame(why).sort_values("อันดับผลกระทบสะสม")
save_csv(why_b, "eda2_def_b_reasons", EDA)
show(why_b, 30)
print()
print("ข้อสังเกต: นิยาม ข ไวต่อค่า 0 และค่าว่างเพียงปีเดียว จังหวัดที่อยู่อันดับต้นของผลกระทบสะสมจึงหลุดได้")
print("ข้อมูลบอกไม่ได้ว่าค่า 0 เหล่านี้คือไม่มีผู้ได้รับผลกระทบจริง หรือไม่ได้รายงาน ทีมจึงใช้นิยาม ก เป็นหลัก")

chronic = (cum.loc[sorted(def_a)]
           .sort_values("people", ascending=False)
           .reset_index()[["province", "people", "households", "deaths", "agri_rai"]])
chronic.columns = ["จังหวัด", "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)", "ครัวเรือนสะสม", "ผู้เสียชีวิตสะสม (คน)", "เกษตรสะสม (ไร่)"]
chronic.insert(0, "อันดับ", range(1, len(chronic) + 1))
save_csv(chronic, "eda2_chronic_provinces", EDA)
print()
print(f"จังหวัดที่เกิดอุทกภัยครบทุกปี (นิยาม ก) มี {len(chronic)} จังหวัด เรียงตามผลกระทบสะสม 15 อันดับแรก:")
show(chronic.head(15))

# %%
both = [p for p in top10["province"] if p in def_a]
explain(
    question="จังหวัดไหนเป็นพื้นที่เสี่ยงซ้ำซากจริง",
    what=f"มี {len(def_a)} จังหวัดที่มีบันทึกอุทกภัยครบทั้ง 7 ปี และ {len(both)} จังหวัดในนั้นอยู่ใน Top 10 ผลกระทบสะสมด้วย",
    so_what="จังหวัดที่ทั้งเกิดบ่อยและเสียหายหนัก คือกลุ่มที่การลงทุนป้องกันคุ้มที่สุด เพราะได้ใช้ทุกปี",
    now_what="แยกงบเป็นงบโครงสร้างถาวรสำหรับกลุ่มซ้ำซาก และงบฉุกเฉินสำหรับจังหวัดที่ท่วมนาน ๆ ครั้งแต่หนัก",
    n=len(cum), period=PERIOD,
    limit="จังหวัดที่ไม่มีบันทึกบางปี แปลว่าไม่มีรายงานในไฟล์ ไม่ได้ยืนยันว่าไม่เกิดเหตุเลย",
)

# %% [markdown]
# ## 7.5 อันดับเปลี่ยนไหม ถ้าจัดด้วยตัวชี้วัดอื่น
# ถ้าอันดับเปลี่ยนมาก แปลว่าการใช้ตัวชี้วัดเดียวตัดสินการจัดสรรงบจะพลาดบางจังหวัด

# %%
rank_tbl = pd.DataFrame({"อันดับ": range(1, 11)})
for m in METRICS:
    rank_tbl["จัดด้วย " + STD_TH[m]] = list(cum.sort_values(m, ascending=False).head(10).index)
save_csv(rank_tbl, "eda2_rank_by_metric", EDA)
show(rank_tbl)

sets = {m: set(cum.sort_values(m, ascending=False).head(10).index) for m in METRICS}
core = set.intersection(*sets.values())
print()
print("จังหวัดที่ติด Top 10 ทุกตัวชี้วัด:", ", ".join(sorted(core)) or "ไม่มี")
for m in METRICS[1:]:
    only = sets[m] - sets["people"]
    print(f"ติด Top 10 ด้าน{STD_TH[m]} แต่ไม่ติดด้านผู้ได้รับผลกระทบ:", ", ".join(sorted(only)) or "ไม่มี")

# %% [markdown]
# ## 7.6 ความสัมพันธ์ระหว่างตัวชี้วัด
# ใช้ค่าสหสัมพันธ์ (ค่าระหว่าง -1 ถึง 1) บอกว่าสองเรื่องขึ้นลงไปด้วยกันแค่ไหน
# **ไม่ได้แปลว่าเป็นสาเหตุของกัน**

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
d = master.dropna(subset=["people", "households"])
axes[0].scatter(d["people"] / 1000, d["households"] / 1000, s=14, alpha=0.5, color="#2d6cdf")
r1 = d["people"].corr(d["households"])
axes[0].set_title(f"ผู้ได้รับผลกระทบ กับ ครัวเรือน (r = {r1:.2f})", fontsize=11)
axes[0].set_xlabel("ผู้ได้รับผลกระทบ (พันคน)")
axes[0].set_ylabel("ผู้ได้รับผลกระทบ (พันครัวเรือน)")

d2 = master.dropna(subset=["people", "deaths"])
axes[1].scatter(d2["people"] / 1000, d2["deaths"], s=14, alpha=0.5, color="#d93025")
r2 = d2["people"].corr(d2["deaths"])
axes[1].set_title(f"ผู้ได้รับผลกระทบ กับ ผู้เสียชีวิต (r = {r2:.2f})", fontsize=11)
axes[1].set_xlabel("ผู้ได้รับผลกระทบ (พันคน)")
axes[1].set_ylabel("ผู้เสียชีวิต (คน)")
fig.suptitle("คำถาม: ตัวชี้วัดความเสียหายแต่ละตัวไปด้วยกันแค่ไหน", fontsize=13)
plt.tight_layout()
savefig(fig, "eda2_scatter_corr")
plt.show()

by_year = pd.DataFrame([{
    "ปี พ.ศ.": y,
    "r ผู้ได้รับผลกระทบ-ครัวเรือน": round(master[master["year"] == y]["people"].corr(master[master["year"] == y]["households"]), 2),
    "r ผู้ได้รับผลกระทบ-ผู้เสียชีวิต": round(master[master["year"] == y]["people"].corr(master[master["year"] == y]["deaths"]), 2),
} for y in YEARS])
save_csv(by_year, "eda2_corr_by_year", EDA)
show(by_year)

explain(
    question="ตัวชี้วัดความเสียหายแต่ละตัวไปด้วยกันแค่ไหน",
    what=f"ผู้ได้รับผลกระทบกับครัวเรือนสัมพันธ์กันสูงมาก (r = {r1:.2f}) แต่กับผู้เสียชีวิตสัมพันธ์กันน้อยกว่ามาก (r = {r2:.2f})",
    so_what="จังหวัดที่คนเดือดร้อนเยอะไม่ได้แปลว่ามีผู้เสียชีวิตเยอะ สองเรื่องนี้ต้องใช้มาตรการคนละแบบ",
    now_what="ใช้ผู้ได้รับผลกระทบวางแผนการอพยพและการเยียวยา ใช้ผู้เสียชีวิตวางแผนระบบเตือนภัยและการกู้ภัย",
    n=len(d), period=PERIOD,
    limit="เป็นความสัมพันธ์ที่พบในข้อมูล ไม่ใช่ความเป็นเหตุเป็นผล และค่า r รายปีไม่เท่ากันทุกปี",
)

# %% [markdown]
# # ขั้นที่ 8/9 ค่าผิดปกติและค่าว่างเชิงสำรวจ
#
# ## 8.1 ค่าผิดปกติ: พบที่ไหน เมื่อไร บ่อยแค่ไหน

# %%
out_rows = []
for y in YEARS:
    g = master[master["year"] == y]
    lo, hi_b = iqr_bounds(g["people"].dropna())
    o = g[g["people"] > hi_b].sort_values("people", ascending=False)
    for _, r in o.iterrows():
        out_rows.append({"ปี พ.ศ.": y, "จังหวัด": r["province"],
                         "ผู้ได้รับผลกระทบ (คน)": r["people"],
                         "ขอบบน IQR ของปีนั้น": round(hi_b, 0),
                         "สูงกว่าขอบบนกี่เท่า": round(r["people"] / hi_b, 1)})
outliers = pd.DataFrame(out_rows)
save_csv(outliers, "eda3_outliers", EDA)
print(f"จังหวัด-ปีที่เกินขอบบน IQR ด้านผู้ได้รับผลกระทบ: {len(outliers)} รายการ")
show(outliers.sort_values("ผู้ได้รับผลกระทบ (คน)", ascending=False).head(15))
print()
freq = outliers["จังหวัด"].value_counts()
print("จังหวัดที่ติดค่าสูงผิดจากกลุ่มบ่อยที่สุด:")
show(freq.head(10).reset_index().rename(columns={"จังหวัด": "จังหวัด", "count": "จำนวนปีที่ติด"}))
print()
print("หมายเหตุ: เกณฑ์ IQR เป็นค่าตั้งต้นที่ทีมตั้งเอง ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ")

# %% [markdown]
# ## 8.2 รูปแบบการขาดหายและผลต่อการจัดอันดับ
# ทดสอบว่า ถ้าเอาปีที่ข้อมูลว่างมากที่สุดออก อันดับ Top 10 จะเปลี่ยนไหม

# %%
blank_year = (missing_zero[missing_zero["ตัวชี้วัด"] == STD_TH["people"]]
              [["ปี พ.ศ.", "ค่าว่าง (%)"]].set_index("ปี พ.ศ."))
worst_year = int(blank_year["ค่าว่าง (%)"].idxmax())
cum_wo = (master[master["year"] != worst_year].groupby("province")["people"].sum(min_count=1)
          .sort_values(ascending=False))
cmp_rank = pd.DataFrame({
    "อันดับ": range(1, 11),
    "Top 10 ใช้ข้อมูลครบ 7 ปี": list(cum.head(10).index),
    f"Top 10 ถ้าตัดปี {worst_year} ออก": list(cum_wo.head(10).index),
})
cmp_rank["เหมือนกันไหม"] = np.where(cmp_rank.iloc[:, 1] == cmp_rank.iloc[:, 2], "เหมือน", "ต่าง")
save_csv(cmp_rank, "eda3_rank_without_worst_year", EDA)
show(cmp_rank)
drop_out = [p for p in cum.head(10).index if p not in cum_wo.head(10).index]
print()
print(f"ปีที่ข้อมูลว่างมากที่สุดคือปี {worst_year} (ว่าง {blank_year['ค่าว่าง (%)'].max()}% ของแถว)")
print("จังหวัดที่หลุด Top 10 ถ้าตัดปีนั้นออก:", ", ".join(drop_out) or "ไม่มี")

# %%
fig, ax = plt.subplots(figsize=(10, 4.3))
piv = missing_zero.pivot(index="ปี พ.ศ.", columns="ตัวชี้วัด", values="ค่าว่าง (%)")[[STD_TH[m] for m in METRICS]]
piv.plot(kind="bar", ax=ax, width=0.82)
ax.set_title("คำถาม: ข้อมูลที่ขาดหายกระจุกอยู่ที่ปีไหน")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("สัดส่วนแถวที่เป็นค่าว่าง (%)")
ax.tick_params(axis="x", rotation=0)
ax.legend(title="ตัวชี้วัด", fontsize=8, title_fontsize=8)
plt.tight_layout()
savefig(fig, "eda3_missing_pattern")
plt.show()

explain(
    question="ข้อมูลที่ขาดหายกระจุกอยู่ที่ปีไหน",
    what=f"ปี {worst_year} แถวรายหมู่บ้านไม่มีตัวเลขผู้ได้รับผลกระทบ {blank_year['ค่าว่าง (%)'].max()}% "
         f"และระดับจังหวัด {int(yearly_n.loc[worst_year] - yearly_n_num.loc[worst_year])} จาก {int(yearly_n.loc[worst_year])} "
         f"จังหวัดไม่มีตัวเลขเลย ปีอื่นทุกจังหวัดที่มีบันทึกมีตัวเลขครบ",
    so_what=("ถึงอย่างนั้น อันดับ Top 10 ก็ไม่เปลี่ยนเมื่อตัดปีนั้นออก แปลว่าข้อสรุปเรื่องพื้นที่เสี่ยงยังมั่นคง"
             if not drop_out else f"และอันดับเปลี่ยนจริง จังหวัดที่หลุดคือ {', '.join(drop_out)}"),
    now_what="ระบุสัดส่วนค่าว่างกำกับทุกกราฟของปีนั้น และเสนอให้เจ้าของข้อมูลกรอก 0 แทนการเว้นว่าง",
    n=len(master), period=PERIOD,
)

# %% [markdown]
# ## 8.3 ผลของนิยามพื้นที่การเกษตรที่ต่างกัน ต่อกราฟแนวโน้ม
# ปี 2566 แยกหมวดย่อยได้ จึงคำนวณเส้นที่เทียบได้กับปี 2562-2565 มาเทียบให้เห็น

# %%
other_2566 = float(agri_sub.loc[agri_sub["หมวดย่อย"] == "อื่น ๆ", "ไร่"].iloc[0])
agri_file = yearly["agri_rai"].copy()
agri_adj = agri_file.copy()
agri_adj.loc[2566] = agri_file.loc[2566] - other_2566

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(agri_file.index, agri_file / 1e6, marker="o", color="#7a5195", label="ตามคอลัมน์ในไฟล์ (นิยามเปลี่ยนปี 2566)")
ax.plot([2562, 2563, 2564, 2565, 2566], agri_adj.loc[[2562, 2563, 2564, 2565, 2566]] / 1e6,
        marker="s", ls="--", color="#1e8e3e", label="ปรับนิยามให้เทียบได้ (ไม่รวมหมวดอื่น ๆ)")
ax.axvline(2565.5, color="#888", ls=":", lw=1.2)
ax.text(2565.6, ax.get_ylim()[1] * 0.92, "นิยามเปลี่ยนตั้งแต่ปี 2566", fontsize=9, color="#555")
ax.set_title("คำถาม: พื้นที่เกษตรเสียหายที่เพิ่มขึ้น เป็นเพราะเสียหายจริงหรือเพราะนิยามเปลี่ยน")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("พื้นที่การเกษตรเสียหาย (ล้านไร่)")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
plt.tight_layout()
savefig(fig, "eda3_agri_definition")
plt.show()

explain(
    question="พื้นที่เกษตรเสียหายที่เพิ่มขึ้น เป็นเพราะเสียหายจริงหรือเพราะนิยามเปลี่ยน",
    what=f"ปี 2566 ตัวเลขตามไฟล์คือ {agri_file.loc[2566]:,.0f} ไร่ แต่ถ้านับแบบเดียวกับปีก่อนหน้าจะเหลือ {agri_adj.loc[2566]:,.0f} ไร่ ต่างกัน {100 * other_2566 / agri_file.loc[2566]:.1f}%",
    so_what="ส่วนต่างเกือบครึ่งมาจากหมวด อื่น ๆ ที่เพิ่งถูกนับรวมตั้งแต่ปี 2566 ไม่ใช่ความเสียหายที่เพิ่มขึ้นทั้งหมด",
    now_what="เวลานำเสนอแนวโน้มเกษตร ให้แยกช่วงปี 2562-2565 กับ 2566-2568 และติดป้ายกำกับว่านิยามต่างกัน",
    n=len(master), period=PERIOD,
    limit="ปี 2567-2568 ไม่มีชีตรายละเอียด จึงปรับนิยามให้เทียบได้เฉพาะปี 2566",
)

# %% [markdown]
# # ขั้นที่ 9/9 ตอบโจทย์ Insight และข้อเสนอจัดสรรงบ
#
# ## 9.1 จัดกลุ่มจังหวัดด้วยความถี่และความรุนแรง
# ความถี่ = จำนวนปีที่มีบันทึกใน 7 ปี | ความรุนแรง = ค่ากลางผู้ได้รับผลกระทบต่อปีที่มีบันทึก
# แบ่งด้วยค่ากลางของทั้งประเทศ (เกณฑ์ตั้งต้นที่ทีมตั้งเอง)

# %%
sev = (master.groupby("province")
       .agg(years=("year", "nunique"), median_people=("people", "median"),
            total_people=("people", "sum"), total_deaths=("deaths", "sum"))
       .reset_index())
cut_freq = 6                                   # "เกิดบ่อย" = มีบันทึกตั้งแต่ 6 ปีขึ้นไปจาก 7 ปี
cut_sev = sev["median_people"].quantile(0.75)  # "รุนแรง" = อยู่ใน 25% บนของค่ากลางรายจังหวัด


def group_of(r):
    bad = r["median_people"] >= cut_sev
    often = r["years"] >= cut_freq
    if often and bad:
        return "ซ้ำซากและรุนแรง"
    if often and not bad:
        return "ซ้ำซากแต่ความรุนแรงต่ำ"
    if not often and bad:
        return "นาน ๆ ครั้งแต่รุนแรง"
    return "ความเสี่ยงต่ำ"


sev["กลุ่ม"] = sev.apply(group_of, axis=1)
# หมายเหตุ: ไม่ตั้งชื่อคอลัมน์เป็นภาษาไทยใน agg() เพราะ Python แปลงสระอำในชื่อตัวแปรเป็นรูปอื่น
grp = (sev.groupby("กลุ่ม")
       .agg(n_prov=("province", "size"),
            sum_people=("total_people", "sum"),
            sum_deaths=("total_deaths", "sum"))
       .reset_index()
       .rename(columns={"n_prov": "จำนวนจังหวัด", "sum_people": "ผู้ได้รับผลกระทบสะสม",
                        "sum_deaths": "ผู้เสียชีวิตสะสม"}))
grp["สัดส่วนผลกระทบ (%)"] = (100 * grp["ผู้ได้รับผลกระทบสะสม"] / grp["ผู้ได้รับผลกระทบสะสม"].sum()).round(1)
save_csv(sev, "eda4_province_groups", EDA)
save_csv(grp, "eda4_group_summary", EDA)
show(grp)

# %%
fig, ax = plt.subplots(figsize=(10, 5.5))
colors = {"ซ้ำซากและรุนแรง": "#d93025", "ซ้ำซากแต่ความรุนแรงต่ำ": "#f9ab00",
          "นาน ๆ ครั้งแต่รุนแรง": "#1a73e8", "ความเสี่ยงต่ำ": "#9aa0a6"}
for g, sub in sev.groupby("กลุ่ม"):
    ax.scatter(sub["years"], sub["median_people"] / 1000, s=42, alpha=0.8,
               color=colors[g], label=f"{g} ({len(sub)} จังหวัด)")
ax.axvline(cut_freq - 0.5, color="#888", ls="--", lw=1)
ax.axhline(cut_sev / 1000, color="#888", ls="--", lw=1)
for _, r in sev.sort_values("total_people", ascending=False).head(8).iterrows():
    ax.annotate(r["province"], (r["years"], r["median_people"] / 1000),
                fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.set_title("คำถาม: จังหวัดไหนควรได้งบโครงสร้างถาวร และจังหวัดไหนควรได้งบฉุกเฉิน")
ax.set_xlabel("จำนวนปีที่มีบันทึกอุทกภัย (จาก 7 ปี)")
ax.set_ylabel("ค่ากลางผู้ได้รับผลกระทบต่อปี (พันคน)")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
plt.tight_layout()
savefig(fig, "eda4_risk_matrix")
plt.show()

g1 = grp[grp["กลุ่ม"] == "ซ้ำซากและรุนแรง"].iloc[0]
explain(
    question="จังหวัดไหนควรได้งบโครงสร้างถาวร และจังหวัดไหนควรได้งบฉุกเฉิน",
    what=f"กลุ่มซ้ำซากและรุนแรงมี {int(g1['จำนวนจังหวัด'])} จังหวัด แต่กินผลกระทบรวม {g1['สัดส่วนผลกระทบ (%)']}% ของทั้งประเทศ",
    so_what="จังหวัดกลุ่มนี้เจอปัญหาเดิมทุกปี การแก้ด้วยงบเยียวยาปีต่อปีจึงไม่ทำให้ปัญหาลดลง",
    now_what="เสนอให้กลุ่มซ้ำซากและรุนแรงได้งบโครงสร้างถาวร ส่วนกลุ่มนาน ๆ ครั้งแต่รุนแรงใช้งบฉุกเฉินและระบบเตือนภัย",
    n=len(sev), period=PERIOD,
    limit="เส้นแบ่งความถี่และความรุนแรงเป็นเกณฑ์ตั้งต้นที่ทีมตั้งเอง ไม่ใช่มาตรฐานทางการ",
)

# %% [markdown]
# ## 9.2 ข้อเสนอสัดส่วนการจัดสรรงบป้องกันน้ำท่วม
# ใช้สัดส่วน ไม่สร้างตัวเลขบาทเอง น้ำหนักที่ทีมตั้ง: ผลกระทบสะสม 50% ความถี่ 30% ผู้เสียชีวิต 20%

# %%
W = {"ผลกระทบสะสม": 0.5, "ความถี่": 0.3, "ผู้เสียชีวิต": 0.2}
b = sev.copy()
b["s_impact"] = b["total_people"] / b["total_people"].sum()
b["s_freq"] = b["years"] / b["years"].sum()
b["s_death"] = b["total_deaths"] / b["total_deaths"].sum() if b["total_deaths"].sum() else 0
b["สัดส่วนงบที่เสนอ (%)"] = (100 * (W["ผลกระทบสะสม"] * b["s_impact"]
                                     + W["ความถี่"] * b["s_freq"]
                                     + W["ผู้เสียชีวิต"] * b["s_death"]))
budget = (b.sort_values("สัดส่วนงบที่เสนอ (%)", ascending=False)
          [["province", "กลุ่ม", "years", "total_people", "total_deaths", "สัดส่วนงบที่เสนอ (%)"]]
          .rename(columns={"province": "จังหวัด", "years": "จำนวนปีที่เกิด",
                           "total_people": "ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)",
                           "total_deaths": "ผู้เสียชีวิตสะสม (คน)"}))
budget["สัดส่วนงบที่เสนอ (%)"] = budget["สัดส่วนงบที่เสนอ (%)"].round(2)
save_csv(budget, "eda4_budget_proposal", EDA)
show(budget.head(15))
print()
print(f"15 จังหวัดแรกรวมกันคิดเป็น {budget['สัดส่วนงบที่เสนอ (%)'].head(15).sum():.1f}% ของงบที่เสนอ")
print("ป้ายข้อมูล: ข้อเสนอของทีม (น้ำหนักตั้งโดยทีม ปรับได้ในแดชบอร์ด)")

# %% [markdown]
# **ทดสอบว่าอันดับเชื่อได้แค่ไหน:** ลองเปลี่ยนน้ำหนักทุกแบบที่ขั้นละ 0.1 โดยให้แต่ละตัวอย่างน้อย 0.1
# (ถ้ายอมให้น้ำหนักเป็น 0 ได้ เช่น ใช้ความถี่ 100% จังหวัดที่เกิดครบ 7 ปีจะเสมอกันหลายสิบจังหวัด อันดับจะไม่มีความหมาย)
# จังหวัดที่ติด 10 อันดับแรกในทุกชุดน้ำหนัก คือรายชื่อที่ไม่ขึ้นกับว่าทีมตั้งน้ำหนักอย่างไร

# %%
W_MIN = 0.1
grid = [(i / 10, j / 10, round(1 - i / 10 - j / 10, 1))
        for i in range(1, 10) for j in range(1, 10) if round(1 - i / 10 - j / 10, 1) >= W_MIN]
hits = {}
for wi, wf, wd in grid:
    sc = wi * b["s_impact"] + wf * b["s_freq"] + wd * b["s_death"]
    for p in b.loc[sc.nlargest(10).index, "province"]:
        hits[p] = hits.get(p, 0) + 1
robust = pd.DataFrame([{"จังหวัด": p, "ติด 10 อันดับแรก (ชุด)": v, "จากทั้งหมด (ชุด)": len(grid),
                        "สัดส่วน (%)": round(100 * v / len(grid), 1)} for p, v in hits.items()])
robust = robust.sort_values("ติด 10 อันดับแรก (ชุด)", ascending=False).reset_index(drop=True)
always_top = list(robust.loc[robust["ติด 10 อันดับแรก (ชุด)"] == len(grid), "จังหวัด"])
save_csv(robust, "eda4_weight_robustness", EDA)
show(robust.head(15))
print()
print(f"ทดสอบน้ำหนัก {len(grid)} ชุด (แต่ละตัวอย่างน้อย {W_MIN})")
print(f"จังหวัดที่ติด 10 อันดับแรกทุกชุด: {len(always_top)} จังหวัด -> {', '.join(always_top)}")
print("ป้ายข้อมูล: ข้อเสนอของทีม (ช่วงน้ำหนักที่ทดสอบเป็นเกณฑ์ที่ทีมตั้งเอง)")

# %% [markdown]
# ## 9.3 ต้นไม้ตัวชี้วัด (สรุปจากหัวข้อ 7.2)
# ```
# ผู้ได้รับผลกระทบรวมทั้งปี = จำนวนจังหวัดที่มีตัวเลข  x  ผู้ได้รับผลกระทบเฉลี่ยต่อจังหวัด
# ```
# ตารางนี้วางสองกิ่งไว้คู่กัน ใช้อ่านประกอบกราฟในหัวข้อ 7.2

# %%
tree_tbl = pd.DataFrame({
    "ปี พ.ศ.": yearly.index,
    "ยอดรวม (คน-ครั้ง)": yearly["people"].round(0).values,
    "จังหวัดที่มีตัวเลข": yearly_n_num.values,
    "เฉลี่ยต่อจังหวัด (คน)": trend["people_per_prov"].round(0).values,
    "หมายเหตุ": ["ปี 2567 มี 17 จังหวัดที่มีบันทึกแต่ไม่มีตัวเลข" if y == 2567 else "" for y in yearly.index],
})
save_csv(tree_tbl, "eda4_metric_tree", EDA)
show(tree_tbl)

# %% [markdown]
# ## 9.4 คิดเป็นเงิน: ความเสียหายภาคเกษตร เทียบกับอัตราเงินช่วยเหลือ
#
# **ทำไมไม่ใช้คอลัมน์มูลค่าในไฟล์:** เล่ม 1 หัวข้อ 1.8 ตรวจแล้วว่าปี 2562 กรอกมูลค่าเพียง 23 จาก 60 จังหวัด
# ปี 2563 เป็น 0 ทั้งคอลัมน์ และปี 2564-2568 ไม่มีคอลัมน์นี้
#
# **วิธีที่ทีมใช้:** พื้นที่เสียหาย (ไร่) แยกประเภทพืช x อัตราเงินช่วยเหลือต่อไร่ ของประเภทพืชนั้น
# - **อัตราหลัก (อัตราเดิม):** ข้าว 1,340 / พืชไร่และพืชผัก 1,980 / ไม้ผล ไม้ยืนต้น 4,048 บาทต่อไร่
#   อัตราจากหลักเกณฑ์ของกระทรวงเกษตรและสหกรณ์ ภายใต้ระเบียบกระทรวงการคลังว่าด้วยเงินทดรองราชการ
#   เพื่อช่วยเหลือผู้ประสบภัยพิบัติกรณีฉุกเฉิน พ.ศ. 2562 (อ้างตามข่าว ทีมยังไม่ได้ตรวจกับตัวบทราชการ)
# - **อัตราเทียบ (อัตราใหม่):** 2,340 / 3,480 / 6,800 บาทต่อไร่ มีผลกับภัยตั้งแต่ 21 ส.ค. 2569
#   ไม่ครอบคลุมปีในข้อมูล ใช้ตอบคำถามว่า "ถ้าภัยขนาดเดิมเกิดอีกภายใต้อัตราใหม่ ต้องใช้เงินเท่าไร"
#   (ข่าวบางแหล่งรายงาน 2,240 / 3,180 ซึ่งไม่ตรงกับแหล่งอื่น ทีมจึงไม่ใช้)
# - **ปีที่ใช้คิดค่าเฉลี่ย:** 2562-2566 เท่านั้น เพราะแยกประเภทพืชได้ (ปี 2566 ใช้ชีตรายละเอียด ไม่รวมหมวดอื่น ๆ)
#   ปี 2567-2568 ไฟล์ไม่ได้แยกประเภทพืชและรวมหมวดอื่น ๆ จึงแสดงแยก (แท่งลาย) และไม่นำมาเฉลี่ย
#
# **ป้ายข้อมูล: ค่าประมาณขั้นสูง** อ่านพร้อมข้อจำกัดเสมอ
# 1. เป็นตัวเลขตามอัตราเงินช่วยเหลือ ไม่ใช่ยอดที่รัฐจ่ายจริง และไม่ใช่มูลค่าความเสียหายจริงของเกษตรกร
# 2. หลักเกณฑ์จ่ายเฉพาะพื้นที่เสียหายสิ้นเชิง และไม่เกินครัวเรือนละ 30 ไร่ ข้อมูลไม่มีรายครัวเรือน ตัวเลขจึงเป็นขอบบน
# 3. ไม่รวมความเสียหายด้านอื่น เช่น บ้าน ถนน ปศุสัตว์ ประมง
# 4. คิดด้วยอัตราเดียวทุกปี ปีก่อน 2564 อาจใช้อัตราที่ต่างจากนี้ (ทีมยังไม่ได้ตรวจ)

# %%
crop = pd.read_csv(FINAL / "agri_by_crop.csv", encoding="utf-8-sig")
RATE_MAIN = ("อัตราเดิม (หลัก)", (1340, 1980, 4048))
RATE_NEW = ("อัตราใหม่ (เทียบ)", (2340, 3480, 6800))
COMPARABLE = [2562, 2563, 2564, 2565, 2566]
crop_year = crop.groupby("year")[["rice_rai", "field_rai", "orchard_rai"]].sum()
mix = crop_year.sum() / crop_year.sum().sum()
CROP_TH = {"rice_rai": "นาข้าว", "field_rai": "พืชไร่/พืชผัก", "orchard_rai": "พืชสวน/ไม้ผล"}
print("ไร่แยกประเภทพืช ปีที่แยกได้:")
show(crop_year.rename(columns=CROP_TH).round(1).reset_index().rename(columns={"year": "ปี พ.ศ."}))
print()
print("สัดส่วนประเภทพืชเฉลี่ย (ใช้กับปี 2567-2568 เท่านั้น):",
      " / ".join(f"{CROP_TH[k]} {100*v:.1f}%" for k, v in mix.items()))

rows = []
for name, (r_rice, r_field, r_orch) in [RATE_MAIN, RATE_NEW]:
    blend = mix["rice_rai"] * r_rice + mix["field_rai"] * r_field + mix["orchard_rai"] * r_orch
    for y in YEARS:
        if y in COMPARABLE:
            c = crop_year.loc[y]
            val = c["rice_rai"] * r_rice + c["field_rai"] * r_field + c["orchard_rai"] * r_orch
            how, comp = "แยกประเภทพืช", "เทียบกันได้"
        else:
            val = float(yearly.loc[y, "agri_rai"]) * blend
            how, comp = f"อัตราถ่วงน้ำหนัก {blend:,.0f} บาท/ไร่ รวมหมวดอื่น ๆ", "เทียบกับปีอื่นไม่ได้"
        rows.append({"อัตรา": name, "ปี พ.ศ.": y, "มูลค่าโดยประมาณ (บาท)": val,
                     "วิธีคิด": how, "เทียบข้ามปี": comp})
money_est = pd.DataFrame(rows)
save_csv(money_est, "eda4_money_estimate", EDA)

piv_money = money_est.pivot(index="ปี พ.ศ.", columns="อัตรา", values="มูลค่าโดยประมาณ (บาท)")[[RATE_MAIN[0], RATE_NEW[0]]]
show((piv_money / 1e6).round(0).reset_index().rename(columns={c: c + " (ล้านบาท)" for c in piv_money.columns}))
avg_main = piv_money.loc[COMPARABLE, RATE_MAIN[0]].mean()
avg_new = piv_money.loc[COMPARABLE, RATE_NEW[0]].mean()
print()
print(f"ค่าเฉลี่ยต่อปี (ปี 2562-2566 เท่านั้น): อัตราเดิม {avg_main/1e6:,.0f} ล้านบาท | อัตราใหม่ {avg_new/1e6:,.0f} ล้านบาท")
print(f"ภัยขนาดเดิมภายใต้อัตราใหม่ ต้องใช้เงินเพิ่มประมาณ {100 * (avg_new / avg_main - 1):.0f}%")

# %%
fig, ax = plt.subplots(figsize=(10, 4.5))
x = np.arange(len(YEARS))
w = 0.38
for i, (name, color) in enumerate([(RATE_MAIN[0], "#1a73e8"), (RATE_NEW[0], "#f9ab00")]):
    for j, y in enumerate(YEARS):
        ok = y in COMPARABLE
        ax.bar(x[j] + (i - 0.5) * w, piv_money.loc[y, name] / 1e9, w,
               color=color if ok else "white", edgecolor=color, hatch=None if ok else "///",
               label=name if j == 0 else None)
ax.bar([0], [0], color="white", edgecolor="#555", hatch="///", label="ปี 2567-2568 รวมหมวดอื่น ๆ (เทียบไม่ได้)")
ax.axhline(avg_main / 1e9, color="#1a73e8", ls="--", lw=1)
ax.text(len(YEARS) - 0.5, avg_main / 1e9, f" เฉลี่ย 2562-2566\n {avg_main/1e9:.2f}", fontsize=8, color="#1a73e8", va="bottom")
ax.set_xticks(x, [str(y) for y in YEARS])
ax.set_title("คำถาม: ถ้าคิดตามอัตราเงินช่วยเหลือ ความเสียหายภาคเกษตรแต่ละปีเทียบเป็นเงินได้เท่าไร")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("ค่าประมาณขั้นสูง (พันล้านบาท)")
ax.legend(fontsize=8)
ax.grid(alpha=0.3, axis="y")
plt.tight_layout()
savefig(fig, "eda4_money_scenarios")
plt.show()

mm = piv_money.loc[COMPARABLE, RATE_MAIN[0]]
explain(
    question="ถ้าคิดตามอัตราเงินช่วยเหลือ ความเสียหายภาคเกษตรแต่ละปีเทียบเป็นเงินได้เท่าไร",
    what=f"ปี 2562-2566 ตามอัตราเดิม เฉลี่ยปีละ {avg_main/1e6:,.0f} ล้านบาท ต่ำสุดปี {int(mm.idxmin())} "
         f"({mm.min()/1e6:,.0f} ล้านบาท) สูงสุดปี {int(mm.idxmax())} ({mm.max()/1e6:,.0f} ล้านบาท)",
    so_what=f"ภัยขนาดเดิมภายใต้อัตราใหม่จะต้องใช้เงินมากขึ้นราว {100 * (avg_new / avg_main - 1):.0f}% การป้องกันจึงมีค่าเป็นเงินมากขึ้นตาม",
    now_what="ใช้ตัวเลขนี้เป็นกรอบบนสำหรับเทียบกับงบป้องกันที่เสนอ ไม่ใช้เป็นยอดงบจริง",
    n=len(master), period="พ.ศ. 2562-2566 (ค่าเฉลี่ย)",
    limit="ค่าประมาณขั้นสูงตามอัตรา ไม่ใช่ยอดจ่ายจริง (เพดาน 30 ไร่/ครัวเรือน จ่ายเฉพาะเสียหายสิ้นเชิง) "
          "อัตราจากข่าว ยังไม่ยืนยันกับเอกสารราชการ คิดอัตราเดียวทุกปี และไม่รวมด้านอื่น",
)

# %% [markdown]
# ## 9.5 ถ้าลดพื้นที่เสียหายในกลุ่มเป้าหมายได้ อาจลดเงินช่วยเหลือได้เท่าไร
# ผูกกับมาตรการข้อ 1 ในตารางปัญหาและแนวทาง (ลงทุนป้องกันในกลุ่มซ้ำซากและรุนแรง)
# ขั้นแรกหาว่ากลุ่มเป้าหมายมีส่วนในความเสียหายภาคเกษตรกี่เปอร์เซ็นต์ (จากข้อมูลจริง)
# แล้วถามว่า **ถ้า** มาตรการลดพื้นที่เสียหายของกลุ่มนั้นได้ 10 / 20 / 30% จะลดเงินลงได้ประมาณเท่าไร
# ระดับการลด 10/20/30% เป็นสมมติฐานของทีม ยังไม่มีผลทดลองว่ามาตรการทำได้จริงแค่ไหน

# %%
cp = crop[crop["year"].isin(COMPARABLE)].copy()
r_rice, r_field, r_orch = RATE_MAIN[1]
cp["baht"] = cp["rice_rai"].fillna(0) * r_rice + cp["field_rai"].fillna(0) * r_field + cp["orchard_rai"].fillna(0) * r_orch
baht_prov = cp.groupby("province")["baht"].sum()
g19 = list(sev.loc[sev["กลุ่ม"] == "ซ้ำซากและรุนแรง", "province"])
targets = {
    f"{len(always_top)} จังหวัดที่ติดอันดับทุกชุดน้ำหนัก": always_top,
    f"{len(g19)} จังหวัดกลุ่มซ้ำซากและรุนแรง": g19,
}
srows = []
for tname, plist in targets.items():
    share = baht_prov.reindex(plist).fillna(0).sum() / baht_prov.sum()
    for red in [10, 20, 30]:
        save_y = avg_main * share * red / 100
        srows.append({"กลุ่มเป้าหมายของมาตรการ": tname,
                      "ส่วนของกลุ่มในความเสียหายเกษตร (%)": round(100 * share, 1),
                      "ถ้าลดพื้นที่เสียหายของกลุ่มได้": f"{red}%",
                      "อาจลดเงินช่วยเหลือได้ประมาณ (ล้านบาท/ปี)": round(save_y / 1e6, 0)})
reduce_tbl = pd.DataFrame(srows)
save_csv(reduce_tbl, "eda4_savings_scenarios", EDA)
show(reduce_tbl)
print()
print("ป้ายข้อมูล: ค่าประมาณ + ข้อเสนอของทีม")
print("ส่วนของกลุ่มคำนวณจากข้อมูลจริง (ปี 2562-2566 อัตราเดิม) ส่วนระดับการลด 10/20/30% เป็นสมมติฐานของทีม")
print("สมมติว่าเงินช่วยเหลือลดตามพื้นที่เสียหายตรง ๆ ซึ่งในความจริงอาจไม่เป็นสัดส่วนเท่ากัน")

# %% [markdown]
# ## 9.6 ข้อสรุปใหญ่ประโยคเดียว

# %%
headline = (f"น้ำท่วมของไทยไม่ใช่ภัยที่มาเป็นครั้งคราว แต่เป็นปัญหาประจำปีของ {int(g1['จำนวนจังหวัด'])} จังหวัด "
            f"ที่รวมกันเป็น {g1['สัดส่วนผลกระทบ (%)']}% ของผู้ได้รับผลกระทบทั้งประเทศ "
            f"และถ้าคิดตามอัตราเงินช่วยเหลือ ความเสียหายภาคเกษตรเทียบได้สูงสุดราวปีละ {avg_main/1e9:.1f} พันล้านบาท "
            f"(ค่าประมาณ ปี 2562-2566)")
print("=" * 100)
print(headline)
print("=" * 100)
(EDA / "headline.txt").write_text(headline, encoding="utf-8")

# %% [markdown]
# ## 9.7 Insight

# %%
top1 = cum.index[0]
top1_share = cum["share_pct"].iloc[0]
death_rate = (cum["deaths"] / cum["people"] * 100000).replace([np.inf, -np.inf], np.nan)
dr_top = death_rate[cum["people"] > cum["people"].median()].sort_values(ascending=False)
y_last, y_first = yearly["people"].iloc[-1], yearly["people"].iloc[0]

n_blank_prov = int(yearly_n.loc[worst_year] - yearly_n_num.loc[worst_year])
blank_two_level = (f"แถวรายหมู่บ้านปี {worst_year} ไม่มีตัวเลขผู้ได้รับผลกระทบ {blank_year['ค่าว่าง (%)'].max()}% "
                   f"และระดับจังหวัด {n_blank_prov} จาก {int(yearly_n.loc[worst_year])} จังหวัดไม่มีตัวเลขเลย")
insights = pd.DataFrame([
    {"ข้อ": 1, "Insight": f"ความเสียหายกระจุกตัวสูง {n80} จังหวัดแรกครอบคลุมผู้ได้รับผลกระทบ 80%",
     "หลักฐานตัวเลข": f"{n80} จังหวัดแรกรวม {cum['cum_share_pct'].iloc[n80-1]:.1f}% จาก {len(cum)} จังหวัด",
     "ตัวเทียบ": f"จังหวัดที่เหลือ {len(cum)-n80} จังหวัด รวมกันไม่ถึง 20%",
     "ความหมาย": "การกระจายงบเท่ากันทุกจังหวัดทำให้เงินไม่ถึงที่ที่เสียหายจริง",
     "ความมั่นใจ": "สูง", "ป้ายข้อมูล": "คำนวณ",
     "ขั้นต่อไป": "ทำสองชั้นงบ: เร่งด่วนและเฝ้าระวัง"},
    {"ข้อ": 2, "Insight": f"{len(def_a)} จังหวัดเกิดอุทกภัยครบทั้ง 7 ปี เป็นปัญหาซ้ำซากไม่ใช่เหตุบังเอิญ",
     "หลักฐานตัวเลข": f"{len(def_a)} จังหวัดมีบันทึกครบ 7 ปี และ {len(both)} จังหวัดในนั้นอยู่ใน Top 10 ผลกระทบสะสม",
     "ตัวเทียบ": f"จังหวัดที่มีบันทึกไม่ครบ 7 ปี มี {len(cum)-len(def_a)} จังหวัด",
     "ความหมาย": "กลุ่มนี้ต้องแก้ด้วยโครงสร้าง ไม่ใช่เยียวยาปีต่อปี",
     "ความมั่นใจ": "สูง", "ป้ายข้อมูล": "คำนวณ",
     "ขั้นต่อไป": "จัดงบโครงสร้างถาวรให้กลุ่มซ้ำซากและรุนแรง"},
    {"ข้อ": 3, "Insight": "จำนวนผู้ได้รับผลกระทบบอกจำนวนผู้เสียชีวิตได้เพียงบางส่วน และความสัมพันธ์ไม่คงที่ในแต่ละปี",
     "หลักฐานตัวเลข": f"r ผู้ได้รับผลกระทบกับครัวเรือน = {r1:.2f} (ไปด้วยกันเกือบเท่ากัน) แต่กับผู้เสียชีวิต = {r2:.2f} (ปานกลาง) "
                      f"และรายปีเปลี่ยนจาก {by_year.iloc[0, 2]:.2f} (ปี {by_year.iloc[0, 0]}) เป็น {by_year.iloc[-1, 2]:.2f} (ปี {by_year.iloc[-1, 0]})",
     "ตัวเทียบ": f"จังหวัดที่อัตราเสียชีวิตต่อแสนคนสูงสุดคือ {dr_top.index[0]} ({dr_top.iloc[0]:.1f} คนต่อแสน)",
     "ความหมาย": "ใช้จำนวนคนเดือดร้อนแทนความเสี่ยงต่อชีวิตตรง ๆ ไม่ได้ ต้องดูผู้เสียชีวิตแยกอีกตัวหนึ่ง",
     "ความมั่นใจ": "ปานกลาง", "ป้ายข้อมูล": "คำนวณ",
     "ขั้นต่อไป": "แยกตัวชี้วัดการเตือนภัยออกจากตัวชี้วัดการเยียวยา"},
    {"ข้อ": 4, "Insight": "ตัวเลขพื้นที่เกษตรที่พุ่งขึ้นตั้งแต่ปี 2566 ส่วนหนึ่งมาจากนิยามที่เปลี่ยน",
     "หลักฐานตัวเลข": f"ปี 2566 หมวด อื่น ๆ คิดเป็น {100 * other_2566 / agri_file.loc[2566]:.1f}% ของตัวเลขเกษตรปีนั้น",
     "ตัวเทียบ": f"ถ้านับแบบปี 2562-2565 จะเหลือ {agri_adj.loc[2566]:,.0f} ไร่ จาก {agri_file.loc[2566]:,.0f} ไร่",
     "ความหมาย": "ถ้าไม่ตรวจนิยาม จะสรุปผิดว่าภาคเกษตรเสียหายเพิ่มขึ้นเท่าตัว",
     "ความมั่นใจ": "สูง", "ป้ายข้อมูล": "คำนวณ",
     "ขั้นต่อไป": "แยกช่วงปีเวลานำเสนอแนวโน้มเกษตร"},
    {"ข้อ": 5, "Insight": f"ปี {worst_year} รายงานข้อมูลไม่ครบจนเทียบกับปีอื่นตรง ๆ ไม่ได้",
     "หลักฐานตัวเลข": blank_two_level,
     "ตัวเทียบ": "ปีอื่นทุกปี ทุกจังหวัดที่มีบันทึกมีตัวเลขครบ",
     "ความหมาย": "ยอดรวมของปีนั้นต่ำกว่าความจริง" + (f" และถ้าตัดปีนั้นออก {', '.join(drop_out)} หลุด Top 10" if drop_out else " แต่อันดับพื้นที่เสี่ยงไม่เปลี่ยน"),
     "ความมั่นใจ": "สูง", "ป้ายข้อมูล": "คำนวณ",
     "ขั้นต่อไป": "เสนอให้เจ้าของข้อมูลกรอก 0 แทนการเว้นว่าง"},
])
save_csv(insights, "eda4_insights", EDA)
show(insights)

# %% [markdown]
# ## 9.8 ตารางปัญหาและแนวทางแก้ (เรียงตามผลกระทบ x ความแน่นอน)

# %%
actions = pd.DataFrame([
    {"ลำดับ": 1, "ปัญหา": "จังหวัดกลุ่มซ้ำซากและรุนแรงเจอน้ำท่วมทุกปี",
     "หลักฐาน": f"{int(g1['จำนวนจังหวัด'])} จังหวัด รวมเป็น {g1['สัดส่วนผลกระทบ (%)']}% ของผู้ได้รับผลกระทบทั้งประเทศ",
     "ผลกระทบ": "สูง", "ความมั่นใจ": "สูง",
     "ทางเลือกที่เทียบ": "ก) กระจายงบเท่ากันทุกจังหวัด ข) ให้ตามความเสียหายปีล่าสุด ค) ให้ตามความถี่+ความรุนแรงสะสม",
     "ทางที่เสนอ": "ค) เพราะใช้ข้อมูล 7 ปี ไม่แกว่งตามปีเดียว",
     "ผู้รับผิดชอบ (เสนอ)": "กรม ปภ. ร่วมกับจังหวัด", "กรอบเวลา": "ปีงบประมาณถัดไป",
     "KPI ก่อน-หลัง": "ผู้ได้รับผลกระทบเฉลี่ยต่อปีของกลุ่มนี้ ลดลง 20% ใน 3 ปี"},
    {"ลำดับ": 2, "ปัญหา": "ข้อมูลปี 2567 ว่างจำนวนมากจนใช้เทียบไม่ได้",
     "หลักฐาน": blank_two_level,
     "ผลกระทบ": "สูง", "ความมั่นใจ": "สูง",
     "ทางเลือกที่เทียบ": "ก) ตัดปีนั้นทิ้ง ข) เติมค่าประมาณ ค) คงไว้พร้อมติดป้ายค่าว่าง",
     "ทางที่เสนอ": "ค) เพราะการเติมค่าประมาณคือการสร้างตัวเลขที่ไม่มีในรายงานราชการ",
     "ผู้รับผิดชอบ (เสนอ)": "ศูนย์ข้อมูลสาธารณภัย", "กรอบเวลา": "3 เดือน",
     "KPI ก่อน-หลัง": "สัดส่วนช่องว่างของปีถัดไป ต่ำกว่า 10%"},
    {"ลำดับ": 3, "ปัญหา": "นิยามคอลัมน์พื้นที่การเกษตรเปลี่ยนกลางชุดข้อมูล",
     "หลักฐาน": f"ปี 2566 หมวด อื่น ๆ คิดเป็น {100 * other_2566 / agri_file.loc[2566]:.1f}% ของตัวเลขเกษตร",
     "ผลกระทบ": "ปานกลาง", "ความมั่นใจ": "สูง",
     "ทางเลือกที่เทียบ": "ก) ใช้ตัวเลขตามไฟล์ทั้งหมด ข) ปรับทุกปีให้เท่ากัน ค) แยกช่วงปีและติดป้าย",
     "ทางที่เสนอ": "ค) เพราะปี 2567-2568 ไม่มีรายละเอียดให้ปรับ",
     "ผู้รับผิดชอบ (เสนอ)": "กรม ปภ.", "กรอบเวลา": "ก่อนเผยแพร่ชุดข้อมูลถัดไป",
     "KPI ก่อน-หลัง": "ชุดข้อมูลปีถัดไปมีชีตคำอธิบายนิยามครบทุกคอลัมน์"},
    {"ลำดับ": 4, "ปัญหา": "ไฟล์แต่ละปีมีโครงสร้างและระดับข้อมูลไม่เหมือนกัน",
     "หลักฐาน": f"ระดับข้อมูลต่างกัน {len(set(LEVEL.values()))} แบบ และมีแถวรวมที่ต้องตัด {_N_TOTAL} แถว",
     "ผลกระทบ": "ปานกลาง", "ความมั่นใจ": "สูง",
     "ทางเลือกที่เทียบ": "ก) ให้ผู้ใช้แต่ละรายแปลงเอง ข) ทำแม่แบบกลาง",
     "ทางที่เสนอ": "ข) ทำแม่แบบคอลัมน์เดียวกันทุกปี",
     "ผู้รับผิดชอบ (เสนอ)": "กรม ปภ.", "กรอบเวลา": "1 ปี",
     "KPI ก่อน-หลัง": "เวลาที่ใช้รวมข้อมูล 7 ปี ลดจากหลายชั่วโมงเหลือไม่เกิน 10 นาที"},
])
save_csv(actions, "eda4_problems_actions", EDA)
show(actions)

# %% [markdown]
# ## 9.9 บทสรุปสำหรับผู้บริหาร (Executive Summary)

# %%
lines = [
    f"1. ระหว่างปี {min(YEARS)}-{max(YEARS)} ประเทศไทยมีผู้ได้รับผลกระทบจากอุทกภัยรวม {cum['people'].sum():,.0f} คน-ครั้ง "
    f"ผู้เสียชีวิต {cum['deaths'].sum():,.0f} คน และพื้นที่การเกษตรเสียหาย {cum['agri_rai'].sum():,.0f} ไร่ "
    "(พื้นที่เกษตรรวม 2 นิยาม ปี 2566-2568 รวมหมวดอื่น ๆ เทียบข้ามปีไม่ได้)",
    f"2. ความเสียหายกระจุกตัวสูงมาก จังหวัดเพียง {n80} จังหวัดจาก {len(cum)} จังหวัด "
    f"ครอบคลุมผู้ได้รับผลกระทบถึง {cum['cum_share_pct'].iloc[n80-1]:.0f}% ของทั้งประเทศ",
    f"3. มี {len(def_a)} จังหวัดที่มีบันทึกอุทกภัยครบทั้ง 7 ปี โดย {len(both)} จังหวัดในนั้นติด 10 อันดับแรกของผลกระทบสะสมด้วย "
    "จึงเป็นปัญหาเชิงโครงสร้างที่เกิดซ้ำ ไม่ใช่เหตุการณ์บังเอิญรายปี",
    f"4. ปีที่หนักที่สุดคือปี {hi} ({yearly['people'].max():,.0f} คน-ครั้ง) และสองปีล่าสุดสูงกว่าช่วงต้นของชุดข้อมูลอย่างชัดเจน",
    f"5. ข้อเสนอจัดสรรงบ: แบ่งเป็นงบโครงสร้างถาวรสำหรับกลุ่มซ้ำซากและรุนแรง {int(g1['จำนวนจังหวัด'])} จังหวัด "
    f"ซึ่งรวมเป็น {g1['สัดส่วนผลกระทบ (%)']}% ของผู้ได้รับผลกระทบ และงบฉุกเฉินกับระบบเตือนภัยสำหรับกลุ่มนาน ๆ ครั้งแต่รุนแรง "
    f"โดย {len(always_top)} จังหวัดติด 10 อันดับแรกทุกชุดน้ำหนักที่ทดสอบ ({', '.join(always_top)})",
    f"6. ถ้าคิดตามอัตราเงินช่วยเหลือเดิม ความเสียหายภาคเกษตรเทียบได้สูงสุดราวปีละ {avg_main/1e6:,.0f} ล้านบาท (ค่าเฉลี่ยปี 2562-2566) "
    f"ถ้าภัยขนาดเดิมเกิดภายใต้อัตราใหม่จะเป็นราว {avg_new/1e6:,.0f} ล้านบาท ทั้งหมดเป็นค่าประมาณขั้นสูง ไม่ใช่ยอดจ่ายจริง",
    "7. สัดส่วนงบที่เสนอคำนวณจากผลกระทบสะสม 50% ความถี่การเกิด 30% และผู้เสียชีวิต 20% "
    "เป็นน้ำหนักที่ทีมตั้งเอง ปรับได้ในแดชบอร์ด",
    f"8. ข้อจำกัด: ปี {worst_year} มี {n_blank_prov} จังหวัดที่ไม่มีตัวเลขผู้ได้รับผลกระทบ "
    "นิยามพื้นที่การเกษตรเปลี่ยนตั้งแต่ปี 2566 ไม่มีจำนวนประชากรรายจังหวัด และยอดสะสมเป็นคน-ครั้ง ไม่ใช่จำนวนคนไม่ซ้ำ",
]
exec_summary = "\n".join(lines)
print(exec_summary)
(EDA / "executive_summary.txt").write_text(exec_summary, encoding="utf-8")
save_csv(pd.DataFrame({"บรรทัด": range(1, len(lines) + 1), "ข้อความ": lines}), "eda4_executive_summary", EDA)

# %% [markdown]
# ## 9.10 ตารางข้อมูลที่ไม่มีและข้อจำกัด

# %%
limits = pd.DataFrame([
    {"เรื่อง": "มูลค่าความเสียหายเป็นบาท", "สถานะ": "ปี 2562 กรอก 23 จาก 60 จังหวัด ปี 2563 เป็น 0 ทั้งคอลัมน์ ปี 2564-2568 ไม่มี",
     "ผลต่อการวิเคราะห์": "ใช้ไร่ x อัตราเงินช่วยเหลือแทน เป็นค่าประมาณขั้นสูง ไม่ใช่ยอดจ่ายจริง"},
    {"เรื่อง": "เงินช่วยเหลือ: เพดานและขอบเขต", "สถานะ": "หลักเกณฑ์จ่ายเฉพาะเสียหายสิ้นเชิง ไม่เกิน 30 ไร่ต่อครัวเรือน",
     "ผลต่อการวิเคราะห์": "ข้อมูลไม่มีรายครัวเรือน ตัวเลขเงินจึงเป็นขอบบน และไม่รวมบ้าน ถนน ปศุสัตว์ ประมง"},
    {"เรื่อง": "อัตราเงินช่วยเหลือรายปี", "สถานะ": "คิดด้วยอัตราเดิมอัตราเดียวทุกปี อ้างตามข่าว",
     "ผลต่อการวิเคราะห์": "ปีก่อน 2564 อาจใช้อัตราที่ต่างจากนี้ ทีมยังไม่ได้ตรวจกับตัวบทราชการ"},
    {"เรื่อง": "พิกัดภูมิศาสตร์", "สถานะ": "ไม่มีในชุดข้อมูล",
     "ผลต่อการวิเคราะห์": "ทำแผนที่ความเสี่ยงไม่ได้ ใช้การจัดกลุ่มจังหวัดแทน"},
    {"เรื่อง": "ภูมิภาค", "สถานะ": "มีเฉพาะไฟล์ปี 2567 และ 2568 และเขียนชื่อต่างกัน",
     "ผลต่อการวิเคราะห์": "วิเคราะห์รายภาคตลอด 7 ปีไม่ได้จากข้อมูลโดยตรง"},
    {"เรื่อง": "จำนวนคนไม่ซ้ำ", "สถานะ": "ไม่มี ข้อมูลเป็นยอดรายงานรายปี",
     "ผลต่อการวิเคราะห์": "ยอดสะสม 7 ปีเป็นคน-ครั้ง ห้ามตีความว่าเป็นจำนวนประชากรที่เดือดร้อน"},
    {"เรื่อง": "จำนวนประชากรรายจังหวัด", "สถานะ": "ไม่มีในชุดข้อมูล",
     "ผลต่อการวิเคราะห์": "คิดเป็นร้อยละของประชากรไม่ได้ จังหวัดใหญ่อาจติดอันดับสูงเพราะมีคนมาก"},
    {"เรื่อง": "ค่าว่างปี 2567", "สถานะ": blank_two_level,
     "ผลต่อการวิเคราะห์": "ยอดรวมปีนั้นต่ำกว่าความจริง" + (f" และถ้าตัดปีนั้นออก {', '.join(drop_out)} หลุด Top 10" if drop_out else "")},
    {"เรื่อง": "นิยามพื้นที่การเกษตร", "สถานะ": "เปลี่ยนตั้งแต่ปี 2566",
     "ผลต่อการวิเคราะห์": "แนวโน้มเกษตรต้องแยกช่วงปี และติดป้ายกำกับทุกครั้ง"},
])
save_csv(limits, "eda4_limitations", EDA)
show(limits)

# %% [markdown]
# ## 9.11 คำถามที่กรรมการอาจถาม พร้อมคำตอบจากตัวเลขที่รันจริง

# %%
qa = pd.DataFrame([
    {"คำถาม": "รู้ได้อย่างไรว่าไม่ได้นับซ้ำ",
     "คำตอบ": f"ตัดแถวรวมของไฟล์ {_N_TOTAL} แถวและแถวซ้ำทุกคอลัมน์ {_N_DUP} แถว แล้วกระทบยอดกับแถวรวมนั้น ตรงกัน {_N_OK} จาก {_N_CMP} รายการที่เทียบได้ ({_N_OK_STRICT} รายการตรงทันที อีก {_N_OK - _N_OK_STRICT} รายการตรงเมื่อบวกแถวซ้ำที่ตัดคืน ปี 2567 ไม่มีแถวรวม)"},
    {"คำถาม": "ทำไมยอดสะสมถึงเรียกว่าคน-ครั้ง",
     "คำตอบ": "เพราะข้อมูลเป็นยอดรายงานรายปี คนเดิมที่ถูกท่วมหลายปีถูกนับซ้ำตามจำนวนปี จึงไม่ใช่จำนวนคนไม่ซ้ำ"},
    {"คำถาม": "ค่า 0 จำนวนมากคือข้อมูลผิดหรือไม่",
     "คำตอบ": "ไม่ใช่ 0 คือค่าจริง เช่นจังหวัดที่ท่วมแต่ไม่มีผู้เสียชีวิต ทีมแยกนับค่าว่างกับค่า 0 ออกจากกันทุกปี"},
    {"คำถาม": "ปี 2567 ข้อมูลว่างเยอะ ทำไมยังใช้",
     "คำตอบ": f"ทดสอบแล้วว่าถ้าตัดปี {worst_year} ออก อันดับ Top 10 " + ("ไม่เปลี่ยน" if not drop_out else f"เปลี่ยน โดย {', '.join(drop_out)} หลุดออก") + " จึงคงไว้พร้อมติดป้ายข้อจำกัด"},
    {"คำถาม": "ทำไมพื้นที่เกษตรปี 2566 ถึงกระโดด",
     "คำตอบ": f"เพราะนิยามเปลี่ยน หมวด อื่น ๆ คิดเป็น {100 * other_2566 / agri_file.loc[2566]:.1f}% ของตัวเลขปีนั้น พิสูจน์จากชีตรายละเอียดของไฟล์เอง"},
    {"คำถาม": "สัดส่วนงบที่เสนอมาจากไหน",
     "คำตอบ": f"จากผลกระทบสะสม 50% ความถี่ 30% ผู้เสียชีวิต 20% เป็นน้ำหนักที่ทีมตั้งเอง แต่ทดสอบแล้ว {len(grid)} ชุดน้ำหนัก "
              f"มี {len(always_top)} จังหวัดที่ติด 10 อันดับแรกทุกชุด รายชื่อนี้จึงไม่ขึ้นกับน้ำหนักที่ทีมเลือก"},
    {"คำถาม": "ตัวเลขเงินมาจากไหน เชื่อได้แค่ไหน",
     "คำตอบ": f"ไม่ได้ใช้คอลัมน์มูลค่าในไฟล์ เพราะปี 2562 กรอกแค่ 23 จาก 60 จังหวัด และปี 2563 เป็น 0 ทั้งคอลัมน์ "
              f"ทีมใช้พื้นที่เสียหาย (ไร่) แยกประเภทพืช คูณอัตราเงินช่วยเหลือเดิม ได้เฉลี่ยปีละ {avg_main/1e6:,.0f} ล้านบาท (ปี 2562-2566) "
              "เป็นค่าประมาณขั้นสูง ไม่ใช่ยอดจ่ายจริง และอัตราอ้างตามข่าว ยังไม่ได้ตรวจกับตัวบทราชการ"},
    {"คำถาม": "ทำไมไม่ใช้อัตราใหม่เป็นหลัก",
     "คำตอบ": "อัตราใหม่ใช้กับภัยตั้งแต่ 21 ส.ค. 2569 ไม่ครอบคลุมปีในข้อมูล ทีมจึงใช้เป็นตัวเทียบว่าถ้าภัยขนาดเดิมเกิดอีกจะต้องใช้เงินเท่าไร"},
    {"คำถาม": "ลดพื้นที่เสียหาย 20% ด้วยวิธีไหน",
     "คำตอบ": "เป็นสมมติฐานของทีม ยังไม่มีผลทดลอง ตารางบอกขนาดของผลถ้ามาตรการในกลุ่มเป้าหมายทำได้ "
              "ส่วนของกลุ่มเป้าหมายในความเสียหายคำนวณจากข้อมูลจริง ส่วนระดับการลดต้องพิสูจน์ด้วยการติดตามผลหลังลงทุน"},
    {"คำถาม": "ทำไมไม่ทำแผนที่",
     "คำตอบ": "ชุดข้อมูลไม่มีพิกัดภูมิศาสตร์ การวาดแผนที่จึงต้องใช้ข้อมูลนอกชุดนี้ ทีมเลือกไม่สร้างข้อมูลที่ไม่มีหลักฐาน"},
])
save_csv(qa, "eda4_judge_qa", EDA)
show(qa)

# %% [markdown]
# ## 9.12 ส่งออกตารางทั้งหมดให้แดชบอร์ดใช้ต่อ

# %%
tables = {
    "สถิติพรรณนา": desc_stats,
    "ยอดรวมรายปี": tbl,
    "Top10ผลกระทบสะสม": t,
    "จังหวัดเกิดครบทุกปี": chronic,
    "จัดกลุ่มจังหวัด": sev.rename(columns={"province": "จังหวัด", "years": "จำนวนปีที่เกิด",
                                            "median_people": "ค่ากลางผู้ได้รับผลกระทบต่อปี",
                                            "total_people": "ผู้ได้รับผลกระทบสะสม",
                                            "total_deaths": "ผู้เสียชีวิตสะสม"}),
    "สัดส่วนงบที่เสนอ": budget,
    "ต้นไม้ตัวชี้วัด": tree_tbl,
    "ทดสอบน้ำหนัก": robust,
    "เหตุผลนิยามข": why_b,
    "มูลค่าประมาณ3สถานการณ์": money_est,
    "งบที่ประหยัดได้": reduce_tbl,
    "Insight": insights,
    "ปัญหาและแนวทางแก้": actions,
    "ข้อจำกัด": limits,
    "คำถามกรรมการ": qa,
}
out = export_all(tables, "eda_report", "รายงานสำรวจและวิเคราะห์ข้อมูลอุทกภัย พ.ศ. 2562-2568",
                 note="ข้อมูล: กรมป้องกันและบรรเทาสาธารณภัย | ยอดสะสมเป็นหน่วยคน-ครั้ง | ทุกตัวเลขคำนวณจากข้อมูล")
for k, v in out.items():
    print(k, ":", v if not isinstance(v, list) else f"{len(v)} ไฟล์")

print()
print("=== สรุปเล่ม 2 ===")
print(f"วิเคราะห์ {len(master):,} แถว ครอบคลุม {master['province'].nunique()} จังหวัด {len(YEARS)} ปี")
print(f"Top 1 ผลกระทบสะสม: {top1} ({top1_share:.1f}% ของทั้งประเทศ)")
print(f"จังหวัดที่มีบันทึกครบ 7 ปี: {len(def_a)} จังหวัด | ครอบคลุม 80% ด้วย {n80} จังหวัด")
print(f"กราฟที่สร้างในเล่มนี้: {len(list(EDA.glob('*.png')))} ภาพ")
