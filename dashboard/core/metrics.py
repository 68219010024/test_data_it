"""ตัวชี้วัดที่คำนวณจากตารางมาตรฐาน ใช้ร่วมกันทุกหน้า เพื่อให้ตัวเลขชุดเดียวกันตรงกันทุกที่

ทุกฟังก์ชันรับตาราง master (คู่จังหวัด-ปี) ที่กรองแล้วหรือทั้งชุด แล้วคืนตารางสรุป
ไม่มีตัวเลขพิมพ์ค้างในไฟล์นี้ ยกเว้นเกณฑ์ที่ทีมตั้งเอง (ติดป้ายไว้ที่ค่าคงที่)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- เกณฑ์ที่ทีมตั้งเอง (ติดป้ายในหน้าเว็บทุกครั้งที่ใช้)
BIG_PEOPLE = 100_000            # "ท่วมหนัก" = ผู้ได้รับผลกระทบเกินค่านี้ต่อจังหวัดต่อปี
FREQ_CUT = 6                    # "เกิดบ่อย" = มีบันทึกตั้งแต่กี่ปีจาก 7 ปี
SEV_Q = 0.75                    # "รุนแรง" = ค่ากลางผู้ได้รับผลกระทบอยู่ในกี่เปอร์เซ็นไทล์บนของประเทศ
COMPARABLE_AGRI = [2562, 2563, 2564, 2565, 2566]   # ปีที่คิดเงินแยกประเภทพืชได้และเทียบกันได้
RATE_OLD = (1340, 1980, 4048)   # บาท/ไร่: นาข้าว, พืชไร่และพืชผัก, ไม้ผลและไม้ยืนต้น (อ้างตามข่าว)
RATE_NEW = (2340, 3480, 6800)   # อัตราที่มีผลกับภัยตั้งแต่ 21 ส.ค. 2569 (ไม่ครอบคลุมปีในข้อมูล)

BAND_SPEC = {   # ตัวชี้วัด -> [(ป้าย, ขอบบน)] เส้นแบ่งเป็นเกณฑ์ที่ทีมตั้งเอง
    "people": [("น้อยกว่า 10,000 คน", 10_000), ("10,000 - 100,000 คน", 100_000), ("มากกว่า 100,000 คน", np.inf)],
    "households": [("น้อยกว่า 3,000 ครัวเรือน", 3_000), ("3,000 - 30,000 ครัวเรือน", 30_000), ("มากกว่า 30,000 ครัวเรือน", np.inf)],
    "deaths": [("ไม่มีผู้เสียชีวิต", 0), ("1 - 5 คน", 5), ("มากกว่า 5 คน", np.inf)],
    "agri_rai": [("น้อยกว่า 1,000 ไร่", 1_000), ("1,000 - 10,000 ไร่", 10_000), ("มากกว่า 10,000 ไร่", np.inf)],
}


# ---------------------------------------------------------------- รายปี
def yearly(df: pd.DataFrame) -> pd.DataFrame:
    """ยอดรวมรายปี + ตัวชี้วัดต่อยอด (เฉลี่ยต่อจังหวัด, % เปลี่ยน, อัตราเสียชีวิต, คนต่อครัวเรือน, สัดส่วน Top 5)"""
    g = df.groupby("year")
    out = pd.DataFrame({
        "n_rec": g["province"].nunique(),
        "people": g["people"].sum(min_count=1),
        "households": g["households"].sum(min_count=1),
        "deaths": g["deaths"].sum(min_count=1),
        "agri_rai": g["agri_rai"].sum(min_count=1),
    })
    for m in ["people", "households", "deaths", "agri_rai"]:
        out[f"n_{m}"] = df[df[m].notna()].groupby("year")["province"].nunique().reindex(out.index).fillna(0)
        out[f"per_prov_{m}"] = out[m] / out[f"n_{m}"].replace(0, np.nan)
    out["yoy_people"] = out["people"].pct_change() * 100
    both = df.dropna(subset=["people", "households"]).groupby("year")[["people", "households"]].sum()
    out["ppl_per_hh"] = (both["people"] / both["households"]).reindex(out.index)
    both_d = df.dropna(subset=["people", "deaths"]).groupby("year")[["people", "deaths"]].sum()
    out["death_per_100k"] = (both_d["deaths"] / both_d["people"] * 100_000).reindex(out.index)
    top5 = df.groupby("year").apply(lambda x: x.nlargest(5, "people")["people"].sum(), include_groups=False)
    out["top5_share"] = (top5 / out["people"] * 100).reindex(out.index)
    out["n_over_big"] = (df[df["people"] > BIG_PEOPLE].groupby("year").size()
                         .reindex(out.index).fillna(0).astype(int))
    return out


def ref_complete_year(y: pd.DataFrame, last: int) -> int:
    """ปีล่าสุดก่อน last ที่ทุกจังหวัดที่มีบันทึกมีตัวเลขผู้ได้รับผลกระทบ (ใช้เป็นฐานเทียบที่ยุติธรรม)
    ปีที่มีจังหวัดไม่มีตัวเลข จำนวนจังหวัดต่ำกว่าความจริง จึงใช้เทียบ 'ท่วมกว้างขึ้นไหม' ตรง ๆ ไม่ได้"""
    prior = [k for k in sorted(y.index) if k < last and int(y.loc[k, "n_people"]) == int(y.loc[k, "n_rec"])]
    return prior[-1] if prior else last - 1


# ---------------------------------------------------------------- รายจังหวัด
def provinces(df: pd.DataFrame) -> pd.DataFrame:
    """ตารางรายจังหวัด: ยอดสะสม อันดับ สัดส่วน จำนวนปี ปีที่ท่วมหนัก ปีที่ติด Top 10 ของปีนั้น อัตราเสียชีวิต"""
    out = df.groupby("province").agg(
        people=("people", "sum"), households=("households", "sum"),
        deaths=("deaths", "sum"), agri_rai=("agri_rai", "sum"),
        years=("year", "nunique"))
    out["years_over_big"] = (df[df["people"] > BIG_PEOPLE].groupby("province").size()
                             .reindex(out.index).fillna(0).astype(int))
    r = df.copy()
    r["rk"] = r.groupby("year")["people"].rank(ascending=False, method="min")
    out["years_top10"] = (r[r["rk"] <= 10].groupby("province").size()
                          .reindex(out.index).fillna(0).astype(int))
    tot = out["people"].sum()
    out["share"] = out["people"] / tot * 100 if tot else 0.0
    out = out.sort_values("people", ascending=False)
    out["rank"] = np.arange(1, len(out) + 1)
    out["cum_share"] = out["share"].cumsum()
    out["death_per_100k"] = np.where(out["people"] > 0, out["deaths"] / out["people"] * 100_000, np.nan)
    return out


def rank_by(df: pd.DataFrame, metric: str) -> pd.Series:
    return df.groupby("province")[metric].sum(min_count=1).sort_values(ascending=False).dropna()


def n_for_share(cum_share: pd.Series, target: float = 80.0) -> int:
    """กี่จังหวัดแรกที่รวมกันได้ถึง target%"""
    return int((cum_share < target).sum() + 1)


def per_year_leaders(df: pd.DataFrame, metric: str = "people", n: int = 3) -> pd.DataFrame:
    rows = []
    for y, g in df.groupby("year"):
        top = g.nlargest(n, metric)
        tot = g[metric].sum()
        for i, (_, r) in enumerate(top.iterrows(), 1):
            rows.append({"year": y, "rank": i, "province": r["province"], "value": r[metric],
                         "share": (r[metric] / tot * 100) if tot else np.nan})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- กลุ่มจังหวัด (ความถี่ x ความรุนแรง)
def groups(df_full: pd.DataFrame, freq_cut: int = FREQ_CUT, sev_q: float = SEV_Q) -> tuple[pd.DataFrame, float]:
    s = df_full.groupby("province").agg(
        years=("year", "nunique"), median_people=("people", "median"),
        total_people=("people", "sum"), total_deaths=("deaths", "sum"),
        total_agri=("agri_rai", "sum")).reset_index()
    cut = float(s["median_people"].quantile(sev_q))

    def g(r):
        often, bad = r["years"] >= freq_cut, r["median_people"] >= cut
        if often and bad:
            return "ซ้ำซากและรุนแรง"
        if often:
            return "ซ้ำซากแต่ความรุนแรงต่ำ"
        if bad:
            return "นาน ๆ ครั้งแต่รุนแรง"
        return "ความเสี่ยงต่ำ"

    s["group"] = s.apply(g, axis=1)
    return s, cut


def group_summary(s: pd.DataFrame) -> pd.DataFrame:
    out = s.groupby("group").agg(n_prov=("province", "size"), people=("total_people", "sum"),
                                 deaths=("total_deaths", "sum"), agri=("total_agri", "sum")).reset_index()
    out["share_people"] = out["people"] / out["people"].sum() * 100
    out["share_agri"] = out["agri"] / out["agri"].sum() * 100
    return out


def definitions_ab(df: pd.DataFrame) -> tuple[set, set]:
    n_years = df["year"].nunique()
    a = df.groupby("province")["year"].nunique()
    pos = df[df["people"].fillna(0) > 0].groupby("province")["year"].nunique()
    return set(a[a == n_years].index), set(pos[pos == n_years].index)


# ---------------------------------------------------------------- ระดับความเสียหาย
def bands(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    spec = BAND_SPEC[metric]
    s = df[metric]
    rows, lo = [], None
    for label, hi in spec:
        # ช่องแรก = ค่าไม่เกิน hi  ช่องถัดไป = มากกว่า lo และไม่เกิน hi (ค่าทุกตัวไม่ติดลบ)
        n = int((s <= hi).sum()) if lo is None else int(((s > lo) & (s <= hi)).sum())
        rows.append({"band": label, "n": n})
        lo = hi
    rows.append({"band": "ไม่มีตัวเลข", "n": int(s.isna().sum())})
    out = pd.DataFrame(rows)
    out["pct"] = out["n"] / out["n"].sum() * 100
    return out


def bands_by_year(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    parts = []
    for y, g in df.groupby("year"):
        b = bands(g, metric)
        b["year"] = y
        parts.append(b)
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------- ความสัมพันธ์
def corr_table(df: pd.DataFrame) -> pd.DataFrame:
    pairs = [("people", "households", "ผู้ได้รับผลกระทบ - ครัวเรือน"),
             ("people", "deaths", "ผู้ได้รับผลกระทบ - ผู้เสียชีวิต"),
             ("people", "agri_rai", "ผู้ได้รับผลกระทบ - พื้นที่เกษตร"),
             ("households", "deaths", "ครัวเรือน - ผู้เสียชีวิต")]
    rows = []
    for a, b, label in pairs:
        row = {"คู่ตัวชี้วัด": label}
        d = df.dropna(subset=[a, b])
        row["รวมทุกปี"] = d[a].corr(d[b]) if len(d) > 2 else np.nan
        row["n (จังหวัด-ปี)"] = len(d)
        for y in sorted(df["year"].unique()):
            dy = df[df["year"] == y].dropna(subset=[a, b])
            row[str(y)] = dy[a].corr(dy[b]) if len(dy) > 2 else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- เงิน
def crop_year(crop: pd.DataFrame) -> pd.DataFrame:
    return crop.groupby("year")[["rice_rai", "field_rai", "orchard_rai"]].sum()


def money_by_year(rates: tuple, crop_y: pd.DataFrame, agri_by_year: pd.Series, mix: pd.Series,
                  years: list) -> dict:
    """มูลค่าโดยประมาณ (บาท) รายปี: ปีที่แยกประเภทพืชได้คูณอัตราแยกประเภท ปีอื่นใช้อัตราถ่วงน้ำหนักจากสัดส่วนเฉลี่ย"""
    blend = mix["rice_rai"] * rates[0] + mix["field_rai"] * rates[1] + mix["orchard_rai"] * rates[2]
    out = {}
    for y in years:
        if y in COMPARABLE_AGRI and y in crop_y.index:
            c = crop_y.loc[y]
            out[y] = float(c["rice_rai"] * rates[0] + c["field_rai"] * rates[1] + c["orchard_rai"] * rates[2])
        else:
            out[y] = float(agri_by_year.get(y, 0) or 0) * blend
    return out


def money_by_province(rates: tuple, crop: pd.DataFrame) -> pd.Series:
    """มูลค่าโดยประมาณรวมของแต่ละจังหวัด เฉพาะปีที่เทียบกันได้ (2562-2566)"""
    c = crop[crop["year"].isin(COMPARABLE_AGRI)].copy()
    c["baht"] = (c["rice_rai"].fillna(0) * rates[0] + c["field_rai"].fillna(0) * rates[1]
                 + c["orchard_rai"].fillna(0) * rates[2])
    return c.groupby("province")["baht"].sum()


# ---------------------------------------------------------------- ภาค และรายเดือน
def with_region(df: pd.DataFrame, region: pd.DataFrame) -> pd.DataFrame:
    return df.merge(region[["province", "region"]], on="province", how="left")


def region_summary(df: pd.DataFrame, region: pd.DataFrame) -> pd.DataFrame:
    m = with_region(df, region)
    g = m.groupby("region").agg(
        n_prov=("province", "nunique"), people=("people", "sum"), households=("households", "sum"),
        deaths=("deaths", "sum"), agri_rai=("agri_rai", "sum")).reset_index()
    g["share_people"] = g["people"] / g["people"].sum() * 100
    g["share_prov"] = g["n_prov"] / g["n_prov"].sum() * 100
    g["people_per_prov"] = g["people"] / g["n_prov"]
    return g.sort_values("people", ascending=False).reset_index(drop=True)


MONTHS_TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def season_share(season: pd.DataFrame) -> pd.DataFrame:
    """สัดส่วนเหตุการณ์รายเดือนภายในแต่ละปี (เทียบข้ามปีโดยตรงไม่ได้ เพราะระดับของแถวต่างกัน)"""
    s = season.copy()
    s["share"] = s["events"] / s.groupby("year")["events"].transform("sum") * 100
    return s


def presence_matrix(df: pd.DataFrame, years: list, metric: str = "people") -> tuple[pd.DataFrame, np.ndarray]:
    """(ใช้ pivot ไม่ใช่ pivot_table เพราะ pivot_table(sum) แปลงค่าว่างทั้งกลุ่มเป็น 0 แบบเงียบ ๆ)
    สถานะของแต่ละจังหวัด x ปี: 2 = มีตัวเลข, 1 = มีแถวบันทึกแต่ไม่มีตัวเลข (ว่าง), 0 = ไม่มีแถวบันทึกเลย
    คืน (ตารางสถานะ, ข้อความกำกับช่อง)"""
    has_rec = df.pivot(index="province", columns="year", values="rows_src").reindex(columns=years).notna()
    has_num = df.pivot(index="province", columns="year", values=metric).reindex(columns=years).notna()
    z = has_num.astype(int) * 2 + (has_rec & ~has_num).astype(int)
    txt = np.where(z.values == 1, "ว่าง", np.where(z.values == 0, "ไม่มีบันทึก", ""))
    return z, txt
