WITH monthly AS (
    SELECT strftime('%Y-%m', order_purchase_timestamp) AS month, COUNT(*) AS orders, SUM(is_late) AS late_orders
    FROM delivered GROUP BY month
)
SELECT month, orders, late_orders, 1.0 * late_orders / orders AS late_rate,
       1.0 * SUM(late_orders) OVER w / SUM(orders) OVER w AS rolling_3_row_late_rate
FROM monthly WINDOW w AS (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) ORDER BY month;
