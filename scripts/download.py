"""Download the official Statbel inputs used by the project."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlretrieve


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SOURCES = {
    "FR_immo_statbel_annee.xlsx": (
        "https://statbel.fgov.be/sites/default/files/files/documents/"
        "Bouwen%20%26%20wonen/2.1%20Vastgoedprijzen/NM/FR_immo_statbel_annee.xlsx"
    ),
    "TU_COM_REFNIS-20250101.zip": (
        "https://statbel.fgov.be/sites/default/files/files/opendata/"
        "REFNIS%20code/TU_COM_REFNIS-20250101.zip"
    ),
    "statistical_sectors_3812_20260101.geojson.zip": (
        "https://statbel.fgov.be/sites/default/files/files/opendata/"
        "Statistische%20sectoren/sh_statbel_statistical_sectors_3812_20260101.geojson.zip"
    ),
}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for filename, url in SOURCES.items():
        destination = RAW / filename
        print(f"Downloading {filename}")
        urlretrieve(url, destination)
        print(f"  saved {destination} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
