# Data sources and licences

All source data were retrieved on 31 December 2026 from Statbel, the Belgian statistical office.

## Official inputs

1. [Annual real-estate sales workbook](https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.1%20Vastgoedprijzen/NM/FR_immo_statbel_annee.xlsx) — annual municipality and regional medians, quartiles and transaction counts, 2010–2025.
2. [REFNIS 2025 reference](https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.zip) — official INS/NIS codes and municipality names.
3. [Statbel statistical-sector GeoJSON](https://statbel.fgov.be/sites/default/files/files/opendata/Statistische%20sectoren/sh_statbel_statistical_sectors_3812_20260101.geojson.zip) — official Lambert 2008 (EPSG:3812) geometries, dissolved by municipality code and converted to WGS84 for the map.
4. [Statbel geographical methodology](https://statbel.fgov.be/fr/propos-de-statbel/methodologie/classifications/geographie) — commune hierarchy, codes and merger notes.
5. [Statbel real-estate methodology](https://statbel.fgov.be/fr/themes/construction-logement/prix-de-limmobilier) — definitions, confidentiality threshold and 2017 methodology change.

Statbel publishes these open data under its [CC BY 4.0 licence](https://statbel.fgov.be/fr/cc-40). The raw downloads are intentionally excluded from Git; `scripts/download.py` retrieves them when reproducing the project.

## Scope decisions

The analysis keeps 2017–2025 because Statbel documents the switch to the detailed, façade-based methodology from 2017. Long-term comparisons use 2017–2024 and stable municipality codes because new municipal codes and mergers entered the nomenclature in late 2024 / 2025. Missing or confidentiality-masked values remain missing.
