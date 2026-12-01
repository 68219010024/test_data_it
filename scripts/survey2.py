import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
path, sheet, nhead = sys.argv[1], sys.argv[2], int(sys.argv[3])
df = pd.read_excel(path, sheet_name=sheet, header=None)
print(f"--- {path.split('/')[-1]} | {sheet} | {df.shape}")
for i in range(min(nhead, len(df))):
    vals = [("" if pd.isna(v) else str(v)) for v in df.iloc[i].tolist()]
    print(f"[row {i}] " + " | ".join(f"{j}:{v}" for j, v in enumerate(vals) if v != ""))
print("... last 3 rows ...")
for i in range(max(0, len(df)-3), len(df)):
    vals = [("" if pd.isna(v) else str(v)) for v in df.iloc[i].tolist()]
    print(f"[row {i}] " + " | ".join(f"{j}:{v}" for j, v in enumerate(vals) if v != ""))
