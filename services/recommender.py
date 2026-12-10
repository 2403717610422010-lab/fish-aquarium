"""
Growth-Based & Personalized Fish Feed Recommendation Service.

Strictly separates:
1. Validated Food-Fish ML Model A (Random Forest Regression trained on FWI + SIMTAP).
2. Ornamental Fish Care-Guideline Calculation grounded in FishBase v25.04 species parameters
   (since genuine ornamental feeding-quantity & frequency ML datasets are publicly unavailable).
"""

import json
import os
import joblib
import pandas as pd

PROC_DIR = os.path.join("data", "processed")
MODEL_DIR = "models"

FOOD_FISH_TRAINED_SPECIES = {
    "Gilthead Seabream",
    "Rohu",
    "Catla",
    "Catla-Rohu Polyculture",
    "Catla-Rohu-Roopchand Polyculture",
    "Catla-Rohu-Grass Carp Polyculture",
    "Roopchand (Pacu)",
    "Grass Carp",
    "Common Carp",
}

# Ornamental feeding rate (% body weight per day) by growth stage and species metabolism
STAGE_PCT_BW = {
    "Fry": 5.0,
    "Fingerling": 3.5,
    "Juvenile": 2.8,
    "Young Adult": 2.0,
    "Adult": 1.5,
    "Senior": 1.0,
}

# Species-specific feeding profile overrides grounded in ornamental husbandry literature
ORNAMENTAL_PROFILES = {
    "Goldfish": {
        "protein_ideal": (28, 36),
        "pellet_type": "Sinking Pellets or Gel Food (prevents swim-bladder air gulping)",
        "pellet_mm_small": 1.0,
        "pellet_mm_large": 2.5,
        "freq_adult": 2,
        "freq_juv": 3,
        "bw_factor": 1.0,
        "image": "goldfish.svg",
    },
    "Koi": {
        "protein_ideal": (30, 38),
        "pellet_type": "Floating Wheat-Germ / Pond Pellets (seasonally adjusted)",
        "pellet_mm_small": 2.0,
        "pellet_mm_large": 4.0,
        "freq_adult": 2,
        "freq_juv": 3,
        "bw_factor": 1.05,
        "image": "koi.svg",
    },
    "Betta": {
        "protein_ideal": (40, 50),
        "pellet_type": "Floating Micro-Pellets (insect/fish-meal rich, insectivore)",
        "pellet_mm_small": 0.8,
        "pellet_mm_large": 1.2,
        "freq_adult": 2,
        "freq_juv": 2,
        "bw_factor": 0.9,
        "image": "betta.svg",
    },
    "Guppy": {
        "protein_ideal": (36, 44),
        "pellet_type": "Crushed Tropical Flakes & Micro-Granules",
        "pellet_mm_small": 0.5,
        "pellet_mm_large": 0.8,
        "freq_adult": 2,
        "freq_juv": 3,
        "bw_factor": 1.15,
        "image": "guppy.svg",
    },
    "Molly": {
        "protein_ideal": (30, 38),
        "pellet_type": "Spirulina-Rich Omnivore Flakes & Plant Wafers",
        "pellet_mm_small": 0.8,
        "pellet_mm_large": 1.2,
        "freq_adult": 2,
        "freq_juv": 3,
        "bw_factor": 1.0,
        "image": "molly.svg",
    },
    "Angelfish": {
        "protein_ideal": (38, 46),
        "pellet_type": "Slow-Sinking Tropical Pellets & Flakes",
        "pellet_mm_small": 1.0,
        "pellet_mm_large": 1.8,
        "freq_adult": 2,
        "freq_juv": 3,
        "bw_factor": 1.0,
        "image": "angelfish.svg",
    },
    "Neon Tetra": {
        "protein_ideal": (38, 45),
        "pellet_type": "Fine Micro-Granules or Crushed Flakes (mid-water feeder)",
        "pellet_mm_small": 0.3,
        "pellet_mm_large": 0.5,
        "freq_adult": 2,
        "freq_juv": 2,
        "bw_factor": 1.2,
        "image": "neon_tetra.svg",
    },
}


