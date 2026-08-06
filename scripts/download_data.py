"""Download the UCI Online Retail II dataset into data/raw/.

Run from the project root:
    python src/download_data.py
"""

import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
ZIP_PATH = RAW_DIR / "online_retail_ii.zip"
XLSX_PATH = RAW_DIR / "online_retail_II.xlsx"


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if XLSX_PATH.exists():
        print(f"Already downloaded: {XLSX_PATH}")
        return

    print(f"Downloading {URL}")
    urllib.request.urlretrieve(URL, ZIP_PATH)
    print(f"Saved {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1e6:.1f} MB)")

    with zipfile.ZipFile(ZIP_PATH) as z:
        z.extractall(RAW_DIR)
    print(f"Extracted to {XLSX_PATH}")


if __name__ == "__main__":
    main()
