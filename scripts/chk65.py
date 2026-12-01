import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
df = pd.read_excel(r'C:/test_data_it/raw_zip/GD027_Flood_Stat2565.xlsx', sheet_name='อำเภอ+ทั้งหมด', header=None)
def isnum(v):
    return isinstance(v,(int,float)) and not pd.isna(v)
tot=[i for i in range(4,len(df)) if isnum(df.iat[i,1]) and isnum(df.iat[i,4])]
print("rows matching both-numeric rule:", len(tot))
print("last:", df.iat[tot[-1],0])
provs=[df.iat[i,0] for i in tot]
print("first5:",provs[:5]); print("bkk in totals:", [p for p in provs if 'กรุงเทพ' in str(p)])
