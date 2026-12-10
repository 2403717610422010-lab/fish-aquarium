import json
import re
import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

def check_wayback(url):
    print(f"=== Wayback check for {url} ===")
    try:
        r = requests.get(f"https://archive.org/wayback/available?url={url}", headers=HEADERS, timeout=15)
        print("Wayback status:", r.status_code, r.text[:400])
    except Exception as e:
        print("Wayback error:", e)

def inspect_ds2():
    print("\n=== DS2: Gilthead Seabream (Dataverse) ===")
    url = "https://entrepot.recherche.data.gouv.fr/api/datasets/:persistentId/?persistentId=doi:10.57745/FPSH2T"
    r = requests.get(url, headers=HEADERS, timeout=30)
    print("Status:", r.status_code)
    if r.status_code == 200:
        d = r.json()
        files = d.get("data", {}).get("latestVersion", {}).get("files", [])
        for f in files:
            df = f.get("dataFile", {})
            print(f"  id={df.get('id')} name={df.get('filename')} size={df.get('filesize')} type={df.get('contentType')}")

def inspect_ds3():
    print("\n=== DS3: FWI Farm Data India (GitHub) ===")
    url = "https://api.github.com/repos/fish-welfare-initiative/fwi-farm-data-india/contents"
    r = requests.get(url, headers=HEADERS, timeout=30)
    print("Status:", r.status_code)
    if r.status_code == 200:
        for item in r.json():
            print(f"  {item.get('type')}: {item.get('name')} ({item.get('size')})")

def inspect_ds4():
    print("\n=== DS4: MedAID Amsacta ===")
    url = "https://amsacta.unibo.it/id/eprint/6821/"
    r = requests.get(url, headers=HEADERS, timeout=30)
    print("Status:", r.status_code)
    links = set(re.findall(r'href=["\']([^"\']+)["\']', r.text))
    for l in sorted(links):
        if any(k in l.lower() for k in [".zip", ".csv", ".xlsx", ".xls", ".json", ".txt", "6821/"]):
            print("  link:", l)

def inspect_ds5():
    print("\n=== DS5: databasesample ===")
    url = "https://databasesample.com/datasets/fish-farm-tank-readings-and-feeding-dataset"
    r = requests.get(url, headers=HEADERS, timeout=30)
    print("Status:", r.status_code)
    links = set(re.findall(r'href=["\']([^"\']+)["\']', r.text))
    for l in sorted(links):
        if any(k in l.lower() for k in [".zip", ".csv", ".xlsx", ".json", "download", "dataset", "fish"]):
            print("  link:", l)

if __name__ == "__main__":
    check_wayback("https://aquariumcompass.com/dataset")
    inspect_ds2()
    inspect_ds3()
    inspect_ds4()
    inspect_ds5()
