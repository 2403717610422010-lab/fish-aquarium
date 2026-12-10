import os
import re
import pandas as pd
import numpy as np

print("=== 1. FISHBASE PARQUET INSPECTION ===")
fb_dir = os.path.join("data", "raw", "dataset1_fishbase_ornamental")
species = pd.read_parquet(os.path.join(fb_dir, "species.parquet"))
stocks = pd.read_parquet(os.path.join(fb_dir, "stocks.parquet"))
ecology = pd.read_parquet(os.path.join(fb_dir, "ecology.parquet"))
aquarium = pd.read_parquet(os.path.join(fb_dir, "aquarium.parquet"))
comnames = pd.read_parquet(os.path.join(fb_dir, "comnames.parquet"))

print("species cols:", list(species.columns))
print("stocks cols:", list(stocks.columns))
print("ecology cols:", list(ecology.columns))
print("aquarium cols:", list(aquarium.columns))

target_sci = [
    ("Goldfish", "Carassius auratus"),
    ("Guppy", "Poecilia reticulata"),
    ("Betta", "Betta splendens"),
    ("Molly", "Poecilia sphenops"),
    ("Koi", "Cyprinus carpio"),
    ("Angelfish", "Pterophyllum scalare"),
    ("Neon Tetra", "Paracheirodon innesi"),
    ("Cardinal Tetra", "Paracheirodon axelrodi"),
    ("Zebra Danio", "Danio rerio"),
    ("Platy", "Xiphophorus maculatus"),
    ("Swordtail", "Xiphophorus hellerii"),
    ("Discus", "Symphysodon aequifasciatus"),
    ("Oscar", "Astronotus ocellatus"),
    ("Harlequin Rasbora", "Trigonostigma heteromorpha"),
    ("Bronze Corydoras", "Corydoras aeneus"),
    ("Dwarf Gourami", "Trichogaster lalius"),
    ("Tiger Barb", "Puntigrus tetrazona"),
    ("Cherry Barb", "Puntius titteya"),
    ("Bristlenose Pleco", "Ancistrus cirrhosus"),
    ("Pearl Gourami", "Trichopodus leerii"),
]

species["SciName"] = species["Genus"].astype(str) + " " + species["Species"].astype(str)
for cname, sci in target_sci:
    sp_row = species[species["SciName"] == sci]
    if sp_row.empty:
        print(f"  MISSING in FishBase species: {cname} ({sci})")
        continue
    code = int(sp_row.iloc[0]["SpecCode"])
    st_row = stocks[stocks["SpecCode"] == code]
    ec_row = ecology[ecology["SpecCode"] == code]
    aq_row = aquarium[aquarium["SpecCode"] == code]
    t_min = st_row["TempMin"].dropna().tolist()[:2] if not st_row.empty else []
    t_max = st_row["TempMax"].dropna().tolist()[:2] if not st_row.empty else []
    ph_min = st_row["pHMin"].dropna().tolist()[:2] if not st_row.empty else []
    ph_max = st_row["pHMax"].dropna().tolist()[:2] if not st_row.empty else []
    length = sp_row.iloc[0].get("Length")
    aq_flag = sp_row.iloc[0].get("Aquarium")
    feeding_type = ec_row.iloc[0].get("FeedingType") if not ec_row.empty else None
    schooling = ec_row.iloc[0].get("Schooling") if not ec_row.empty else None
    print(f"  {cname} ({sci}, SpecCode={code}): Length={length}cm, Aq={aq_flag}, T={t_min}-{t_max}, pH={ph_min}-{ph_max}, FeedingType={feeding_type}, Schooling={schooling}, aq_rows={len(aq_row)}")

print("\nTotal FishBase Freshwater species with Aquarium flag:", len(species[(species["Fresh"] == -1) | (species["Fresh"] == 1) & species["Aquarium"].notna()]))
print("Species Aquarium unique values:", species["Aquarium"].dropna().unique().tolist())

print("\n=== 2. DS2: GILTHEAD SEABREAM DETAILS ===")
ds2_dir = os.path.join("data", "raw", "dataset2_gilthead_seabream", "extracted")
df2_ind = pd.read_csv(os.path.join(ds2_dir, "1-2019 SIMTAP data fish individual.tab"), sep="\t")
df2_grp = pd.read_csv(os.path.join(ds2_dir, "2-2019 SIMTAP data fish group.tab"), sep="\t")
df2_feed = pd.read_csv(os.path.join(ds2_dir, "3-2019 SIMTAP quantities of feed delivered.tab"), sep="\t")
print("df2_ind treatments:", df2_ind["treatment"].value_counts(dropna=False).to_dict(), "dates:", pd.to_datetime(df2_ind["date"], unit="D", origin="1899-12-30").dt.strftime("%Y-%m-%d").unique().tolist())
print("df2_grp treatments:", df2_grp["treatment"].value_counts(dropna=False).to_dict(), "dates:", pd.to_datetime(df2_grp["date"], unit="D", origin="1899-12-30").dt.strftime("%Y-%m-%d").unique().tolist())
print("df2_feed shape:", df2_feed.shape, "treatments:", df2_feed["treatment"].value_counts(dropna=False).to_dict())
print(df2_feed.groupby("treatment")[["Formulatedfeeddelivered(g)", "Fleshofmusseldelivered(g)"]].describe())

print("\n=== 3. DS3: FWI INDIA DETAILS ===")
fwi_data = os.path.join("data", "raw", "dataset3_fwi_india", "fwi-farm-data-india-main", "data")
wq = pd.read_csv(os.path.join(fwi_data, "water_quality.csv"), low_memory=False)
ep = pd.read_csv(os.path.join(fwi_data, "enrolled_ponds.csv"), low_memory=False)
sh = pd.read_csv(os.path.join(fwi_data, "stocking_harvest.csv"), low_memory=False)
print("wq shape:", wq.shape)
print("wq non-null counts key cols:")
for c in ["DO (mg/L)", "pH", "Temp (in °C)", "Ammonia—TAN (NH3-N) (mg/L)", "Ammonia—TAN (NH3) (mg/L)", "Ammonia—NH3 (mg/L)", "Feed amount (kg)", "Stocking density (per acre)", "Species", "Weight"]:
    print(f"  {c}: {wq[c].notna().sum()} ({wq[c].notna().mean()*100:.1f}%)")
print("wq Species top 10:", wq["Species"].value_counts(dropna=False).head(10).to_dict())
print("ep Feed type:", ep["Feed type"].value_counts(dropna=False).to_dict())
print("sh Type:", sh["Type"].value_counts(dropna=False).to_dict())
print("sh Lifecycle:", sh["Lifecycle"].value_counts(dropna=False).to_dict())

print("\n=== 4. DS5: SYNTHETIC DETAILS ===")
ds5_dir = os.path.join("data", "raw", "dataset5_synthetic_databasesample")
sp5 = pd.read_csv(os.path.join(ds5_dir, "species.csv"))
tk5 = pd.read_csv(os.path.join(ds5_dir, "tanks.csv"))
fd5 = pd.read_csv(os.path.join(ds5_dir, "feedings.csv"))
rd5 = pd.read_csv(os.path.join(ds5_dir, "readings.csv"))
print("species.csv:\n", sp5.to_string())
print("tanks.csv:\n", tk5.to_string())
print("feedings.csv date range:", fd5["fed_at"].min(), "->", fd5["fed_at"].max(), "per tank counts:", fd5["tank_id"].value_counts().to_dict())
print("readings.csv date range:", rd5["reading_at"].min(), "->", rd5["reading_at"].max(), "per tank counts:", rd5["tank_id"].value_counts().to_dict())
