import os
import zipfile
import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
RAW_DIR = os.path.join("data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def download_file(url, dest_path):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with requests.get(url, headers=HEADERS, stream=True, timeout=60, allow_redirects=True) as r:
        r.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
    print(f"Downloaded: {dest_path} ({os.path.getsize(dest_path)} bytes)")


def download_ds1_attempt():
    ds1_dir = os.path.join(RAW_DIR, "dataset1_aquariumcompass")
    os.makedirs(ds1_dir, exist_ok=True)
    log_path = os.path.join(ds1_dir, "ACCESS_ERROR.txt")
    url = "https://aquariumcompass.com/dataset"
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        with open(os.path.join(ds1_dir, "dataset_page.html"), "wb") as f:
            f.write(r.content)
    except Exception as e:
        msg = f"URL: {url}\nError Type: {type(e).__name__}\nError Details: {e}\n"
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(msg)
        print("DS1 FAILED (logged):", type(e).__name__)


def download_ds2():
    ds2_dir = os.path.join(RAW_DIR, "dataset2_gilthead_seabream")
    os.makedirs(ds2_dir, exist_ok=True)
    meta_url = "https://entrepot.recherche.data.gouv.fr/api/datasets/:persistentId/?persistentId=doi:10.57745/FPSH2T"
    download_file(meta_url, os.path.join(ds2_dir, "dataverse_metadata.json"))

    zip_url = "https://entrepot.recherche.data.gouv.fr/api/access/dataset/:persistentId/?persistentId=doi:10.57745/FPSH2T"
    zip_path = os.path.join(ds2_dir, "dataverse_files.zip")
    download_file(zip_url, zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(os.path.join(ds2_dir, "extracted"))
    print("DS2 extracted files:", os.listdir(os.path.join(ds2_dir, "extracted")))


def download_ds3():
    ds3_dir = os.path.join(RAW_DIR, "dataset3_fwi_india")
    os.makedirs(ds3_dir, exist_ok=True)
    zip_url = "https://github.com/fish-welfare-initiative/fwi-farm-data-india/archive/refs/heads/main.zip"
    zip_path = os.path.join(ds3_dir, "fwi-farm-data-india-main.zip")
    download_file(zip_url, zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(ds3_dir)
    print("DS3 extracted.")


def download_ds4():
    ds4_dir = os.path.join(RAW_DIR, "dataset4_medaid")
    os.makedirs(ds4_dir, exist_ok=True)
    zip_url = "https://amsacta.unibo.it/id/eprint/6821/1/MedAID_WP2_ImprovingZootechnicalPerformance_RawData.zip"
    zip_path = os.path.join(ds4_dir, "MedAID_WP2_ImprovingZootechnicalPerformance_RawData.zip")
    download_file(zip_url, zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(os.path.join(ds4_dir, "extracted"))
    print("DS4 extracted.")


def download_ds5():
    ds5_dir = os.path.join(RAW_DIR, "dataset5_synthetic_databasesample")
    os.makedirs(ds5_dir, exist_ok=True)
    base = "https://database-sample-website.s3.eu-north-1.amazonaws.com/datasets/fish-farm-tank-readings-and-feeding-dataset/v1"
    files = [
        ("csv/feedings.csv", "feedings.csv"),
        ("csv/mortalities.csv", "mortalities.csv"),
        ("csv/readings.csv", "readings.csv"),
        ("csv/species.csv", "species.csv"),
        ("csv/tanks.csv", "tanks.csv"),
        ("fish-farm-tank-readings-and-feeding-dataset.json", "fish-farm-tank-readings-and-feeding-dataset.json"),
    ]
    for rel, local in files:
        download_file(f"{base}/{rel}", os.path.join(ds5_dir, local))


if __name__ == "__main__":
    download_ds1_attempt()
    download_ds2()
    download_ds3()
    download_ds4()
    download_ds5()
