"""สร้างตารางรายอำเภอ final/district_year.csv จากไฟล์ "หลังทำ" (clean_output/rows/3_...)
ปีที่มีชื่ออำเภอในไฟล์ดิบ: 2563, 2564, 2565, 2567 (ปี 2562, 2566, 2568 มีแค่ระดับจังหวัด)
รัน: python scripts/build_before_after.py แล้วตามด้วย python scripts/build_district.py"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
a = pd.read_csv(ROOT / "clean_output/rows/3_หลังทำ_แถวที่ใช้วิเคราะห์.csv", encoding="utf-8-sig")
a = a[a["อำเภอ"].notna() & (a["อำเภอ"].astype(str).str.strip() != "")].copy()
a["อำเภอ"] = a["อำเภอ"].astype(str).str.replace(r"^(อ\.|อำเภอ)\s*", "", regex=True).str.strip()
g = (a.groupby(["ปี พ.ศ.", "จังหวัด (ล้างแล้ว)", "อำเภอ"], as_index=False)
       .agg(people=("คน", "sum"), households=("ครัวเรือน", "sum"), deaths=("เสียชีวิต", "sum"),
            agri_rai=("เกษตร (ไร่)", "sum"), events=("คน", "size")))
g = g.rename(columns={"ปี พ.ศ.": "year", "จังหวัด (ล้างแล้ว)": "province", "อำเภอ": "district"})
g.to_csv(ROOT / "final/district_year.csv", index=False, encoding="utf-8-sig")
print(len(g), "แถว ปี", sorted(g["year"].unique()))
print(g.groupby("year").agg(n_district=("district", "nunique"), people=("people", "sum"), deaths=("deaths", "sum")))
