import os
import json
import pandas as pd

RAW_DIR = os.path.join("data", "raw")

def list_tree(root):
    for dirpath, _, filenames in os.walk(root):
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            print(f"  {p} ({os.path.getsize(p)} bytes)")

print("=== ALL RAW FILES ===")
list_tree(RAW_DIR)

print("\n=== DS2: Gilthead Seabream ===")
ds2_dir = os.path.join(RAW_DIR, "dataset2_gilthead_seabream", "extracted")
for fn in sorted(os.listdir(ds2_dir)):
    p = os.path.join(ds2_dir, fn)
    if fn.endswith(".tab"):
        df = pd.read_csv(p, sep="\t")
        print(f"\nFile: {fn} | shape={df.shape}")
        print("Columns:", list(df.columns))
        print(df.head(3).to_string())
    else:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            print(f"\nFile: {fn}\n" + f.read()[:1000])

print("\n=== DS3: FWI India README & docs ===")
fwi_root = os.path.join(RAW_DIR, "dataset3_fwi_india", "fwi-farm-data-india-main")
for doc in ["README.md", "CHANGELOG.md"]:
    p = os.path.join(fwi_root, doc)
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            print(f"\n--- {doc} ---\n" + f.read()[:3000])

data_dir = os.path.join(fwi_root, "data")
for dirpath, _, filenames in os.walk(data_dir):
    for fn in sorted(filenames):
        if fn.endswith(".csv"):
            p = os.path.join(dirpath, fn)
            try:
                df = pd.read_csv(p, low_memory=False)
                print(f"\nFWI CSV: {os.path.relpath(p, fwi_root)} | shape={df.shape}")
                print("Columns:", list(df.columns))
                print(df.head(2).to_string())
            except Exception as e:
                print(f"Error reading {p}: {e}")

print("\n=== DS5: Synthetic Databasesample ===")
ds5_dir = os.path.join(RAW_DIR, "dataset5_synthetic_databasesample")
for fn in sorted(os.listdir(ds5_dir)):
    if fn.endswith(".csv"):
        df = pd.read_csv(os.path.join(ds5_dir, fn))
        print(f"\nDS5 CSV: {fn} | shape={df.shape}")
        print("Columns:", list(df.columns))
        print(df.head(3).to_string())
