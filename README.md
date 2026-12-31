# Belgian Real Estate Analytics

Evidence-based analysis of Belgian municipal real-estate prices using official Statbel open data, Python, pandas and reusable SQLite SQL.

## What this project answers

- How did official median sale prices evolve by municipality and property type?
- Which municipalities rank highest in the latest annual release, and how many transactions support each figure?
- How do the official regional medians compare without incorrectly averaging municipal medians?

The reproducible scope is 2017–2025. Statbel documents a methodology change in 2017, so 2015–2016 are not mixed into the comparable series. Long-term comparisons stop at 2024 to avoid silently combining pre-merger and post-merger municipality codes.

## Architecture

```text
data/raw/              downloaded sources (ignored)
data/processed/        normalized long-format CSVs
scripts/download.py    official downloads
scripts/analyze.py     pandas preparation + in-memory SQLite execution
sql/                   six independent analytical queries
tests/                 targeted SQL tests
docs/                  self-contained GitHub Pages report
```

SQLite is used through `sqlite3.connect(":memory:")`: it keeps the project portable, avoids infrastructure and permanent database files, and is sufficient for a small analytical dataset whose value is in transparent SQL logic.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\download.py
.\.venv\Scripts\python.exe scripts\analyze.py
.\.venv\Scripts\python.exe -m pytest -q
```

Open `docs/index.html` or serve the repository with a static server. No backend, API key, database file, Docker or paid service is required.

## Results

The generated dashboard reports 15,255 normalized municipality/property/year rows, 565 current municipality codes and official regional medians. Exactly three quantified business conclusions are presented on the page; they are generated from the SQL outputs rather than hard-coded assumptions.

## Limits

Statbel reports medians only when its publication rules are met. A median is not an average, an index or a guaranteed investment return. Municipal mergers, masked values, changing coverage and property mix limit direct historical interpretation. The map uses current Statbel municipality geometries and does not reconstruct historical boundaries.

See [DATA_SOURCES.md](DATA_SOURCES.md) for exact URLs, retrieval date, licence and scope decisions.
