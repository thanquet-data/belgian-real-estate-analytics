"""Prepare Statbel data, execute reusable SQLite analyses and build dashboard assets."""

from __future__ import annotations

import argparse
import json
import numbers
import re
import sqlite3
import time
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import plotly


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DERIVED = ROOT / "data" / "derived"
WEB_DATA = ROOT / "docs" / "assets" / "data"
SQL_DIR = ROOT / "sql"
YEARS = list(range(2017, 2026))
COMPARABLE_LONG_TERM_YEARS = list(range(2017, 2025))
PROPERTY_BLOCKS = {
    "closed_semi_closed": (10, "Closed and semi-closed houses"),
    "open": (15, "Open houses"),
    "apartments": (20, "Apartments"),
}


def fix_text(value: object) -> str:
    text = "" if pd.isna(value) else str(value).strip()
    if "Ã" in text or "â" in text:
        try:
            text = text.encode("latin1").decode("utf-8")
        except UnicodeError:
            pass
    return text


def numeric(value: object) -> float | int | None:
    if pd.isna(value):
        return None
    if isinstance(value, numbers.Number):
        number = float(value)
        return int(number) if number.is_integer() else number
    text = fix_text(value).replace(" ", "").replace(".", "")
    if text in {"", "...", "-", "NA", "N/A"} or text.startswith("<"):
        return None
    try:
        number = float(text.replace(",", "."))
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


def read_sheet(path: Path, sheet: str, level: str) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=sheet, header=None, skiprows=3)
    rows: list[dict[str, object]] = []
    for row in raw.itertuples(index=False, name=None):
        if len(row) < 21 or pd.isna(row[0]) or pd.isna(row[2]):
            continue
        year_value = numeric(row[2])
        if year_value is None or int(year_value) not in YEARS:
            continue
        code = str(int(float(row[0]))).zfill(5) if str(row[0]).strip() else ""
        location = fix_text(row[1])
        year = int(year_value)
        for property_type, (start, label) in PROPERTY_BLOCKS.items():
            rows.append(
                {
                    "geo_level": level,
                    "nis_code": code,
                    "location": location,
                    "year": year,
                    "property_type": property_type,
                    "property_label": label,
                    "transactions": numeric(row[start]),
                    "median_price": numeric(row[start + 1]),
                    "q1_price": numeric(row[start + 2]),
                    "q3_price": numeric(row[start + 3]),
                }
            )
    return pd.DataFrame(rows)


