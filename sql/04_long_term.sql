-- Long-term change uses only stable municipality codes observed in every 2017-2024 year.
WITH valid AS (
    SELECT nis_code, location, property_type, property_label, year, median_price
    FROM prices
    WHERE geo_level = 'municipality'
      AND year BETWEEN 2017 AND 2024
      AND median_price IS NOT NULL
), stable AS (
    SELECT nis_code, property_type
    FROM valid
    GROUP BY nis_code, property_type
    HAVING COUNT(DISTINCT year) = 8
), endpoints AS (
    SELECT v.nis_code, v.location, v.property_type, v.property_label,
           MAX(CASE WHEN v.year = 2017 THEN v.median_price END) AS first_median,
           MAX(CASE WHEN v.year = 2024 THEN v.median_price END) AS last_median
    FROM valid v
    JOIN stable s USING (nis_code, property_type)
    GROUP BY v.nis_code, v.location, v.property_type, v.property_label
)
SELECT *,
       ROUND(100.0 * (last_median - first_median) / first_median, 2) AS cumulative_change_pct,
       ROUND(100.0 * (POWER(last_median / first_median, 1.0 / 7.0) - 1), 2) AS cagr_pct
FROM endpoints
WHERE first_median IS NOT NULL AND last_median IS NOT NULL;
