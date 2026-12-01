"""ตารางเสริมสำหรับเว็บ: ภาคของจังหวัด และรูปแบบรายเดือน

ทั้งสองตารางสร้างจากไฟล์ดิบของกรม ปภ. เท่านั้น ไม่ใส่ข้อมูลจากภายนอก
  - province_region.csv  : ภาคตามที่ไฟล์ปี 2567 และ 2568 เขียนไว้ (ใช้กับทุกปี เพราะภาคของจังหวัดไม่เปลี่ยน)
  - season_month_year.csv: จำนวนเหตุการณ์และผู้ได้รับผลกระทบรายเดือน เฉพาะปีที่ไฟล์มีวันที่เกิดเหตุ

รัน: python src/extras.py   (หรือเรียก build_all() จากโน้ตบุ๊กเล่ม 1)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (COLS, DATA_START, FINAL, RAW, RAWFILE, clean_name, read_raw,  # noqa: E402
                    save_csv, to_num, total_row_mask)

REGION_STD = {
    "กลาง": "กลาง", "ภาคกลาง": "กลาง",
    "ตะวันออก": "ตะวันออก", "ภาคตะวันออก": "ตะวันออก",
    "ตะวันออกเฉียงเหนือ": "ตะวันออกเฉียงเหนือ", "ภาคตะวันออกเฉียงเหนือ": "ตะวันออกเฉียงเหนือ",
    "เหนือ": "เหนือ", "ภาคเหนือ": "เหนือ",
    "ใต้": "ใต้", "ภาคใต้": "ใต้",
}
NO_REGION = "ไม่มีข้อมูลภาคในไฟล์"
TEAM_REGION = {"สมุทรสงคราม": "กลาง", "เพชรบุรี": "กลาง"}
TEAM_REGION_SRC = "ทีมใส่เอง (ไฟล์ไม่ระบุ) ตามจังหวัดข้างเคียงในไฟล์ของกรม"

TH_MONTH_FULL = {"มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4, "พฤษภาคม": 5, "มิถุนายน": 6,
                 "กรกฎาคม": 7, "สิงหาคม": 8, "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12}
TH_MONTH_ABBR = {"ม.ค.": 1, "ก.พ.": 2, "มี.ค.": 3, "เม.ย.": 4, "พ.ค.": 5, "มิ.ย.": 6,
                 "ก.ค.": 7, "ส.ค.": 8, "ก.ย.": 9, "ต.ค.": 10, "พ.ย.": 11, "ธ.ค.": 12}


# ---------------------------------------------------------------- ภาค
def build_region(master_provinces: list | None = None) -> pd.DataFrame:
    d67, d68 = read_raw(2567), read_raw(2568)
    r67 = pd.DataFrame({"province": clean_name(d67[5]).iloc[2:], "region": clean_name(d67[3]).iloc[2:]})
    r68 = pd.DataFrame({"province": clean_name(d68[2]).iloc[2:], "region": clean_name(d68[1]).iloc[2:]})
    r68 = r68[~r68["region"].str.contains("ผลรวม", na=False) & ~r68["province"].str.isnumeric()]
    r67["region"] = r67["region"].map(REGION_STD)
    r68["region"] = r68["region"].map(REGION_STD)
    r67 = r67.dropna().drop_duplicates()
    r68 = r68.dropna().drop_duplicates()
    r67["source"] = "ไฟล์ปี 2567"
    r68["source"] = "ไฟล์ปี 2568"
    both = r67.merge(r68, on="province", suffixes=("_67", "_68"))
    conflict = both[both["region_67"] != both["region_68"]]
    if len(conflict):
        raise ValueError(f"ภาคขัดกันระหว่างไฟล์ 2567 และ 2568: {conflict['province'].tolist()}")
    allr = pd.concat([r68, r67[~r67["province"].isin(r68["province"])]], ignore_index=True)
    allr["source"] = np.where(allr["province"].isin(r67["province"]) & allr["province"].isin(r68["province"]),
                              "ทั้งสองไฟล์", allr["source"])
    if master_provinces is not None:
        missing = sorted(set(master_provinces) - set(allr["province"]))
        # จังหวัดที่ไฟล์ไม่ได้ระบุภาค: ทีมใส่เองตามจังหวัดข้างเคียงที่ไฟล์ของกรมจัดไว้ (ราชบุรี ประจวบคีรีขันธ์ สมุทรสาคร = กลาง)
        # ติดป้ายที่มาไว้ทุกแถว เพื่อแยกจากภาคที่มาจากไฟล์จริง
        extra = pd.DataFrame({"province": missing,
                              "region": [TEAM_REGION.get(p, NO_REGION) for p in missing],
                              "source": [TEAM_REGION_SRC if p in TEAM_REGION else "ไม่พบในไฟล์ 2567 และ 2568"
                                         for p in missing]})
        allr = pd.concat([allr, extra], ignore_index=True)
    return allr.sort_values("province").reset_index(drop=True)


# ---------------------------------------------------------------- รายเดือน
def _month_from_text(v) -> tuple[float, float]:
    """คืน (เดือน, ปี พ.ศ.) จากข้อความวันที่ 3 รูปแบบที่พบในไฟล์"""
    if pd.isna(v):
        return np.nan, np.nan
    s = " ".join(str(v).split())
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":          # 2024-01-16 00:00:00 (ค.ศ.)
        try:
            return int(s[5:7]), int(s[:4]) + 543
        except ValueError:
            return np.nan, np.nan
    parts = s.split(" ")
    if len(parts) >= 3:
        mon = TH_MONTH_FULL.get(parts[1]) or TH_MONTH_ABBR.get(parts[1])
        try:
            return (mon if mon else np.nan), int(parts[2])
        except ValueError:
            return np.nan, np.nan
    return np.nan, np.nan


def _season_one(year: int, date_col: int, people_col: int | None, sheet: str | None = None,
                start: int | None = None) -> pd.DataFrame:
    d = read_raw(year, sheet)
    st = DATA_START[year] if start is None else start
    body = d.iloc[st:].copy()
    if sheet is None:
        body = body[~total_row_mask(year, d).iloc[st:].values]
    prov = clean_name(body[COLS[year]["province"] if sheet is None else 3])
    ok = ~prov.isin(["", "nan"]) & ~prov.str.contains("รวม|ข้อมูล|กรมป้องกัน|ศูนย์อำนวยการ", na=False)
    body = body[ok.values]
    mon_year = body[date_col].map(_month_from_text)
    body["month"] = [t[0] for t in mon_year]
    body["by"] = [t[1] for t in mon_year]
    body["people"] = to_num(body[people_col]).values if people_col is not None else np.nan
    n_all = len(body)
    body = body[(body["by"] == year) & body["month"].notna()]
    g = body.groupby("month").agg(events=("month", "size"), people=("people", "sum")).reset_index()
    if people_col is None:
        g["people"] = np.nan
    g.insert(0, "year", year)
    g["rows_in_year"] = len(body)
    g["rows_outside_year_or_no_date"] = n_all - len(body)
    return g


def build_season() -> pd.DataFrame:
    parts = [
        _season_one(2563, 10, COLS[2563]["people"]),
        _season_one(2564, 10, COLS[2564]["people"]),
        _season_one(2565, 6, COLS[2565]["people"]),
        _season_one(2566, 1, None, sheet="พื้นที่เกิด", start=3),
        _season_one(2567, 2, COLS[2567]["people"]),
    ]
    out = pd.concat(parts, ignore_index=True)
    gran = {2563: "อำเภอ/เหตุการณ์", 2564: "อำเภอ/เหตุการณ์", 2565: "อำเภอ/เขต",
            2566: "หมู่บ้าน/เหตุการณ์ (ไม่มีจำนวนคนรายแถว)", 2567: "หมู่บ้าน/เหตุการณ์"}
    out["ระดับของแถว"] = out["year"].map(gran)
    return out


def build_all() -> dict:
    m = pd.read_csv(FINAL / "master_province_year.csv", encoding="utf-8-sig")
    region = build_region(sorted(m["province"].unique()))
    save_csv(region, "province_region", FINAL)
    season = build_season()
    save_csv(season, "season_month_year", FINAL)
    return {"region": region, "season": season}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    res = build_all()
    r, s = res["region"], res["season"]
    print("ภาค:", len(r), "จังหวัด | แยกตามภาค:", r["region"].value_counts().to_dict())
    print("รายเดือน:", len(s), "แถว | ปีที่มี:", sorted(s["year"].unique()))
    print(s.groupby("year")[["events", "rows_in_year", "rows_outside_year_or_no_date"]].agg(
        {"events": "sum", "rows_in_year": "first", "rows_outside_year_or_no_date": "first"}).to_string())