def prepare_prices(input_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    municipality = read_sheet(input_path, "Par commune", "municipality")
    regions = read_sheet(input_path, "Par région", "region")
    for frame in (municipality, regions):
        frame["transactions"] = pd.to_numeric(frame["transactions"], errors="coerce").astype("Int64")
        for column in ("median_price", "q1_price", "q3_price"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return municipality, regions


def extract_refnis(zip_path: Path) -> pd.DataFrame:
    target = RAW / "refnis"
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(target)
    txt = next(target.glob("*.txt"))
    refnis = pd.read_csv(txt, sep=";", encoding="latin1", dtype=str)
    refnis.columns = [re.sub(r"[^a-z0-9]+", "_", fix_text(c).lower()).strip("_") for c in refnis.columns]
    return refnis


def build_map_geojson(zip_path: Path, output: Path) -> None:
    target = RAW / "sectors"
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(target)
    source = next(path for path in target.rglob("*.geojson") if path.is_file())
    sectors = gpd.read_file(source)
    municipalities = sectors.dissolve(
        by="cd_munty_refnis", as_index=False, aggfunc={"tx_munty_descr_fr": "first"}
    )
    municipalities = municipalities[["cd_munty_refnis", "tx_munty_descr_fr", "geometry"]]
    municipalities = municipalities.to_crs(4326)
    municipalities["geometry"] = municipalities.geometry.simplify(0.00035, preserve_topology=True)
    municipalities = municipalities.rename(columns={"cd_munty_refnis": "nis_code", "tx_munty_descr_fr": "location"})
    output.parent.mkdir(parents=True, exist_ok=True)
    municipalities.to_file(output, driver="GeoJSON", encoding="utf-8")


def run_sql(prices: pd.DataFrame, regions: pd.DataFrame) -> dict[str, pd.DataFrame]:
    connection = sqlite3.connect(":memory:")
    prices.to_sql("prices", connection, index=False, if_exists="replace")
    regions.to_sql("region_prices", connection, index=False, if_exists="replace")
    outputs: dict[str, pd.DataFrame] = {}
    DERIVED.mkdir(parents=True, exist_ok=True)
    for sql_path in sorted(SQL_DIR.glob("*.sql")):
        query = sql_path.read_text(encoding="utf-8")
        result = pd.read_sql_query(query, connection)
        outputs[sql_path.stem] = result
        result.to_csv(DERIVED / f"{sql_path.stem}.csv", index=False)
    connection.close()
    return outputs


def build_dashboard_data(prices: pd.DataFrame, regions: pd.DataFrame, results: dict[str, pd.DataFrame]) -> None:
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    map_path = WEB_DATA / "municipalities.geojson"
    raw_map = RAW / "statistical_sectors_3812_20260101.geojson.zip"
    if raw_map.exists():
        build_map_geojson(raw_map, map_path)
    map_rows = prices.dropna(subset=["median_price"])[
        ["nis_code", "location", "year", "property_type", "property_label", "median_price", "transactions"]
    ].to_dict("records")
    trend = regions[regions.nis_code.isin({"02000", "03000", "04000", "01000"})].sort_values(["property_type", "year"])
    # Keep every property type in the dashboard payload; the browser selects the
    # top twelve rows after the user chooses a property type.
    ranking = results["02_ranking"]
    wallonia_houses = regions[(regions.location == "REGION WALLONNE") & (regions.property_type == "closed_semi_closed")]
    flanders_apartments = regions[(regions.location == "REGION FLAMANDE") & (regions.property_type == "apartments")]
    top_apartments = ranking[ranking.property_type == "apartments"].sort_values("price_rank").iloc[0]
    def growth(frame: pd.DataFrame) -> float:
        first = float(frame.loc[frame.year == 2017, "median_price"].iloc[0])
        last = float(frame.loc[frame.year == 2024, "median_price"].iloc[0])
        return round(100 * (last / first - 1), 1)

    summary = {
        "years": YEARS,
        "comparable_long_term_years": COMPARABLE_LONG_TERM_YEARS,
        "municipality_rows": int(len(prices)),
        "municipalities_in_latest_reference": int(prices[prices.year == 2025].nis_code.nunique()),
        "property_types": sorted(prices.property_label.unique().tolist()),
        "latest_map_year": 2025,
        "data_source": "Statbel annual real-estate sales workbook",
        "conclusions": [
            f"In Wallonia, the median for closed and semi-closed houses rose from €135,000 in 2017 to €175,000 in 2024 (+{growth(wallonia_houses)}%).",
            f"In Flanders, the median for apartments rose from €180,000 in 2017 to €250,000 in 2024 (+{growth(flanders_apartments)}%).",
            f"In the 2025 municipal ranking, Knokke-Heist led apartments at €{int(top_apartments.median_price):,} across {int(top_apartments.transactions):,} transactions; this is a median, not an investment return.",
        ],
    }
    payload = {
        "summary": summary,
        "map": map_rows,
        "trends": trend.to_dict("records"),
        "ranking": ranking.to_dict("records"),
        "long_term": results["04_long_term"].to_dict("records"),
        "regions": results["06_regions"].to_dict("records"),
    }
    (WEB_DATA / "dashboard.json").write_text(json.dumps(payload, ensure_ascii=False, default=str), encoding="utf-8")
    (ROOT / "docs" / "assets" / "plotly.min.js").write_text(plotly.offline.get_plotlyjs(), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=RAW / "FR_immo_statbel_annee.xlsx")
    parser.add_argument("--refnis", type=Path, default=RAW / "TU_COM_REFNIS-20250101.zip")
    parser.add_argument("--geojson", type=Path, default=RAW / "statistical_sectors_3812_20260101.geojson.zip")
    args = parser.parse_args()
    started = time.perf_counter()
    PROCESSED.mkdir(parents=True, exist_ok=True)
    municipality, regions = prepare_prices(args.input)
    extract_refnis(args.refnis)
    municipality.to_csv(PROCESSED / "municipality_prices.csv", index=False)
    regions.to_csv(PROCESSED / "region_prices.csv", index=False)
    results = run_sql(municipality, regions)
    build_dashboard_data(municipality, regions, results)
    print(f"Municipality rows: {len(municipality):,}")
    print(f"Municipalities: {municipality.nis_code.nunique():,}")
    print(f"Years: {municipality.year.min()}-{municipality.year.max()}")
    print(f"Analysis duration: {time.perf_counter() - started:.2f}s")


if __name__ == "__main__":
    main()
