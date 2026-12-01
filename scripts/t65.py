import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
df = pd.read_excel(r'C:/test_data_it/raw_zip/GD027_Flood_Stat2565.xlsx', sheet_name='อำเภอ+ทั้งหมด', header=None)
n=0
for i in range(4, len(df)):
    a=df.iat[i,0]; b=df.iat[i,1]
    isnum = isinstance(b,(int,float)) and not pd.isna(b)
    if isnum or ("รวม" in str(a)) or ("รวม" in str(b)):
        n+=1
        if n<=4 or i>len(df)-4: print(f"[{i}] c0={a!r} c1={b!r} c10={df.iat[i,10]!r}")
print("count marked rows:", n, "total rows:", len(df))
