-- Consecutive year-over-year change by municipality and property type.
WITH lagged AS (
    SELECT *,
           LAG(year) OVER (PARTITION BY nis_code, property_type ORDER BY year) AS previous_year,
           LAG(median_price) OVER (PARTITION BY nis_code, property_type ORDER BY year) AS previous_median
    FROM prices
    WHERE geo_level = 'municipality'
)
SELECT nis_code, location, year, property_type, property_label,
       median_price, previous_median,
       ROUND(100.0 * (median_price - previous_median) / previous_median, 2) AS change_pct
FROM lagged
WHERE previous_year = year - 1
  AND median_price IS NOT NULL
  AND previous_median IS NOT NULL;
