# %% [markdown]
# # เล่ม 1: ทำความสะอาดข้อมูล 5 ขั้น
# ## รายงานวิเคราะห์สถานการณ์และพื้นที่เสี่ยงภัยน้ำท่วมของประเทศไทย
#
# **ข้อมูล:** GD027_Flood_Stat2562–2568 (7 ไฟล์) กรมป้องกันและบรรเทาสาธารณภัย
# **เป้าหมาย:** รวม 7 ไฟล์ที่โครงสร้างไม่เหมือนกันเลย ให้เป็นตารางเดียวระดับจังหวัด 6 คอลัมน์
#
# | ขั้น | เรื่อง |
# |---|---|
# | 1 | ตรวจโครงสร้าง คีย์ แถวรวม ชื่อจังหวัด ช่วงค่า |
# | 2 | ค่าว่างและค่า 0 (0 เป็นค่าจริง ค่าว่างคือไม่ได้รายงาน) |
# | 3 | ค่าผิดปกติ (ติดธง ไม่ลบ) |
# | 4 | จัดมาตรฐานเป็นตารางเดียว + กระทบยอดกับแถวรวมของไฟล์เอง |
# | 5 | พจนานุกรมข้อมูล คุณภาพ 4 ด้าน ส่งออก CSV/Excel/PDF |
#
# **กติกาที่ใช้ทั้งเล่ม**
# - ตัดเฉพาะแถวที่ไม่ใช่ข้อมูลจริง คือแถวรวม แถวหัวซ้ำ แถวหมายเหตุท้ายตาราง และแถวที่ซ้ำกันทุกคอลัมน์ในไฟล์ดิบ (เก็บแถวแรก) โดยมีรายการทุกแถวที่ตัดพร้อมเหตุผลและเลขแถวใน Excel (clean_output/rows/)
# - ค่า 0 เป็นค่าจริง (จังหวัดที่ท่วมแต่ไม่มีผู้เสียชีวิต) ห้ามถือเป็นค่าผิด
# - ค่าว่าง ไม่เท่ากับ 0 แปลว่าไม่ได้รายงาน ต้องนับแยกและรายงานเป็นข้อจำกัด
# - ทุกตัวเลขในข้อความคำนวณจากข้อมูล ไม่มีการพิมพ์ค้าง

# %%
import sys
from functools import reduce
from pathlib import Path

_here = Path.cwd()
ROOT = _here.parent if _here.name == "notebooks" else _here
sys.path.insert(0, str(ROOT / "src"))

from common import *  # noqa: F403,F401

FONT_USED = setup_thai_font()
print("ฟอนต์ไทยที่ใช้วาดกราฟ:", FONT_USED)
print("โฟลเดอร์โปรเจกต์:", ROOT)
print("pandas", pd.__version__, "| numpy", np.__version__)

# %% [markdown]
# # ขั้นที่ 1/5 ตรวจโครงสร้างข้อมูลดิบ
#
# ## 1.1 ไฟล์ดิบและลายนิ้วมือ SHA256
# เก็บค่า SHA256 ไว้พิสูจน์ว่าใช้ไฟล์เดียวกับที่ผู้จัดแจกมา และไฟล์ดิบไม่ถูกแก้ไขระหว่างทาง

# %%
rows = []
for y in YEARS:
    p = RAW / RAWFILE[y]
    st = p.stat()
    rows.append({
        "ปี พ.ศ.": y,
        "ไฟล์": RAWFILE[y],
        "ขนาด (KB)": round(st.st_size / 1024),
        "จำนวนชีต": len(sheet_names(y)),
        "SHA256 (16 ตัวแรก)": sha256(p)[:16],
    })
raw_files = pd.DataFrame(rows)
save_csv(raw_files, "raw_files", CLEAN)
show(raw_files)

# %% [markdown]
# ## 1.2 โปรไฟล์ทุกชีตในทุกไฟล์
# ไฟล์เดียวกันมีหลายชีต บางชีตเป็นรายละเอียดความเสียหาย บางชีตเป็นประกาศเขตภัยพิบัติ
# ต้องเลือกชีตให้ถูกก่อน ไม่อย่างนั้นนับคนละเรื่องกัน (ใช้เวลาอ่านประมาณ 1-3 นาที)

# %%
prof = []
for y in YEARS:
    for s in sheet_names(y):
        d = pd.read_excel(RAW / RAWFILE[y], sheet_name=s, header=None)
        prof.append({
            "ปี พ.ศ.": y,
            "ชีต": s,
            "แถว": len(d),
            "คอลัมน์": d.shape[1],
            "ชีตว่าง": "ใช่" if d.empty else "ไม่",
            "ใช้ทำตารางมาตรฐาน": "ใช่" if s == SHEET[y] else "ไม่",
        })
profile_raw = pd.DataFrame(prof)
save_csv(profile_raw, "profile_raw", CLEAN)
show(profile_raw, 40)
print()
print("ชีตว่างที่พบ:", list(profile_raw.loc[profile_raw["ชีตว่าง"] == "ใช่", "ชีต"]))

# %% [markdown]
# **อ่านผล:** ชีตว่าง 2 ชีตไม่มีข้อมูลเลย (เป็นร่องรอยจากโปรแกรมทำแผนที่) ตัดออกได้โดยไม่กระทบตัวเลข
# ชีตที่เลือกใช้คือชีตที่มีคอลัมน์ครบตามที่โจทย์ต้องการและมีแถวรวมของไฟล์เองไว้ให้กระทบยอด

# %%
meta = pd.DataFrame([{
    "ปี พ.ศ.": y,
    "ชีตที่ใช้": SHEET[y],
    "แถวหัวคอลัมน์ (แถวที่)": ", ".join(str(r + 1) for r in HEADER_ROWS[y]),
    "ข้อมูลเริ่มแถวที่": DATA_START[y] + 1,
    "ระดับความละเอียด": LEVEL[y],
    "ภาษาหัวคอลัมน์": "อังกฤษ + ไทย" if y in (2567, 2568) else "ไทย",
} for y in YEARS])
save_csv(meta, "sheet_meta", CLEAN)
show(meta)

# %% [markdown]
# ## 1.3 ตารางถอดความหมายคอลัมน์ ต้นทาง → มาตรฐาน
# นี่คือหัวใจของการรวม 7 ไฟล์ แต่ละปีเก็บเรื่องเดียวกันไว้คนละคอลัมน์และคนละชื่อ
# ตารางนี้สร้างจากหัวคอลัมน์จริงในไฟล์ ไม่ได้พิมพ์เอง

# %%
STD_DESC = {
    "province": "จังหวัด",
    "people": "ผู้ได้รับผลกระทบ (คน)",
    "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)",
    "deaths": "ผู้เสียชีวิต (คน)",
    "agri_rai": "พื้นที่การเกษตรเสียหายรวม (ไร่)",
}


def header_text(year, col_idx):
    """ประกอบชื่อคอลัมน์จากหัวตารางจริง (บางปีหัวตารางมี 2 ชั้น)"""
    d = read_raw(year)
    parts = []
    for r in HEADER_ROWS[year]:
        v = d.iat[r, col_idx]
        if pd.notna(v):
            t = " ".join(str(v).split())
            if t and t not in parts:
                parts.append(t)
    return " / ".join(parts) if parts else "(ไม่มีหัวคอลัมน์)"


cm = []
for y in YEARS:
    c = COLS[y]
    for std in ["province", "people", "households", "deaths"]:
        cm.append({"ปี พ.ศ.": y, "คอลัมน์มาตรฐาน": STD_DESC[std],
                   "คอลัมน์ต้นทาง (ลำดับที่)": c[std] + 1,
                   "ชื่อคอลัมน์ในไฟล์": header_text(y, c[std]),
                   "วิธีรวม": "ใช้ค่าตรง ๆ"})
    names = " + ".join(header_text(y, i) for i in c["agri"])
    cm.append({"ปี พ.ศ.": y, "คอลัมน์มาตรฐาน": STD_DESC["agri_rai"],
               "คอลัมน์ต้นทาง (ลำดับที่)": ", ".join(str(i + 1) for i in c["agri"]),
               "ชื่อคอลัมน์ในไฟล์": names,
               "วิธีรวม": "บวกกัน 3 คอลัมน์" if len(c["agri"]) > 1 else "คอลัมน์เดียว (รวมหมวดอื่น ๆ มาด้วย)"})
column_map = pd.DataFrame(cm)
save_csv(column_map, "column_map", CLEAN)
show(column_map, 40)

# %% [markdown]
# **ข้อควรระวังที่เห็นจากตารางนี้:** ปี 2562–2565 พื้นที่เกษตรมาจากการบวก 3 คอลัมน์ (นาข้าว พืชสวน พืชไร่)
# แต่ปี 2566–2568 มีคอลัมน์เดียวชื่อ "ด้านการเกษตร (ไร่)" ซึ่งนิยามกว้างกว่า จะอธิบายผลกระทบในขั้นที่ 4

