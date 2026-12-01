import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
df = pd.read_excel(r'C:/test_data_it/raw_zip/GD027_Flood_Stat2567.xlsx', sheet_name='อุทกภัย67-รายการพื้นที่เกิด (2)', header=None)
print("shape", df.shape)
hdr = df[df[5].astype(str).str.strip()=='จังหวัด']
print("rows where col5=='จังหวัด' (header rows):", list(hdr.index)[:10], "count", len(hdr))
tot = df[df[0].astype(str).str.contains('รวม', na=False)]
print("rows with 'รวม' in col0:", list(tot.index)[:10], "count", len(tot))
print("region values:", sorted(set(df[3].dropna().astype(str).str.strip()))[:15])
print("province count (excl header rows):", df.loc[2:,5].astype(str).str.strip().replace('จังหวัด',pd.NA).nunique())
