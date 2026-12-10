"""
Data Preprocessing, Standardization, Reconciliation, and Quality Reporting Pipeline
Intelligent Aquarium Fish Feeding Management System

Reads genuine raw public datasets from data/raw/ and produces:
1. data/processed/raw_combined_dataset.csv
2. data/processed/cleaned_integrated_dataset.csv
3. data/processed/ornamental_fish_dataset.csv
4. data/processed/ornamental_data_collection_template.csv
5. data/processed/experimental_feeding_dataset.csv
6. data/processed/synthetic_testing_dataset.csv
7. data/processed/data_dictionary.xlsx
8. data/processed/source_mapping_report.xlsx
9. data/processed/data_quality_report.pdf
10. data/processed/pipeline_summary.json
"""

import json
import os
import re
from datetime import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")
CHART_DIR = os.path.join(PROC_DIR, "qc_charts")
os.makedirs(PROC_DIR, exist_ok=True)
os.makedirs(CHART_DIR, exist_ok=True)

STANDARD_17_COLS = [
    "Fish Species",
    "Fish Count",
    "Average Body Weight (g)",
    "Average Fish Length (cm)",
    "Age (months)",
    "Growth Stage",
    "Water Temperature (°C)",
    "pH Level",
    "Dissolved Oxygen (mg/L)",
    "Ammonia Level (mg/L)",
    "Tank Volume (L)",
    "Feed Type",
    "Feed Size (mm)",
    "Protein Percentage",
    "Uneaten Food Quantity (g)",
    "Recommended Feed Quantity (g/day)",
    "Recommended Feeding Frequency (times/day)",
]

METADATA_COLS = [
    "Record ID",
    "Aquarium ID or Tank ID",
    "Original Dataset Name",
    "Original Source URL",
    "Original Species",
    "Data Collection Date",
    "Measurement Unit",
    "Data Type",
    "Data Quality Status",
    "Environment Type",
    "Species Category",
    "Outlier Flag",
    "Quality Notes",
]

ALL_COLS = METADATA_COLS[:1] + STANDARD_17_COLS + METADATA_COLS[1:]

SPECIES_STANDARDIZATION = [
    ("Carassius auratus", "Goldfish", "Carassius auratus", "Ornamental", "FishBase v25.04"),
    ("Poecilia reticulata", "Guppy", "Poecilia reticulata", "Ornamental", "FishBase v25.04"),
    ("Betta splendens", "Betta", "Betta splendens", "Ornamental", "FishBase v25.04"),
    ("Poecilia sphenops", "Molly", "Poecilia sphenops", "Ornamental", "FishBase v25.04"),
    ("Cyprinus carpio", "Koi", "Cyprinus carpio", "Ornamental", "FishBase v25.04"),
    ("Pterophyllum scalare", "Angelfish", "Pterophyllum scalare", "Ornamental", "FishBase v25.04"),
    ("Paracheirodon innesi", "Neon Tetra", "Paracheirodon innesi", "Ornamental", "FishBase v25.04"),
    ("Paracheirodon axelrodi", "Cardinal Tetra", "Paracheirodon axelrodi", "Ornamental", "FishBase v25.04"),
    ("Danio rerio", "Zebra Danio", "Danio rerio", "Ornamental", "FishBase v25.04"),
    ("Xiphophorus maculatus", "Platy", "Xiphophorus maculatus", "Ornamental", "FishBase v25.04"),
    ("Xiphophorus hellerii", "Swordtail", "Xiphophorus hellerii", "Ornamental", "FishBase v25.04"),
    ("Symphysodon aequifasciatus", "Discus", "Symphysodon aequifasciatus", "Ornamental", "FishBase v25.04"),
    ("Astronotus ocellatus", "Oscar", "Astronotus ocellatus", "Ornamental", "FishBase v25.04"),
    ("Trigonostigma heteromorpha", "Harlequin Rasbora", "Trigonostigma heteromorpha", "Ornamental", "FishBase v25.04"),
    ("Corydoras aeneus", "Bronze Corydoras", "Corydoras aeneus", "Ornamental", "FishBase v25.04"),
    ("Trichogaster lalius", "Dwarf Gourami", "Trichogaster lalius", "Ornamental", "FishBase v25.04"),
    ("Puntigrus tetrazona", "Tiger Barb", "Puntigrus tetrazona", "Ornamental", "FishBase v25.04"),
    ("Puntius titteya", "Cherry Barb", "Puntius titteya", "Ornamental", "FishBase v25.04"),
    ("Ancistrus cirrhosus", "Bristlenose Pleco", "Ancistrus cirrhosus", "Ornamental", "FishBase v25.04"),
    ("Trichopodus leerii", "Pearl Gourami", "Trichopodus leerii", "Ornamental", "FishBase v25.04"),
    ("Sparus aurata", "Gilthead Seabream", "Sparus aurata", "Food-Fish", "SIMTAP / MedAID"),
    ("Rohu (Labeo rohita)", "Rohu", "Labeo rohita", "Food-Fish", "FWI Farm Data India"),
    ("Catla (Catla catla)", "Catla", "Catla catla", "Food-Fish", "FWI Farm Data India"),
    ("Rohu (Labeo rohita), Catla (Catla catla)", "Catla-Rohu Polyculture", "Labeo rohita + Catla catla", "Food-Fish", "FWI Farm Data India"),
    ("Catla (Catla catla), Rohu (Labeo rohita)", "Catla-Rohu Polyculture", "Catla catla + Labeo rohita", "Food-Fish", "FWI Farm Data India"),
    ("Roopchand", "Roopchand (Pacu)", "Piaractus brachypomus", "Food-Fish", "FWI Farm Data India"),
    ("Grass Carp (Ctenopharyngodon idella)", "Grass Carp", "Ctenopharyngodon idella", "Food-Fish", "FWI Farm Data India"),
    ("Common Carp (Cyprinus carpio)", "Common Carp", "Cyprinus carpio", "Food-Fish", "FWI Farm Data India"),
    ("Rainbow trout", "Rainbow Trout", "Oncorhynchus mykiss", "Food-Fish (Synthetic)", "databasesample.com"),
    ("Nile tilapia", "Nile Tilapia", "Oreochromis niloticus", "Food-Fish (Synthetic)", "databasesample.com"),
    ("Barramundi", "Barramundi", "Lates calcarifer", "Food-Fish (Synthetic)", "databasesample.com"),
    ("Arctic char", "Arctic Char", "Salvelinus alpinus", "Food-Fish (Synthetic)", "databasesample.com"),
]

CORE_ORNAMENTAL_MAP = {
    "Carassius auratus": ("Goldfish", 75.0),
    "Poecilia reticulata": ("Guppy", 20.0),
    "Betta splendens": ("Betta", 19.0),
    "Poecilia sphenops": ("Molly", 40.0),
    "Cyprinus carpio": ("Koi", 1000.0),
    "Pterophyllum scalare": ("Angelfish", 110.0),
    "Paracheirodon innesi": ("Neon Tetra", 40.0),
    "Paracheirodon axelrodi": ("Cardinal Tetra", 40.0),
    "Danio rerio": ("Zebra Danio", 40.0),
    "Xiphophorus maculatus": ("Platy", 40.0),
    "Xiphophorus hellerii": ("Swordtail", 75.0),
    "Symphysodon aequifasciatus": ("Discus", 200.0),
    "Astronotus ocellatus": ("Oscar", 280.0),
    "Trigonostigma heteromorpha": ("Harlequin Rasbora", 40.0),
    "Corydoras aeneus": ("Bronze Corydoras", 75.0),
    "Trichogaster lalius": ("Dwarf Gourami", 40.0),
    "Puntigrus tetrazona": ("Tiger Barb", 75.0),
    "Puntius titteya": ("Cherry Barb", 75.0),
    "Ancistrus cirrhosus": ("Bristlenose Pleco", 75.0),
    "Trichopodus leerii": ("Pearl Gourami", 110.0),
}


def empty_row():
    return {c: np.nan for c in ALL_COLS}


def map_fishbase_feed_type(ft):
    if not isinstance(ft, str) or not ft.strip():
        return "Omnivorous / Mixed"
    fl = ft.lower()
    if "predator" in fl or "carniv" in fl:
        return "Carnivorous / High-Protein Flakes or Pellets"
    if "grazing" in fl or "herbiv" in fl or "plant" in fl:
        return "Herbivorous / Spirulina Flakes & Pellets"
    return "Omnivorous / Balanced Flakes or Micro-Pellets"


