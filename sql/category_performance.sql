SELECT category, COUNT(*) AS orders, SUM(is_late) AS late_orders, AVG(is_late) AS late_rate,
       AVG(review_score) AS avg_review
FROM delivered GROUP BY category ORDER BY late_orders DESC;
