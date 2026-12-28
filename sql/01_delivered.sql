-- Analysis population: delivered orders with usable dates. Late = delivered on a later calendar day than estimated.
CREATE VIEW delivered AS
SELECT *, CASE WHEN date(order_delivered_customer_date) > date(order_estimated_delivery_date)
               THEN 1 ELSE 0 END AS is_late
FROM order_base
WHERE order_status = 'delivered'
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL
  AND order_delivered_customer_date >= order_purchase_timestamp;
