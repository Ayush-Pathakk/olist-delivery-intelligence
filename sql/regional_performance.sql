SELECT customer_state, COUNT(*) AS orders, SUM(is_late) AS late_orders, AVG(is_late) AS late_rate,
       AVG(julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp)) AS avg_delivery_days,
       AVG(freight_value) AS avg_freight, AVG(review_score) AS avg_review
FROM delivered GROUP BY customer_state ORDER BY late_rate DESC;
