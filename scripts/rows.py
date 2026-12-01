import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
path, sheet, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
cols = [int(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
df = pd.read_excel(path, sheet_name=sheet, header=None)
print(f"--- {sheet} | {df.shape}")
for i in range(a, min(b, len(df))):
    row = df.iloc[i]
    idx = cols if cols else range(df.shape[1])
    vals = [(j, row.iloc[j]) for j in idx]
    s = " | ".join(f"{j}:{v}" for j, v in vals if not pd.isna(v))
    print(f"[{i}] {s}")