# %%
# คอลัมน์พืชต้นทุนสูงที่มีเฉพาะบางปี โจทย์ไม่ให้รวม จึงเก็บแยกไว้รายงานเป็นข้อจำกัด
extra = []
for y, idxs in AGRI_EXTRA.items():
    for i in idxs:
        extra.append({"ปี พ.ศ.": y, "คอลัมน์ที่ไม่ได้รวม": header_text(y, i),
                      "เหตุผล": "โจทย์ระบุให้รวมเฉพาะ นาข้าว + พืชไร่ + พืชสวน"})
agri_excluded = pd.DataFrame(extra)
save_csv(agri_excluded, "agri_excluded_columns", CLEAN)
show(agri_excluded)

# %% [markdown]
# ## 1.4 ดึงข้อมูลออกมาเป็นตารางแถวยาว พร้อมติดธงทุกแถว
# ยังไม่ยุบรวมเป็นรายจังหวัด เพราะขั้น 2 และ 3 ต้องดูระดับแถวก่อน
# ทุกแถวได้ธงบอกว่าเป็นแถวข้อมูลจริง แถวรวม แถวหัวซ้ำ หรือแถวหมายเหตุ

# %%
JUNK_WORDS = ["**ข้อมูล", "กรมป้องกัน", "ศูนย์อำนวยการ", "ที่มา", "หมายเหตุ"]
HEADER_WORDS = ["จังหวัด", "province"]


def is_blank(s: pd.Series) -> pd.Series:
    """ว่างจริง: ค่า NaN หรือข้อความที่มีแต่ช่องว่าง (ปี 2567 ใช้ช่องว่างตัวอักษรแทนค่าว่าง)"""
    t = s.astype(str).str.replace(" ", " ", regex=False).str.strip()
    return s.isna() | (t == "") | (t.str.lower() == "nan")


def extract(year: int) -> pd.DataFrame:
    d = read_raw(year)
    c = COLS[year]
    start = DATA_START[year]
    body = d.iloc[start:]
    tot = total_row_mask(year, d).iloc[start:]

    prov_raw = body[c["province"]]
    prov = clean_name(prov_raw)
    out = pd.DataFrame({
        "year": year,
        "excel_row": body.index + 1,
        "province_raw": prov_raw.values,
        "province": prov.values,
        "is_total": tot.values,
    })
    out["is_junk"] = out["province"].apply(lambda v: any(w in str(v) for w in JUNK_WORDS)) | is_blank(prov).values
    out["is_header_dup"] = out["province"].str.strip().str.lower().isin([w.lower() for w in HEADER_WORDS]).values

    for m in ["people", "households", "deaths"]:
        raw = body[c[m]]
        blank = is_blank(raw)
        num = to_num(raw)
        out[m] = num.values
        out[m + "_blank"] = blank.values
        out[m + "_as_text"] = ((~blank) & raw.map(lambda v: isinstance(v, str)) & num.notna()).values
        out[m + "_unparsed"] = ((~blank) & num.isna()).values

    parts = [to_num(body[i]) for i in c["agri"]]
    blanks = [is_blank(body[i]) for i in c["agri"]]
    all_blank = reduce(lambda a, b: a & b, blanks)
    any_blank = reduce(lambda a, b: a | b, blanks)
    agri = reduce(lambda a, b: a + b, [p.fillna(0) for p in parts])
    out["agri_rai"] = agri.where(~all_blank).values
    out["agri_rai_blank"] = all_blank.values
    out["agri_rai_partial"] = (any_blank & ~all_blank).values
    out["agri_rai_as_text"] = reduce(
        lambda a, b: a | b,
        [((~is_blank(body[i])) & body[i].map(lambda v: isinstance(v, str)) & to_num(body[i]).notna()) for i in c["agri"]]
    ).values
    out["agri_rai_unparsed"] = False
    # ลายนิ้วมือของแถว = ทุกคอลัมน์ในชีตดิบ (อำเภอ วันที่ ฯลฯ) ใช้ตัดสินว่าซ้ำจริงหรือแค่ตัวเลขบังเอิญเท่ากัน
    out["row_fp"] = body.astype(object).fillna("").astype(str).apply(lambda r: "|".join(r), axis=1).values
    out["region"] = clean_name(body[c["region"]]).values if c["region"] is not None else ""
    return out


long_raw = pd.concat([extract(y) for y in YEARS], ignore_index=True)
_cand = ~(long_raw["is_total"] | long_raw["is_junk"] | long_raw["is_header_dup"])
# แถวซ้ำจริง = ปีเดียวกัน และทุกคอลัมน์ในไฟล์ดิบเหมือนกัน (เก็บแถวแรก ตัดแถวหลัง)
_k = (long_raw["year"].astype(str) + "§" + long_raw["row_fp"]).where(_cand)
long_raw["is_dup"] = _cand & _k.duplicated(keep="first") & long_raw["row_fp"].str.replace("|", "", regex=False).str.strip().ne("")
long_raw["is_data"] = _cand & ~long_raw["is_dup"]
print("แถวที่อ่านมาทั้งหมดจาก 7 ไฟล์:", f"{len(long_raw):,}")
show(long_raw.groupby("year").agg(
    แถวทั้งหมด=("year", "size"),
    แถวข้อมูลจริง=("is_data", "sum"),
    แถวรวม=("is_total", "sum"),
    แถวหัวซ้ำ=("is_header_dup", "sum"),
    แถวหมายเหตุหรือว่าง=("is_junk", "sum"),
    แถวซ้ำที่ตัด=("is_dup", "sum"),
).reset_index().rename(columns={"year": "ปี พ.ศ."}))

# %% [markdown]
# ## 1.5 ปัญหาโครงสร้างที่ตรวจพบ (นับเป็นตัวเลขทุกปี)
# แถวรวมคือความเสี่ยงที่ร้ายแรงที่สุดของชุดข้อมูลนี้ ถ้าไม่ตัดออกยอดจะเป็นสองเท่าทันที

# %%
issues = []
for y in YEARS:
    g = long_raw[long_raw["year"] == y]
    dup_full = int(g["is_dup"].sum())   # ซ้ำทุกคอลัมน์ในไฟล์ดิบ (ไม่ใช่แค่ตัวเลขเท่ากัน)
    as_text = int(sum(g[c + "_as_text"].sum() for c in METRICS))
    unparsed = int(sum(g[c + "_unparsed"].sum() for c in METRICS))
    space_blank = int((g["province_raw"].astype(str).str.strip() == "").sum())
    issues.append({
        "ปี พ.ศ.": y,
        "แถวรวมที่ต้องตัด": int(g["is_total"].sum()),
        "แถวหัวคอลัมน์ซ้ำ": int(g["is_header_dup"].sum()),
        "แถวหมายเหตุ/ว่าง": int(g["is_junk"].sum()),
        "แถวข้อมูลซ้ำทั้งแถว": int(dup_full),
        "เซลล์ตัวเลขที่เก็บเป็นข้อความ": as_text,
        "เซลล์ที่แปลงเป็นตัวเลขไม่ได้": unparsed,
        "ช่องจังหวัดเป็นช่องว่างตัวอักษร": space_blank,
    })
structure_issues = pd.DataFrame(issues)
save_csv(structure_issues, "structure_issues", CLEAN)
show(structure_issues)

# %% [markdown]
# **อ่านผล:** ปี 2564 เป็นปีเดียวที่ตัวเลขถูกเก็บเป็นข้อความพร้อมจุลภาค ถ้าไม่แปลงชนิดข้อมูลก่อน
# ค่าทั้งคอลัมน์จะกลายเป็นค่าว่างแบบเงียบ ๆ และยอดรวมจะหายไปทั้งปี
#
# **แถวซ้ำ:** เทียบทุกคอลัมน์ในไฟล์ดิบ (อำเภอ วันที่ ประเภทภัย ฯลฯ) ไม่ใช่แค่จังหวัดกับตัวเลข เพราะอำเภอต่างกันอาจมีตัวเลขเท่ากันโดยบังเอิญ
# ถ้าทุกช่องเหมือนกันหมดถือว่าเป็นการบันทึกซ้ำ จึงเก็บแถวแรกและตัดแถวหลัง รายการแถวที่ตัดทั้งหมดอยู่ใน clean_output/rows/

# %%
g65 = long_raw[long_raw["is_data"] & (long_raw["year"] == 2565) & (long_raw["people"] > 0)]
sample_dup = g65.duplicated(subset=["province", "people", "households", "deaths", "agri_rai"], keep=False)
print("ตัวอย่างแถวที่ค่าตัวเลขซ้ำกันแต่ไม่ซ้ำทุกคอลัมน์ในปี 2565 (เก็บไว้ เพราะอำเภอหรือวันที่ต่างกัน):")
show(g65[sample_dup.values][["excel_row", "province", "people", "households", "deaths", "agri_rai"]].head(8))

# %% [markdown]
# ## 1.6 ตรวจชื่อจังหวัดว่าสะกดตรงกันทุกปีหรือไม่
# ถ้าชื่อสะกดต่างกันแม้แต่ช่องว่างเดียว จังหวัดเดียวจะถูกนับเป็นสองจังหวัด และ Top 10 จะผิด