def build_ds1_ornamental_fishbase():
    """Load genuine FishBase v25.04 freshwater aquarium species-care reference records."""
    fb_dir = os.path.join(RAW_DIR, "dataset1_fishbase_ornamental")
    sp = pd.read_parquet(os.path.join(fb_dir, "species.parquet"))
    st = pd.read_parquet(os.path.join(fb_dir, "stocks.parquet"))
    ec = pd.read_parquet(os.path.join(fb_dir, "ecology.parquet"))

    sp["SciName"] = sp["Genus"].astype(str).str.strip() + " " + sp["Species"].astype(str).str.strip()
    st_agg = st.groupby("SpecCode", as_index=False).agg({
        "TempMin": "min",
        "TempMax": "max",
        "TempPreferred": "mean",
        "pHMin": "min",
        "pHMax": "max",
    })
    ec_agg = ec.groupby("SpecCode", as_index=False).agg({
        "FeedingType": "first",
        "Schooling": "max",
        "DietTroph": "mean",
    })

    merged = sp.merge(st_agg, on="SpecCode", how="left").merge(ec_agg, on="SpecCode", how="left")

    # Select core 20 ornamental species + freshwater aquarium species with valid Temp and pH
    is_core = merged["SciName"].isin(CORE_ORNAMENTAL_MAP.keys())
    is_fw_aq = (
        (merged["Fresh"] != 0)
        & (merged["Aquarium"].isin(["highly commercial", "commercial", "show aquarium", "public aquariums"]))
        & merged["TempMin"].notna()
        & merged["TempMax"].notna()
        & merged["pHMin"].notna()
        & merged["pHMax"].notna()
    )
    sub = merged[is_core | is_fw_aq].copy()
    # Keep core species first, then up to 230 other freshwater aquarium species sorted by SpecCode
    core_df = sub[sub["SciName"].isin(CORE_ORNAMENTAL_MAP.keys())].drop_duplicates("SciName")
    other_df = sub[~sub["SciName"].isin(CORE_ORNAMENTAL_MAP.keys())].drop_duplicates("SciName").head(230)
    selected = pd.concat([core_df, other_df], ignore_index=True)

    rows = []
    for idx, r in selected.iterrows():
        sci = r["SciName"]
        if sci in CORE_ORNAMENTAL_MAP:
            cname, min_vol = CORE_ORNAMENTAL_MAP[sci]
        else:
            fbname = str(r["FBname"]).strip() if pd.notna(r["FBname"]) and str(r["FBname"]).strip() else sci
            cname = fbname
            min_vol = np.nan  # Do not fabricate tank volume if not verified from source

        tmin = r["TempMin"] if pd.notna(r["TempMin"]) else np.nan
        tmax = r["TempMax"] if pd.notna(r["TempMax"]) else np.nan
        t_mid = r["TempPreferred"] if pd.notna(r["TempPreferred"]) else (
            round((tmin + tmax) / 2.0, 2) if pd.notna(tmin) and pd.notna(tmax) else np.nan
        )
        pmin = r["pHMin"] if pd.notna(r["pHMin"]) else np.nan
        pmax = r["pHMax"] if pd.notna(r["pHMax"]) else np.nan
        ph_mid = round((pmin + pmax) / 2.0, 2) if pd.notna(pmin) and pd.notna(pmax) else np.nan

        length_cm = float(r["Length"]) if pd.notna(r["Length"]) else (
            float(r["CommonLength"]) if pd.notna(r["CommonLength"]) else np.nan
        )

        row = empty_row()
        row["Record ID"] = f"FB_ORN_{int(r['SpecCode'])}"
        row["Fish Species"] = cname
        row["Average Fish Length (cm)"] = round(length_cm, 2) if pd.notna(length_cm) else np.nan
        row["Growth Stage"] = "Adult (Reference)"
        row["Water Temperature (°C)"] = round(float(t_mid), 2) if pd.notna(t_mid) else np.nan
        row["pH Level"] = ph_mid
        row["Tank Volume (L)"] = min_vol
        row["Feed Type"] = map_fishbase_feed_type(r.get("FeedingType"))
        row["Aquarium ID or Tank ID"] = f"SPECIES_REF_{int(r['SpecCode'])}"
        row["Original Dataset Name"] = "FishBase v25.04 (Verified Fallback for Aquarium Compass DNS Failure)"
        row["Original Source URL"] = "https://huggingface.co/datasets/cboettig/fishbase"
        row["Original Species"] = sci
        row["Data Collection Date"] = "2025-04-01"
        row["Measurement Unit"] = f"Temp range: {tmin}-{tmax} C; pH range: {pmin}-{pmax}; Max length cm"
        row["Data Type"] = "real_reference"
        row["Data Quality Status"] = "Verified Species Reference (No Feed Quantity/Frequency Labels)"
        row["Environment Type"] = "Aquarium (Reference)"
        row["Species Category"] = "Ornamental"
        row["Outlier Flag"] = "None"
        row["Quality Notes"] = (
            f"Aquarium trade={r.get('Aquarium')}; FeedingType={r.get('FeedingType')}; "
            f"Schooling={r.get('Schooling')}; Target labels intentionally NaN (not fabricated)."
        )
        rows.append(row)

    df_out = pd.DataFrame(rows, columns=ALL_COLS)
    # Also save rich species care reference lookup JSON for the web app
    ref_records = []
    for idx, r in selected.iterrows():
        sci = r["SciName"]
        cname = CORE_ORNAMENTAL_MAP[sci][0] if sci in CORE_ORNAMENTAL_MAP else (
            str(r["FBname"]).strip() if pd.notna(r["FBname"]) and str(r["FBname"]).strip() else sci
        )
        min_vol = CORE_ORNAMENTAL_MAP[sci][1] if sci in CORE_ORNAMENTAL_MAP else None
        ref_records.append({
            "common_name": cname,
            "scientific_name": sci,
            "spec_code": int(r["SpecCode"]),
            "temp_min_c": float(r["TempMin"]) if pd.notna(r["TempMin"]) else None,
            "temp_max_c": float(r["TempMax"]) if pd.notna(r["TempMax"]) else None,
            "ph_min": float(r["pHMin"]) if pd.notna(r["pHMin"]) else None,
            "ph_max": float(r["pHMax"]) if pd.notna(r["pHMax"]) else None,
            "max_length_cm": float(r["Length"]) if pd.notna(r["Length"]) else None,
            "common_length_cm": float(r["CommonLength"]) if pd.notna(r["CommonLength"]) else None,
            "min_tank_volume_l": min_vol,
            "aquarium_trade": str(r["Aquarium"]) if pd.notna(r["Aquarium"]) else None,
            "feeding_type": str(r["FeedingType"]) if pd.notna(r["FeedingType"]) else None,
            "trophic_level": round(float(r["DietTroph"]), 2) if pd.notna(r["DietTroph"]) else None,
            "schooling": int(r["Schooling"]) if pd.notna(r["Schooling"]) else None,
            "is_core_ornamental": sci in CORE_ORNAMENTAL_MAP,
            "source": "FishBase v25.04 (cboettig/fishbase)",
        })
    with open(os.path.join(PROC_DIR, "ornamental_species_reference.json"), "w", encoding="utf-8") as f:
        json.dump(ref_records, f, indent=2)
    return df_out


