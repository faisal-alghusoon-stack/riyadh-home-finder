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
       ROUND(km_downtown, 1) AS km_to_downtown, ROUND(km_kafd, 1) AS km_to_kafd, CAST(rank_without_location AS INT) AS rank_without_location,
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

-- Q4. Do the fastest-rising districts also cost the most compared with rent?
WITH g AS (
  SELECT price_change_pct, years_of_rent, NTILE(4) OVER (ORDER BY price_change_pct DESC) AS growth_group
  FROM district_summary
  WHERE property_type = 'Apartment' AND like_for_like = 1)
SELECT growth_group AS growth_group_1_is_fastest, COUNT(*) AS districts,
       ROUND(AVG(price_change_pct), 1) AS average_price_change_pct, ROUND(AVG(years_of_rent), 1) AS average_years_of_rent
FROM g GROUP BY growth_group ORDER BY growth_group;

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

-- Q7. In the ten best-value districts, what does a 140 m2 apartment cost to buy and to rent, and are rents rising?
SELECT s.district_en, 1000 * CAST(ROUND(s.price_m2_h1_2025 * 140 / 1000) AS INTEGER) AS price_140m2_sar, 100 * CAST(ROUND(s.rent_m2_h1_2025 * 140 / 100) AS INTEGER) AS yearly_rent_140m2_sar,
       ROUND(s.years_of_rent, 1) AS years_of_rent, ROUND(100.0 * (b.rent_m2 / a.rent_m2 - 1), 1) AS rent_change_pct_q1_2025_to_q1_2026
FROM district_summary s
JOIN rent_quarter a ON a.district_ar = s.district_ar AND a.period = '2025-Q1'
JOIN rent_quarter b ON b.district_ar = s.district_ar AND b.period = '2026-Q1'
WHERE s.property_type = 'Apartment' AND s.value_rank <= 10
ORDER BY s.years_of_rent;

-- Q8. How close are REGA and MOJ on 2023 apartment prices?
SELECT COUNT(*) AS districts, ROUND(AVG(difference_pct), 1) AS average_difference_pct,
       SUM(ABS(difference_pct) <= 10) AS within_10_pct, ROUND(MIN(difference_pct), 1) AS lowest, ROUND(MAX(difference_pct), 1) AS highest
FROM crosscheck;
