-- Attributed to the main seller of each order.
WITH seller AS (
    SELECT seller_id, seller_state, COUNT(*) AS orders, SUM(is_late) AS late_orders,
           AVG(is_late) AS late_rate, AVG(review_score) AS avg_review,
           SUM(CASE WHEN is_late = 1 THEN order_value ELSE 0 END) AS late_order_value
    FROM delivered WHERE seller_id IS NOT NULL GROUP BY seller_id, seller_state
)
SELECT *, RANK() OVER (ORDER BY late_orders DESC) AS late_volume_rank FROM seller ORDER BY late_volume_rank;
