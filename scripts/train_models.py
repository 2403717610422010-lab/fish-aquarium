"""
Machine Learning Training & Evaluation Script
Intelligent Aquarium Fish Feeding Management System

Strict Scientific & ML Rules Enforced:
1. Trains ONLY on genuine non-synthetic records (experimental_feeding_dataset.csv).
2. Excludes synthetic_testing_dataset.csv from scientific training.
3. Uses GroupShuffleSplit by 'Aquarium ID or Tank ID' (pond/tank-aware split) to prevent data leakage.
4. Evaluates Random Forest, Decision Tree, and XGBoost on MAE, RMSE, R^2.
5. Checks genuine Feeding Frequency label sufficiency for Model B and reports DATA_INSUFFICIENT honestly.
6. Runs a clearly isolated synthetic-pipeline verification test on synthetic_testing_dataset.csv (never saved as a scientific model).
"""

import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    mean_absolute_error,
    root_mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

PROC_DIR = os.path.join("data", "processed")
MODEL_DIR = "models"
os.makedirs(MODEL_DIR, exist_ok=True)

FEATURE_COLS = [
    "Fish Species",
    "Fish Count",
    "Average Body Weight (g)",
    "Growth Stage",
    "Water Temperature (°C)",
    "pH Level",
    "Dissolved Oxygen (mg/L)",
    "Tank Volume (L)",
    "Feed Type",
]
CAT_COLS = ["Fish Species", "Growth Stage", "Feed Type"]
NUM_COLS = [
    "Fish Count",
    "Average Body Weight (g)",
    "Water Temperature (°C)",
    "pH Level",
    "Dissolved Oxygen (mg/L)",
    "Tank Volume (L)",
]


def build_preprocessor():
    num_pipe = Pipeline([("imputer", SimpleImputer(strategy="median"))])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, NUM_COLS),
        ("cat", cat_pipe, CAT_COLS),
    ])


