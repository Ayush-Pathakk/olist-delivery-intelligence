SELECT is_late, CAST(review_score AS INTEGER) AS review_score, COUNT(*) AS orders,
       1.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY is_late) AS share
FROM delivered WHERE review_score IS NOT NULL GROUP BY is_late, review_score ORDER BY is_late, review_score;
