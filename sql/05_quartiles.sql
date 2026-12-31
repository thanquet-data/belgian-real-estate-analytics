-- Quartiles of municipality medians by year and property type.
SELECT nis_code, location, year, property_type, property_label, median_price,
       NTILE(4) OVER (PARTITION BY year, property_type ORDER BY median_price) AS price_quartile
FROM prices
WHERE geo_level = 'municipality'
  AND median_price IS NOT NULL;
