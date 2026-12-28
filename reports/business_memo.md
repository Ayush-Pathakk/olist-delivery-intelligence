# Business memo: late delivery and review scores

## Question
Are late deliveries associated with lower review scores, and where is lateness concentrated?

## Method
96,470 delivered orders. Late means delivered on a later date than estimated. Mann-Whitney U (primary), Welch t-test (sensitivity), stratified comparisons, chronological model test.

## Findings
- 6,534 orders were late (6.8%).
- Mean score: 2.27 late vs 4.29 on time; difference -2.02 (95% CI -2.06 to -1.98).
- Effect size: Cliff's delta -0.64 (95% CI -0.65 to -0.63), Hedges' g -1.71; one-sided Mann-Whitney p < 1e-300.
- Scores of 1-2 stars: 62.4% late vs 9.3% on time.
- Counting only reviews requested on or after delivery, the difference is -0.76 (1,630 late orders, median 2 days late against 7 for all late orders). Much of the headline gap comes from surveys answered while the parcel was still missing; this subset is also selective.
- High-risk states: AL (21.4% of 397); MA (17.4% of 717); CE (13.8% of 1279).
- High-risk categories: audio (11.9% of 344); baby (8.1% of 2761); health_beauty (7.5% of 8613).
- High-risk sellers: 78 with at least 30 orders.
- Order value on late orders: BRL 985,924. This is exposure, not lost revenue.
- Model (random_forest) on test: PR-AUC 0.069 against a late rate of 0.035; precision 0.08, recall 0.50. This is too weak to drive individual order decisions.

## Recommendations (proposals to test, not proven fixes)
1. Review carriers and delivery estimates for the listed states first.
2. Audit handling times with flagged sellers, prioritised by number of late orders.
3. Contact customers before the estimated date passes, and measure the effect with an A/B test.
4. Do not automate decisions from the model unless its test precision and recall justify the cost.

## Caveats
Observational data: association is not causation. Product category, seller, region, freight and season can confound. Stratification reduces but does not remove this. Reviews are voluntary and can be sent before a late parcel arrives. Only delivered orders are analysed, so lost and cancelled orders are missing. Historical data may not describe current operations.