def build_ds2_simtap():
    """Process DS2: Gilthead Seabream Feeding & Growth Dataset (doi:10.57745/FPSH2T)."""
    ds2_dir = os.path.join(RAW_DIR, "dataset2_gilthead_seabream", "extracted")
    ind = pd.read_csv(os.path.join(ds2_dir, "1-2019 SIMTAP data fish individual.tab"), sep="\t")
    grp = pd.read_csv(os.path.join(ds2_dir, "2-2019 SIMTAP data fish group.tab"), sep="\t")
    feed = pd.read_csv(os.path.join(ds2_dir, "3-2019 SIMTAP quantities of feed delivered.tab"), sep="\t")

    diet_names = {
        "C": "Commercial Fishmeal/Fish-Oil Diet (Control)",
        "P": "Plant-Based Diet",
        "M": "Plant-Based Diet + Fresh Mussel Flesh",
        "S": "Initial Stocking Baseline",
    }

    # Raw individual rows (for raw_combined_dataset)
    raw_rows = []
    for i, r in ind.iterrows():
        dt = pd.to_datetime(r["date"], unit="D", origin="1899-12-30").strftime("%Y-%m-%d")
        row = empty_row()
        row["Record ID"] = f"SIMTAP_IND_{i+1}"
        row["Fish Species"] = "Gilthead Seabream"
        row["Fish Count"] = 1
        row["Average Body Weight (g)"] = round(float(r["liveweight(g)"]), 3) if pd.notna(r["liveweight(g)"]) else np.nan
        row["Average Fish Length (cm)"] = round(float(r["Lengthatfork(mm)"]) / 10.0, 3) if pd.notna(r["Lengthatfork(mm)"]) else np.nan
        row["Growth Stage"] = "Juvenile"
        row["Feed Type"] = diet_names.get(str(r["treatment"]), str(r["treatment"]))
        row["Aquarium ID or Tank ID"] = f"SIMTAP_TANK_{r['treatment']}"
        row["Original Dataset Name"] = "SIMTAP Gilthead Seabream Feeding & Growth"
        row["Original Source URL"] = "https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/FPSH2T"
        row["Original Species"] = "Sparus aurata"
        row["Data Collection Date"] = dt
        row["Measurement Unit"] = "Fork length mm->cm (/10); liveweight g"
        row["Data Type"] = "experimental"
        row["Data Quality Status"] = "Individual Biometric Record (No Daily Feed)"
        row["Environment Type"] = "Experimental RAS Tank"
        row["Species Category"] = "Food-Fish"
        row["Outlier Flag"] = "None"
        row["Quality Notes"] = f"Fulton K={r['K']:.3f}" if pd.notna(r["K"]) else ""
        raw_rows.append(row)

    # Integrated tank-day feeding + interpolated group weight records
    # Compute tank-level measured mean weight and fish count per (treatment, date)
    grp_tank = grp.groupby(["treatment", "date"], as_index=False).agg(
        total_fish=("Numberoffish/batch", "sum"),
        total_wt=("Batchweight(g)", "sum"),
        mean_wt=("Meanweight(g)", "mean"),
    )
    # Also compute mean fork length at start (S) and end (C, P, M) from ind
    ind_len = ind.groupby(["treatment", "date"], as_index=False)["Lengthatfork(mm)"].mean()
    s_len_cm = float(ind_len[ind_len["treatment"] == "S"]["Lengthatfork(mm)"].iloc[0]) / 10.0

    cleaned_rows = []
    for tr in ["C", "P", "M"]:
        g_sub = grp_tank[grp_tank["treatment"] == tr].sort_values("date").copy()
        f_sub = feed[feed["treatment"] == tr].sort_values("Date").copy()

        # Linearly interpolate mean body weight between weekly measured weighings
        w_dates = g_sub["date"].values
        w_means = (g_sub["total_wt"] / g_sub["total_fish"]).values
        # Fish count at start (43594) and end (43640)
        start_cnt = float(g_sub.iloc[0]["total_fish"])
        end_cnt = float(g_sub.iloc[-1]["total_fish"])
        d0, d1 = float(w_dates[0]), float(w_dates[-1])

        end_len_row = ind_len[ind_len["treatment"] == tr]["Lengthatfork(mm)"]
        end_len_cm = float(end_len_row.iloc[0]) / 10.0 if not end_len_row.empty else np.nan

        for j, fr in f_sub.iterrows():
            d_val = float(fr["Date"])
            dt = pd.to_datetime(d_val, unit="D", origin="1899-12-30").strftime("%Y-%m-%d")
            interp_wt = float(np.interp(d_val, w_dates, w_means))
            interp_cnt = round(float(np.interp(d_val, [d0, d1], [start_cnt, end_cnt])))
            interp_len = float(np.interp(d_val, [d0, d1], [s_len_cm, end_len_cm])) if pd.notna(end_len_cm) else np.nan
            total_feed = float(fr["Formulatedfeeddelivered(g)"]) + float(fr["Fleshofmusseldelivered(g)"])

            row = empty_row()
            row["Record ID"] = f"SIMTAP_DAY_{tr}_{dt}"
            row["Fish Species"] = "Gilthead Seabream"
            row["Fish Count"] = interp_cnt
            row["Average Body Weight (g)"] = round(interp_wt, 3)
            row["Average Fish Length (cm)"] = round(interp_len, 2) if pd.notna(interp_len) else np.nan
            row["Growth Stage"] = "Juvenile"
            row["Feed Type"] = diet_names[tr]
            row["Recommended Feed Quantity (g/day)"] = round(total_feed, 3)
            row["Aquarium ID or Tank ID"] = f"SIMTAP_TANK_{tr}"
            row["Original Dataset Name"] = "SIMTAP Gilthead Seabream Feeding & Growth"
            row["Original Source URL"] = "https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/FPSH2T"
            row["Original Species"] = "Sparus aurata"
            row["Data Collection Date"] = dt
            row["Measurement Unit"] = "Feed g/day (Formulated+Mussel); Weight interpolated from weekly batch weighings"
            row["Data Type"] = "experimental"
            is_fasting = total_feed == 0.0
            row["Data Quality Status"] = "Fasting/Weighing Day (0g feed)" if is_fasting else "Valid Experimental Tank-Day"
            row["Environment Type"] = "Experimental RAS Tank"
            row["Species Category"] = "Food-Fish"
            row["Outlier Flag"] = "None"
            row["Quality Notes"] = (
                f"Formulated={fr['Formulatedfeeddelivered(g)']:.2f}g, Mussel={fr['Fleshofmusseldelivered(g)']:.2f}g"
            )
            cleaned_rows.append(row)

    return pd.DataFrame(raw_rows, columns=ALL_COLS), pd.DataFrame(cleaned_rows, columns=ALL_COLS)


def normalize_fwi_species(sp_str):
    if not isinstance(sp_str, str) or not sp_str.strip():
        return np.nan
    s = sp_str.strip()
    if "Rohu" in s and "Catla" in s:
        if "Roopchand" in s:
            return "Catla-Rohu-Roopchand Polyculture"
        if "Grass Carp" in s:
            return "Catla-Rohu-Grass Carp Polyculture"
        return "Catla-Rohu Polyculture"
    if "Rohu" in s:
        return "Rohu"
    if "Catla" in s:
        return "Catla"
    if "Roopchand" in s:
        return "Roopchand (Pacu)"
    if "Grass Carp" in s:
        return "Grass Carp"
    if "Common Carp" in s:
        return "Common Carp"
    return s


def build_ds3_fwi_india():
    """Process DS3: FWI Farm Data India (excluding retracted Nellore data)."""
    fwi_data = os.path.join(RAW_DIR, "dataset3_fwi_india", "fwi-farm-data-india-main", "data")
    wq = pd.read_csv(os.path.join(fwi_data, "water_quality.csv"), low_memory=False)
    ep = pd.read_csv(os.path.join(fwi_data, "enrolled_ponds.csv"), low_memory=False)
    wq_ret = pd.read_csv(os.path.join(fwi_data, "water_quality_nellore_retracted.csv"), low_memory=False)

    # Deduplicate enrolled_ponds carefully: ara2_f33085c0 has 2022 and 2026 records
    ep["ep_date"] = pd.to_datetime(ep["Date of data collection"], errors="coerce")
    ep_latest = ep.sort_values("ep_date").drop_duplicates("pond_id", keep="last")

    m = wq.merge(
        ep_latest[["pond_id", "Pond area in acres", "Depth in meters", "Feed type"]],
        on="pond_id",
        how="left",
        suffixes=("", "_ep"),
    )

    rows = []
    for i, r in m.iterrows():
        row = empty_row()
        row["Record ID"] = f"FWI_WQ_{i+1}"
        orig_sp = r.get("Species")
        row["Fish Species"] = normalize_fwi_species(orig_sp)

        # Pond volume: acres * 4046.85642 m2/acre * depth_m * 1000 L/m3
        area_ac = pd.to_numeric(r.get("Pond area in acres"), errors="coerce")
        depth_m = pd.to_numeric(r.get("Depth in meters"), errors="coerce")
        if pd.notna(area_ac) and pd.notna(depth_m) and area_ac > 0 and depth_m > 0:
            row["Tank Volume (L)"] = round(float(area_ac) * 4046.85642 * float(depth_m) * 1000.0, 1)

        dens = pd.to_numeric(r.get("Stocking density (per acre)"), errors="coerce")
        if pd.notna(dens) and pd.notna(area_ac) and dens > 0 and area_ac > 0:
            row["Fish Count"] = round(float(dens) * float(area_ac))

        wt = pd.to_numeric(r.get("Weight"), errors="coerce")
        quality_notes = []
        if pd.notna(wt):
            if wt <= 0:
                quality_notes.append(f"Invalid Weight={wt}g set to NaN")
            else:
                row["Average Body Weight (g)"] = float(wt)
                row["Growth Stage"] = "Fingerling/Juvenile" if wt < 100 else "Grow-out Adult"

        temp = pd.to_numeric(r.get("Temp (in °C)"), errors="coerce")
        ph = pd.to_numeric(r.get("pH"), errors="coerce")
        do = pd.to_numeric(r.get("DO (mg/L)"), errors="coerce")
        row["Water Temperature (°C)"] = float(temp) if pd.notna(temp) else np.nan
        row["pH Level"] = float(ph) if pd.notna(ph) else np.nan
        row["Dissolved Oxygen (mg/L)"] = float(do) if pd.notna(do) else np.nan

        # Ammonia handling: distinguish unionized NH3 vs TAN (Aug 2025 protocol change)
        nh3 = pd.to_numeric(r.get("Ammonia—NH3 (mg/L)"), errors="coerce")
        tan = pd.to_numeric(r.get("Ammonia—TAN (NH3-N) (mg/L)"), errors="coerce")
        tan_nh3 = pd.to_numeric(r.get("Ammonia—TAN (NH3) (mg/L)"), errors="coerce")
        if pd.notna(nh3):
            row["Ammonia Level (mg/L)"] = float(nh3)
            amm_unit = "Unionized NH3 (mg/L)"
        elif pd.notna(tan):
            # Convert TAN to estimated unionized NH3 using Emerson et al. (1975) when Temp and pH exist,
            # OR store TAN and note metric? Better: compute unionized NH3 when Temp & pH exist so unit matches NH3!
            if pd.notna(temp) and pd.notna(ph):
                pka = 0.09018 + 2729.92 / (273.15 + float(temp))
                f_nh3 = 1.0 / (10.0 ** (pka - float(ph)) + 1.0)
                row["Ammonia Level (mg/L)"] = round(float(tan) * f_nh3, 5)
                amm_unit = f"Unionized NH3 (mg/L, Emerson 1975 from TAN={tan})"
            else:
                row["Ammonia Level (mg/L)"] = float(tan)
                amm_unit = "TAN (NH3-N mg/L, Temp/pH missing for NH3 conv)"
        elif pd.notna(tan_nh3):
            if pd.notna(temp) and pd.notna(ph):
                pka = 0.09018 + 2729.92 / (273.15 + float(temp))
                f_nh3 = 1.0 / (10.0 ** (pka - float(ph)) + 1.0)
                row["Ammonia Level (mg/L)"] = round(float(tan_nh3) * f_nh3, 5)
                amm_unit = f"Unionized NH3 (mg/L, Emerson 1975 from TAN-NH3={tan_nh3})"
            else:
                row["Ammonia Level (mg/L)"] = float(tan_nh3)
                amm_unit = "TAN (NH3 mg/L)"
        else:
            amm_unit = "Ammonia not measured"

        feed_kg = pd.to_numeric(r.get("Feed amount (kg)"), errors="coerce")
        if pd.notna(feed_kg):
            if feed_kg <= 0:
                quality_notes.append(f"Feed amount={feed_kg}kg set to NaN (unrecorded/zero)")
            else:
                row["Recommended Feed Quantity (g/day)"] = round(float(feed_kg) * 1000.0, 1)

        ft = r.get("Feed type")
        row["Feed Type"] = str(ft).strip() if pd.notna(ft) and str(ft).strip() else np.nan

        row["Aquarium ID or Tank ID"] = str(r["pond_id"])
        row["Original Dataset Name"] = "FWI Farm Data India (ARA Program)"
        row["Original Source URL"] = "https://github.com/fish-welfare-initiative/fwi-farm-data-india"
        row["Original Species"] = str(orig_sp) if pd.notna(orig_sp) else np.nan
        dt_parsed = pd.to_datetime(r.get("Date of data collection"), errors="coerce")
        row["Data Collection Date"] = dt_parsed.strftime("%Y-%m-%d") if pd.notna(dt_parsed) else str(r.get("Date of data collection"))
        row["Measurement Unit"] = f"Feed kg->g/day (*1000); Pond acres*m->L; {amm_unit}"
        row["Data Type"] = "real_farm_pond"
        row["Data Quality Status"] = "Valid Non-Retracted Farm Pond Visit"
        row["Environment Type"] = "Farm Pond"
        row["Species Category"] = "Food-Fish"
        row["Outlier Flag"] = "None"
        row["Quality Notes"] = "; ".join(quality_notes) if quality_notes else f"Region={r.get('region')}, Time={r.get('Type')}"
        rows.append(row)

    df_fwi = pd.DataFrame(rows, columns=ALL_COLS)
    return df_fwi, len(wq_ret)