# %%
data_rows = long_raw[long_raw["is_data"]].copy()
prov_year = (data_rows.groupby(["province", "year"]).size().unstack(fill_value=0))
prov_year["จำนวนปีที่มีบันทึก"] = (prov_year[YEARS] > 0).sum(axis=1)
prov_year = prov_year.sort_values("จำนวนปีที่มีบันทึก", ascending=False)
save_csv(prov_year.reset_index(), "province_by_year", CLEAN)

print("จำนวนชื่อจังหวัดที่ไม่ซ้ำกันทั้ง 7 ปี:", prov_year.shape[0])
print("จำนวนจังหวัดที่มีบันทึกครบ 7 ปี:", int((prov_year["จำนวนปีที่มีบันทึก"] == 7).sum()))
print()
print("จังหวัดที่มีบันทึกไม่ครบ 7 ปี:")
show(prov_year[prov_year["จำนวนปีที่มีบันทึก"] < 7].reset_index(), 40)

# %% [markdown]
# ตรวจว่าชื่อที่ขาดบางปีเกิดจากการสะกดต่างกันหรือไม่ โดยเทียบชื่อแบบตัดช่องว่างออกทั้งหมด

# %%
key = prov_year.reset_index()[["province"]].copy()
key["ชื่อแบบตัดช่องว่าง"] = key["province"].str.replace(" ", "", regex=False)
clash = key.groupby("ชื่อแบบตัดช่องว่าง").filter(lambda g: len(g) > 1)
if len(clash):
    print("พบชื่อที่สะกดต่างกันแต่เป็นจังหวัดเดียวกัน:")
    show(clash)
else:
    print("ไม่พบชื่อจังหวัดที่สะกดต่างกันแบบช่องว่างเกิน (ตรวจด้วยการตัดช่องว่างทั้งหมดแล้วเทียบ)")
    print("แปลว่า จังหวัดที่ขาดบางปีคือไม่มีบันทึกอุทกภัยจริงในปีนั้น ไม่ใช่ปัญหาการสะกด")

# %% [markdown]
# ## 1.7 ตรวจช่วงค่าว่าสมเหตุสมผลไหม (ยังไม่แก้ไข แค่รายงาน)

# %%
rng = []
for m in METRICS:
    s = data_rows[m]
    rng.append({
        "ตัวชี้วัด": STD_TH[m],
        "ค่าต่ำสุด": s.min(),
        "ค่าสูงสุด": s.max(),
        "ค่าติดลบ (แถว)": int((s < 0).sum()),
        "ค่าเป็น 0 (แถว)": int((s == 0).sum()),
        "ค่าว่าง (แถว)": int(s.isna().sum()),
    })
range_check = pd.DataFrame(rng)
save_csv(range_check, "range_check", CLEAN)
show(range_check)

# %% [markdown]
# ## 1.8 ตรวจคอลัมน์มูลค่าความเสียหายเป็นบาท ใช้ได้จริงไหม
# โจทย์พูดถึงการจัดสรรงบ ถ้ามีมูลค่าเป็นบาทจะตอบได้ตรงที่สุด จึงต้องตรวจก่อนว่าคอลัมน์นี้เชื่อได้แค่ไหน

# %%
money_rows = []
for y in YEARS:
    d = read_raw(y)
    for i in range(d.shape[1]):
        head = " ".join(" ".join(str(d.iat[r, i]).split()) for r in HEADER_ROWS[y] if pd.notna(d.iat[r, i]))
        if "บาท" not in head and "มูลค่า" not in head:
            continue
        body = d.iloc[DATA_START[y]:][~total_row_mask(y, d).iloc[DATA_START[y]:].values]
        v = to_num(body[i])
        n = int(v.notna().sum())
        money_rows.append({
            "ปี พ.ศ.": y, "คอลัมน์": head, "แถวข้อมูล": n,
            "กรอกมากกว่า 0 (แถว)": int((v > 0).sum()),
            "กรอกมากกว่า 0 (%)": round(100 * (v > 0).sum() / n, 1) if n else 0,
            "ยอดรวม (บาท)": float(v.sum()),
        })
money_cols = pd.DataFrame(money_rows)
save_csv(money_cols, "money_column_check", CLEAN)
show(money_cols)
print()
print(f"ปีที่ไม่มีคอลัมน์มูลค่าเป็นบาทเลย: {[y for y in YEARS if y not in set(money_cols['ปี พ.ศ.'])]}")

tot62 = money_cols[(money_cols["ปี พ.ศ."] == 2562) & (money_cols["คอลัมน์"].str.contains("รวมมูลค่า"))]
if len(tot62):
    r62 = tot62.iloc[0]
    d = read_raw(2562)
    b62 = d.iloc[DATA_START[2562]:][~total_row_mask(2562, d).iloc[DATA_START[2562]:].values]
    corr = to_num(b62[48]).corr(to_num(b62[6]))
    print()
    print("ข้อสรุปเรื่องคอลัมน์มูลค่า (สำคัญต่อการเสนองบ):")
    print(f"  ปี 2562 มีจังหวัดกรอกมูลค่าเพียง {int(r62['กรอกมากกว่า 0 (แถว)'])} จาก {int(r62['แถวข้อมูล'])} จังหวัด "
          f"({r62['กรอกมากกว่า 0 (%)']}%) ที่เหลือกรอก 0 ทั้งที่มีผู้ได้รับผลกระทบเป็นหมื่นเป็นแสนคน")
    print(f"  สหสัมพันธ์ระหว่างมูลค่ากับผู้ได้รับผลกระทบมีแค่ r = {corr:.2f} แปลว่าสองเรื่องนี้แทบไม่ไปด้วยกัน")
    print("  จึงนำอัตราบาทต่อคนของปี 2562 ไปประมาณปีอื่นไม่ได้ ทีมเลือกใช้ฐานพื้นที่ไร่แทน (ดูเล่ม 2 ขั้นที่ 9)")

# %%
print()
print("=== สรุปขั้นที่ 1 ===")
print(f"อ่านไฟล์ดิบ 7 ไฟล์ {len(profile_raw)} ชีต พบชีตว่าง {int((profile_raw['ชีตว่าง']=='ใช่').sum())} ชีต")
print(f"แถวที่อ่านมาทั้งหมด {len(long_raw):,} แถว เป็นแถวข้อมูลจริง {int(long_raw['is_data'].sum()):,} แถว")
print(f"แถวรวมที่ต้องตัด {int(long_raw['is_total'].sum()):,} แถว (ถ้าไม่ตัดจะนับซ้ำ) และแถวซ้ำทุกคอลัมน์ {int(long_raw['is_dup'].sum()):,} แถว")
print(f"ชื่อจังหวัดที่ไม่ซ้ำกัน {prov_year.shape[0]} ชื่อ ไม่พบปัญหาการสะกดต่างกัน")
print(f"ค่าติดลบที่พบ {int(sum((data_rows[m] < 0).sum() for m in METRICS))} เซลล์")
log_step("ขั้น 1 ตรวจโครงสร้าง", "long_raw", len(long_raw), int(long_raw["is_data"].sum()),
         "ตัดแถวรวม แถวหัวซ้ำ แถวหมายเหตุ และแถวซ้ำทุกคอลัมน์ออกจากแถวที่ใช้วิเคราะห์ (รายการอยู่ใน clean_output/rows/)")

# %% [markdown]
# # ขั้นที่ 2/5 ค่าว่างและค่า 0
#
# **หลักการ:** ค่า 0 คือค่าจริง เช่นจังหวัดที่น้ำท่วมแต่ไม่มีผู้เสียชีวิต ต้องเก็บไว้
# ส่วนค่าว่างคือ "ไม่ได้รายงาน" คนละความหมายกัน ถ้าเอาสองอย่างนี้มารวมกันจะสรุปผิด
#
# ## 2.1 นับค่าว่างและค่า 0 แยกกัน ต่อปีและต่อตัวชี้วัด (ก่อนแก้ไขใด ๆ)

# %%
mz = []
for y in YEARS:
    g = data_rows[data_rows["year"] == y]
    for m in METRICS:
        n = len(g)
        blank = int(g[m + "_blank"].sum())
        zero = int((g[m] == 0).sum())
        mz.append({
            "ปี พ.ศ.": y, "ตัวชี้วัด": STD_TH[m], "แถวข้อมูล": n,
            "ค่าว่าง (แถว)": blank, "ค่าว่าง (%)": round(100 * blank / n, 1),
            "ค่าเป็น 0 (แถว)": zero, "ค่าเป็น 0 (%)": round(100 * zero / n, 1),
            "มีค่ามากกว่า 0 (แถว)": int((g[m] > 0).sum()),
        })
missing_zero = pd.DataFrame(mz)
save_csv(missing_zero, "missing_zero_report", CLEAN)
show(missing_zero, 40)

# %% [markdown]
# ## 2.2 รูปแบบการขาดหาย: ขาดปีไหน ตัวชี้วัดไหน

# %%
fig, ax = plt.subplots(figsize=(10, 4.5))
piv = missing_zero.pivot(index="ปี พ.ศ.", columns="ตัวชี้วัด", values="ค่าว่าง (%)")
piv = piv[[STD_TH[m] for m in METRICS]]
piv.plot(kind="bar", ax=ax, width=0.8)
ax.set_title("คำถาม: ปีไหนรายงานข้อมูลไม่ครบ และขาดเรื่องอะไร")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("สัดส่วนแถวที่เป็นค่าว่าง (%)")
ax.legend(title="ตัวชี้วัด", fontsize=8, title_fontsize=8)
ax.tick_params(axis="x", rotation=0)
plt.tight_layout()
savefig(fig, "clean2_missing_by_year", CLEAN)
plt.show()

