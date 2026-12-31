-- Official regional medians, never an average of municipality medians.
SELECT nis_code, location, year, property_type, property_label,
       median_price, transactions
FROM region_prices
WHERE median_price IS NOT NULL
ORDER BY year, property_type, location;