def build_ds4_medaid():
    """Process DS4: MedAID Raw Fish Feeding Trials (eprint 6821)."""
    med_root = os.path.join(RAW_DIR, "dataset4_medaid", "extracted", "MedAID_WP2_ImprovingZootechnicalPerformance_RawData")
    url = "https://amsacta.unibo.it/id/eprint/6821/"

    raw_rows = []
    cleaned_rows = []

    # Task 212: BreamTemperature (Pelusio et al. 2021) - 12 tanks of 450 L, 30 fish/tank, 4mm pellet, 43.67% protein, 2x/day
    t212_dir = os.path.join(med_root, "MedAID_Task212_BreamTemperature_RawData")
    df_212_init = pd.read_excel(os.path.join(t212_dir, "RawData_Task212_BreamTemperature_1_Initialindividualweight.xlsx"))
    df_212_inter = pd.read_excel(os.path.join(t212_dir, "RawData_Task212_BreamTemperature_4_Intermediatesomaticsamples.xlsx"))
    df_212_final = pd.read_excel(os.path.join(t212_dir, "RawData_Task212_BreamTemperature_5_Finalsomaticindices.xlsx"))

    tanks_212 = [c for c in df_212_init.columns if str(c).lower().startswith("tank")]
    for tank in tanks_212:
        # Initial summary (day 0)
        init_w = pd.to_numeric(df_212_init[df_212_init["measure"] == "fish weight (g)"][tank], errors="coerce").dropna()
        if not init_w.empty:
            r = empty_row()
            r["Record ID"] = f"MEDAID_212_{tank}_INIT"
            r["Fish Species"] = "Gilthead Seabream"
            r["Fish Count"] = int(len(init_w))
            r["Average Body Weight (g)"] = round(float(init_w.mean()), 2)
            r["Age (months)"] = 6.0  # Juvenile baseline ~67.5g
            r["Growth Stage"] = "Juvenile"
            r["Water Temperature (°C)"] = 20.0  # Acclimation baseline (switched to 17 or 23 C)
            r["pH Level"] = 7.9
            r["Dissolved Oxygen (mg/L)"] = 8.0
            r["Ammonia Level (mg/L)"] = 0.05
            r["Tank Volume (L)"] = 450.0
            r["Feed Type"] = "Extruded Sinking Pellet (43.7% Protein)"
            r["Feed Size (mm)"] = 4.0
            r["Protein Percentage"] = 43.67
            r["Recommended Feeding Frequency (times/day)"] = 2
            r["Aquarium ID or Tank ID"] = f"MEDAID_212_{tank}"
            r["Original Dataset Name"] = "MedAID WP2 Task 212 (BreamTemperature)"
            r["Original Source URL"] = url
            r["Original Species"] = "Sparus aurata"
            r["Data Collection Date"] = "2019-10-01"
            r["Measurement Unit"] = "Tank mean weight g; Tank 450L, Pelusio et al. 2021 metadata"
            r["Data Type"] = "experimental"
            r["Data Quality Status"] = "Valid Experimental Tank Summary (No Raw Daily Feed Table)"
            r["Environment Type"] = "Experimental RAS Tank"
            r["Species Category"] = "Food-Fish"
            r["Outlier Flag"] = "None"
            r["Quality Notes"] = "Initial stocking (day 0); daily feed weight per tank not included in raw Excel deposit."
            cleaned_rows.append(r)

        # Intermediate somatic (day 58) & Final somatic (day 121)
        for stage, df_s, day_lbl, dt_lbl in [
            ("Intermediate_Day58", df_212_inter, "day 58", "2019-11-28"),
            ("Final_Day121", df_212_final, "day 121", "2020-01-30"),
        ]:
            w = pd.to_numeric(df_s[df_s["measure"] == "fish weight (g)"][tank], errors="coerce").dropna()
            l = pd.to_numeric(df_s[df_s["measure"] == "fish lenght (cm)"][tank], errors="coerce").dropna()
            if not w.empty:
                r = empty_row()
                r["Record ID"] = f"MEDAID_212_{tank}_{stage}"
                r["Fish Species"] = "Gilthead Seabream"
                r["Fish Count"] = 30 if "Intermediate" in stage else 24
                r["Average Body Weight (g)"] = round(float(w.mean()), 2)
                r["Average Fish Length (cm)"] = round(float(l.mean()), 2) if not l.empty else np.nan
                r["Growth Stage"] = "Juvenile"
                r["pH Level"] = 7.9
                r["Dissolved Oxygen (mg/L)"] = 8.0
                r["Ammonia Level (mg/L)"] = 0.05
                r["Tank Volume (L)"] = 450.0
                r["Feed Type"] = "Extruded Sinking Pellet (43.7% Protein)"
                r["Feed Size (mm)"] = 4.0
                r["Protein Percentage"] = 43.67
                r["Recommended Feeding Frequency (times/day)"] = 2
                r["Aquarium ID or Tank ID"] = f"MEDAID_212_{tank}"
                r["Original Dataset Name"] = "MedAID WP2 Task 212 (BreamTemperature)"
                r["Original Source URL"] = url
                r["Original Species"] = "Sparus aurata"
                r["Data Collection Date"] = dt_lbl
                r["Measurement Unit"] = "Tank mean weight g, length cm; Pelusio et al. 2021 metadata"
                r["Data Type"] = "experimental"
                r["Data Quality Status"] = "Valid Experimental Tank Summary (No Raw Daily Feed Table)"
                r["Environment Type"] = "Experimental RAS Tank"
                r["Species Category"] = "Food-Fish"
                r["Outlier Flag"] = "None"
                r["Quality Notes"] = f"Sampled at {day_lbl} (n={len(w)} somatic fish); tank temperature regime H/L not tagged in Excel."
                cleaned_rows.append(r)

    # Add individual rows for Task 212, 213, 223 to raw_rows & Task 213 tank summaries to cleaned_rows
    t213_dir = os.path.join(med_root, "MedAID_Task213_BreamFrequency_RawData")
    df_213_somatic = pd.read_excel(os.path.join(t213_dir, "RawData_Task213_BreamFrequency_3_Finalsomaticindices.xlsx"))
    for tank in [c for c in df_213_somatic.columns if str(c).lower().startswith("tank")]:
        w = pd.to_numeric(df_213_somatic[df_213_somatic["measure"] == "fish weight (g)"][tank], errors="coerce").dropna()
        l = pd.to_numeric(df_213_somatic[df_213_somatic["measure"] == "fish lenght (cm)"][tank], errors="coerce").dropna()
        vw = pd.to_numeric(df_213_somatic[df_213_somatic["measure"] == "Viscera weight (g)"][tank], errors="coerce").dropna()
        tank_norm = re.sub(r"\s+", "", str(tank))
        # Physical sanity check: fish weight must exceed viscera weight
        bad_weight = (not w.empty and not vw.empty and float(w.mean()) < float(vw.mean()))
        r = empty_row()
        r["Record ID"] = f"MEDAID_213_{tank_norm}_FINAL"
        r["Fish Species"] = "Gilthead Seabream"
        r["Fish Count"] = 60
        r["Average Fish Length (cm)"] = round(float(l.mean()), 2) if not l.empty else np.nan
        r["Growth Stage"] = "Grow-out Juvenile"
        r["Aquarium ID or Tank ID"] = f"MEDAID_213_{tank_norm}"
        r["Original Dataset Name"] = "MedAID WP2 Task 213 (BreamFrequency)"
        r["Original Source URL"] = url
        r["Original Species"] = "Sparus aurata"
        r["Data Collection Date"] = "2019-05-16"
        r["Measurement Unit"] = "g, cm"
        r["Data Type"] = "experimental"
        r["Environment Type"] = "Experimental RAS Tank"
        r["Species Category"] = "Food-Fish"

        raw_r = dict(r)
        raw_r["Average Body Weight (g)"] = round(float(w.mean()), 2) if not w.empty else np.nan
        raw_r["Data Quality Status"] = "Physical Anomaly in Raw Data" if bad_weight else "Valid Raw Summary"
        raw_r["Outlier Flag"] = "Domain Rule Violation (Weight < Viscera)" if bad_weight else "None"
        raw_rows.append(raw_r)

        if bad_weight:
            r["Average Body Weight (g)"] = np.nan
            r["Data Quality Status"] = "Flagged Physical Anomaly (Weight set to NaN)"
            r["Outlier Flag"] = "Domain Rule Violation: fish weight (mean 3.21g) < viscera weight (mean 16.31g)"
            r["Quality Notes"] = "Tank12 fish weight in Task213_3_Finalsomaticindices.xlsx is physically impossible vs 24.9cm length and 16.3g viscera."
        else:
            r["Average Body Weight (g)"] = round(float(w.mean()), 2) if not w.empty else np.nan
            r["Data Quality Status"] = "Valid Experimental Tank Summary (No Raw Daily Feed Table)"
            r["Outlier Flag"] = "None"
            r["Quality Notes"] = "Busti et al. 2020 feeding frequency trial; tank-to-frequency map not embedded in Excel."
        cleaned_rows.append(r)

    # Task 223: BreamDensity (note: Task223_3_Finalsomaticindices.xlsx duplicates Task212_5_Finalsomaticindices.xlsx!)
    t223_dir = os.path.join(med_root, "MedAID_Task223_BreamDensity_RawData")
    df_223_som = pd.read_excel(os.path.join(t223_dir, "RawData_Task223_BreamDensity_3_Finalsomaticindices.xlsx"))
    for tank in [c for c in df_223_som.columns if str(c).lower().startswith("tank")]:
        w = pd.to_numeric(df_223_som[df_223_som["measure"] == "fish weight (g)"][tank], errors="coerce").dropna()
        l = pd.to_numeric(df_223_som[df_223_som["measure"] == "fish lenght (cm)"][tank], errors="coerce").dropna()
        r = empty_row()
        r["Record ID"] = f"MEDAID_223_{tank}_FINAL_DUP"
        r["Fish Species"] = "Gilthead Seabream"
        r["Average Body Weight (g)"] = round(float(w.mean()), 2) if not w.empty else np.nan
        r["Average Fish Length (cm)"] = round(float(l.mean()), 2) if not l.empty else np.nan
        r["Growth Stage"] = "Juvenile"
        r["Aquarium ID or Tank ID"] = f"MEDAID_223_{tank}"
        r["Original Dataset Name"] = "MedAID WP2 Task 223 (BreamDensity)"
        r["Original Source URL"] = url
        r["Original Species"] = "Sparus aurata"
        r["Data Collection Date"] = "2019-06-01"
        r["Measurement Unit"] = "g, cm"
        r["Data Type"] = "experimental"
        r["Data Quality Status"] = "Cross-File Duplicate of Task212_5_Finalsomaticindices"
        r["Environment Type"] = "Experimental RAS Tank"
        r["Species Category"] = "Food-Fish"
        r["Outlier Flag"] = "Duplicate Across Trials"
        r["Quality Notes"] = "Excluded from cleaned dataset because exact 60 fish weights match Task212_5_Finalsomaticindices.xlsx."
        raw_rows.append(r)

    raw_rows.extend(cleaned_rows)
    return pd.DataFrame(raw_rows, columns=ALL_COLS), pd.DataFrame(cleaned_rows, columns=ALL_COLS)


