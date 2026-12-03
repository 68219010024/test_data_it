"""คำนวณตัวเลขหลักซ้ำจากไฟล์ดิบ โดยไม่ใช้โค้ดของโน้ตบุ๊กและไม่ใช้ src/common.py
ใช้ตรวจว่าตัวเลขที่นำเสนอถูกต้องจริง ไม่ใช่ความผิดพลาดที่ซ้ำกันทั้งโปรเจกต์

รันจากโฟลเดอร์โปรเจกต์:  python -I scripts/verify.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_zip"

# เขียนค่าคงที่ใหม่ทั้งหมดในไฟล์นี้ ไม่ import จากโปรเจกต์ เพื่อไม่ให้ความผิดพลาดเดียวกันถูกใช้ซ้ำ
FILES = {2562: "GD027_Flood_Stat2562.xlsx", 2563: "GD027_Flood_Stat2563.xls",
         2564: "GD027_Flood_Stat2564.xlsx", 2565: "GD027_Flood_Stat2565.xlsx",
         2566: "GD027_Flood_Stat2566.xlsx", 2567: "GD027_Flood_Stat2567.xlsx",
         2568: "GD027_Flood_Stat2568.xlsx"}
SHEETS = {2562: "flood2562cut", 2563: "ความเสียหายรวม", 2564: "ความเสียหายรวม",
          2565: "อำเภอ+ทั้งหมด", 2566: "พื้นที่เกิดรายจังหวัด",
          2567: "อุทกภัย67-รายการพื้นที่เกิด (2)", 2568: "อุทกภัย68"}
START = {2562: 3, 2563: 3, 2564: 4, 2565: 4, 2566: 4, 2567: 2, 2568: 2}
PEOPLE = {2562: 6, 2563: 14, 2564: 14, 2565: 10, 2566: 4, 2567: 24, 2568: 7}
PROV = {2562: 0, 2563: 0, 2564: 0, 2565: 0, 2566: 0, 2567: 5, 2568: 2}

TOTAL_WORDS = ("รวม", "ผลรวม", "จ. และ กทม.")
JUNK_WORDS = ("**ข้อมูล", "กรมป้องกัน", "ศูนย์อำนวยการ")


def num(v):
    if isinstance(v, str):
        v = v.replace(",", "").replace(" ", " ").strip()
        if v == "":
            return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(f) else f


def rows_of(year):
    """คืนค่า (ชื่อจังหวัด, ผู้ได้รับผลกระทบ) ของแถวข้อมูลจริง ตัดแถวรวม/หมายเหตุออกด้วยวิธีเขียนใหม่"""
    df = pd.read_excel(RAW / FILES[year], sheet_name=SHEETS[year], header=None)
    out = []
    seen = set()   # แถวที่ซ้ำกันทุกคอลัมน์ในไฟล์ดิบ นับครั้งเดียว (ตรงกับกติกาของเล่ม 1)
    for i in range(START[year], len(df)):
        prov = df.iat[i, PROV[year]]
        name = "" if pd.isna(prov) else " ".join(str(prov).split())
        if name == "" or any(w in name for w in JUNK_WORDS) or name == "จังหวัด":
            continue
        if any(w in name for w in TOTAL_WORDS):
            continue
        if year == 2565:
            # แถวรวมรายจังหวัดของปี 2565 ไม่มีคำว่ารวม แต่ช่องอำเภอและเขตเป็นตัวเลขพร้อมกัน
            if num(df.iat[i, 1]) is not None and num(df.iat[i, 4]) is not None:
                continue
        if year == 2568 and ("ผลรวม" in str(df.iat[i, 0]) or "ผลรวม" in str(df.iat[i, 1])):
            # ปี 2568 มีทั้งแถวผลรวมรายภาค (คำอยู่ช่องที่ 2) และแถวผลรวมใหญ่ (คำอยู่ช่องที่ 1)
            continue
        fp = "|".join("" if pd.isna(v) else str(v) for v in df.iloc[i].tolist())
        if fp in seen:
            continue
        seen.add(fp)
        out.append((name, num(df.iat[i, PEOPLE[year]])))
    return out


print("ตรวจซ้ำ: ยอดผู้ได้รับผลกระทบรายปี และจำนวนจังหวัด (คำนวณใหม่จากไฟล์ดิบ)\n")
master = pd.read_csv(ROOT / "final" / "master_province_year.csv", encoding="utf-8-sig")
fail = 0
cum = {}
for y in sorted(FILES):
    rows = rows_of(y)
    total = sum(v for _, v in rows if v is not None)
    provs = {n for n, _ in rows}
    for n, v in rows:
        cum[n] = cum.get(n, 0) + (v or 0)
    m = master[master["year"] == y]
    m_total, m_prov = float(m["people"].sum()), m["province"].nunique()
    ok_t, ok_p = abs(total - m_total) < 0.5, len(provs) == m_prov
    fail += (not ok_t) + (not ok_p)
    print(f"  ปี {y}: ยอด {total:>12,.0f} เทียบโน้ตบุ๊ก {m_total:>12,.0f}  {'ตรง' if ok_t else 'ไม่ตรง'}"
          f" | จังหวัด {len(provs):>2} เทียบ {m_prov:>2}  {'ตรง' if ok_p else 'ไม่ตรง'}")

print("\nตรวจซ้ำ: 10 จังหวัดผู้ได้รับผลกระทบสะสมสูงสุด")
mine = sorted(cum.items(), key=lambda kv: -kv[1])[:10]
nb = pd.read_csv(ROOT / "eda_output" / "eda2_top10_people.csv", encoding="utf-8-sig")
for i, ((name, val), (_, r)) in enumerate(zip(mine, nb.iterrows()), 1):
    same = name == r["จังหวัด"] and abs(val - r["ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)"]) < 0.5
    fail += not same
    print(f"  {i:>2}. {name:<16}{val:>12,.0f}   เทียบโน้ตบุ๊ก {r['จังหวัด']:<16}"
          f"{r['ผู้ได้รับผลกระทบสะสม (คน-ครั้ง)']:>12,.0f}  {'ตรง' if same else 'ไม่ตรง'}")

# ---------------------------------------------------------------- ตรวจเพิ่ม (เขียนสูตรใหม่ ไม่ใช้โค้ดโน้ตบุ๊ก)
print("\nตรวจซ้ำ: ความครบถ้วนระดับตารางมาตรฐาน (เซลล์ที่มีตัวเลขใน 4 ตัวชี้วัด / แถว x 4)")
cols4 = ["people", "households", "deaths", "agri_rai"]
filled = int(master[cols4].notna().sum().sum())
pct = 100 * filled / (len(master) * 4)
q = pd.read_csv(ROOT / "final" / "data_quality_summary.csv", encoding="utf-8-sig")
nb_txt = q.loc[q["ด้าน"].str.contains("ตารางมาตรฐาน"), "ค่าที่วัดได้"].iloc[0]
ok = nb_txt.startswith(f"{pct:.1f}%")
fail += not ok
print(f"  คำนวณได้ {pct:.1f}% ({filled:,} จาก {len(master)*4:,}) | โน้ตบุ๊กเขียน: {nb_txt}  {'ตรง' if ok else 'ไม่ตรง'}")

print("\nตรวจซ้ำ: เงินเฉลี่ยต่อปี ปี 2562-2566 อัตราเดิม (อ่านไร่แยกพืชจากไฟล์ดิบเอง)")
CROPS = {2562: (27, 29, 28), 2563: (41, 43, 42), 2564: (37, 39, 38), 2565: (37, 39, 38)}
RATE = (1340, 1980, 4048)
baht = {}
for y, cidx in CROPS.items():
    df = pd.read_excel(RAW / FILES[y], sheet_name=SHEETS[y], header=None)
    tot = 0.0
    for i in range(START[y], len(df)):
        name = "" if pd.isna(df.iat[i, 0]) else " ".join(str(df.iat[i, 0]).split())
        if name == "" or any(w in name for w in TOTAL_WORDS + JUNK_WORDS):
            continue
        if y == 2565 and num(df.iat[i, 1]) is not None and num(df.iat[i, 4]) is not None:
            continue
        tot += sum((num(df.iat[i, c]) or 0) * r for c, r in zip(cidx, RATE))
    baht[y] = tot
det = pd.read_excel(RAW / FILES[2566], sheet_name="รายละเอียดความเสียหาย", header=None).iloc[4:77]
baht[2566] = sum(sum((num(v) or 0) for v in det[c]) * r for c, r in zip((27, 28, 29), RATE))
avg = sum(baht.values()) / len(baht)
me = pd.read_csv(ROOT / "eda_output" / "eda4_money_estimate.csv", encoding="utf-8-sig")
nb_avg = me[(me["อัตรา"] == "อัตราเดิม (หลัก)") & me["ปี พ.ศ."].between(2562, 2566)]["มูลค่าโดยประมาณ (บาท)"].mean()
ok = abs(avg - nb_avg) < 1
fail += not ok
print(f"  คำนวณได้ {avg/1e6:,.1f} ล้านบาท/ปี | โน้ตบุ๊ก {nb_avg/1e6:,.1f}  {'ตรง' if ok else 'ไม่ตรง'}")

print("\nตรวจซ้ำ: จังหวัดที่ติด 10 อันดับแรกทุกชุดน้ำหนัก (แต่ละน้ำหนัก >= 0.1)")
g = master.groupby("province").agg(y=("year", "nunique"), p=("people", "sum"), d=("deaths", "sum"))
sets = []
for i in range(1, 10):
    for j in range(1, 10):
        k = 10 - i - j
        if k < 1:
            continue
        s = i / 10 * g.p / g.p.sum() + j / 10 * g.y / g.y.sum() + k / 10 * g.d / g.d.sum()
        sets.append(set(s.nlargest(10).index))
mine7 = set.intersection(*sets)
rb = pd.read_csv(ROOT / "eda_output" / "eda4_weight_robustness.csv", encoding="utf-8-sig")
nb7 = set(rb.loc[rb["ติด 10 อันดับแรก (ชุด)"] == rb["จากทั้งหมด (ชุด)"], "จังหวัด"])
ok = mine7 == nb7
fail += not ok
print(f"  คำนวณได้ {len(mine7)} จังหวัด ({len(sets)} ชุด) | โน้ตบุ๊ก {len(nb7)} จังหวัด  {'ตรง' if ok else 'ไม่ตรง'}")

print("\n" + ("=== ตรวจซ้ำ: ตัวเลขตรงกันทั้งหมด ===" if fail == 0
             else f"=== ตรวจซ้ำ: ไม่ตรง {fail} รายการ ==="))
sys.exit(1 if fail else 0)
