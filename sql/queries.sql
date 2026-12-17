-- Business questions answered with SQL on the clean database (data/sales.db)

-- name: monthly_revenue
-- Q1. How much revenue did we make each month, and how did it change from the month before?
WITH monthly AS (
    SELECT substr(date, 1, 7) AS month,
           ROUND(SUM(revenue), 2) AS revenue
    FROM fact_sales
    GROUP BY month
)
SELECT month,
       revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS growth_pct
FROM monthly
ORDER BY month;

-- name: outlet_performance
-- Q2. Which outlets bring in the most revenue, and what is their average basket size?
SELECT o.outlet,
       COUNT(*) AS transactions,
       ROUND(SUM(f.revenue), 2) AS revenue,
       ROUND(AVG(f.revenue), 2) AS avg_transaction_value,
       RANK() OVER (ORDER BY SUM(f.revenue) DESC) AS revenue_rank
FROM fact_sales f
JOIN dim_outlet o ON o.outlet_id = f.outlet_id
GROUP BY o.outlet
ORDER BY revenue DESC;

-- name: top_products
-- Q3. What are the top-selling products by units, and what share of revenue do they make?
SELECT p.product,
       p.category,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.revenue), 2) AS revenue,
       ROUND(100.0 * SUM(f.revenue) / (SELECT SUM(revenue) FROM fact_sales), 1) AS revenue_share_pct
FROM fact_sales f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.product, p.category
ORDER BY units_sold DESC;

-- name: weekend_vs_weekday
-- Q4. Do customers buy more on weekends?
SELECT CASE WHEN strftime('%w', date) IN ('0', '6') THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       ROUND(AVG(quantity), 2) AS avg_items_per_transaction,
       ROUND(AVG(revenue), 2) AS avg_transaction_value
FROM fact_sales
GROUP BY day_type;

-- name: payment_mix
-- Q5. How do customers pay at each outlet?
SELECT o.outlet,
       f.payment_method,
       COUNT(*) AS transactions,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY o.outlet), 1) AS pct_of_outlet
FROM fact_sales f
JOIN dim_outlet o ON o.outlet_id = f.outlet_id
GROUP BY o.outlet, f.payment_method
ORDER BY o.outlet, transactions DESC;