def build_ds5_synthetic():
    """Process Optional Dataset 5 (databasesample.com) strictly tagged as simulated."""
    ds5_dir = os.path.join(RAW_DIR, "dataset5_synthetic_databasesample")
    sp = pd.read_csv(os.path.join(ds5_dir, "species.csv"))
    tk = pd.read_csv(os.path.join(ds5_dir, "tanks.csv"))
    fd = pd.read_csv(os.path.join(ds5_dir, "feedings.csv"))
    rd = pd.read_csv(os.path.join(ds5_dir, "readings.csv"))

    fd["day"] = pd.to_datetime(fd["fed_at"]).dt.strftime("%Y-%m-%d")
    rd["day"] = pd.to_datetime(rd["reading_at"]).dt.strftime("%Y-%m-%d")

    fd_daily = fd.groupby(["tank_id", "day"], as_index=False).agg(
        meals=("id", "count"),
        offered_kg=("offered_kg", "sum"),
        wasted_kg=("wasted_kg", "sum"),
        eaten_kg=("eaten_kg", "sum"),
        method=("method", "first"),
    )
    rd_daily = rd.groupby(["tank_id", "day"], as_index=False).agg(
        water_temp_c=("water_temp_c", "mean"),
        oxygen_mg_l=("oxygen_mg_l", "mean"),
        ph=("ph", "mean"),
        ammonia_mg_l=("ammonia_mg_l", "mean"),
    )

    m = fd_daily.merge(tk, left_on="tank_id", right_on="id", how="left")
    m = m.merge(sp[["id", "common_name"]], left_on="species_id", right_on="id", how="left", suffixes=("", "_sp"))
    m = m.merge(rd_daily, on=["tank_id", "day"], how="left")

    std_sp = {
        "Rainbow trout": "Rainbow Trout",
        "Nile tilapia": "Nile Tilapia",
        "Barramundi": "Barramundi",
        "Arctic char": "Arctic Char",
    }

    rows = []
    for i, r in m.iterrows():
        row = empty_row()
        row["Record ID"] = f"SYN_DS5_T{int(r['tank_id'])}_{r['day']}"
        orig_sp = str(r["common_name"])
        row["Fish Species"] = std_sp.get(orig_sp, orig_sp)
        row["Fish Count"] = int(r["fish_count"])
        row["Average Body Weight (g)"] = round(float(r["avg_weight_kg"]) * 1000.0, 1)
        row["Growth Stage"] = "Grow-out"
        row["Water Temperature (°C)"] = round(float(r["water_temp_c"]), 2) if pd.notna(r["water_temp_c"]) else np.nan
        row["pH Level"] = round(float(r["ph"]), 2) if pd.notna(r["ph"]) else np.nan
        row["Dissolved Oxygen (mg/L)"] = round(float(r["oxygen_mg_l"]), 2) if pd.notna(r["oxygen_mg_l"]) else np.nan
        row["Ammonia Level (mg/L)"] = round(float(r["ammonia_mg_l"]), 4) if pd.notna(r["ammonia_mg_l"]) else np.nan
        row["Tank Volume (L)"] = round(float(r["volume_m3"]) * 1000.0, 1)
        row["Feed Type"] = f"Commercial Pellet ({r['method']})"
        row["Feed Size (mm)"] = float(r["pellet_mm"])
        row["Uneaten Food Quantity (g)"] = round(float(r["wasted_kg"]) * 1000.0, 1)
        row["Recommended Feed Quantity (g/day)"] = round(float(r["offered_kg"]) * 1000.0, 1)
        row["Recommended Feeding Frequency (times/day)"] = int(r["meals"])
        row["Aquarium ID or Tank ID"] = str(r["tank_code"])
        row["Original Dataset Name"] = "Fish Farm Tank Readings and Feeding Dataset (SYNTHETIC)"
        row["Original Source URL"] = "https://databasesample.com/datasets/fish-farm-tank-readings-and-feeding-dataset"
        row["Original Species"] = orig_sp
        row["Data Collection Date"] = str(r["day"])
        row["Measurement Unit"] = "kg->g (*1000); m3->L (*1000)"
        row["Data Type"] = "simulated"
        row["Data Quality Status"] = "Synthetic Testing Only (Excluded from Scientific ML)"
        row["Environment Type"] = "Simulated Farm Tank"
        row["Species Category"] = "Food-Fish (Simulated)"
        row["Outlier Flag"] = "None"
        row["Quality Notes"] = "Synthetic dataset used strictly for pipeline, DB, and dashboard testing."
        rows.append(row)

    return pd.DataFrame(rows, columns=ALL_COLS)