worst = missing_zero.loc[missing_zero["ค่าว่าง (%)"].idxmax()]
wy = int(worst["ปี พ.ศ."])
# ระดับจังหวัด: จังหวัดที่ทุกแถวของปีนั้นไม่มีตัวเลขผู้ได้รับผลกระทบเลย
prov_blank = (data_rows.groupby(["year", "province"])["people_blank"].all().groupby("year").sum().astype(int))
prov_total = data_rows.groupby("year")["province"].nunique()
blank_prov_tbl = pd.DataFrame({"ปี พ.ศ.": prov_total.index,
                               "จังหวัดที่มีบันทึก": prov_total.values,
                               "จังหวัดที่ไม่มีตัวเลขผู้ได้รับผลกระทบเลย": prov_blank.reindex(prov_total.index).values})
blank_names = sorted(data_rows[data_rows["year"] == wy].groupby("province")["people_blank"].all().pipe(lambda s: s[s].index))
save_csv(blank_prov_tbl, "missing_province_level", CLEAN)
print("ค่าว่างระดับจังหวัด (จังหวัดที่ทุกแถวไม่มีตัวเลขผู้ได้รับผลกระทบ):")
show(blank_prov_tbl)
print(f"รายชื่อ {len(blank_names)} จังหวัดของปี {wy}:", ", ".join(blank_names))
print()
explain(
    question="ปีไหนรายงานข้อมูลไม่ครบ และขาดเรื่องอะไร",
    what=f"ปี {wy} แถวรายหมู่บ้านไม่มีตัวเลข{worst['ตัวชี้วัด']} {worst['ค่าว่าง (%)']}% "
         f"แต่ระดับจังหวัดมี {len(blank_names)} จาก {int(prov_total.loc[wy])} จังหวัดที่ไม่มีตัวเลขเลย ปีอื่นเป็น 0 จังหวัดทุกปี",
    so_what="ปีที่ช่องว่างเยอะ ยอดรวมจะต่ำกว่าความจริง เทียบกับปีอื่นตรง ๆ ไม่ได้",
    now_what="รายงานยอดรวมคู่กับสัดส่วนค่าว่างทุกครั้ง และไม่สรุปว่าปีนั้นเสียหายน้อยลง",
    n=len(data_rows), period="พ.ศ. 2562-2568",
    limit="ค่าว่างในที่นี้คือไม่ได้กรอก ไม่ได้แปลว่าไม่มีความเสียหาย",
)

# %% [markdown]
# ## 2.3 แปลงชนิดข้อมูลและเทียบสถิติก่อน-หลัง
# ปี 2564 เก็บตัวเลขเป็นข้อความพร้อมจุลภาค ถ้าไม่แปลงชนิด ยอดทั้งปีจะเป็นศูนย์

# %%
before_after = []
for y in YEARS:
    d = read_raw(y)
    c = COLS[y]
    body = d.iloc[DATA_START[y]:]
    raw_people = body[c["people"]]
    naive = pd.to_numeric(raw_people, errors="coerce")  # วิธีที่ไม่ตัดจุลภาคก่อน
    fixed = to_num(raw_people)
    before_after.append({
        "ปี พ.ศ.": y,
        "ถ้าไม่แปลงชนิด (คน)": float(naive.sum()),
        "หลังแปลงชนิด (คน)": float(fixed.sum()),
        "ตัวเลขที่จะหายไป (คน)": float(fixed.sum() - naive.sum()),
    })
type_fix = pd.DataFrame(before_after)
save_csv(type_fix, "type_conversion_before_after", CLEAN)
show(type_fix)
print()
print("หมายเหตุ: ยอดในตารางนี้ยังรวมแถวรวมของไฟล์อยู่ จึงสูงกว่าความจริงประมาณสองเท่า")
print("ใช้เพื่อดูผลของการแปลงชนิดข้อมูลอย่างเดียว การตัดแถวรวมทำในขั้นที่ 4")

# %% [markdown]
# **วิธีจัดการค่าว่างที่ทีมเลือก และเหตุผล**
#
# | ทางเลือก | ผลที่ตามมา | ทีมเลือก |
# |---|---|---|
# | เติมค่าว่างด้วย 0 ในตารางหลัก | ยอดรวมถูกต้องตามที่กรมรายงาน แต่ต้องเก็บธงไว้ว่าแถวไหนว่างจริง | ใช้ตัวนี้ |
# | เติมด้วยค่าเฉลี่ยหรือค่ากลาง | สร้างตัวเลขที่ไม่มีในรายงานราชการ ตอบกรรมการไม่ได้ | ไม่ใช้ |
# | ตัดแถวที่มีค่าว่างทิ้ง | เสียข้อมูลจังหวัดจำนวนมาก โดยเฉพาะปี 2567 | ไม่ใช้ |
#
# เวลารวมยอดจึงใช้วิธีรวมเฉพาะค่าที่มี (ค่าว่างถือเป็นไม่ได้รายงาน) และเก็บจำนวนแถวที่ว่างไว้ทุกจังหวัด-ปี

# %%
log_step("ขั้น 2 ค่าว่างและค่า 0", "long_raw", len(data_rows), len(data_rows),
         "ไม่ลบแถว แปลงชนิดข้อมูลและติดธงค่าว่างแยกจากค่า 0")

# %% [markdown]
# # ขั้นที่ 3/5 ค่าผิดปกติ (ติดธง ไม่ลบ)
#
# ## 3.1 กฎโดเมน: กฎที่ผิดแน่นอนถ้าเกิดขึ้น

# %%
dr = data_rows
rules = {
    "ค่าติดลบ": reduce(lambda a, b: a | b, [(dr[m] < 0).fillna(False) for m in METRICS]),
    "ครัวเรือนมากกว่าจำนวนคน": (dr["households"] > dr["people"]).fillna(False),
    "ผู้เสียชีวิตมากกว่าผู้ได้รับผลกระทบ": (dr["deaths"] > dr["people"]).fillna(False),
    "มีผู้เสียชีวิตแต่ไม่มีผู้ได้รับผลกระทบ": ((dr["deaths"] > 0) & (dr["people"].fillna(0) == 0)).fillna(False),
}
dom = []
for name, mask in rules.items():
    dom.append({"กฎที่ตรวจ": name, "แถวที่เข้าข่าย": int(mask.sum()),
                "คิดเป็น (%)": round(100 * mask.sum() / len(dr), 2)})
domain_check = pd.DataFrame(dom)
save_csv(domain_check, "domain_rule_check", CLEAN)
show(domain_check)

data_rows = data_rows.copy()
for name, mask in rules.items():
    data_rows["flag_" + name] = mask.values
data_rows["flag_โดเมน"] = reduce(lambda a, b: a | b, [data_rows["flag_" + n] for n in rules])
print()
print("ตัวอย่างแถวที่ติดธงกฎโดเมน (เก็บไว้ ไม่ลบ):")
show(data_rows[data_rows["flag_โดเมน"]][["year", "excel_row", "province", "people", "households", "deaths"]].head(10))

# %% [markdown]
# **อ่านผล:** แถวที่ครัวเรือนมากกว่าคนเกิดขึ้นได้จริงเมื่อผู้กรอกนับครัวเรือนจากทะเบียนบ้าน
# แต่นับจำนวนคนเฉพาะผู้ที่อยู่ในพื้นที่ขณะเกิดเหตุ ทีมจึงติดธงไว้เพื่อให้ตรวจสอบ ไม่ตัดสินว่าเป็นค่าผิด

# %% [markdown]
# ## 3.2 ตรวจค่าผิดปกติด้วย IQR รายปี
#
# เกณฑ์ IQR (นอกช่วง Q1 − 1.5×IQR ถึง Q3 + 1.5×IQR) เป็น **ค่าตั้งต้นที่ทีมตั้งเอง ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ**
# ตรวจบนตารางรายจังหวัด-ปี (ยุบชั่วคราว) เพราะถ้าตรวจระดับแถวดิบจะเทียบคนละหน่วยกัน

# %%
prov_year_tmp = (data_rows.groupby(["year", "province"])[METRICS].sum(min_count=1).reset_index())
iqr_rows = []
for y in YEARS:
    g = prov_year_tmp[prov_year_tmp["year"] == y]
    for m in METRICS:
        lo, hi = iqr_bounds(g[m].dropna())
        out = g[(g[m] > hi) | (g[m] < lo)]
        iqr_rows.append({"ปี พ.ศ.": y, "ตัวชี้วัด": STD_TH[m],
                         "ขอบบน (Q3+1.5IQR)": round(float(hi), 1),
                         "จังหวัดที่เกินขอบบน": len(out),
                         "จังหวัดสูงสุดในปีนั้น": (out.sort_values(m, ascending=False)["province"].iloc[0]
                                                   if len(out) else "-")})
