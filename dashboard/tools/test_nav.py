"""ทดสอบสถานการณ์ที่เคยเกิดบั๊ก: เซิร์ฟเวอร์ใหม่ เซสชันแรก ไม่เปิดตัวกรอง แล้วสลับทุกหน้า

รันจากโฟลเดอร์ dashboard:  python tools/test_nav.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")

from streamlit.testing.v1 import AppTest  # noqa: E402

# หน้าเข้าสู่ระบบ: ทดสอบแยกด้านล่าง
PAGES = ["home", "trend", "bands", "width", "top10", "chronic",
         "quality", "accuracy", "money", "budget", "data"]
fail = 0

print("ก) เซสชันแรก ไม่แตะตัวกรอง แล้วสลับทุกหน้าตามลำดับ")
at = AppTest.from_file(str(HERE / "app.py"), default_timeout=90)
at.session_state["auth"] = True; at.session_state["_raise"] = True
at.run()
if at.exception:
    fail += 1
    print(f"   ไม่ผ่าน หน้าแรก: {at.exception[0].message[:160]}")
else:
    print("   ผ่าน    หน้าแรก (หน้าเริ่มต้น)")
for p in sorted((HERE / "views").glob("*.py")):
    at2 = AppTest.from_file(str(HERE / "app.py"), default_timeout=90)
    at2.session_state["auth"] = True; at2.session_state["_raise"] = True
    at2.run()
    at2.switch_page(f"views/{p.name}")
    at2.run()
    if at2.exception:
        fail += 1
        print(f"   ไม่ผ่าน {p.name:<18} {at2.exception[0].message[:140]}")
    else:
        print(f"   ผ่าน    {p.name}")

print("\nข) ตั้งตัวกรองแคบ (ปี 2566 จังหวัดเดียว) แล้วสลับหน้าที่กรองได้")
at5 = AppTest.from_file(str(HERE / "app.py"), default_timeout=90)
at5.run()   # ยังไม่ลงชื่อ ต้องเห็นหน้าเข้าสู่ระบบ ไม่ล่ม
if at5.exception or not any(b.label == "เข้าชมโดยไม่ต้องลงชื่อ" for b in at5.button):
    fail += 1
    print("   ไม่ผ่าน หน้าเข้าสู่ระบบ")
else:
    print("   ผ่าน    หน้าเข้าสู่ระบบ (ยังไม่ลงชื่อ)")
narrow = {"years": (2566, 2566), "provinces": ["เชียงใหม่"]}
for name in ["02_trend.py", "03_bands.py", "04_width.py", "05_top10.py", "09_money.py"]:
    at3 = AppTest.from_file(str(HERE / "views" / name), default_timeout=90)
    at3.session_state["flt"] = narrow
    at3.run()
    if at3.exception:
        fail += 1
        print(f"   ไม่ผ่าน {name:<18} {at3.exception[0].message[:140]}")
    else:
        print(f"   ผ่าน    {name}")

print("\nค) ตัวกรองที่ไม่เหลือข้อมูล (จังหวัดที่ไม่มีบันทึกในปีที่เลือก)")
import pandas as pd  # noqa: E402

m = pd.read_csv(HERE.parent / "final" / "master_province_year.csv", encoding="utf-8-sig")
y = 2562
absent = sorted(set(m["province"]) - set(m[m["year"] == y]["province"]))
print(f"   ใช้ปี {y} กับจังหวัด {absent[0]} ซึ่งไม่มีบันทึกในปีนั้น")
for name in ["02_trend.py", "05_top10.py", "09_money.py"]:
    at4 = AppTest.from_file(str(HERE / "views" / name), default_timeout=90)
    at4.session_state["flt"] = {"years": (y, y), "provinces": [absent[0]]}
    at4.run()
    if at4.exception:
        fail += 1
        print(f"   ไม่ผ่าน {name:<18} {at4.exception[0].message[:140]}")
    else:
        warn = len(at4.warning) + len(at4.info)
        print(f"   ผ่าน    {name:<18} (ขึ้นข้อความแจ้งผู้ใช้ {warn} จุด ไม่ใช่หน้าล่ม)")

print("\n" + ("=== ทดสอบการสลับหน้าและตัวกรอง: ผ่านทั้งหมด ==="
             if fail == 0 else f"=== ไม่ผ่าน {fail} รายการ ==="))
sys.exit(1 if fail else 0)