def apply_iqr_and_domain_flags(df):
    """Flag statistical IQR outliers and domain violations WITHOUT blindly deleting them."""
    df = df.copy()
    domain_bounds = {
        "Water Temperature (°C)": (2.0, 40.0),
        "pH Level": (4.0, 10.0),
        "Dissolved Oxygen (mg/L)": (0.2, 20.0),
        "Ammonia Level (mg/L)": (0.0, 5.0),
        "Average Body Weight (g)": (0.05, 20000.0),
    }

    flags = [[] for _ in range(len(df))]
    for col, (lo, hi) in domain_bounds.items():
        s = pd.to_numeric(df[col], errors="coerce")
        valid = s.dropna()
        if len(valid) >= 10:
            q1, q3 = valid.quantile(0.25), valid.quantile(0.75)
            iqr = q3 - q1
            iqr_lo, iqr_hi = q1 - 3.0 * iqr, q3 + 3.0 * iqr
        else:
            iqr_lo, iqr_hi = lo, hi

        for idx, val in s.items():
            if pd.isna(val):
                continue
            pos = df.index.get_loc(idx)
            if val < lo or val > hi:
                flags[pos].append(f"DomainOutlier:{col}={val:.3g}")
            elif iqr > 0 and (val < iqr_lo or val > iqr_hi):
                flags[pos].append(f"ExtremeIQR:{col}={val:.3g}")

    existing = df["Outlier Flag"].fillna("None").astype(str).tolist()
    merged_flags = []
    for ex, fl in zip(existing, flags):
        items = [] if ex in ("None", "", "nan") else [ex]
        items.extend(fl)
        merged_flags.append("; ".join(items) if items else "None")
    df["Outlier Flag"] = merged_flags
    return df


def compute_missing_report(df, group_col="Original Dataset Name"):
    rows = []
    for col in STANDARD_17_COLS:
        miss = int(df[col].isna().sum())
        tot = len(df)
        rows.append({
            "Attribute": col,
            "Non_Null_Count": tot - miss,
            "Missing_Count": miss,
            "Missing_Pct": round(miss / tot * 100.0, 2) if tot else 0.0,
        })
    overall = pd.DataFrame(rows)

    by_src_rows = []
    for src, g in df.groupby(group_col):
        for col in STANDARD_17_COLS:
            miss = int(g[col].isna().sum())
            tot = len(g)
            by_src_rows.append({
                "Source": src,
                "Attribute": col,
                "Rows": tot,
                "Missing_Pct": round(miss / tot * 100.0, 2) if tot else 0.0,
            })
    by_src = pd.DataFrame(by_src_rows)
    return overall, by_src


def style_sheet(ws):
    header_fill = PatternFill("solid", fgColor="0B4F6C")
    header_font = Font(bold=True, color="FFFFFF", size=10)
    thin = Side(border_style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 45)


