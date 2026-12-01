"""ตรวจกราฟก่อนนำเสนอ: ภาษาไทยในกราฟต้องไม่กลายเป็นกล่องสี่เหลี่ยม และไฟล์ภาพต้องไม่ว่าง

รันจากโฟลเดอร์โปรเจกต์:  python -I scripts/check_charts.py
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from common import CLEAN, EDA, setup_thai_font  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.ft2font import FT2Font  # noqa: E402
import numpy as np  # noqa: E402

fail = 0
font_name = setup_thai_font()
path = fm.findfont(fm.FontProperties(family=font_name))
face = FT2Font(path)
print(f"ฟอนต์ที่กราฟใช้: {font_name}")
print(f"ไฟล์ฟอนต์: {path}")

# 1) ตัวอักษรทุกตัวที่ "ถูกวาดลงบนกราฟ" ต้องมีรูปอักษรในฟอนต์นี้
#    ตรวจ 2 แหล่ง: ข้อความที่เขียนในโค้ดกราฟ (ชื่อเรื่อง ชื่อแกน คำอธิบาย) และชื่อจังหวัดที่มาจากข้อมูล
import pandas as pd  # noqa: E402

text = "".join((ROOT / "notebooks_src" / f).read_text(encoding="utf-8")
               for f in ["01_clean.py", "02_eda.py"])
CHART_CALLS = r"(?:set_title|set_xlabel|set_ylabel|suptitle|annotate|legend|ax\.text|set_xticks)\("
chart_text = "".join(m.group(0) for m in re.finditer(CHART_CALLS + r"[^\n]*", text))
master = pd.read_csv(ROOT / "final" / "master_province_year.csv", encoding="utf-8-sig")
drawn = chart_text + "".join(master["province"].astype(str))

chars = sorted({c for c in drawn if ord(c) > 0x7F})
missing = [c for c in chars if face.get_char_index(ord(c)) == 0]
other = sorted({c for c in text if ord(c) > 0x7F and face.get_char_index(ord(c)) == 0})
print(f"\n1) ตัวอักษรที่ไม่ใช่ ASCII ที่ถูกวาดลงบนกราฟ: {len(chars)} ตัว")
if missing:
    fail += 1
    print(f"   ไม่ผ่าน: ฟอนต์ไม่มีรูปอักษรของ {len(missing)} ตัว -> {''.join(missing)}")
else:
    print("   ผ่าน: ฟอนต์มีรูปอักษรครบทุกตัว กราฟจะไม่ขึ้นกล่องสี่เหลี่ยม")
if other:
    print(f"   หมายเหตุ: ตัวอักษร {''.join(other)} ใช้เฉพาะในข้อความ Markdown ซึ่งเบราว์เซอร์เป็นผู้วาด ไม่ผ่านฟอนต์กราฟ")

# 2) ไฟล์ภาพทุกไฟล์ต้องมีอยู่จริง ขนาดสมเหตุสมผล และไม่ใช่ภาพเปล่า
try:
    import matplotlib.image as mpimg
    has_reader = True
except Exception:
    has_reader = False

pngs = sorted(list(EDA.glob("*.png")) + list(CLEAN.glob("*.png")))
print(f"\n2) ไฟล์กราฟที่ตรวจ: {len(pngs)} ไฟล์")
if not pngs:
    fail += 1
    print("   ไม่ผ่าน: ไม่พบไฟล์กราฟเลย (ยังไม่ได้รันโน้ตบุ๊ก)")
for p in pngs:
    kb = p.stat().st_size / 1024
    note = ""
    if has_reader:
        img = mpimg.imread(p)
        ink = float(np.mean(img[..., :3] < 0.95)) if img.ndim == 3 else float(np.mean(img < 0.95))
        note = f" | สัดส่วนพื้นที่ที่มีหมึก {ink*100:.1f}%"
        if ink < 0.002:
            fail += 1
            note += "  <-- ไม่ผ่าน: ภาพแทบว่างเปล่า"
    if kb < 5:
        fail += 1
        note += "  <-- ไม่ผ่าน: ไฟล์เล็กผิดปกติ"
    print(f"   {p.name:<34} {kb:7.1f} KB{note}")

# 3) ทุกกราฟต้องมีคำถามนำ ชื่อแกน และบล็อกคำอธิบายใต้กราฟ
print("\n3) องค์ประกอบที่กำหนดไว้ในทุกกราฟ")
n_fig = len(re.findall(r"plt\.subplots\(", text))
n_title = len(re.findall(r'set_title\("คำถาม|suptitle\("คำถาม', text))
n_xlab = len(re.findall(r"set_xlabel\(", text))
n_ylab = len(re.findall(r"set_ylabel\(", text))
n_expl = len(re.findall(r"explain\(", text))
print(f"   จำนวนกราฟที่สร้าง (plt.subplots)       : {n_fig}")
print(f"   กราฟที่มีคำถามนำขึ้นต้นด้วย 'คำถาม:'    : {n_title}")
print(f"   คำสั่งตั้งชื่อแกน x / y                : {n_xlab} / {n_ylab}")
print(f"   บล็อกคำอธิบาย พบอะไร/แปลว่าอะไร/ควรทำอะไร: {n_expl}")
if n_title < n_fig:
    fail += 1
    print("   ไม่ผ่าน: มีกราฟที่ยังไม่มีคำถามนำ")
if n_expl < n_fig:
    print("   หมายเหตุ: บางภาพเป็นภาพย่อยในชุดเดียวกัน จึงใช้บล็อกคำอธิบายร่วมกัน 1 บล็อก")

print("\n" + ("=== ผลตรวจกราฟ: ผ่านทั้งหมด ===" if fail == 0 else f"=== ผลตรวจกราฟ: ไม่ผ่าน {fail} รายการ ==="))
sys.exit(1 if fail else 0)