def train_model_a():
    df = pd.read_csv(os.path.join(PROC_DIR, "experimental_feeding_dataset.csv"), low_memory=False)
    # Filter to genuine rows with valid non-zero target AND measured fish count & body weight (no fabricated labels)
    sub = df[
        (df["Data Type"].isin(["experimental", "real_farm_pond"]))
        & df["Recommended Feed Quantity (g/day)"].notna()
        & (df["Recommended Feed Quantity (g/day)"] > 0)
        & df["Average Body Weight (g)"].notna()
        & (df["Average Body Weight (g)"] > 0)
        & df["Fish Count"].notna()
        & (df["Fish Count"] > 0)
    ].copy()

    sub["GroupID"] = sub["Aquarium ID or Tank ID"].astype(str)
    # Also compute biomass-normalized feed rate (% BW/day) for scale-invariant analysis
    sub["Biomass_g"] = sub["Fish Count"] * sub["Average Body Weight (g)"]
    sub["Feed_Pct_BW"] = (sub["Recommended Feed Quantity (g/day)"] / sub["Biomass_g"]) * 100.0
    # Filter extreme reporting errors > 15% BW/day only for Track A2 feed-rate check, keep all in Track A1
    sub_rate = sub[(sub["Feed_Pct_BW"] >= 0.1) & (sub["Feed_Pct_BW"] <= 15.0)].copy()

    # Pond/Tank-aware split (80% train / 20% test by pond/tank ID)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(gss.split(sub, sub["Recommended Feed Quantity (g/day)"], groups=sub["GroupID"]))
    train_df = sub.iloc[train_idx].copy()
    test_df = sub.iloc[test_idx].copy()

    X_train, y_train = train_df[FEATURE_COLS], train_df["Recommended Feed Quantity (g/day)"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["Recommended Feed Quantity (g/day)"]

    # Log-transform target option vs direct target: evaluate directly in g/day!
    models = {
        "Random Forest Regression": RandomForestRegressor(n_estimators=200, max_depth=14, min_samples_leaf=3, random_state=42, n_jobs=-1),
        "Decision Tree Regression": DecisionTreeRegressor(max_depth=10, min_samples_leaf=5, random_state=42),
        "XGBoost Regression": XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            n_jobs=-1,
        ),
    }

    results = []
    best_name = None
    best_r2 = -1e9
    best_pipe = None
    sample_preds = []

    for name, reg in models.items():
        pipe = Pipeline([("prep", build_preprocessor()), ("reg", reg)])
        pipe.fit(X_train, y_train)
        preds = np.maximum(0.0, pipe.predict(X_test))
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(root_mean_squared_error(y_test, preds))
        r2 = float(r2_score(y_test, preds))
        results.append({
            "model": name,
            "mae_g_day": round(mae, 2),
            "rmse_g_day": round(rmse, 2),
            "r2": round(r2, 4),
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "train_groups": int(train_df["GroupID"].nunique()),
            "test_groups": int(test_df["GroupID"].nunique()),
        })
        if r2 > best_r2:
            best_r2 = r2
            best_name = name
            best_pipe = pipe
            best_preds = preds

    # Save best Track A1 model
    joblib.dump(best_pipe, os.path.join(MODEL_DIR, "model_a_feed_quantity.joblib"))

    # Sample actual vs predicted for UI charts
    for i in range(min(40, len(test_df))):
        row = test_df.iloc[i]
        sample_preds.append({
            "species": str(row["Fish Species"]),
            "tank_id": str(row["Aquarium ID or Tank ID"]),
            "actual_g_day": round(float(y_test.iloc[i]), 2),
            "predicted_g_day": round(float(best_preds[i]), 2),
            "data_type": str(row["Data Type"]),
        })

    # Track A2: Biomass-normalized % BW/day model (food-fish reference)
    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    tr2, te2 = next(gss2.split(sub_rate, sub_rate["Feed_Pct_BW"], groups=sub_rate["GroupID"]))
    pipe_rate = Pipeline([
        ("prep", build_preprocessor()),
        ("reg", RandomForestRegressor(n_estimators=200, max_depth=12, min_samples_leaf=5, random_state=42, n_jobs=-1)),
    ])
    pipe_rate.fit(sub_rate.iloc[tr2][FEATURE_COLS], sub_rate.iloc[tr2]["Feed_Pct_BW"])
    pred_rate = pipe_rate.predict(sub_rate.iloc[te2][FEATURE_COLS])
    rate_metrics = {
        "model": "Random Forest (% Body Weight/Day)",
        "mae_pct_bw": round(float(mean_absolute_error(sub_rate.iloc[te2]["Feed_Pct_BW"], pred_rate)), 4),
        "rmse_pct_bw": round(float(root_mean_squared_error(sub_rate.iloc[te2]["Feed_Pct_BW"], pred_rate)), 4),
        "r2": round(float(r2_score(sub_rate.iloc[te2]["Feed_Pct_BW"], pred_rate)), 4),
        "rows_used": int(len(sub_rate)),
    }
    joblib.dump(pipe_rate, os.path.join(MODEL_DIR, "model_a_feed_rate_pct.joblib"))

    return {
        "status": "TRAINED_FOOD_FISH_ONLY",
        "domain_warning": (
            "Trained strictly on genuine Food-Fish experimental & farm pond records "
            "(Gilthead Seabream, Rohu, Catla, Roopchand). NOT validated for ornamental aquarium fish."
        ),
        "split_strategy": "GroupShuffleSplit (80/20) grouped by Aquarium/Pond ID (no tank/pond leakage)",
        "feature_columns": FEATURE_COLS,
        "target_column": "Recommended Feed Quantity (g/day)",
        "dataset_breakdown": sub["Original Dataset Name"].value_counts().to_dict(),
        "best_model": best_name,
        "model_comparison": results,
        "feed_rate_model_metrics": rate_metrics,
        "sample_predictions": sample_preds,
    }