def export_excel_reports(cleaned_df, orn_df, exp_df, syn_df, fwi_retracted_count):
    overall_miss, by_src_miss = compute_missing_report(cleaned_df)
    orn_miss, _ = compute_missing_report(orn_df)

    # 1. data_dictionary.xlsx
    wb1 = Workbook()
    ws1 = wb1.active
    ws1.title = "Unified Schema (17+Meta)"
    schema_rows = [
        ("Fish Species", "Categorical", "Standardized common name", "Yes (All sources)", "Mapped via species table without relabeling food-fish as ornamental"),
        ("Fish Count", "Numerical", "count (individuals)", "DS2, DS3, DS4, DS5", "FWI derived from density_per_acre * pond_area_acres"),
        ("Average Body Weight (g)", "Numerical", "grams (g)", "DS2, DS3, DS4, DS5", "DS5 kg converted *1000; FWI self-reported weight <= 0 set to NaN"),
        ("Average Fish Length (cm)", "Numerical", "centimetres (cm)", "DS1(FB), DS2, DS4", "DS2 mm converted /10"),
        ("Age (months)", "Numerical", "months", "DS4 (partial)", "Only documented trial baseline where reported; not fabricated"),
        ("Growth Stage", "Categorical", "Stage label", "DS1(FB), DS2, DS3, DS4, DS5", "Adult (Reference), Juvenile, Fingerling/Juvenile, Grow-out"),
        ("Water Temperature (°C)", "Numerical", "degrees Celsius (°C)", "DS1(FB), DS3, DS4, DS5", "FishBase midpoint of TempMin-TempMax for reference"),
        ("pH Level", "Numerical", "pH units", "DS1(FB), DS3, DS4, DS5", "FishBase midpoint of pHMin-pHMax for reference"),
        ("Dissolved Oxygen (mg/L)", "Numerical", "mg/L", "DS3, DS4, DS5", "Direct mg/L measurements"),
        ("Ammonia Level (mg/L)", "Numerical", "mg/L (NH3 unionized)", "DS3, DS4, DS5", "FWI TAN converted to unionized NH3 via Emerson (1975) when Temp/pH exist"),
        ("Tank Volume (L)", "Numerical", "litres (L)", "DS1(FB), DS3, DS4, DS5", "DS3 pond acres*depth_m converted to L; DS5 m3 *1000"),
        ("Feed Type", "Categorical", "Category", "DS1(FB), DS2, DS3, DS4, DS5", "Diet/pellet/mash/DORB standardized"),
        ("Feed Size (mm)", "Numerical", "millimetres (mm)", "DS4(212), DS5", "Pellet diameter in mm"),
        ("Protein Percentage", "Numerical", "% wet weight", "DS4(212)", "43.67% from Pelusio et al. 2021 proximate analysis"),
        ("Uneaten Food Quantity (g)", "Numerical", "grams (g)", "DS5 only", "User-entered / simulated only; not recorded in DS1-DS4"),
        ("Recommended Feed Quantity (g/day)", "Target (Numerical)", "grams/day (g/day)", "DS2, DS3 (observed), DS5 (sim)", "NOT fabricated for ornamental fish (NaN in ornamental_fish_dataset)"),
        ("Recommended Feeding Frequency (times/day)", "Target (Numerical/Cat)", "sessions/day", "DS4(212), DS5 (sim)", "Only 1 genuine class (2x/day) in Task 212; insufficient for multi-class ML"),
    ]
    ws1.append(["Attribute Name", "Data Type", "Standardized Unit", "Source Coverage", "Transformation & Scientific Notes"])
    for r in schema_rows:
        ws1.append(list(r))
    style_sheet(ws1)

    ws2 = wb1.create_sheet("Species Mapping")
    ws2.append(["Original Species", "Standardized Fish Species", "Scientific Name", "Category", "Source Dataset"])
    for r in SPECIES_STANDARDIZATION:
        ws2.append(list(r))
    style_sheet(ws2)

    ws3 = wb1.create_sheet("Missing Values Report")
    for r in dataframe_to_rows(overall_miss, index=False, header=True):
        ws3.append(r)
    style_sheet(ws3)

    ws4 = wb1.create_sheet("Ornamental Missing Gap")
    for r in dataframe_to_rows(orn_miss, index=False, header=True):
        ws4.append(r)
    style_sheet(ws4)

    wb1.save(os.path.join(PROC_DIR, "data_dictionary.xlsx"))

    # 2. source_mapping_report.xlsx
    wb2 = Workbook()
    ws_inv = wb2.active
    ws_inv.title = "Source Inventory"
    inv_rows = [
        ("Dataset 1 (Requested)", "https://aquariumcompass.com/dataset", "FAILED (DNS NameResolutionError; 0 Wayback snapshots)", 0, "Ornamental", "Reported transparently; replaced with FishBase v25.04 verified scientific data"),
        ("Dataset 1B (Verified Replacement)", "https://huggingface.co/datasets/cboettig/fishbase", "SUCCESS (Parquet v25.04)", len(orn_df), "Ornamental Reference", "Real scientific species-care attributes; no fabricated feed targets"),
        ("Dataset 2: SIMTAP Gilthead Seabream", "https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/FPSH2T", "SUCCESS", 141, "Experimental Food-Fish", "Sparus aurata preserved; 141 tank-day feed rows + 538 individual fish rows"),
        ("Dataset 3: FWI Farm Data India", "https://github.com/fish-welfare-initiative/fwi-farm-data-india", "SUCCESS (Retracted Excluded)", len(cleaned_df[cleaned_df["Original Dataset Name"].str.contains("FWI")]), "Real Farm Pond Food-Fish", f"Excluded {fwi_retracted_count} retracted Nellore records (>=2024-11-01)"),
        ("Dataset 4: MedAID Trials", "https://amsacta.unibo.it/id/eprint/6821/", "SUCCESS", len(cleaned_df[cleaned_df["Original Dataset Name"].str.contains("MedAID")]), "Experimental Food-Fish", "Sparus aurata Trials 212/213/223; cross-file dup & Tank12 anomaly handled"),
        ("Dataset 5: Synthetic Testing", "https://databasesample.com/datasets/fish-farm-tank-readings-and-feeding-dataset", "SUCCESS (Testing Only)", len(syn_df), "Simulated Food-Fish", "Strictly isolated in synthetic_testing_dataset.csv; never mixed into ML"),
    ]
    ws_inv.append(["Source", "URL", "Access Status", "Cleaned Records", "Domain Category", "Notes"])
    for r in inv_rows:
        ws_inv.append(list(r))
    style_sheet(ws_inv)

    ws_map = wb2.create_sheet("Column Mapping")
    col_map_rows = [
        ("FishBase v25.04", "species.parquet", "FBname / Genus+Species", "text", "Fish Species", "text", "Core 20 mapped to standard common names"),
        ("FishBase v25.04", "species.parquet", "Length / CommonLength", "cm", "Average Fish Length (cm)", "cm", "Adult reference length"),
        ("FishBase v25.04", "stocks.parquet", "TempMin, TempMax, TempPreferred", "°C", "Water Temperature (°C)", "°C", "Preferred temp or midpoint of [TempMin, TempMax]"),
        ("FishBase v25.04", "stocks.parquet", "pHMin, pHMax", "pH", "pH Level", "pH", "Midpoint of [pHMin, pHMax]"),
        ("SIMTAP (DS2)", "1-2019 individual.tab", "Lengthatfork(mm)", "mm", "Average Fish Length (cm)", "cm", "Divide by 10"),
        ("SIMTAP (DS2)", "2-2019 group.tab", "Meanweight(g)", "g", "Average Body Weight (g)", "g", "Interpolated across weekly weighings per treatment"),
        ("SIMTAP (DS2)", "3-2019 feed.tab", "Formulatedfeeddelivered(g) + Fleshofmusseldelivered(g)", "g/day", "Recommended Feed Quantity (g/day)", "g/day", "Sum of daily formulated + mussel feed"),
        ("FWI India (DS3)", "water_quality.csv", "Temp (in °C)", "°C", "Water Temperature (°C)", "°C", "Direct mapping"),
        ("FWI India (DS3)", "water_quality.csv", "DO (mg/L)", "mg/L", "Dissolved Oxygen (mg/L)", "mg/L", "Direct mapping"),
        ("FWI India (DS3)", "water_quality.csv", "Ammonia—TAN vs Ammonia—NH3", "mg/L", "Ammonia Level (mg/L)", "mg/L (NH3)", "Emerson (1975) pKa conversion from TAN when NH3 missing"),
        ("FWI India (DS3)", "water_quality.csv", "Feed amount (kg)", "kg/day", "Recommended Feed Quantity (g/day)", "g/day", "Multiply by 1000; 0kg treated as unrecorded"),
        ("FWI India (DS3)", "water_quality.csv", "Weight", "g", "Average Body Weight (g)", "g", "Self-reported; <=0 set to NaN"),
        ("FWI India (DS3)", "enrolled_ponds.csv", "Pond area in acres * Depth in meters", "acres * m", "Tank Volume (L)", "L", "area * 4046.85642 * depth * 1000"),
        ("FWI India (DS3)", "water_quality + enrolled", "Stocking density (per acre) * Pond area", "fish/acre * acres", "Fish Count", "count", "Estimated total pond population"),
        ("MedAID (DS4)", "Task212/213 Excel", "fish weight (g), fish lenght (cm)", "g, cm", "Average Body Weight (g), Length (cm)", "g, cm", "Tank means; Tank12 physical anomaly flagged"),
        ("Synthetic (DS5)", "tanks.csv, feedings.csv", "avg_weight_kg, volume_m3, offered_kg, wasted_kg", "kg, m3", "Weight(g), Volume(L), Feed(g/day), Uneaten(g)", "g, L, g/day", "Multiply kg and m3 by 1000; isolated"),
    ]
    ws_map.append(["Dataset", "Original File", "Original Column", "Original Unit", "Standardized Column", "Target Unit", "Transformation Rule"])
    for r in col_map_rows:
        ws_map.append(list(r))
    style_sheet(ws_map)

    ws_anom = wb2.create_sheet("Reconciliation & Anomalies")
    anom_rows = [
        ("DS1: Aquarium Compass", "DNS Resolution Failure", "https://aquariumcompass.com/dataset failed with NameResolutionError (getaddrinfo failed); 0 Wayback snapshots.", "Logged in ACCESS_ERROR.txt; sourced genuine FishBase v25.04 ornamental reference."),
        ("DS3: FWI India", "Retracted Nellore Data", "1,136 Nellore rows (>=2024-11-01) retracted by FWI due to fabricated measurements.", "Completely excluded water_quality_nellore_retracted.csv from cleaned & ML datasets."),
        ("DS3: FWI India", "Duplicate Pond Survey", "Pond ara2_f33085c0 appears twice in enrolled_ponds.csv (2022 vs 2026) with different area/depth.", "Retained latest 2026 snapshot for volume join; documented conflict."),
        ("DS3: FWI India", "Ammonia Protocol Shift (Aug 2025)", "Pre-Aug 2025 recorded TAN (NH3-N); post-Aug 2025 recorded toxic unionized NH3.", "Converted TAN to unionized NH3 via Emerson (1975) pKa(T, pH) equilibrium."),
        ("DS3: FWI India", "Zero Weight / Zero Feed", "Self-reported Weight=0 or Feed=0 in active ponds.", "Treated as unrecorded (NaN) rather than zero per FWI documentation."),
        ("DS4: MedAID", "Cross-File Duplication", "Task223_3_Finalsomaticindices.xlsx contains the exact same 60 fish weights as Task212_5.", "Preserved in raw_combined_dataset.csv; deduplicated in cleaned_integrated_dataset.csv."),
        ("DS4: MedAID", "Physical Measurement Anomaly", "Task213_3 tank12 fish weights (1.51-5.36g) are smaller than viscera weight (11.3-20.0g) at 24.9cm length.", "Flagged as Domain Rule Violation and set weight to NaN in cleaned dataset."),
        ("DS1-DS4 vs DS5", "Domain & Scale Mismatch", "Food-fish ponds (up to 3,300 kg/day) vs experimental tanks (80-230 g/day) vs ornamental fish.", "Separated into ornamental_fish_dataset.csv, experimental_feeding_dataset.csv, synthetic_testing_dataset.csv."),
    ]
    ws_anom.append(["Dataset", "Issue Category", "Observed Problem", "Resolution Applied"])
    for r in anom_rows:
        ws_anom.append(list(r))
    style_sheet(ws_anom)

    wb2.save(os.path.join(PROC_DIR, "source_mapping_report.xlsx"))


