"""ตัวช่วยกลางของโปรเจกต์ "รายงานวิเคราะห์สถานการณ์และพื้นที่เสี่ยงภัยน้ำท่วมของประเทศไทย"

ข้อมูล: GD027_Flood_Stat2562-2568 กรมป้องกันและบรรเทาสาธารณภัย
ทุกอย่างในไฟล์นี้ใช้ pandas/matplotlib ธรรมดา เพื่อให้นักเรียนอธิบายกรรมการได้ทุกบรรทัด
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

try:
    get_ipython  # noqa: F821
except NameError:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.backends.backend_pdf import PdfPages

# ---------------------------------------------------------------- เส้นทางไฟล์
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_zip"
CLEAN = ROOT / "clean_output"
FINAL = ROOT / "final"
EDA = ROOT / "eda_output"
EXPORT = ROOT / "export"
FONTS = ROOT / "fonts"
for _d in (CLEAN, FINAL, EDA, EXPORT):
    _d.mkdir(parents=True, exist_ok=True)

YEARS = [2562, 2563, 2564, 2565, 2566, 2567, 2568]

RAWFILE = {
    2562: "GD027_Flood_Stat2562.xlsx",
    2563: "GD027_Flood_Stat2563.xls",
    2564: "GD027_Flood_Stat2564.xlsx",
    2565: "GD027_Flood_Stat2565.xlsx",
    2566: "GD027_Flood_Stat2566.xlsx",
    2567: "GD027_Flood_Stat2567.xlsx",
    2568: "GD027_Flood_Stat2568.xlsx",
}

# ชีตที่ใช้สร้างตารางมาตรฐาน (ชีตอื่นในไฟล์เป็นรายละเอียดหรือประกาศเขต ไม่ใช้)
SHEET = {
    2562: "flood2562cut",
    2563: "ความเสียหายรวม",
    2564: "ความเสียหายรวม",
    2565: "อำเภอ+ทั้งหมด",
    2566: "พื้นที่เกิดรายจังหวัด",
    2567: "อุทกภัย67-รายการพื้นที่เกิด (2)",
    2568: "อุทกภัย68",
}

# แถวที่เป็นหัวคอลัมน์ (index เริ่มที่ 0) และแถวแรกของข้อมูลจริง
HEADER_ROWS = {2562: [2], 2563: [2], 2564: [2, 3], 2565: [2, 3],
               2566: [2, 3], 2567: [0, 1], 2568: [0, 1]}
DATA_START = {2562: 3, 2563: 3, 2564: 4, 2565: 4, 2566: 4, 2567: 2, 2568: 2}

# ระดับความละเอียดของแต่ละปี (ก่อนยุบเป็นรายจังหวัด)
LEVEL = {2562: "จังหวัด", 2563: "อำเภอ/เหตุการณ์", 2564: "อำเภอ/เหตุการณ์",
         2565: "อำเภอ/เขต", 2566: "จังหวัด", 2567: "หมู่บ้าน/เหตุการณ์", 2568: "จังหวัด"}

# ตำแหน่งคอลัมน์ (index เริ่มที่ 0) ของตัวชี้วัดที่โจทย์ต้องการ
# agri = รายการคอลัมน์ที่ต้องบวกกันให้เป็น "พื้นที่การเกษตรเสียหายรวม (ไร่)"
COLS = {
    2562: {"province": 0, "people": 6, "households": 7, "deaths": 10, "agri": [27, 28, 29], "region": None},
    2563: {"province": 0, "people": 14, "households": 15, "deaths": 18, "agri": [41, 42, 43], "region": None},
    2564: {"province": 0, "people": 14, "households": 15, "deaths": 18, "agri": [37, 38, 39], "region": None},
    2565: {"province": 0, "people": 10, "households": 11, "deaths": 14, "agri": [37, 38, 39], "region": None},
    2566: {"province": 0, "people": 4, "households": 5, "deaths": 8, "agri": [13], "region": None},
    2567: {"province": 5, "people": 24, "households": 25, "deaths": 28, "agri": [33], "region": 3},
    2568: {"province": 2, "people": 7, "households": 8, "deaths": 11, "agri": [16], "region": 1},
}

# คอลัมน์พืชต้นทุนสูง: มีเฉพาะบางปี โจทย์ไม่ให้รวม เก็บไว้รายงานเป็นข้อจำกัด
AGRI_EXTRA = {2563: [44], 2564: [40], 2565: [40, 41]}

STD_COLS = ["year", "province", "people", "households", "deaths", "agri_rai"]
STD_TH = {
    "year": "ปี พ.ศ.",
    "province": "จังหวัด",
    "people": "ผู้ได้รับผลกระทบ (คน)",
    "households": "ผู้ได้รับผลกระทบ (ครัวเรือน)",
    "deaths": "ผู้เสียชีวิต (คน)",
    "agri_rai": "พื้นที่การเกษตรเสียหายรวม (ไร่)",
}
METRICS = ["people", "households", "deaths", "agri_rai"]


# ---------------------------------------------------------------- ฟอนต์ไทย
_THAI_CANDIDATES = ["TH Sarabun New", "Sarabun", "Leelawadee UI", "Tahoma",
                    "Noto Sans Thai", "Noto Sans Thai UI", "Loma", "Garuda", "Norasi", "Waree"]
THAI_FONT_NAME = None


def setup_thai_font(size: float = 11) -> str:
    """เลือกฟอนต์ไทยที่มีในเครื่อง ถ้าไม่มีใช้ Loma ที่แนบมาในโฟลเดอร์ fonts/
    ถ้าไม่ตั้งค่าฟอนต์ matplotlib จะวาดภาษาไทยเป็นกล่องสี่เหลี่ยม"""
    global THAI_FONT_NAME
    for f in sorted(FONTS.glob("*.[ot]tf")):
        try:
            fm.fontManager.addfont(str(f))
        except Exception:
            pass
    installed = {f.name for f in fm.fontManager.ttflist}
    for name in _THAI_CANDIDATES:
        if name in installed:
            THAI_FONT_NAME = name
            break
    if THAI_FONT_NAME is None:
        raise RuntimeError("ไม่พบฟอนต์ไทย: ติดตั้ง TH Sarabun New หรือวางไฟล์ฟอนต์ไว้ในโฟลเดอร์ fonts/")
    plt.rcParams.update({
        "font.family": THAI_FONT_NAME,
        "font.size": size,
        "axes.unicode_minus": False,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 100,
        "savefig.dpi": 150,
        "pdf.fonttype": 3,
    })
    return THAI_FONT_NAME


# ---------------------------------------------------------------- อ่านข้อมูลดิบ
_CACHE: dict = {}


def read_raw(year: int, sheet: str | None = None) -> pd.DataFrame:
    """อ่านชีตดิบทั้งแผ่นโดยไม่ตีความหัวคอลัมน์ (header=None) ไฟล์ดิบไม่ถูกแก้ไข"""
    key = (year, sheet)
    if key not in _CACHE:
        _CACHE[key] = pd.read_excel(RAW / RAWFILE[year], sheet_name=sheet or SHEET[year], header=None)
    return _CACHE[key].copy()


def sheet_names(year: int) -> list:
    return pd.ExcelFile(RAW / RAWFILE[year]).sheet_names


def to_num(s: pd.Series) -> pd.Series:
    """ข้อความ -> ตัวเลข: ตัดจุลภาค ช่องว่าง และช่องว่างแบบตัวอักษร ค่าที่แปลงไม่ได้เป็น NaN"""
    if s.dtype.kind in "if":
        return s
    t = (s.astype(str)
           .str.replace(" ", " ", regex=False)
           .str.replace(",", "", regex=False)
           .str.strip())
    t = t.replace({"": None, "nan": None, "-": None, "None": None})
    return pd.to_numeric(t, errors="coerce")


def clean_name(s: pd.Series) -> pd.Series:
    """ชื่อจังหวัด: ตัดช่องว่างหัวท้าย ยุบช่องว่างซ้ำ แปลงช่องว่างไม่ตัดคำเป็นช่องว่างปกติ"""
    return (s.astype(str)
             .str.replace(" ", " ", regex=False)
             .str.replace(r"\s+", " ", regex=True)
             .str.strip())


def total_row_mask(year: int, df: pd.DataFrame) -> pd.Series:
    """แถวที่เป็นยอดรวมของไฟล์เอง ต้องตัดก่อนรวม ไม่อย่างนั้นนับซ้ำ
    กติกาต่างกันรายปี เพราะแต่ละปีเขียนแถวรวมคนละแบบ (ตรวจจากไฟล์จริงแล้ว)"""
    c0 = df[0].astype(str)
    if year == 2562:
        return c0.str.contains("รวมทั้งหมด", na=False)
    if year in (2563, 2564):
        return c0.str.contains("รวม", na=False)
    if year == 2565:
        def isnum(v):
            return isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v)
        return df.apply(lambda r: isnum(r.iloc[1]) and isnum(r.iloc[4]), axis=1)
    if year == 2566:
        return c0.str.contains("จ. และ กทม.", na=False)
    if year == 2567:
        return pd.Series(False, index=df.index)
    if year == 2568:
        c1 = df[1].astype(str)
        return c0.str.contains("ผลรวม", na=False) | c1.str.contains("ผลรวม", na=False)
    raise ValueError(year)


# ---------------------------------------------------------------- บันทึกและส่งออก
CLEAN_LOG = CLEAN / "cleaning_log.csv"


def log_step(step: str, table: str, rows_before: int, rows_after: int, note: str) -> None:
    """บันทึกประวัติการทำความสะอาด 1 บรรทัด เพื่อตรวจย้อนกลับและกระทบยอดได้"""
    row = pd.DataFrame([{
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "step": step, "table": table,
        "rows_before": int(rows_before), "rows_after": int(rows_after),
        "rows_changed": int(rows_before) - int(rows_after), "note": note,
    }])
    if CLEAN_LOG.exists():
        old = pd.read_csv(CLEAN_LOG)
        old = old[~((old["step"] == step) & (old["table"] == table))]
        row = pd.concat([old, row], ignore_index=True)
    row.to_csv(CLEAN_LOG, index=False, encoding="utf-8-sig")


def save_csv(df: pd.DataFrame, name: str, folder: Path = FINAL) -> Path:
    """CSV แบบ UTF-8 BOM เพื่อให้ Excel เปิดภาษาไทยไม่เพี้ยน"""
    path = folder / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def save_excel(tables: dict, path: Path, thai_headers: dict | None = None) -> Path:
    with pd.ExcelWriter(path, engine="xlsxwriter") as xw:
        for sheet, df in tables.items():
            out = df.rename(columns=thai_headers) if thai_headers else df
            out.to_excel(xw, sheet_name=str(sheet)[:31], index=False)
            ws = xw.sheets[str(sheet)[:31]]
            for i, col in enumerate(out.columns):
                width = min(45, max(10, int(out[col].astype(str).str.len().quantile(0.9)) + 2, len(str(col)) + 2))
                ws.set_column(i, i, width)
            ws.freeze_panes(1, 0)
    return path


def save_pdf_report(path: Path, title: str, tables: dict, figures: list | None = None,
                    note: str = "", rows_per_page: int = 28) -> Path:
    setup_thai_font()
    with PdfPages(path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.5, 0.65, title, ha="center", fontsize=20, fontweight="bold", wrap=True)
        fig.text(0.5, 0.56, f"สร้างเมื่อ {datetime.now():%d/%m/%Y %H:%M}", ha="center", fontsize=12)
        if note:
            fig.text(0.5, 0.48, note, ha="center", va="top", fontsize=11, wrap=True)
        pdf.savefig(fig)
        plt.close(fig)
        for tname, df in tables.items():
            for start in range(0, max(len(df), 1), rows_per_page):
                part = df.iloc[start:start + rows_per_page]
                fig, ax = plt.subplots(figsize=(11.69, 8.27))
                ax.axis("off")
                ax.set_title(f"{tname}  (แถว {start + 1}-{start + len(part)} จาก {len(df)})", fontsize=13, loc="left")
                cells = part.map(lambda v: str(v) if len(str(v)) <= 28 else str(v)[:27] + "…")
                tb = ax.table(cellText=cells.values, colLabels=[str(c) for c in part.columns],
                              loc="upper center", cellLoc="left")
                tb.auto_set_font_size(False)
                tb.set_fontsize(8)
                tb.auto_set_column_width(list(range(len(part.columns))))
                pdf.savefig(fig, bbox_inches="tight")
                plt.close(fig)
        for f in figures or []:
            pdf.savefig(f, bbox_inches="tight")
    return path


def export_all(tables: dict, name: str, title: str, thai_headers: dict | None = None,
               figures: list | None = None, note: str = "") -> dict:
    """ส่งออก 3 รูปแบบตามที่โจทย์ต้องการ: CSV (ไฟล์ละตาราง), Excel (ชีตละตาราง), PDF"""
    EXPORT.mkdir(exist_ok=True)
    csvs = []
    for t, df in tables.items():
        out = df.rename(columns=thai_headers) if thai_headers else df
        csvs.append(save_csv(out, f"{name}_{t}", EXPORT))
    xlsx = save_excel(tables, EXPORT / f"{name}.xlsx", thai_headers)
    pdf = save_pdf_report(EXPORT / f"{name}.pdf", title, tables, figures, note)
    return {"csv": csvs, "xlsx": xlsx, "pdf": pdf}


def savefig(fig, name: str, folder: Path = EDA) -> Path:
    path = folder / f"{name}.png"
    fig.savefig(path, bbox_inches="tight")
    return path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def iqr_bounds(s, k: float = 1.5):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


def explain(question: str, what: str, so_what: str, now_what: str,
            n=None, period: str = "", limit: str = "") -> None:
    """บล็อกคำอธิบายใต้กราฟทุกใบ ตัวเลขส่งมาจากโค้ด ข้อความจึงตรงกับข้อมูลเสมอ"""
    print(f"คำถาม: {question}")
    meta = " | ".join(x for x in [f"n = {n:,}" if isinstance(n, (int, np.integer)) else (f"n = {n}" if n else ""), period] if x)
    if meta:
        print(f"ข้อมูล: {meta}")
    print(f"- พบอะไร: {what}")
    print(f"- แปลว่าอะไร: {so_what}")
    print(f"- ควรทำอะไร: {now_what}")
    if limit:
        print(f"- ข้อจำกัด: {limit}")


def bar_labels(ax, fmt="{:,.0f}", fontsize=9):
    for c in ax.containers:
        ax.bar_label(c, labels=[fmt.format(v) for v in c.datavalues], fontsize=fontsize, padding=2)


def show(df, n: int = 100):
    """แสดงตารางแบบข้อความโดยไม่ตัดคอลัมน์"""
    with pd.option_context("display.max_columns", None, "display.width", 250,
                           "display.max_colwidth", 60):
        print(df.head(n).to_string(index=False))
