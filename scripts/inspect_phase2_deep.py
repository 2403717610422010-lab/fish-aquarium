import os
import re
import pandas as pd
import numpy as np

print("=== 1. FRONTIERS TABLES ===")
with open(r"data\raw\dataset4_medaid\frontiers_2021_664701.html", "r", encoding="utf-8", errors="replace") as f:
    html = f.read()
tables = re.findall(r"<table[\s\S]*?</table>", html, re.IGNORECASE)
print(f"Found {len(tables)} HTML tables in Frontiers paper.")
for idx, tbl in enumerate(tables):
    rows = re.findall(r"<tr[\s\S]*?</tr>", tbl, re.IGNORECASE)
    print(f"\n--- Table {idx+1} ({len(rows)} rows) ---")
    for r in rows[:15]:
        cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[hd][\s\S]*?</t[hd]>", r, re.IGNORECASE)]
        print(" | ".join(cells))

print("\n=== 2. DS2: SIMTAP EXACT MERGE CHECK ===")
ds2_dir = os.path.join("data", "raw", "dataset2_gilthead_seabream", "extracted")
df2_ind = pd.read_csv(os.path.join(ds2_dir, "1-2019 SIMTAP data fish individual.tab"), sep="\t")
df2_grp = pd.read_csv(os.path.join(ds2_dir, "2-2019 SIMTAP data fish group.tab"), sep="\t")
df2_feed = pd.read_csv(os.path.join(ds2_dir, "3-2019 SIMTAP quantities of feed delivered.tab"), sep="\t")
print("df2_grp sample (first 12 rows):")
print(df2_grp.head(12).to_string())
print("df2_feed sample (first 12 rows):")
print(df2_feed.head(12).to_string())

print("\n=== 3. DS3: FWI INDIA FEED & WEIGHT JOINABILITY ===")
fwi_data = os.path.join("data", "raw", "dataset3_fwi_india", "fwi-farm-data-india-main", "data")
wq = pd.read_csv(os.path.join(fwi_data, "water_quality.csv"), low_memory=False)
ep = pd.read_csv(os.path.join(fwi_data, "enrolled_ponds.csv"), low_memory=False)
sh = pd.read_csv(os.path.join(fwi_data, "stocking_harvest.csv"), low_memory=False)
wq_ret = pd.read_csv(os.path.join(fwi_data, "water_quality_nellore_retracted.csv"), low_memory=False)
print(f"FWI retracted rows: {len(wq_ret)} (excluded!)")
print(f"FWI valid wq rows: {len(wq)}")
print(f"FWI wq rows with Feed amount (kg) > 0: {(wq['Feed amount (kg)'] > 0).sum()}, == 0: {(wq['Feed amount (kg)'] == 0).sum()}, NaN: {wq['Feed amount (kg)'].isna().sum()}")
print("FWI Feed amount (kg) quantiles:", wq["Feed amount (kg)"].dropna().quantile([0, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1.0]).to_dict())
print("FWI Weight quantiles:", wq["Weight"].dropna().quantile([0, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1.0]).to_dict())
print("FWI Temp quantiles:", wq["Temp (in °C)"].dropna().quantile([0, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]).to_dict())
print("FWI pH quantiles:", wq["pH"].dropna().quantile([0, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]).to_dict())
print("FWI DO quantiles:", wq["DO (mg/L)"].dropna().quantile([0, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]).to_dict())
print("FWI ep duplicate pond_ids:", ep[ep.duplicated("pond_id", keep=False)][["pond_id", "Date of data collection", "Pond area in acres", "Depth in meters", "Feed type"]].to_string())
print("FWI sh future dates (> 2026-08-31):")
sh_dt = pd.to_datetime(sh["Event date"], errors="coerce")
print(sh[sh_dt > "2026-08-31"][["pond_id", "Event date", "Type", "Species"]].to_string())

print("\n=== 4. MEDAID TASK 212/213/223 SUMMARY ===")
med_root = os.path.join("data", "raw", "dataset4_medaid", "extracted", "MedAID_WP2_ImprovingZootechnicalPerformance_RawData")
for folder, fn in [
    ("MedAID_Task212_BreamTemperature_RawData", "RawData_Task212_BreamTemperature_5_Finalsomaticindices.xlsx"),
    ("MedAID_Task213_BreamFrequency_RawData", "RawData_Task213_BreamFrequency_3_Finalsomaticindices.xlsx"),
    ("MedAID_Task223_BreamDensity_RawData", "RawData_Task223_BreamDensity_3_Finalsomaticindices.xlsx"),
]:
    df = pd.read_excel(os.path.join(med_root, folder, fn))
    print(f"{fn}: unique measures = {df['measure'].unique().tolist()}")
    for m in df["measure"].unique():
        sub = df[df["measure"] == m].drop(columns=["measure"]).apply(pd.to_numeric, errors="coerce")
        print(f"  {m}: count={sub.notna().sum().sum()}, mean={sub.stack().mean():.2f}, min={sub.stack().min():.2f}, max={sub.stack().max():.2f}")
