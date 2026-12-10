import os
import re
import openpyxl
import pandas as pd

med_root = os.path.join("data", "raw", "dataset4_medaid", "extracted", "MedAID_WP2_ImprovingZootechnicalPerformance_RawData")

# Read RTF text roughly by stripping RTF control words
rtf_path = os.path.join(med_root, "MedAID_WP2_ImprovingZootechnicalPerformance_RawData_README.rtf")
with open(rtf_path, "r", encoding="latin-1", errors="replace") as f:
    rtf = f.read()

# Remove embedded binary/pict blocks if any, then strip RTF tags
rtf_clean = re.sub(r"\{\\pict[\s\S]*?\}", "", rtf)
rtf_clean = re.sub(r"\{\\object[\s\S]*?\}", "", rtf_clean)
rtf_clean = re.sub(r"\\[a-zA-Z]+-?\d* ?", " ", rtf_clean)
rtf_clean = re.sub(r"[{}]", "", rtf_clean)
rtf_clean = re.sub(r"\s+", " ", rtf_clean)
print("=== MEDAID README EXCERPT ===")
print(rtf_clean[:5000])

print("\n=== MEDAID EXCEL FILES ===")
for dirpath, _, filenames in os.walk(med_root):
    for fn in sorted(filenames):
        if fn.endswith(".xlsx"):
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, med_root)
            xl = pd.ExcelFile(p)
            print(f"\nFile: {rel} | sheets={xl.sheet_names}")
            for sh in xl.sheet_names:
                df = pd.read_excel(p, sheet_name=sh)
                print(f"  Sheet '{sh}': shape={df.shape} cols={list(df.columns)[:15]}")
                print(df.head(3).to_string())
