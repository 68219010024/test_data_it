import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
path, sheet, hdr = sys.argv[1], sys.argv[2], int(sys.argv[3])
df = pd.read_excel(path, sheet_name=sheet, header=None)
for i in range(hdr, len(df)):
    a = str(df.iat[i,0]); b = str(df.iat[i,1]) if df.shape[1]>1 else ""
    if "รวม" in a or "รวม" in b:
        print(f"[{i}] c0={a!r} c1={b!r} c14={df.iat[i,14] if df.shape[1]>14 else ''}")