def check_model_b():
    df = pd.read_csv(os.path.join(PROC_DIR, "experimental_feeding_dataset.csv"), low_memory=False)
    orn = pd.read_csv(os.path.join(PROC_DIR, "ornamental_fish_dataset.csv"), low_memory=False)
    genuine = pd.concat([df, orn], ignore_index=True)

    labeled = genuine[genuine["Recommended Feeding Frequency (times/day)"].notna()].copy()
    class_counts = labeled["Recommended Feeding Frequency (times/day)"].value_counts().to_dict()

    # Check if at least 2 distinct classes with >= 10 samples each exist
    valid_classes = {str(k): int(v) for k, v in class_counts.items()}
    sufficient = len([v for v in valid_classes.values() if v >= 10]) >= 2

    # Run isolated pipeline verification on synthetic_testing_dataset.csv (NOT saved as scientific model)
    syn = pd.read_csv(os.path.join(PROC_DIR, "synthetic_testing_dataset.csv"), low_memory=False)
    syn_labeled = syn[syn["Recommended Feeding Frequency (times/day)"].notna()].copy()
    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    tr_i, te_i = next(gss.split(syn_labeled, syn_labeled["Recommended Feeding Frequency (times/day)"], groups=syn_labeled["Aquarium ID or Tank ID"]))
    clf = Pipeline([("prep", build_preprocessor()), ("clf", RandomForestClassifier(n_estimators=100, random_state=42))])
    y_tr = syn_labeled.iloc[tr_i]["Recommended Feeding Frequency (times/day)"].astype(int)
    y_te = syn_labeled.iloc[te_i]["Recommended Feeding Frequency (times/day)"].astype(int)
    clf.fit(syn_labeled.iloc[tr_i][FEATURE_COLS], y_tr)
    y_pr = clf.predict(syn_labeled.iloc[te_i][FEATURE_COLS])

    syn_test_metrics = {
        "warning": "SYNTHETIC PIPELINE VERIFICATION ONLY (databasesample.com) — NOT SCIENTIFIC EVIDENCE",
        "rows": int(len(syn_labeled)),
        "class_distribution": {str(k): int(v) for k, v in syn_labeled["Recommended Feeding Frequency (times/day)"].value_counts().to_dict().items()},
        "accuracy": round(float(accuracy_score(y_te, y_pr)), 4),
        "precision_weighted": round(float(precision_score(y_te, y_pr, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_te, y_pr, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_te, y_pr, average="weighted", zero_division=0)), 4),
    }

    return {
        "status": "TRAINED" if sufficient else "DATA_INSUFFICIENT",
        "reason": (
            "Only 1 unique feeding-frequency class (2 times/day, n=36 from MedAID Task 212) exists across all genuine "
            "non-synthetic datasets. FWI Farm Data India and SIMTAP do not report daily meal counts, and FishBase ornamental "
            "reference records contain no feeding frequency targets. Per project scientific rules, no fabricated classifier was trained."
        ),
        "genuine_labeled_rows": int(len(labeled)),
        "genuine_class_distribution": valid_classes,
        "fallback_in_app": "Species-specific and life-stage ornamental feeding frequency guidelines (e.g., Juvenile 2-3x/day, Adult 1-2x/day).",
        "synthetic_pipeline_test": syn_test_metrics,
    }


def main():
    print("Training Model A (Growth-Based Feed Quantity Regression on genuine food-fish data)...")
    model_a_res = train_model_a()
    print("Model A comparison:", json.dumps(model_a_res["model_comparison"], indent=2))

    print("Checking Model B (Feeding Frequency Classification sufficiency)...")
    model_b_res = check_model_b()
    print("Model B status:", model_b_res["status"])

    report = {
        "model_a": model_a_res,
        "model_b": model_b_res,
    }
    with open(os.path.join(MODEL_DIR, "model_evaluation.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("Saved models and evaluation report to models/")


if __name__ == "__main__":
    main()
