-- Three consecutive annual medians, not a transaction-level median.
WITH ordered AS (
    SELECT *,
           LAG(year, 1) OVER w AS year_minus_1,
           LAG(year, 2) OVER w AS year_minus_2,
           AVG(median_price) OVER w3 AS three_year_average
    FROM prices
    WHERE geo_level = 'municipality'
    WINDOW w AS (PARTITION BY nis_code, property_type ORDER BY year),
           w3 AS (PARTITION BY nis_code, property_type ORDER BY year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
)
SELECT nis_code, location, year, property_type, property_label,
       median_price, three_year_average
FROM ordered
WHERE year_minus_1 = year - 1
  AND year_minus_2 = year - 2
  AND median_price IS NOT NULL;
