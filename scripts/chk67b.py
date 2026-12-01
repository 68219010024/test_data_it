import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
df = pd.read_excel(r'C:/test_data_it/raw_zip/GD027_Flood_Stat2567.xlsx', sheet_name='อุทกภัย67-รายการพื้นที่เกิด (2)', header=None)
s = df.loc[2:,5].astype(str).str.strip()
s = s[(s!='') & (s!='nan') & (s!='จังหวัด')]
print("unique provinces 2567:", s.nunique())
print(sorted(s.unique())[:5], "...")
v = pd.to_numeric(df.loc[2:,24], errors='coerce')
print("sum affected people 2567:", v.sum(), "| non-null", v.notna().sum(), "| blank", v.isna().sum())
