# ลำดับสร้างข้อมูลใหม่ทั้งหมด (รันจากโฟลเดอร์โปรเจกต์)

```
python src/nbtools.py run 01_clean        # เล่ม 1: ทำความสะอาด -> clean_output/, final/ (ตารางมาตรฐาน)
python src/nbtools.py run 02_eda          # เล่ม 2: วิเคราะห์ -> eda_output/, export/
python src/nbtools.py build               # แปลงเป็น notebooks/*.ipynb
python scripts/build_before_after.py      # รายการแถวก่อน/ลบ/หลัง -> clean_output/rows/
python scripts/build_district.py          # ตารางรายอำเภอ -> final/district_year.csv
python scripts/build_season_region.py     # เดือนรายภาค (ปี 2567) -> final/season_region_2567.csv
python scripts/verify.py                  # ตรวจซ้ำจากไฟล์ดิบโดยไม่ใช้โค้ดของโน้ตบุ๊ก (ต้องขึ้น "ตรงกันทั้งหมด")
cd dashboard && python tools/preflight.py && python tools/test_nav.py && python tools/test_filters.py
```

ต้องติดตั้ง `python-calamine` เพื่ออ่านไฟล์ `.xls` ปี 2563 (pandas 3 ไม่รวม xlrd)
`scripts/archive/` คือสคริปต์สำรวจที่ใช้ตอนทำงาน ไม่จำเป็นต่อการรันซ้ำ