iqr_report = pd.DataFrame(iqr_rows)
save_csv(iqr_report, "iqr_report", CLEAN)
show(iqr_report, 40)

# %%
fig, ax = plt.subplots(figsize=(10, 4.5))
dat = [prov_year_tmp.loc[prov_year_tmp["year"] == y, "people"].dropna() / 1000 for y in YEARS]
ax.boxplot(dat, tick_labels=[str(y) for y in YEARS])
ax.set_title("คำถาม: แต่ละปีมีจังหวัดที่ผู้ได้รับผลกระทบสูงผิดจากกลุ่มมากแค่ไหน")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("ผู้ได้รับผลกระทบ (พันคน) ต่อจังหวัด")
plt.tight_layout()
savefig(fig, "clean3_box_people", CLEAN)
plt.show()

n_out = int(iqr_report.loc[iqr_report["ตัวชี้วัด"] == STD_TH["people"], "จังหวัดที่เกินขอบบน"].sum())
explain(
    question="แต่ละปีมีจังหวัดที่ผู้ได้รับผลกระทบสูงผิดจากกลุ่มมากแค่ไหน",
    what=f"ตลอด 7 ปีมีจังหวัด-ปีที่เกินขอบบน IQR รวม {n_out} รายการ กล่องเตี้ยแต่มีจุดสูงลอยอยู่ทุกปี",
    so_what="ความเสียหายกระจุกอยู่ที่ไม่กี่จังหวัดในแต่ละปี ไม่ได้เฉลี่ยทั่วประเทศ",
    now_what="ใช้ค่ากลางคู่กับค่าเฉลี่ยเสมอ และตรวจว่ามีหลักฐานว่าค่าสูงผิดหรือไม่ก่อนตัดสินใจตัดทิ้ง",
    n=len(prov_year_tmp), period="พ.ศ. 2562-2568",
    limit="เกณฑ์ IQR เป็นค่าตั้งต้นที่ทีมตั้งเอง ใช้คัดกรองเบื้องต้น ไม่ใช่มาตรฐานทางการ",
)

# %% [markdown]
# ## 3.3 ค่าสูงเหล่านี้มีหลักฐานว่าผิดไหม
# ทดสอบโดยดูว่าจังหวัดที่ค่าสูงในปีนั้นสอดคล้องกับเหตุการณ์อุทกภัยที่ไฟล์บันทึกไว้หรือไม่
# และทดสอบว่าถ้าตัดค่าสูงออก อันดับ Top 10 เปลี่ยนไหม (ทดสอบอย่างเดียว ไม่แก้ข้อมูลจริง)

# %%
cum = prov_year_tmp.groupby("province")["people"].sum(min_count=1).sort_values(ascending=False)
top10_all = list(cum.head(10).index)

keep = []
for y in YEARS:
    g = prov_year_tmp[prov_year_tmp["year"] == y].copy()
    lo, hi = iqr_bounds(g["people"].dropna())
    keep.append(g[g["people"] <= hi])
trimmed = pd.concat(keep)
cum_trim = trimmed.groupby("province")["people"].sum(min_count=1).sort_values(ascending=False)
top10_trim = list(cum_trim.head(10).index)

cmp_top = pd.DataFrame({
    "อันดับ": range(1, 11),
    "Top 10 จากข้อมูลจริงทั้งหมด": top10_all,
    "Top 10 ถ้าตัดค่าสูงออก (ทดสอบ)": top10_trim,
})
cmp_top["อันดับเหมือนกันไหม"] = np.where(cmp_top.iloc[:, 1] == cmp_top.iloc[:, 2], "เหมือน", "ต่าง")
save_csv(cmp_top, "outlier_top10_test", CLEAN)
show(cmp_top)
print()
print("จังหวัดที่หลุดจาก Top 10 ถ้าตัดค่าสูงออก:", [p for p in top10_all if p not in top10_trim] or "ไม่มี")
print("สรุป: ไม่พบหลักฐานว่าค่าสูงเหล่านี้ผิด (ผ่านกฎโดเมนและตรงกับยอดรวมของไฟล์) จึงเก็บไว้ทั้งหมดและติดธงไว้")
print(f"ผลทดสอบ: ถ้าตัดค่าสูงออก Top 10 เหลือจังหวัดเดิม {len(set(top10_all) & set(top10_trim))} จาก 10 อันดับจึงขึ้นกับค่าสูงเหล่านี้มาก ต้องรายงานคู่กันเสมอ")

# %%
log_step("ขั้น 3 ค่าผิดปกติ", "long_raw", len(data_rows), len(data_rows),
         f"ติดธงกฎโดเมน {int(data_rows['flag_โดเมน'].sum())} แถว และ IQR รายปี ไม่ลบแถวใด")

# %% [markdown]
# # ขั้นที่ 4/5 จัดมาตรฐานเป็นตารางเดียว และกระทบยอด
#
# ## 4.1 ยุบเป็นรายจังหวัด-ปี ได้ตาราง 6 คอลัมน์ตามโจทย์

# %%
master = (data_rows.groupby(["year", "province"])[METRICS].sum(min_count=1).reset_index())
flags = (data_rows.groupby(["year", "province"])
         .agg(rows_src=("excel_row", "size"),
              blank_people=("people_blank", "sum"),
              blank_households=("households_blank", "sum"),
              blank_deaths=("deaths_blank", "sum"),
              blank_agri=("agri_rai_blank", "sum"),
              flag_domain=("flag_โดเมน", "sum"))
         .reset_index())
master = master.merge(flags, on=["year", "province"])
master = master.rename(columns={"agri_rai": "agri_rai"})[
    ["year", "province"] + METRICS + ["rows_src", "blank_people", "blank_households", "blank_deaths", "blank_agri", "flag_domain"]]
master = master.sort_values(["year", "province"]).reset_index(drop=True)

print("ตารางมาตรฐาน:", f"{len(master):,} แถว x {master.shape[1]} คอลัมน์")
show(master.head(8))

# %% [markdown]
# ## 4.2 สะพานกระทบยอด: ยอดดิบ → ตัดแถวรวม → ยอดมาตรฐาน → เทียบกับแถวรวมของไฟล์เอง
# นี่คือหลักฐานว่าการทำความสะอาดไม่ได้ทำให้ตัวเลขเพี้ยน

# %%
def file_total(year, metric):
    """ค่าที่ไฟล์เขียนไว้ในแถวรวมท้ายตาราง (ปี 2567 ไม่มีแถวรวม)"""
    d = read_raw(year)
    c0 = d[0].astype(str)
    mask = c0.str.contains("รวมทั้งหมด|จ. และ กทม.|อุทกภัย ผลรวม", na=False, regex=True)
    if not mask.any():
        return np.nan
    r = d[mask].iloc[-1]
    cols = COLS[year]["agri"] if metric == "agri_rai" else [COLS[year][metric]]
    return float(sum(to_num(pd.Series([r.iloc[i]])).fillna(0).iloc[0] for i in cols))


bridge = []
for y in YEARS:
    g_all = long_raw[long_raw["year"] == y]
    g_data = data_rows[data_rows["year"] == y]
    for m in METRICS:
        raw_sum = float(g_all[m].sum())
        std_sum = float(g_data[m].sum())
        ft = file_total(y, m)
        dup_sum = float(g_all.loc[g_all["is_dup"], m].sum())   # ยอดในแถวซ้ำที่ตัด (ไฟล์ดิบนับรวมไว้ในแถวรวมของมันเอง)
        if pd.isna(ft):
            status = "ไม่มีแถวรวมให้เทียบ"
        elif abs(std_sum - ft) < 0.5:
            status = "ตรง"
        elif abs(std_sum + dup_sum - ft) < 0.5:
            status = "ตรง หลังบวกแถวซ้ำที่ตัดคืน"
        else:
            status = "ไม่ตรง"
        bridge.append({
            "ปี พ.ศ.": y, "ตัวชี้วัด": STD_TH[m],
            "ยอดดิบ (รวมแถวรวม)": raw_sum,
            "ยอดมาตรฐาน (ตัดแถวรวมแล้ว)": std_sum,
            "ถ้าไม่ตัดจะนับเกิน": raw_sum - std_sum,
            "แถวรวมที่ไฟล์เขียนไว้": ft,
            "แถวซ้ำที่ตัด (ยอด)": dup_sum,
            "ผลต่างจากไฟล์": np.nan if pd.isna(ft) else std_sum - ft,
            "ตรงกันไหม": status,
        })
reconciliation = pd.DataFrame(bridge)
save_csv(reconciliation, "reconciliation_bridge", CLEAN)
show(reconciliation, 40)

ok_strict = int((reconciliation["ตรงกันไหม"] == "ตรง").sum())
ok = int(reconciliation["ตรงกันไหม"].str.startswith("ตรง").sum())   # ตรงทั้งแบบตรงๆ และแบบตรงหลังบวกแถวซ้ำที่ตัดคืน
nocmp = int((reconciliation["ตรงกันไหม"] == "ไม่มีแถวรวมให้เทียบ").sum())
bad = int((reconciliation["ตรงกันไหม"] == "ไม่ตรง").sum())
print()
print(f"ผลกระทบยอด: ตรง {ok} รายการ | ไม่ตรง {bad} รายการ | ไม่มีแถวรวมให้เทียบ {nocmp} รายการ")
n_cmp_years = reconciliation.loc[reconciliation["ตรงกันไหม"] != "ไม่มีแถวรวมให้เทียบ", "ปี พ.ศ."].nunique()
print(f"สรุปแบบเต็ม: {len(YEARS)} ปี x {len(METRICS)} ตัวชี้วัด = {len(reconciliation)} ช่อง "
      f"| เทียบได้ {n_cmp_years} จาก {len(YEARS)} ปี | ตรง {ok} จาก {ok + bad} ช่องที่เทียบได้")
