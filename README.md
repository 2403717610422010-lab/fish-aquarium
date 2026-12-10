# Intelligent Aquarium Fish Feeding Management System Using Machine Learning

A working full-stack prototype and scientifically transparent data-engineering pipeline for ornamental aquarium and aquaculture feeding management.

## 1. Public Dataset Sources & Access Audit

| Source | Requested URL | Status | Usage & Notes |
|---|---|---|---|
| **Dataset 1**: Aquarium Compass | `https://aquariumcompass.com/dataset` | **UNREACHABLE** (`NameResolutionError: Failed to resolve 'aquariumcompass.com'`; 0 Wayback snapshots) | Logged in `data/raw/dataset1_aquariumcompass/ACCESS_ERROR.txt`. Not replaced with invented data. |
| **Dataset 1B (Verified Fallback)**: FishBase v25.04 | `https://huggingface.co/datasets/cboettig/fishbase` | **Downloaded** | Sourced 250 genuine freshwater ornamental species-care reference records (no fabricated target labels). |
| **Dataset 2**: SIMTAP Gilthead Seabream | `https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/FPSH2T` | **Downloaded** | Experimental RAS trials on *Sparus aurata* (141 daily tank-feed rows + 538 individual fish rows). |
| **Dataset 3**: FWI Farm Data India | `https://github.com/fish-welfare-initiative/fwi-farm-data-india` | **Downloaded** | 12,431 valid pond water-quality/feeding visits; **1,136 retracted Nellore records excluded**. |
| **Dataset 4**: MedAID Feeding Trials | `https://amsacta.unibo.it/id/eprint/6821/` | **Downloaded** | Tasks 212, 213, 223 (*Sparus aurata*); cross-file duplicate & Task 213 `tank12` physical anomaly handled. |
| **Dataset 5 (Optional)**: Fish Farm Tank Readings | `https://databasesample.com/datasets/fish-farm-tank-readings-and-feeding-dataset` | **Downloaded (Testing Only)** | 200 simulated tank-day rows isolated in `synthetic_testing_dataset.csv`; excluded from scientific ML. |

## 2. Project Structure

```text
fish/
├── app.py                              # Flask web application (9 pages + downloads)
├── requirements.txt
├── database/
│   ├── schema.sql                      # SQLite schema
│   ├── db.py                           # DB initializer & demo seed
│   └── aquarium.db                     # Auto-created SQLite database
├── services/
│   └── recommender.py                  # Validated Food-Fish ML + Ornamental Care Guidelines
├── scripts/
│   ├── download_datasets.py            # Downloads raw public datasets
│   ├── preprocess_pipeline.py          # Cleans, standardizes, reconciles & exports CSV/XLSX/PDF
│   ├── train_models.py                 # Trains & evaluates ML models (GroupShuffleSplit)
│   └── test_app_e2e.py                 # Automated end-to-end test suite
├── data/
│   ├── raw/                            # Original preserved source datasets
│   └── processed/                      # Cleaned CSVs, template, Excel reports, PDF report
├── models/                             # Saved joblib models & model_evaluation.json
├── static/                             # CSS and SVG fish species illustrations
└── templates/                          # Bootstrap 5 + Chart.js HTML templates
```

## 3. Setup & Execution

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Data Collection, Preprocessing & ML Training
```bash
python scripts/download_datasets.py
python scripts/preprocess_pipeline.py
python scripts/train_models.py
```

### Run the Web Application
```bash
python app.py
```
Open `http://127.0.0.1:5000` in your browser and use **Quick Demo Login (`demo` / `aqua2026`)** or register a new account.

## 4. Machine Learning Transparency

- **Model A (Growth-Based Feed Quantity Regression)**: Trained on **3,466** genuine food-fish records (`FWI Farm Data India` + `SIMTAP`) using pond/tank-aware `GroupShuffleSplit` (80/20, 204 train groups / 52 unseen test groups). Best model: **Random Forest Regression** (`MAE = 176,314.76 g/day`, `RMSE = 273,241.64 g/day`, `R² = 0.6927`). Strictly flagged as **Food-Fish Only — Not Validated for Ornamental Fish**.
- **Model B (Feeding Frequency Classification)**: Honestly reported as **`DATA_INSUFFICIENT`** because all 36 genuine labeled non-synthetic rows belong to a single class (`2 times/day`). The application uses species- and stage-specific ornamental feeding frequency guidelines instead of training on fabricated targets.
