-- Latest-year municipal ranking; transaction counts provide context.
SELECT nis_code, location, year, property_type, property_label,
       median_price, transactions,
       DENSE_RANK() OVER (PARTITION BY year, property_type ORDER BY median_price DESC) AS price_rank
FROM prices
WHERE geo_level = 'municipality'
  AND year = (SELECT MAX(year) FROM prices)
  AND median_price IS NOT NULL;