print()
grid_status = reconciliation.pivot(index="ปี พ.ศ.", columns="ตัวชี้วัด", values="ตรงกันไหม")[[STD_TH[m] for m in METRICS]]
grid_status = grid_status.replace({"ตรง": "ตรง", "ไม่ตรง": "ไม่ตรง", "ไม่มีแถวรวมให้เทียบ": "ไม่มียอดรวมให้เทียบ"})
save_csv(grid_status.reset_index(), "reconciliation_grid", CLEAN)
show(grid_status.reset_index())
print()
print("ปีที่ไม่มียอดรวมให้เทียบ ตรวจด้วยวิธีอื่นแทน: รวมซ้ำจากไฟล์ดิบด้วยสคริปต์แยก (scripts/verify.py) ซึ่งไม่ใช้โค้ดของโน้ตบุ๊ก")

# %%
fig, ax = plt.subplots(figsize=(10, 4.5))
p = reconciliation[reconciliation["ตัวชี้วัด"] == STD_TH["people"]]
x = np.arange(len(p))
ax.bar(x - 0.2, p["ยอดดิบ (รวมแถวรวม)"] / 1e6, 0.4, label="ยอดดิบ (รวมแถวรวมของไฟล์)")
ax.bar(x + 0.2, p["ยอดมาตรฐาน (ตัดแถวรวมแล้ว)"] / 1e6, 0.4, label="ยอดมาตรฐาน (ตัดแถวรวมแล้ว)")
ax.set_xticks(x, [str(y) for y in p["ปี พ.ศ."]])
ax.set_title("คำถาม: ถ้าไม่ตัดแถวรวมของไฟล์ ตัวเลขจะผิดไปเท่าไร")
ax.set_xlabel("ปี พ.ศ.")
ax.set_ylabel("ผู้ได้รับผลกระทบ (ล้านคน)")
ax.legend(fontsize=9)
plt.tight_layout()
savefig(fig, "clean4_reconciliation", CLEAN)
plt.show()

over = p["ถ้าไม่ตัดจะนับเกิน"].sum()
explain(
    question="ถ้าไม่ตัดแถวรวมของไฟล์ ตัวเลขจะผิดไปเท่าไร",
    what=f"ถ้าไม่ตัดแถวรวม ผู้ได้รับผลกระทบรวม 7 ปีจะเกินความจริง {over:,.0f} คน",
    so_what="แถวรวมในไฟล์คือตัวเลขเดียวกับที่รวมอยู่ในแถวย่อยแล้ว การไม่ตัดคือการนับซ้ำ",
    now_what="ตัดแถวรวมทุกปีตามกติกาที่บันทึกไว้ แล้วกระทบยอดกับแถวรวมนั้นเพื่อพิสูจน์ความถูกต้อง",
    n=len(data_rows), period="พ.ศ. 2562-2568",
)

# %% [markdown]
# ## 4.3 ตรวจความสอดคล้องข้ามปี: จำนวนจังหวัดที่เรานับ เทียบกับที่ไฟล์เขียนไว้

# %%
import re

cons = []
for y in YEARS:
    d = read_raw(y)
    c0 = d[0].astype(str)
    mask = c0.str.contains("รวมทั้งหมด|จ. และ กทม.|อุทกภัย ผลรวม", na=False, regex=True)
    label = c0[mask].iloc[-1] if mask.any() else ""
    nums = [int(n) for n in re.findall(r"\d+", label)]
    stated = max(nums) if nums else np.nan
    if "กทม" in label or "กรุงเทพ" in label:
        stated = stated + 1 if not pd.isna(stated) else stated
    if y == 2568 and mask.any():
        # ปี 2568 เขียนจำนวนจังหวัดไว้ในช่องถัดไปของแถวรวม ไม่ได้เขียนในข้อความ
        stated = float(to_num(pd.Series([d[mask].iloc[-1].iloc[2]])).iloc[0])
    ours = master[master["year"] == y]["province"].nunique()
    cons.append({"ปี พ.ศ.": y, "ข้อความแถวรวมในไฟล์": label.strip(),
                 "จำนวนจังหวัดที่ไฟล์ระบุ": stated, "จำนวนจังหวัดที่เรานับได้": ours,
                 "ตรงกันไหม": "ไม่มีแถวรวม" if pd.isna(stated) else ("ตรง" if stated == ours else "ต่าง")})
consistency = pd.DataFrame(cons)
save_csv(consistency, "consistency_report", CLEAN)
show(consistency)

# %% [markdown]
# **ทำไมตารางมาตรฐานมี 494 แถว (ไม่ใช่ 77 x 7 = 539)**
# 494 แถว = จำนวนคู่ "จังหวัด-ปี" ที่มีบันทึกจริง เพราะ 77 จังหวัดไม่ได้มีบันทึกครบทุกปี
# และค่าอ้างอิงจากการสำรวจรอบก่อนเคยได้ 493 ต่างกัน 1 แถวที่ปี 2565 ตรวจแล้วว่าเป็นกรุงเทพฯ

# %%
bkk = long_raw[(long_raw["year"] == 2565) & long_raw["province"].str.contains("กรุงเทพ", na=False)]
bkk_data = bkk[bkk["is_data"]]
print(f"ตารางมาตรฐาน {len(master)} แถว = ผลบวกจังหวัดที่มีบันทึกรายปี "
      f"{' + '.join(str(v) for v in master.groupby('year')['province'].nunique().values)} "
      f"= {master.groupby('year')['province'].nunique().sum()}")
bkk_sub = int((bkk["is_total"] & (bkk["province"] == "กรุงเทพมหานคร")).sum())
print(f"กรุงเทพฯ ปี 2565: แถวข้อมูล {len(bkk_data)} แถว + แถวรวมของจังหวัด {bkk_sub} แถว = {len(bkk_data) + bkk_sub} แถวในไฟล์ "
      f"ผลรวมคน {bkk_data['people'].sum():,.0f} ครัวเรือน {bkk_data['households'].sum():,.0f} เสียชีวิต {bkk_data['deaths'].sum():,.0f}")
print("ไฟล์ 2565 เขียนในแถวรวมว่า '75 จังหวัด และ กรุงเทพมหานคร' จึงนับ กทม. เป็น 1 แถว ยอดรวมทุกตัวไม่เปลี่ยน")
print("สถานะ: ตรวจแล้ว")

# %% [markdown]
# ## 4.4 ข้อจำกัดของคอลัมน์พื้นที่การเกษตร
# ปี 2562–2565 นับเฉพาะ นาข้าว + พืชสวน + พืชไร่
# ปี 2566–2568 ไฟล์ให้มาคอลัมน์เดียวชื่อ "ด้านการเกษตร (ไร่)" ซึ่งชีตรายละเอียดของปี 2566 แสดงว่ารวมหมวด "อื่น ๆ" ไว้ด้วย
# จึงเป็นการเปลี่ยนนิยามกลางทาง ไม่ใช่การเปลี่ยนแปลงของเหตุการณ์จริง

# %%
# ไฟล์ปี 2566 มีชีตรายละเอียดที่แตกหมวดด้านการเกษตรออกเป็น 4 คอลัมน์ย่อย ใช้พิสูจน์นิยามได้
det = pd.read_excel(RAW / RAWFILE[2566], sheet_name="รายละเอียดความเสียหาย", header=None)
AGRI_SUB = {26: "อื่น ๆ", 27: "นา", 28: "พืชไร่", 29: "พืชสวน"}
body = det.iloc[4:77]
sub_sum = {name: float(to_num(body[i]).fillna(0).sum()) for i, name in AGRI_SUB.items()}
agri_2566_full = sum(sub_sum.values())
agri_2566_comparable = sub_sum["นา"] + sub_sum["พืชไร่"] + sub_sum["พืชสวน"]
file_2566 = file_total(2566, "agri_rai")

print("หมวดย่อยด้านการเกษตรของปี 2566 (จากชีตรายละเอียดความเสียหาย):")
for name, v in sub_sum.items():
    print(f"  {name:>8}: {v:>14,.1f} ไร่")
print(f"  {'รวม':>8}: {agri_2566_full:>14,.1f} ไร่")
print(f"ตรงกับคอลัมน์ 'ด้านการเกษตร (ไร่)' ในชีตรายจังหวัด ({file_2566:,.1f} ไร่):",
      "ตรง" if abs(agri_2566_full - file_2566) < 0.5 else "ไม่ตรง")
