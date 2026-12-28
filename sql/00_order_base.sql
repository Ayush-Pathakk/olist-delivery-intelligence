-- One row per order. Each one-to-many table is collapsed in its own CTE before joining.
CREATE VIEW order_base AS
WITH item_agg AS (
    SELECT order_id, COUNT(*) AS n_items, COUNT(DISTINCT seller_id) AS n_sellers,
           SUM(price) AS order_value, SUM(freight_value) AS freight_value
    FROM items GROUP BY order_id
),
main_item AS (  -- most expensive line defines the order's seller and category
    SELECT order_id, seller_id, product_id FROM (
        SELECT order_id, seller_id, product_id,
               ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY price DESC, order_item_id) AS rn
        FROM items) WHERE rn = 1
),
latest_review AS (
    SELECT order_id, review_score, review_creation_date FROM (
        SELECT order_id, review_score, review_creation_date,
               ROW_NUMBER() OVER (PARTITION BY order_id
                   ORDER BY review_answer_timestamp DESC, review_id) AS rn
        FROM reviews WHERE review_score BETWEEN 1 AND 5) WHERE rn = 1
)
SELECT o.order_id, o.order_status, o.order_purchase_timestamp,
       o.order_delivered_customer_date, o.order_estimated_delivery_date,
       c.customer_state, c.customer_zip_code_prefix,
       i.n_items, i.n_sellers, i.order_value, i.freight_value,
       m.seller_id, s.seller_state, s.seller_zip_code_prefix,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       r.review_score, r.review_creation_date
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN item_agg i ON i.order_id = o.order_id
LEFT JOIN main_item m ON m.order_id = o.order_id
LEFT JOIN sellers s ON s.seller_id = m.seller_id
LEFT JOIN products p ON p.product_id = m.product_id
LEFT JOIN translation t ON t.product_category_name = p.product_category_name
LEFT JOIN latest_review r ON r.order_id = o.order_id;
