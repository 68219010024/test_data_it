"""สร้างไฟล์ "ก่อนทำ / แถวที่ลบ / หลังทำ" ระดับแถว ลงโฟลเดอร์ใหม่ clean_output/rows/
ไม่แก้ไฟล์เดิมใด ๆ  รัน: python scripts/build_before_after.py

กติกา: ลบเฉพาะ (1) แถวรวม/หัวซ้ำ/หมายเหตุ (2) แถวที่ซ้ำกันทุกคอลัมน์ในไฟล์ดิบ (เก็บแถวแรกไว้)
ไม่เติมค่าว่าง ไม่ลบค่าสูงผิดปกติ
"""
from __future__ import annotations

import sys
from functools import reduce
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common import (COLS, DATA_START, LEVEL, RAWFILE, YEARS, clean_name, read_raw,  # noqa: E402
                        to_num, total_row_mask)

OUT = ROOT / "clean_output" / "rows"
OUT.mkdir(parents=True, exist_ok=True)

# คอลัมน์ชื่ออำเภอ (ปีที่ไฟล์ดิบมีชื่ออำเภอรายแถว: 2563, 2564, 2565, 2567)
DISTRICT_COL = {2563: 1, 2564: 1, 2565: 1, 2567: 7}
JUNK_WORDS = ["**ข้อมูล", "กรมป้องกัน", "ศูนย์อำนวยการ", "ที่มา", "หมายเหตุ"]
HEADER_WORDS = ["จังหวัด", "province"]


def is_blank(s: pd.Series) -> pd.Series:
    t = s.astype(str).str.replace(" ", " ", regex=False).str.strip()
    return s.isna() | (t == "") | (t.str.lower() == "nan")


def extract(year: int) -> pd.DataFrame:
    d = read_raw(year)
    c = COLS[year]
    body = d.iloc[DATA_START[year]:]
    tot = total_row_mask(year, d).iloc[DATA_START[year]:]
    prov_raw = body[c["province"]]
    prov = clean_name(prov_raw)
    out = pd.DataFrame({"ปี พ.ศ.": year, "ไฟล์ดิบ": RAWFILE[year], "แถวใน Excel": body.index + 1,
                        "จังหวัด (ดิบ)": prov_raw.values, "จังหวัด (ล้างแล้ว)": prov.values})
    is_junk = prov.apply(lambda v: any(w in str(v) for w in JUNK_WORDS)).values | is_blank(prov).values
    is_hdr = prov.str.strip().str.lower().isin([w.lower() for w in HEADER_WORDS]).values
    dcol = DISTRICT_COL.get(year)
    out["อำเภอ"] = clean_name(body[dcol]).values if dcol is not None else ""
    out["_total"], out["_junk"], out["_hdr"] = tot.values, is_junk, is_hdr
    for m, name in [("people", "คน"), ("households", "ครัวเรือน"), ("deaths", "เสียชีวิต")]:
        out[name] = to_num(body[c[m]]).values
    parts = [to_num(body[i]) for i in c["agri"]]
    all_blank = reduce(lambda a, b: a & b, [is_blank(body[i]) for i in c["agri"]])
    out["เกษตร (ไร่)"] = reduce(lambda a, b: a + b, [p.fillna(0) for p in parts]).where(~all_blank).values
    # ลายนิ้วมือของแถว: ทุกคอลัมน์ของชีตดิบ (อำเภอ วันที่ ฯลฯ) ใช้ตัดสินว่า "ซ้ำจริง"
    out["_fp"] = body.astype(object).fillna("").astype(str).apply(lambda r: "|".join(r), axis=1).values
    return out