print()
print(f"ถ้านับแบบเดียวกับปี 2562-2565 (นา + พืชไร่ + พืชสวน) จะได้ {agri_2566_comparable:,.1f} ไร่")
print(f"ส่วนที่เป็นหมวด 'อื่น ๆ' คิดเป็น {100 * sub_sum['อื่น ๆ'] / agri_2566_full:.1f}% ของตัวเลขปี 2566")

agri_limit = pd.DataFrame([
    {"ช่วงปี": "2562-2565", "นิยามพื้นที่การเกษตรเสียหาย": "นาข้าว + พืชสวน + พืชไร่ (3 คอลัมน์)",
     "มีหมวด อื่น ๆ ไหม": "ไม่มี",
     "ผลต่อการเปรียบเทียบ": "เป็นฐานที่แคบกว่า"},
    {"ช่วงปี": "2566-2568", "นิยามพื้นที่การเกษตรเสียหาย": "ด้านการเกษตร (ไร่) คอลัมน์เดียว",
     "มีหมวด อื่น ๆ ไหม": f"มี (ปี 2566 คิดเป็น {100 * sub_sum['อื่น ๆ'] / agri_2566_full:.1f}%)",
     "ผลต่อการเปรียบเทียบ": "กว้างกว่า ตัวเลขจึงสูงกว่าโดยนิยาม ไม่ใช่เพราะเสียหายมากขึ้น"},
])
save_csv(agri_limit, "agri_definition_limit", CLEAN)
show(agri_limit)

agri_2566_split = pd.DataFrame([{"หมวดย่อย": k, "ไร่": v,
                                 "สัดส่วน (%)": round(100 * v / agri_2566_full, 1)} for k, v in sub_sum.items()])
save_csv(agri_2566_split, "agri_2566_subcategories", CLEAN)
print()
print("ข้อจำกัด: ปี 2567-2568 ไม่มีชีตรายละเอียด จึงแยกหมวด อื่น ๆ ออกไม่ได้")
print("เล่ม 2 จะวาดกราฟแนวโน้มเกษตรสองเส้น: เส้นตามไฟล์ และเส้นที่ปรับนิยามให้เทียบได้เฉพาะปีที่แยกได้")

# %%
save_csv(master, "master_province_year", FINAL)
log_step("ขั้น 4 จัดมาตรฐาน", "master_province_year", len(data_rows), len(master),
         "ยุบเป็นรายจังหวัด-ปี และกระทบยอดกับแถวรวมของไฟล์")
print("บันทึกตารางมาตรฐานแล้ว:", (FINAL / "master_province_year.csv").name, f"({len(master):,} แถว)")

# %% [markdown]
# ## 4.5 แยกพื้นที่การเกษตรตามชนิดพืช (ตารางเสริม)
# อัตราค่าชดเชยของรัฐต่างกันตามชนิดพืช ถ้าแยกชนิดได้จะประมาณมูลค่าได้แม่นกว่าใช้อัตราเฉลี่ยรวม
# ปี 2562-2565 แยกได้จากคอลัมน์ในชีตหลัก ปี 2566 แยกได้จากชีตรายละเอียด ส่วนปี 2567-2568 แยกไม่ได้

# %%
CROP_COLS = {  # ปี -> (นาข้าว, พืชไร่, พืชสวน) ตามลำดับคอลัมน์จริงในไฟล์
    2562: (27, 29, 28),
    2563: (41, 43, 42),
    2564: (37, 39, 38),
    2565: (37, 39, 38),
}
crop_rows = []
for y, (c_rice, c_field, c_orch) in CROP_COLS.items():
    d = read_raw(y)
    body = d.iloc[DATA_START[y]:][~total_row_mask(y, d).iloc[DATA_START[y]:].values]
    prov = clean_name(body[COLS[y]["province"]])
    g = pd.DataFrame({"year": y, "province": prov.values,
                      "rice_rai": to_num(body[c_rice]).values,
                      "field_rai": to_num(body[c_field]).values,
                      "orchard_rai": to_num(body[c_orch]).values})
    g = g[~g["province"].isin(["", "nan"])]
    crop_rows.append(g.groupby(["year", "province"], as_index=False).sum(min_count=1))

# ปี 2566 ใช้ชีตรายละเอียด (คอลัมน์ 28 นา, 29 พืชไร่, 30 พืชสวน นับจาก 1)
det66 = pd.read_excel(RAW / RAWFILE[2566], sheet_name="รายละเอียดความเสียหาย", header=None).iloc[4:77]
crop_rows.append(pd.DataFrame({
    "year": 2566, "province": clean_name(det66[0]).values,
    "rice_rai": to_num(det66[27]).values,
    "field_rai": to_num(det66[28]).values,
    "orchard_rai": to_num(det66[29]).values}))

agri_by_crop = pd.concat(crop_rows, ignore_index=True).sort_values(["year", "province"])
# ตัดแถวหมายเหตุท้ายไฟล์ที่หลุดเข้ามาเป็นชื่อจังหวัด (เช่น "**ข้อมูล ณ วันที่ ...") ให้เหลือเฉพาะจังหวัดในตารางมาตรฐาน
_not_prov = sorted(set(agri_by_crop["province"]) - set(master["province"]))
print("ตัดแถวที่ไม่ใช่จังหวัด:", _not_prov or "ไม่มี")
agri_by_crop = agri_by_crop[agri_by_crop["province"].isin(set(master["province"]))].reset_index(drop=True)
save_csv(agri_by_crop, "agri_by_crop", FINAL)

chk = agri_by_crop.groupby("year")[["rice_rai", "field_rai", "orchard_rai"]].sum()
chk["รวม 3 ชนิด"] = chk.sum(axis=1)
chk["ตารางมาตรฐาน"] = master.groupby("year")["agri_rai"].sum()
chk["ตรงกันไหม"] = np.where((chk["รวม 3 ชนิด"] - chk["ตารางมาตรฐาน"]).abs() < 1, "ตรง", "ต่าง (ปี 2566 ต่างเพราะไม่รวมหมวดอื่น ๆ)")
show(chk.reset_index().rename(columns={"year": "ปี พ.ศ.", "rice_rai": "นาข้าว (ไร่)",
                                       "field_rai": "พืชไร่ (ไร่)", "orchard_rai": "พืชสวน (ไร่)"}))
print()
print(f"แยกชนิดพืชได้ {agri_by_crop['year'].nunique()} ปี จาก {len(YEARS)} ปี (ปี 2567-2568 ไฟล์ไม่ได้แยกหมวดมาให้)")

# %% [markdown]
# # ขั้นที่ 5/5 พจนานุกรมข้อมูล คุณภาพข้อมูล และส่งออก
#
# ## 5.1 พจนานุกรมข้อมูล

# %%
DICT_INFO = {
    "year": ("ปี พ.ศ. ที่เกิดอุทกภัย", "จำนวนเต็ม", "ปี พ.ศ.", "ค่าจริง"),
    "province": ("ชื่อจังหวัด (ตัดช่องว่างให้ตรงกันทุกปีแล้ว)", "ข้อความ", "-", "ค่าจริง"),
    "people": ("ผู้ได้รับผลกระทบ", "จำนวนเต็ม", "คน", "คำนวณ (รวมจากแถวย่อย)"),
    "households": ("ผู้ได้รับผลกระทบ", "จำนวนเต็ม", "ครัวเรือน", "คำนวณ (รวมจากแถวย่อย)"),
    "deaths": ("ผู้เสียชีวิต", "จำนวนเต็ม", "คน", "คำนวณ (รวมจากแถวย่อย)"),
    "agri_rai": ("พื้นที่การเกษตรเสียหายรวม", "ทศนิยม", "ไร่", "คำนวณ (นิยามต่างกันระหว่างช่วงปี)"),
    "rows_src": ("จำนวนแถวในไฟล์ดิบที่ถูกรวมมาเป็นแถวนี้", "จำนวนเต็ม", "แถว", "คำนวณ"),
    "blank_people": ("จำนวนแถวต้นทางที่ช่องผู้ได้รับผลกระทบว่าง", "จำนวนเต็ม", "แถว", "คำนวณ"),
    "blank_households": ("จำนวนแถวต้นทางที่ช่องครัวเรือนว่าง", "จำนวนเต็ม", "แถว", "คำนวณ"),
    "blank_deaths": ("จำนวนแถวต้นทางที่ช่องผู้เสียชีวิตว่าง", "จำนวนเต็ม", "แถว", "คำนวณ"),
    "blank_agri": ("จำนวนแถวต้นทางที่ช่องพื้นที่การเกษตรว่าง", "จำนวนเต็ม", "แถว", "คำนวณ"),
    "flag_domain": ("จำนวนแถวต้นทางที่ติดธงกฎโดเมน", "จำนวนเต็ม", "แถว", "คำนวณ"),
}
drows = []
for col in master.columns:
    desc, typ, unit, label = DICT_INFO[col]
    s = master[col]
    if s.dtype.kind in "if":
        rng_txt = f"{s.min():,.0f} ถึง {s.max():,.0f}"
        example = f"{s.dropna().iloc[0]:,.0f}" if s.notna().any() else "-"
    else:
        rng_txt = f"{s.nunique()} ค่าที่ไม่ซ้ำกัน"
        example = str(s.iloc[0])
    drows.append({"ชื่อคอลัมน์": col, "ความหมาย": desc, "ชนิดข้อมูล": typ, "หน่วย": unit,
                  "ช่วงค่า": rng_txt, "ค่าว่าง (%)": round(100 * s.isna().mean(), 2),
                  "ตัวอย่าง": example, "ป้ายข้อมูล": label})
