import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def connection() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    prices = pd.DataFrame(
        [
            ["municipality", "00001", "A", 2017, "apartments", "Apartments", 20, 100000],
            ["municipality", "00001", "A", 2018, "apartments", "Apartments", 21, 110000],
            ["municipality", "00001", "A", 2020, "apartments", "Apartments", 19, 130000],
        ],
        columns=["geo_level", "nis_code", "location", "year", "property_type", "property_label", "transactions", "median_price"],
    )
    prices.to_sql("prices", con, index=False)
    return con


def test_annual_change_rejects_non_consecutive_years():
    con = connection()
    query = (ROOT / "sql" / "01_annual_change.sql").read_text(encoding="utf-8")
    result = pd.read_sql_query(query, con)
    assert result["year"].tolist() == [2018]


def test_moving_average_requires_three_consecutive_years():
    con = connection()
    query = (ROOT / "sql" / "03_three_year_moving_average.sql").read_text(encoding="utf-8")
    result = pd.read_sql_query(query, con)
    assert result.empty