def main() -> None:
    allr = pd.concat([extract(y) for y in YEARS], ignore_index=True)

    reason = pd.Series("", index=allr.index, dtype=object)
    reason[allr["_hdr"]] = "แถวหัวคอลัมน์ซ้ำ"
    reason[allr["_junk"] & (reason == "")] = "แถวหมายเหตุ/ว่าง"
    reason[allr["_total"] & (reason == "")] = "แถวรวมของไฟล์ (นับซ้ำถ้าไม่ตัด)"
    keepable = reason == ""

    # ซ้ำจริง = ทุกคอลัมน์ในไฟล์ดิบเหมือนกัน (ในปีเดียวกัน) เก็บแถวแรก ลบแถวหลัง
    key = allr["ปี พ.ศ."].astype(str) + "§" + allr["_fp"]
    kk = key.where(keepable)
    first_row = allr.groupby(kk)["แถวใน Excel"].transform("min")
    is_dup = keepable & kk.duplicated(keep="first") & allr["_fp"].str.replace("|", "", regex=False).str.strip().ne("")
    reason[is_dup] = "แถวซ้ำทุกคอลัมน์ (เก็บแถวแรกไว้)"
    allr["ซ้ำกับแถวใน Excel"] = np.where(is_dup, first_row, np.nan)
    allr["สถานะ"] = np.where(reason == "", "เก็บไว้", "ลบ")
    allr["เหตุผลที่ลบ"] = reason

    show = ["ปี พ.ศ.", "ไฟล์ดิบ", "แถวใน Excel", "จังหวัด (ดิบ)", "จังหวัด (ล้างแล้ว)", "อำเภอ", "คน", "ครัวเรือน", "เสียชีวิต", "เกษตร (ไร่)"]
    before = allr[show + ["สถานะ", "เหตุผลที่ลบ", "ซ้ำกับแถวใน Excel"]]
    removed = before[before["สถานะ"] == "ลบ"]
    after = before[before["สถานะ"] == "เก็บไว้"][show]

    before.to_csv(OUT / "1_ก่อนทำ_ทุกแถวที่อ่านจากไฟล์ดิบ.csv", index=False, encoding="utf-8-sig")
    removed.to_csv(OUT / "2_แถวที่ลบ_พร้อมเหตุผลและเลขแถวใน_Excel.csv", index=False, encoding="utf-8-sig")
    after.to_csv(OUT / "3_หลังทำ_แถวที่ใช้วิเคราะห์.csv", index=False, encoding="utf-8-sig")

    # สรุปก่อน-หลังรายปี และตรวจ ก่อน = ลบ + หลัง
    summ = before.groupby("ปี พ.ศ.").agg(ก่อน=("สถานะ", "size"), ลบ=("สถานะ", lambda s: (s == "ลบ").sum())).reset_index()
    rs = removed.pivot_table(index="ปี พ.ศ.", columns="เหตุผลที่ลบ", values="แถวใน Excel", aggfunc="count").fillna(0).astype(int)
    summ = summ.merge(rs.reset_index(), on="ปี พ.ศ.", how="left").fillna(0)
    summ = summ.astype({c: int for c in summ.columns if c != "ปี พ.ศ."})
    summ["หลัง"] = summ["ก่อน"] - summ["ลบ"]
    summ["ระดับข้อมูลในไฟล์"] = summ["ปี พ.ศ."].map(LEVEL)
    tot = summ.drop(columns=["ระดับข้อมูลในไฟล์"]).sum(numeric_only=True)
    summ["ปี พ.ศ."] = summ["ปี พ.ศ."].astype(str)
    tot = tot.drop("ปี พ.ศ.").astype(int)
    tot = tot.astype(object)
    tot["ปี พ.ศ."] = "รวม"
    summ = pd.concat([summ, tot.to_frame().T], ignore_index=True)
    summ.to_csv(OUT / "0_สรุปก่อน-หลังรายปี.csv", index=False, encoding="utf-8-sig")

    # ผลของการลบแถวซ้ำต่อยอดรวม
    d = removed[removed["เหตุผลที่ลบ"].str.startswith("แถวซ้ำ")]
    eff = d.groupby("ปี พ.ศ.")[["คน", "ครัวเรือน", "เสียชีวิต", "เกษตร (ไร่)"]].sum(min_count=1).reset_index()
    eff.insert(1, "จำนวนแถวซ้ำที่ลบ", d.groupby("ปี พ.ศ.").size().reindex(eff["ปี พ.ศ."]).values)
    eff.to_csv(OUT / "4_ผลของการลบแถวซ้ำต่อยอดรวม.csv", index=False, encoding="utf-8-sig")

    # ตรวจ: ก่อน = ลบ + หลัง และไม่มีแถวหายหรือซ้ำซ้อน
    assert len(before) == len(removed) + len(after), "ก่อน != ลบ + หลัง"
    assert before.duplicated(["ปี พ.ศ.", "แถวใน Excel"]).sum() == 0
    print("ก่อน", len(before), "| ลบ", len(removed), "| หลัง", len(after))
    print(removed["เหตุผลที่ลบ"].value_counts().to_string())
    print(summ.to_string(index=False))
    print(eff.to_string(index=False))


if __name__ == "__main__":
    main()