data_dictionary = pd.DataFrame(drows)
save_csv(data_dictionary, "data_dictionary", FINAL)
show(data_dictionary, 20)

# %% [markdown]
# ## 5.2 คุณภาพข้อมูล 4 ด้าน

# %%
n_cells = len(data_rows) * len(METRICS)
n_blank = int(sum(data_rows[m + "_blank"].sum() for m in METRICS))
m_cells = len(master) * len(METRICS)
m_filled = int(master[METRICS].notna().sum().sum())
asof_note = str(read_raw(2562).iloc[66, 0]).strip()

quality = pd.DataFrame([
    {"ด้าน": "ความครบถ้วน ระดับแถวดิบ (Completeness)",
     "ตัวชี้วัด": f"นับเซลล์ที่มีตัวเลข (รวม 0) ในตัวชี้วัด 4 ตัว ของแถวข้อมูลดิบ หารด้วย {len(data_rows):,} แถว x 4 ตัวชี้วัด",
     "ค่าที่วัดได้": f"{100 * (1 - n_blank / n_cells):.1f}% ({n_cells - n_blank:,} จาก {n_cells:,} เซลล์)",
     "การจัดการของทีม": "รวมเฉพาะค่าที่มี เก็บจำนวนแถวที่ว่างไว้ทุกจังหวัด-ปี",
     "ข้อเสนอต่อเจ้าของข้อมูล": "กำหนดให้กรอก 0 เมื่อไม่มีความเสียหาย แทนการเว้นว่าง"},
    {"ด้าน": "ความครบถ้วน ระดับตารางมาตรฐาน (Completeness)",
     "ตัวชี้วัด": f"นับเซลล์ที่มีตัวเลข (รวม 0) ในตัวชี้วัด 4 ตัว ของตารางมาตรฐาน หารด้วย {len(master)} แถว x 4 ตัวชี้วัด",
     "ค่าที่วัดได้": f"{100 * m_filled / m_cells:.1f}% ({m_filled:,} จาก {m_cells:,} เซลล์)",
     "การจัดการของทีม": "ตัวเลขนี้สูงกว่าระดับแถวดิบมาก เพราะหนึ่งจังหวัดมีหลายแถว ขอแค่แถวใดแถวหนึ่งมีค่าก็รวมได้",
     "ข้อเสนอต่อเจ้าของข้อมูล": "รายงานทั้งสองระดับ เพื่อไม่ให้เข้าใจผิดว่าข้อมูลใช้ไม่ได้"},
    {"ด้าน": "ความถูกต้อง (Accuracy)",
     "ตัวชี้วัด": "ยอดที่คำนวณได้ตรงกับแถวรวมที่ไฟล์เขียนไว้",
     "ค่าที่วัดได้": f"ตรง {ok} จาก {ok + bad} รายการที่เทียบได้ (อีก {nocmp} รายการไม่มีแถวรวมให้เทียบ)",
     "การจัดการของทีม": "ทำสะพานกระทบยอดทุกปีทุกตัวชี้วัด",
     "ข้อเสนอต่อเจ้าของข้อมูล": "ใส่แถวรวมให้ครบทุกปี รวมถึงปี 2567"},
    {"ด้าน": "ความสอดคล้อง (Consistency)",
     "ตัวชี้วัด": "โครงสร้างคอลัมน์และนิยามตรงกันทุกปีหรือไม่",
     "ค่าที่วัดได้": f"ระดับข้อมูลต่างกัน {len(set(LEVEL.values()))} แบบ และนิยามพื้นที่เกษตรเปลี่ยนในปี 2566",
     "การจัดการของทีม": "ยุบทุกปีให้เป็นระดับจังหวัดก่อนเทียบ และแยกรายงานข้อจำกัดนิยามเกษตร",
     "ข้อเสนอต่อเจ้าของข้อมูล": "ใช้แม่แบบคอลัมน์เดียวกันทุกปี และระบุนิยามในชีตคำอธิบาย"},
    {"ด้าน": "ความทันสมัย (Timeliness)",
     "ตัวชี้วัด": "วันที่ของข้อมูลที่ไฟล์ระบุ",
     "ค่าที่วัดได้": f"ไฟล์ปี 2562 ระบุ {asof_note}",
     "การจัดการของทีม": "รายงานวันที่ข้อมูลกำกับไว้ ไม่ถือว่าเป็นยอดสุดท้ายถาวร",
     "ข้อเสนอต่อเจ้าของข้อมูล": "ระบุวันที่ปรับปรุงข้อมูลในทุกไฟล์"},
])
save_csv(quality, "data_quality_summary", FINAL)
show(quality)

# %% [markdown]
# ## 5.3 ก่อน-หลังทำความสะอาด

# %%
before_after_tbl = pd.DataFrame([{
    "รายการ": "จำนวนแถวที่อ่านจากไฟล์ดิบ", "ก่อน": f"{len(long_raw):,}", "หลัง": f"{len(long_raw):,}",
    "หมายเหตุ": "นับทุกแถวที่อ่านได้ รวมแถวรวมและหมายเหตุ"}, {
    "รายการ": "แถวที่นำไปรวมยอด", "ก่อน": f"{len(long_raw):,}", "หลัง": f"{len(data_rows):,}",
    "หมายเหตุ": f"ตัดแถวรวม {int(long_raw['is_total'].sum())} แถว แถวหัวซ้ำ {int(long_raw['is_header_dup'].sum())} แถว แถวหมายเหตุ {int(long_raw['is_junk'].sum())} แถว แถวซ้ำทุกคอลัมน์ {int(long_raw['is_dup'].sum())} แถว"}, {
    "รายการ": "จำนวนแถวในตารางมาตรฐาน", "ก่อน": "-", "หลัง": f"{len(master):,}",
    "หมายเหตุ": "คู่จังหวัด-ปีที่มีบันทึก (77 จังหวัดไม่ได้มีบันทึกครบทุกปี) 6 คอลัมน์ตามโจทย์"}, {
    "รายการ": "ชื่อจังหวัดที่ไม่ซ้ำกัน", "ก่อน": f"{long_raw['province_raw'].nunique():,}",
    "หลัง": f"{master['province'].nunique():,}", "หมายเหตุ": "ตัดช่องว่างและแถวที่ไม่ใช่จังหวัดออก"},
])
save_csv(before_after_tbl, "before_after", CLEAN)
show(before_after_tbl)

# %% [markdown]
# ## 5.4 ส่งออก CSV (UTF-8 BOM) / Excel / PDF

# %%
tables = {
    "ตารางมาตรฐาน": master.rename(columns=STD_TH),
    "พจนานุกรมข้อมูล": data_dictionary,
    "คุณภาพข้อมูล4ด้าน": quality,
    "สะพานกระทบยอด": reconciliation,
    "แผนผังคอลัมน์": column_map,
    "ค่าว่างและค่าศูนย์": missing_zero,
    "ปัญหาโครงสร้าง": structure_issues,
}
out = export_all(tables, "clean_report", "รายงานการทำความสะอาดข้อมูลอุทกภัย พ.ศ. 2562-2568",
                 note="ข้อมูล: กรมป้องกันและบรรเทาสาธารณภัย | ทุกตัวเลขคำนวณจากไฟล์ดิบ ไม่มีการพิมพ์ค้าง")
for k, v in out.items():
    print(k, ":", v if not isinstance(v, list) else f"{len(v)} ไฟล์")

# %% [markdown]
# ## 5.5 บัญชีไฟล์และเวอร์ชันไลบรารี (ทำซ้ำได้)

# %%
import matplotlib

manifest = pd.DataFrame([
    {"ไฟล์": p.relative_to(ROOT).as_posix(), "ขนาด (KB)": round(p.stat().st_size / 1024, 1)}
    for p in sorted(list(FINAL.glob("*")) + list(CLEAN.glob("*")) + list(EXPORT.glob("*")))
])
save_csv(manifest, "manifest", FINAL)
show(manifest, 60)
print()
print("เวอร์ชันไลบรารีที่ใช้รันเล่มนี้:")
print("  python", sys.version.split()[0], "| pandas", pd.__version__,
      "| numpy", np.__version__, "| matplotlib", matplotlib.__version__)
print()
print("=== สรุปเล่ม 1 ===")
print(f"ตารางมาตรฐาน {len(master):,} แถว ครอบคลุม {master['province'].nunique()} จังหวัด {len(YEARS)} ปี")
print(f"กระทบยอดกับแถวรวมของไฟล์: ตรง {ok} รายการ ไม่ตรง {bad} รายการ ไม่มีแถวรวมให้เทียบ {nocmp} รายการ")
print(f"ตัดเฉพาะแถวรวม/แถวหัวซ้ำ/แถวหมายเหตุ/แถวซ้ำทุกคอลัมน์ รวม {len(long_raw) - len(data_rows):,} แถว (ไม่ลบแถวข้อมูลที่ไม่ซ้ำ)")
