-- Q1. How did apartment and house prices change citywide, H1 2024 to H1 2025?
WITH half AS (
  SELECT property_type, substr(period, 1, 4) AS year,
         SUM(sales) AS sales, SUM(total_value_sar) / SUM(total_area_m2) AS price_m2
  FROM district_quarter
  WHERE period IN ('2024-Q1', '2024-Q2', '2025-Q1', '2025-Q2')
  GROUP BY property_type, year)
SELECT a.property_type, a.sales AS sales_h1_2024, b.sales AS sales_h1_2025,
       ROUND(a.price_m2) AS price_m2_h1_2024, ROUND(b.price_m2) AS price_m2_h1_2025,
       ROUND(100.0 * (b.price_m2 / a.price_m2 - 1), 1) AS price_change_pct
FROM half a JOIN half b ON a.property_type = b.property_type
WHERE a.year = '2024' AND b.year = '2025';

-- Q2. Which districts offer the best value for apartment buyers, counting location?
SELECT CAST(value_rank AS INT) AS rank, district_en, district_ar, ROUND(value_score, 1) AS value_score,
       ROUND(km_downtown, 1) AS km_to_downtown, ROUND(km_growth, 1) AS km_to_growth_side, CAST(rank_without_location AS INT) AS rank_without_location,
       ROUND(price_m2_h1_2025) AS price_m2, sales_h1_2025 AS sales, ROUND(price_variation_pct, 1) AS price_variation_pct
FROM district_summary
WHERE property_type = 'Apartment' AND ranked = 1
ORDER BY value_rank LIMIT 10;

-- Q3. Where are apartment prices rising fastest (like-for-like districts only)?
SELECT CAST(growth_rank AS INT) AS rank, district_en, ROUND(price_change_pct, 1) AS price_change_pct,
       ROUND(price_m2_h1_2024) AS price_2024, ROUND(price_m2_h1_2025) AS price_2025, sales_h1_2024, sales_h1_2025
FROM district_summary
WHERE property_type = 'Apartment' AND like_for_like = 1
ORDER BY growth_rank LIMIT 10;

-- Q4. Which districts are both cheaper than the median district and growing faster than it?
WITH e AS (SELECT * FROM district_summary WHERE property_type = 'Apartment' AND like_for_like = 1),
     p AS (SELECT price_m2_h1_2025 AS v FROM e ORDER BY v LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM e)),
     g AS (SELECT price_change_pct AS v FROM e ORDER BY v LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM e))
SELECT district_en, ROUND(price_m2_h1_2025) AS price_m2, ROUND(price_change_pct, 1) AS price_change_pct, sales_h1_2025
FROM e WHERE price_m2_h1_2025 < (SELECT v FROM p) AND price_change_pct > (SELECT v FROM g)
ORDER BY price_change_pct DESC;

-- Q5. In which districts did apartment prices fall?
SELECT district_en, ROUND(price_change_pct, 1) AS price_change_pct, sales_h1_2024, sales_h1_2025
FROM district_summary
WHERE property_type = 'Apartment' AND like_for_like = 1 AND price_change_pct < 0
ORDER BY price_change_pct;

-- Q6. How concentrated is the apartment market in H1 2025?
WITH r AS (SELECT district_en, sales_h1_2025 AS sales,
                  ROW_NUMBER() OVER (ORDER BY sales_h1_2025 DESC) AS n,
                  100.0 * sales_h1_2025 / SUM(sales_h1_2025) OVER () AS share
           FROM district_summary WHERE property_type = 'Apartment')
SELECT n AS rank, district_en, sales, ROUND(share, 1) AS share_pct, ROUND(SUM(share) OVER (ORDER BY n), 1) AS running_share_pct
FROM r WHERE n <= 10;

-- Q7. What would a typical 140 m2 apartment cost in the ten best-value districts?
SELECT district_en, ROUND(price_m2_h1_2025 * 140, -3) AS price_140m2_sar,
       ROUND(avg_size_h1_2025) AS average_size_sold_m2
FROM district_summary
WHERE property_type = 'Apartment' AND value_rank <= 10
ORDER BY price_140m2_sar;

-- Q8. How close are REGA and MOJ on 2023 apartment prices?
SELECT COUNT(*) AS districts, ROUND(AVG(difference_pct), 1) AS average_difference_pct,
       SUM(ABS(difference_pct) <= 10) AS within_10_pct, ROUND(MIN(difference_pct), 1) AS lowest, ROUND(MAX(difference_pct), 1) AS highest
FROM crosscheck;
