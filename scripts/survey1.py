import sys, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
for p in sys.argv[1:]:
    print("="*70); print(p.split("/")[-1])
    xl = pd.ExcelFile(p)
    for s in xl.sheet_names:
        df = xl.parse(s, header=None)
        print(f"  sheet={s!r} rows={df.shape[0]} cols={df.shape[1]}")
