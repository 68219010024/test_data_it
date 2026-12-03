"""ตารางเดือนที่เกิดเหตุแยกภาค เฉพาะปี 2567 (ปีเดียวที่ไฟล์ดิบมีทั้งภาคและวันที่) -> final/season_region_2567.csv
หน่วยนับ = แถวระดับหมู่บ้าน/เหตุการณ์ ใช้ดูสัดส่วนภายในภาคเท่านั้น"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common import read_raw  # noqa: E402

d = read_raw(2567).iloc[2:]
x = pd.DataFrame({"region": d[3].astype(str).str.strip(), "month": pd.to_datetime(d[2], errors="coerce").dt.month})
x = x.dropna(subset=["month"])
x = x[x["region"].ne("") & x["region"].ne("nan")]
t = x.groupby(["region", "month"]).size().rename("rows").reset_index()
t["month"] = t["month"].astype(int)
t["share_pct"] = t["rows"] / t.groupby("region")["rows"].transform("sum") * 100
t.to_csv(ROOT / "final" / "season_region_2567.csv", index=False, encoding="utf-8-sig")
print(t.pivot(index="region", columns="month", values="share_pct").round(0).fillna(0).astype(int).to_string())
