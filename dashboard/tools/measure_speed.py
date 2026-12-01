"""วัดเวลาโหลดของทุกหน้าในแดชบอร์ด (วัดจริง) แล้วบันทึกเป็น ../final/speed_test.csv

วิธีใช้ (รันจากโฟลเดอร์ dashboard):
    python tools/measure_speed.py

- เปิดแอปด้วย streamlit.testing.v1.AppTest (ไม่ต้องเปิดเบราว์เซอร์) ตั้ง session_state auth=True
- แต่ละหน้ารัน 2 ครั้ง: ครั้งแรก = เปิดหน้าครั้งแรก, ครั้งที่สอง = รันซ้ำ (เหมือนผู้ใช้กดปุ่ม/รีเฟรช ใช้แคชแล้ว)
- จับเวลาด้วย time.perf_counter
- เวลาที่ได้รวมค่าใช้จ่ายของตัวทดสอบ AppTest ด้วย ตัวเลขจริงในเบราว์เซอร์จึงต่างได้เล็กน้อย
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import time
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

HERE = Path(__file__).resolve().parent.parent          # โฟลเดอร์ dashboard
OUT = HERE.parent / "final" / "speed_test.csv"


def page_list() -> list:
    """อ่านรายชื่อหน้าจาก SPEC ใน app.py: [(ชื่อหน้า, ไฟล์)]"""
    src = (HERE / "app.py").read_text(encoding="utf-8")
    return re.findall(r'\(\s*"([^"]+)"\s*,\s*"(\d\d_[^"]+\.py)"', src)


def main() -> None:
    import os
    try:   # คอนโซล Windows บางเครื่องพิมพ์ภาษาไทยไม่ได้
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    os.chdir(HERE)
    sys.path.insert(0, str(HERE))
    pages = page_list()
    at = AppTest.from_file(str(HERE / "app.py"), default_timeout=180)
    at.session_state["auth"] = True
    at.session_state["mode"] = "light"
    t0 = time.perf_counter()
    at.run()
    boot = time.perf_counter() - t0
    print(f"เปิดแอปครั้งแรก {boot:.2f} วินาที")
    stamp = dt.datetime.now()
    when = f"{stamp.day}/{stamp.month}/{stamp.year + 543} {stamp:%H:%M} น."
    rows = []
    for name, fname in pages:
        at.switch_page(f"views/{fname}")
        t1 = time.perf_counter()
        at.run()
        first = time.perf_counter() - t1
        t2 = time.perf_counter()
        at.run()
        second = time.perf_counter() - t2
        err = "มีข้อผิดพลาด" if len(at.exception) else "ผ่าน"
        print(f"{name:<28} {first:6.2f}  {second:6.2f}  {err}")
        rows.append({"หน้า": name, "ครั้งแรก (วินาที)": round(first, 3), "ครั้งที่สอง (วินาที)": round(second, 3),
                     "ผลการเปิด": err, "วัดเมื่อ": when})
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"บันทึก {OUT} ({len(df)} หน้า) · เปิดแอปครั้งแรก {boot:.2f} วินาที")


if __name__ == "__main__":
    main()
