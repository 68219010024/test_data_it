"""ตรวจความพร้อมก่อนส่ง: ไลบรารี ไฟล์ข้อมูล และเปิดทุกหน้าด้วย Streamlit AppTest

รันจากโฟลเดอร์ dashboard:  python tools/preflight.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")

fail = 0

# ---------------------------------------------------------------- 1 ไลบรารี
print("1) ไลบรารีที่ต้องมี")
for mod in ["streamlit", "pandas", "numpy", "plotly"]:
    try:
        m = __import__(mod)
        print(f"   {mod:<12} {getattr(m, '__version__', '?')}")
    except Exception as e:  # pragma: no cover
        fail += 1
        print(f"   {mod:<12} ไม่พบ: {e}")
for opt in ["xlsxwriter"]:
    try:
        __import__(opt)
        print(f"   {opt:<12} มี (ใช้ส่งออก Excel)")
    except Exception:
        print(f"   {opt:<12} ไม่มี ปุ่มส่งออก Excel จะไม่ทำงาน แต่หน้าอื่นยังเปิดได้")

# ---------------------------------------------------------------- 2 ไฟล์ข้อมูล
print("\n2) ไฟล์ข้อมูลที่เว็บใช้")
NEEDED = [
    ("final", "master_province_year"), ("final", "agri_by_crop"),
    ("final", "data_dictionary"), ("final", "data_quality_summary"), ("final", "manifest"),
    ("eda", "eda2_yearly_totals"), ("eda", "eda2_top10_people"), ("eda", "eda2_rank_by_metric"),
    ("eda", "eda2_province_cumulative"), ("eda", "eda2_def_b_reasons"),
    ("eda", "eda1_descriptive_stats"), ("eda", "eda4_metric_tree"),
    ("eda", "eda4_province_groups"), ("eda", "eda4_group_summary"),
    ("eda", "eda4_weight_robustness"), ("eda", "eda4_money_estimate"),
    ("eda", "eda4_savings_scenarios"), ("eda", "eda4_insights"),
    ("eda", "eda4_problems_actions"), ("eda", "eda4_limitations"), ("eda", "eda4_judge_qa"),
    ("clean", "reconciliation_grid"), ("clean", "reconciliation_bridge"),
    ("clean", "consistency_report"), ("clean", "cleaning_log"), ("clean", "column_map"),
    ("clean", "missing_province_level"), ("clean", "missing_zero_report"),
    ("clean", "money_column_check"), ("clean", "before_after"),
]
BASE = {"final": HERE.parent / "final", "eda": HERE.parent / "eda_output",
        "clean": HERE.parent / "clean_output"}
missing = [f"{f}/{n}.csv" for f, n in NEEDED if not (BASE[f] / f"{n}.csv").exists()]
print(f"   ต้องมี {len(NEEDED)} ไฟล์ | ขาด {len(missing)}")
for x in missing:
    print(f"   ขาด: {x}")
fail += len(missing)
for extra in [HERE.parent / "eda_output" / "headline.txt",
              HERE.parent / "eda_output" / "executive_summary.txt"]:
    if not extra.exists():
        fail += 1
        print(f"   ขาด: {extra.name}")

# ---------------------------------------------------------------- 3 ตัวเลขหลัก
print("\n3) ตัวเลขหลักที่หน้าแรกใช้")
import pandas as pd  # noqa: E402

m = pd.read_csv(BASE["final"] / "master_province_year.csv", encoding="utf-8-sig")
print(f"   ตารางมาตรฐาน {len(m):,} แถว | {m['province'].nunique()} จังหวัด | "
      f"ผู้ได้รับผลกระทบรวม {m['people'].sum():,.0f} คน-ครั้ง | ผู้เสียชีวิต {m['deaths'].sum():,.0f} คน")
if len(m) != 494:
    fail += 1
    print("   ไม่ผ่าน: จำนวนแถวไม่ใช่ 494 ตรวจว่ารันโน้ตบุ๊กเล่ม 1 ใหม่แล้วหรือยัง")

# ---------------------------------------------------------------- 4 เปิดทุกหน้า
print("\n4) เปิดทุกหน้าด้วย Streamlit AppTest (โหมดสว่างและโหมดมืด)")
try:
    from streamlit.testing.v1 import AppTest
except Exception as e:  # pragma: no cover
    print(f"   ข้ามขั้นนี้: เรียก AppTest ไม่ได้ ({e})")
else:
    views = sorted((HERE / "views").glob("*.py"))
    for mode in ["light", "dark"]:
        print(f"   --- โหมด {mode} ---")
        for v in views:
            t0 = time.time()
            at = AppTest.from_file(str(v), default_timeout=90)
            at.session_state["mode"] = mode
            at.run()
            sec = time.time() - t0
            if at.exception:
                fail += 1
                msg = at.exception[0].message if at.exception else ""
                print(f"   ไม่ผ่าน {v.name:<18} {msg[:140]}")
            else:
                print(f"   ผ่าน    {v.name:<18} {sec:5.1f} วินาที")

print("\n" + ("=== ตรวจก่อนส่ง: ผ่านทั้งหมด ===" if fail == 0
             else f"=== ตรวจก่อนส่ง: ไม่ผ่าน {fail} รายการ ==="))
sys.exit(1 if fail else 0)
