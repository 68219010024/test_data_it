"""ทดสอบทุกหน้าด้วยตัวกรองที่เคยทำให้หน้าพัง (เช่น ปี 2567 + แม่ฮ่องสอน ที่มีบันทึกแต่ไม่มีตัวเลข)
รัน: python tools/test_filters.py   (จากโฟลเดอร์ dashboard)"""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
SCEN = [{"years": (2567, 2567), "provinces": ["แม่ฮ่องสอน"]}, {"years": (2562, 2562), "provinces": ["กรุงเทพมหานคร"]},
        {"years": (2566, 2566), "provinces": []}, {"years": (2568, 2568), "provinces": ["สงขลา", "เชียงใหม่"]},
        {"years": (2562, 2568), "provinces": ["ภูเก็ต"]}]
bad = 0
for f in sorted((HERE / "views").glob("*.py")):
    for s in SCEN:
        a = AppTest.from_file(str(f), default_timeout=120)
        a.session_state["_raise"] = True
        a.session_state["flt"] = s
        a.run()
        err = [e.value[:120] for e in a.exception] + [w.value[:60] for w in a.warning if "ไม่สำเร็จ" in w.value]
        if err:
            bad += 1
            print("ไม่ผ่าน", f.name, s, err)
print(f"=== ทดสอบตัวกรองทุกหน้า: {'ผ่านทั้งหมด' if not bad else f'ไม่ผ่าน {bad} รายการ'} ===")
sys.exit(1 if bad else 0)