class FeedRecommender:
    def __init__(self):
        with open(os.path.join(PROC_DIR, "ornamental_species_reference.json"), "r", encoding="utf-8") as f:
            refs = json.load(f)
        self.species_refs = {r["common_name"]: r for r in refs}
        self.all_ornamental_list = sorted(
            refs, key=lambda x: (not x.get("is_core_ornamental", False), x["common_name"])
        )

        with open(os.path.join(MODEL_DIR, "model_evaluation.json"), "r", encoding="utf-8") as f:
            self.eval_report = json.load(f)

        self.model_a = joblib.load(os.path.join(MODEL_DIR, "model_a_feed_quantity.joblib"))
        self.model_a_rate = joblib.load(os.path.join(MODEL_DIR, "model_a_feed_rate_pct.joblib"))

    def get_species_reference(self, species_name):
        return self.species_refs.get(species_name)

    def get_species_image(self, species_name):
        prof = ORNAMENTAL_PROFILES.get(species_name)
        return prof["image"] if prof else "generic_fish.svg"

    def recommend(self, params):
        species = params.get("species_name", "Goldfish")
        count = max(1, int(params.get("fish_count", 1)))
        avg_wt_g = max(0.05, float(params.get("avg_body_weight_g", 10.0)))
        avg_len_cm = float(params.get("avg_length_cm", 5.0))
        growth_stage = params.get("growth_stage", "Adult")
        temp_c = float(params.get("water_temp_c", 24.0))
        ph = float(params.get("ph_level", 7.2))
        do_mg_l = float(params.get("dissolved_oxygen_mg_l", 7.5))
        ammonia_mg_l = float(params.get("ammonia_mg_l", 0.0))
        tank_vol_l = max(1.0, float(params.get("tank_volume_l", 60.0)))
        feed_type = params.get("feed_type", "Omnivorous Flakes")
        protein_pct = float(params.get("feed_protein_pct", 38.0))
        health_status = params.get("health_status", "Healthy")

        total_biomass_g = count * avg_wt_g
        ref = self.get_species_reference(species)
        warnings = []
        notes = []

        # Water quality & husbandry safety checks
        if ammonia_mg_l > 0.05:
            warnings.append(
                f"Elevated Ammonia ({ammonia_mg_l:.2f} mg/L > 0.05 mg/L): Reduce feeding by 50% and perform a partial water change."
            )
        if do_mg_l < 5.0:
            warnings.append(
                f"Low Dissolved Oxygen ({do_mg_l:.1f} mg/L < 5.0 mg/L): Increase aeration and feed lightly until DO recovers."
            )

        # Check FishBase environmental bounds if ornamental reference exists
        temp_factor = 1.0
        if ref:
            tmin, tmax = ref.get("temp_min_c"), ref.get("temp_max_c")
            pmin, pmax = ref.get("ph_min"), ref.get("ph_max")
            min_vol = ref.get("min_tank_volume_l")
            if tmin is not None and tmax is not None:
                tmid = (tmin + tmax) / 2.0
                if temp_c < tmin:
                    warnings.append(f"Water temperature ({temp_c}°C) is below FishBase min ({tmin}°C) for {species}. Metabolism is reduced.")
                    temp_factor = 0.75
                elif temp_c > tmax:
                    warnings.append(f"Water temperature ({temp_c}°C) exceeds FishBase max ({tmax}°C) for {species}. Risk of thermal stress.")
                    temp_factor = 0.85
                else:
                    # Mild Q10-inspired metabolic scaling within safe zone (0.9 to 1.1)
                    temp_factor = max(0.85, min(1.15, 1.0 + (temp_c - tmid) * 0.02))
            if pmin is not None and pmax is not None and (ph < pmin or ph > pmax):
                warnings.append(f"pH ({ph:.1f}) is outside FishBase range ({pmin:.1f}-{pmax:.1f}) for {species}.")
            if min_vol and tank_vol_l < min_vol:
                warnings.append(f"Tank volume ({tank_vol_l:.0f} L) is below recommended minimum ({min_vol:.0f} L) for {species}.")

        # Health adjustment
        health_factor = 1.0
        if health_status and health_status.lower() in ("stressed", "sick", "recovering", "lethargic"):
            health_factor = 0.65
            warnings.append(f"Fish health status is '{health_status}': Feeding quantity reduced to 65% to minimize digestive & water-quality stress.")

        # Case 1: Food-fish species within Model A validated domain
        if species in FOOD_FISH_TRAINED_SPECIES:
            X = pd.DataFrame([{
                "Fish Species": species,
                "Fish Count": count,
                "Average Body Weight (g)": avg_wt_g,
                "Growth Stage": growth_stage,
                "Water Temperature (°C)": temp_c,
                "pH Level": ph,
                "Dissolved Oxygen (mg/L)": do_mg_l,
                "Tank Volume (L)": tank_vol_l,
                "Feed Type": feed_type,
            }])
            ml_qty = max(0.1, float(self.model_a.predict(X)[0]))
            ml_rate = max(0.2, float(self.model_a_rate.predict(X)[0]))
            # Use direct ML prediction if biomass is in pond/trial scale, or rate-scaled if small RAS batch
            if total_biomass_g < 1000.0:
                rec_qty = round(total_biomass_g * (ml_rate / 100.0), 2)
                basis = "Model A (% Body Weight/Day RF) scaled for small tank biomass (direct pond RF cannot extrapolate below training batch sizes)"
            else:
                rec_qty = round(ml_qty, 2)
                basis = "Model A: Random Forest Regression (Validated on Food-Fish Datasets: FWI + SIMTAP)"

            return {
                "species_name": species,
                "scientific_name": ref["scientific_name"] if ref else species,
                "domain_category": "Food-Fish (ML Validated)",
                "ml_validation_status": "VALIDATED_FOOD_FISH",
                "recommended_qty_g_day": rec_qty,
                "recommended_frequency": 2,
                "per_session_qty_g": round(rec_qty / 2.0, 2),
                "feed_rate_pct_bw": round((rec_qty / total_biomass_g) * 100.0, 2),
                "total_biomass_g": round(total_biomass_g, 2),
                "suggested_feed_type": feed_type,
                "suggested_pellet_mm": 3.0 if avg_wt_g > 50 else 1.5,
                "protein_target_pct": "32-44%",
                "basis": basis,
                "confidence_note": "Food-fish Model A test-set R² = 0.6927 (GroupShuffleSplit). Model B frequency classifier is DATA_INSUFFICIENT (defaulting to 2x/day per MedAID protocol).",
                "warnings": warnings,
                "notes": notes,
                "fishbase_ref": ref,
                "image": self.get_species_image(species),
            }

        # Case 2: Ornamental Aquarium Species (Honest Guideline-Based + Cross-Domain Reference)
        base_pct = STAGE_PCT_BW.get(growth_stage, 1.5)
        prof = ORNAMENTAL_PROFILES.get(species)
        bw_factor = prof["bw_factor"] if prof else 1.0

        # Ammonia & DO conservative moderation
        wq_factor = 0.5 if ammonia_mg_l > 0.05 else (0.75 if do_mg_l < 5.0 else 1.0)
        adj_pct = base_pct * bw_factor * temp_factor * health_factor * wq_factor

        # Protein density slight adjustment (higher protein feed requires slightly lower bulk mass)
        if protein_pct >= 42:
            adj_pct *= 0.95
        elif protein_pct <= 30:
            adj_pct *= 1.05

        rec_qty = round(max(0.02, total_biomass_g * (adj_pct / 100.0)), 2)

        # Frequency recommendation (Rule-based because genuine Model B is DATA_INSUFFICIENT)
        is_young = growth_stage.lower() in ("fry", "fingerling", "juvenile")
        if prof:
            freq = prof["freq_juv"] if is_young else prof["freq_adult"]
            pellet_type = prof["pellet_type"]
            pellet_mm = prof["pellet_mm_small"] if avg_len_cm < 6.0 else prof["pellet_mm_large"]
            prot_lo, prot_hi = prof["protein_ideal"]
        else:
            freq = 3 if growth_stage.lower() in ("fry", "fingerling") else 2
            ft_fb = (ref.get("feeding_type") or "") if ref else ""
            if "predator" in ft_fb.lower():
                pellet_type = "High-Protein Carnivore Pellets / Frozen-Dry Mix"
                prot_lo, prot_hi = 40, 48
            elif "grazing" in ft_fb.lower():
                pellet_type = "Herbivorous Spirulina Flakes & Algae Wafers"
                prot_lo, prot_hi = 28, 36
            else:
                pellet_type = "Balanced Omnivorous Tropical Flakes or Micro-Pellets"
                prot_lo, prot_hi = 34, 42
            pellet_mm = 0.5 if avg_len_cm < 4.0 else (1.0 if avg_len_cm < 10.0 else 2.0)

        if protein_pct < prot_lo or protein_pct > prot_hi:
            notes.append(
                f"Your current feed protein ({protein_pct:.0f}%) is outside the typical {prot_lo}-{prot_hi}% guideline range for {species}."
            )

        # Unvalidated cross-domain food-fish %BW ML comparison (clearly flagged!)
        X_cross = pd.DataFrame([{
            "Fish Species": species,
            "Fish Count": count,
            "Average Body Weight (g)": avg_wt_g,
            "Growth Stage": growth_stage,
            "Water Temperature (°C)": temp_c,
            "pH Level": ph,
            "Dissolved Oxygen (mg/L)": do_mg_l,
            "Tank Volume (L)": tank_vol_l,
            "Feed Type": feed_type,
        }])
        cross_rate_pct = float(self.model_a_rate.predict(X_cross)[0])
        cross_qty_ref = round(total_biomass_g * (cross_rate_pct / 100.0), 2)

        notes.append(
            "Feed only as much as fish consume completely within 2-3 minutes; remove uneaten food to prevent ammonia spikes."
        )

        return {
            "species_name": species,
            "scientific_name": ref["scientific_name"] if ref else "Ornamental Freshwater Species",
            "domain_category": "Ornamental Aquarium Fish (Guideline-Based)",
            "ml_validation_status": "ORNAMENTAL_DATA_GAP_DISCLOSED",
            "recommended_qty_g_day": rec_qty,
            "recommended_frequency": freq,
            "per_session_qty_g": round(rec_qty / freq, 2),
            "feed_rate_pct_bw": round(adj_pct, 2),
            "total_biomass_g": round(total_biomass_g, 2),
            "suggested_feed_type": pellet_type,
            "suggested_pellet_mm": pellet_mm,
            "protein_target_pct": f"{prot_lo}-{prot_hi}%",
            "basis": (
                f"Ornamental Husbandry Nutritional Guidelines ({base_pct:.1f}% BW base for {growth_stage}, "
                f"Temp factor {temp_factor:.2f}x via FishBase v25.04, Health factor {health_factor:.2f}x)"
            ),
            "confidence_note": (
                f"Honest Disclosure: Public datasets lack genuine ornamental feeding-quantity & frequency target labels, "
                f"so food-fish ML Model A is NOT claimed as validated here. (Unvalidated food-fish %BW model reference: "
                f"{cross_rate_pct:.2f}% BW = {cross_qty_ref} g/day). Model B status: DATA_INSUFFICIENT."
            ),
            "warnings": warnings,
            "notes": notes,
            "fishbase_ref": ref,
            "image": self.get_species_image(species),
        }