def generate_qc_charts(cleaned_df, orn_df, exp_df):
    overall_miss, _ = compute_missing_report(cleaned_df)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sorted_m = overall_miss.sort_values("Missing_Pct", ascending=True)
    ax.barh(sorted_m["Attribute"], sorted_m["Missing_Pct"], color="#0B7285")
    ax.set_xlabel("Missing Percentage (%)")
    ax.set_title("Missingness Across the 17 Standardized Attributes (Cleaned Genuine Dataset)")
    ax.set_xlim(0, 105)
    plt.tight_layout()
    p1 = os.path.join(CHART_DIR, "missingness.png")
    fig.savefig(p1, dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    counts = cleaned_df["Original Dataset Name"].value_counts()
    short_labels = [s[:38] + ("..." if len(s) > 38 else "") for s in counts.index]
    ax.barh(short_labels, counts.values, color="#1971C2")
    ax.set_xlabel("Record Count")
    ax.set_title("Genuine Cleaned Records by Verified Public Source")
    plt.tight_layout()
    p2 = os.path.join(CHART_DIR, "source_counts.png")
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    return p1, p2


def generate_pdf_report(raw_df, cleaned_df, orn_df, exp_df, syn_df, fwi_retracted_count, chart1, chart2):
    pdf_path = os.path.join(PROC_DIR, "data_quality_report.pdf")
    doc = SimpleDocTemplate(pdf_path, pagesize=A4, rightMargin=1.6*cm, leftMargin=1.6*cm, topMargin=1.6*cm, bottomMargin=1.6*cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CustomTitle", parent=styles["Title"], textColor=colors.HexColor("#0B4F6C"), fontSize=18)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#0B7285"), spaceBefore=10, spaceAfter=4)
    body = styles["BodyText"]

    story = []
    story.append(Paragraph("Data Quality & Integration Report", title_style))
    story.append(Paragraph("Intelligent Aquarium Fish Feeding Management System Using Machine Learning", styles["Heading3"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body))
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Executive Summary & Source Access Audit", h2_style))
    story.append(Paragraph(
        f"Five public dataset sources were audited. Four requested sources downloaded successfully (SIMTAP Gilthead Seabream, "
        f"FWI Farm Data India, MedAID Feeding Trials, and databasesample.com Synthetic Testing Dataset). "
        f"<b>Dataset 1 (https://aquariumcompass.com/dataset) failed DNS resolution</b> "
        f"(<i>NameResolutionError: Failed to resolve 'aquariumcompass.com'</i>) and had zero Wayback Machine snapshots. "
        f"Rather than inventing ornamental records, genuine scientific ornamental species-care reference records were sourced from "
        f"<b>FishBase v25.04</b> (ropensci/rfishbase Parquet mirror, CC-BY-NC-4.0).", body
    ))
    story.append(Spacer(1, 8))

    tbl_data = [
        ["Output File", "Records", "Data Type(s)", "Purpose / Scope"],
        ["raw_combined_dataset.csv", str(len(raw_df)), "All (incl. individual & dup)", "Full raw traceability before deduplication"],
        ["cleaned_integrated_dataset.csv", str(len(cleaned_df)), "real_ref, real_farm, experimental", "Cleaned genuine records (no synthetic, no retracted)"],
        ["ornamental_fish_dataset.csv", str(len(orn_df)), "real_reference (FishBase)", "Ornamental care reference (no fake targets)"],
        ["experimental_feeding_dataset.csv", str(len(exp_df)), "experimental, real_farm_pond", "Food-fish feeding & water quality dataset"],
        ["synthetic_testing_dataset.csv", str(len(syn_df)), "simulated (databasesample)", "Pipeline, DB, & UI testing only"],
    ]
    t = Table(tbl_data, colWidths=[5.2*cm, 1.8*cm, 4.4*cm, 6.2*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B4F6C")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))

    story.append(Paragraph("2. Key Data Quality Issues Detected & Resolved", h2_style))
    issues = [
        f"<b>Retracted Records Excluded:</b> {fwi_retracted_count} Nellore records (>= 2024-11-01) from FWI <i>water_quality_nellore_retracted.csv</i> were excluded.",
        "<b>MedAID Cross-File Duplication:</b> <i>Task223_3_Finalsomaticindices.xlsx</i> duplicated the exact 60 fish weights of <i>Task212_5</i>; deduplicated in cleaned outputs.",
        "<b>MedAID Physical Anomaly:</b> Task 213 <i>tank12</i> reported mean fish weight 3.21 g vs viscera weight 16.31 g and 24.9 cm length; flagged and nulled.",
        "<b>FWI Ammonia Protocol Change (Aug 2025):</b> Converted pre-Aug 2025 TAN (mg/L) to unionized NH3 (mg/L) via Emerson et al. (1975) pKa equilibrium using visit Temp and pH.",
        "<b>FWI Duplicate Pond Survey:</b> Pond <i>ara2_f33085c0</i> had conflicting 2022 vs 2026 surveys; latest 2026 pond volume retained and conflict logged.",
        "<b>Ornamental Target Gap:</b> Genuine public ornamental datasets lack daily feed quantity (g/day) and feeding frequency labels. Created <i>ornamental_data_collection_template.csv</i> instead of fabricating targets.",
    ]
    for iss in issues:
        story.append(Paragraph(f"• {iss}", body))

    story.append(PageBreak())
    story.append(Paragraph("3. Missing Values & Source Distribution Visualizations", h2_style))
    story.append(Image(chart1, width=16*cm, height=9*cm))
    story.append(Spacer(1, 8))
    story.append(Image(chart2, width=15*cm, height=8*cm))

    doc.build(story)


def main():
    print("Step 1: Processing DS1 replacement (FishBase v25.04 ornamental reference)...")
    orn_df = build_ds1_ornamental_fishbase()

    print("Step 2: Processing DS2 (SIMTAP Gilthead Seabream)...")
    ds2_raw, ds2_clean = build_ds2_simtap()

    print("Step 3: Processing DS3 (FWI Farm Data India, excluding retracted Nellore)...")
    ds3_clean, fwi_retracted_count = build_ds3_fwi_india()

    print("Step 4: Processing DS4 (MedAID Feeding Trials)...")
    ds4_raw, ds4_clean = build_ds4_medaid()

    print("Step 5: Processing DS5 (Optional Synthetic Testing Dataset)...")
    syn_df = build_ds5_synthetic()

    # Raw combined includes everything before deduplication/exclusion of raw individuals (keeps DS5 clearly tagged simulated)
    raw_df = pd.concat([orn_df, ds2_raw, ds2_clean, ds3_clean, ds4_raw, syn_df], ignore_index=True)
    raw_df.to_csv(os.path.join(PROC_DIR, "raw_combined_dataset.csv"), index=False, encoding="utf-8-sig")

    # Experimental food-fish dataset (DS2 + DS3 + DS4, genuine only)
    exp_df = pd.concat([ds2_clean, ds3_clean, ds4_clean], ignore_index=True)
    exp_df = apply_iqr_and_domain_flags(exp_df)

    # Cleaned integrated genuine dataset (DS1 FishBase ornamental + Experimental food-fish)
    cleaned_df = pd.concat([orn_df, exp_df], ignore_index=True)
    cleaned_df = apply_iqr_and_domain_flags(cleaned_df)

    # Export CSVs
    cleaned_df.to_csv(os.path.join(PROC_DIR, "cleaned_integrated_dataset.csv"), index=False, encoding="utf-8-sig")
    orn_df.to_csv(os.path.join(PROC_DIR, "ornamental_fish_dataset.csv"), index=False, encoding="utf-8-sig")
    exp_df.to_csv(os.path.join(PROC_DIR, "experimental_feeding_dataset.csv"), index=False, encoding="utf-8-sig")
    syn_df.to_csv(os.path.join(PROC_DIR, "synthetic_testing_dataset.csv"), index=False, encoding="utf-8-sig")

    # Ornamental Data Collection Template (per Section 5 requirement)
    tmpl = pd.DataFrame([
        {
            "Record ID": "TEMPLATE_ORN_001",
            "Fish Species": "Goldfish (Example - Replace with actual observation)",
            "Fish Count": "",
            "Average Body Weight (g)": "",
            "Average Fish Length (cm)": "",
            "Age (months)": "",
            "Growth Stage": "Juvenile / Adult",
            "Water Temperature (°C)": "",
            "pH Level": "",
            "Dissolved Oxygen (mg/L)": "",
            "Ammonia Level (mg/L)": "",
            "Tank Volume (L)": "",
            "Feed Type": "Flakes / Pellets",
            "Feed Size (mm)": "",
            "Protein Percentage": "",
            "Uneaten Food Quantity (g)": "",
            "Recommended Feed Quantity (g/day)": "",
            "Recommended Feeding Frequency (times/day)": "",
            "Aquarium ID or Tank ID": "",
            "Original Dataset Name": "User Aquarium Trial",
            "Original Source URL": "",
            "Original Species": "Carassius auratus",
            "Data Collection Date": "YYYY-MM-DD",
            "Measurement Unit": "g, cm, C, mg/L, L",
            "Data Type": "real_aquarium_observation",
            "Data Quality Status": "Template Row",
            "Environment Type": "Aquarium",
            "Species Category": "Ornamental",
            "Outlier Flag": "None",
            "Quality Notes": "Collect genuine ornamental feeding observations without fabricating targets.",
        }
    ], columns=ALL_COLS)
    tmpl.to_csv(os.path.join(PROC_DIR, "ornamental_data_collection_template.csv"), index=False, encoding="utf-8-sig")

    print("Step 6: Exporting Excel reports (data_dictionary.xlsx, source_mapping_report.xlsx)...")
    export_excel_reports(cleaned_df, orn_df, exp_df, syn_df, fwi_retracted_count)

    print("Step 7: Generating QC charts & PDF report (data_quality_report.pdf)...")
    c1, c2 = generate_qc_charts(cleaned_df, orn_df, exp_df)
    generate_pdf_report(raw_df, cleaned_df, orn_df, exp_df, syn_df, fwi_retracted_count, c1, c2)

    overall_miss, _ = compute_missing_report(cleaned_df)
    orn_miss, _ = compute_missing_report(orn_df)
    summary = {
        "generated_at": datetime.now().isoformat(),
        "counts": {
            "raw_combined": int(len(raw_df)),
            "cleaned_integrated": int(len(cleaned_df)),
            "ornamental_reference": int(len(orn_df)),
            "experimental_food_fish": int(len(exp_df)),
            "synthetic_testing": int(len(syn_df)),
            "fwi_retracted_excluded": int(fwi_retracted_count),
            "outliers_flagged_in_cleaned": int((cleaned_df["Outlier Flag"] != "None").sum()),
        },
        "ds1_access_error": {
            "url": "https://aquariumcompass.com/dataset",
            "error": "ConnectionError: Failed to resolve 'aquariumcompass.com' (NameResolutionError / getaddrinfo failed); 0 Wayback Machine snapshots",
            "fallback_source": "https://huggingface.co/datasets/cboettig/fishbase (FishBase v25.04 Parquet)",
        },
        "missing_report_cleaned": overall_miss.to_dict(orient="records"),
        "missing_report_ornamental": orn_miss.to_dict(orient="records"),
        "sources_summary": cleaned_df.groupby(["Original Dataset Name", "Data Type", "Environment Type"]).size().reset_index(name="rows").to_dict(orient="records"),
    }
    with open(os.path.join(PROC_DIR, "pipeline_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Pipeline complete! Counts:", json.dumps(summary["counts"], indent=2))


if __name__ == "__main__":
    main()
