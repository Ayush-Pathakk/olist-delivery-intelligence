# Public aggregate snapshot

Historical outputs of the real project pipeline (Olist data, 2016–2018). The original
dataset is the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
These curated derived aggregate files retain that license and are offered for
noncommercial educational use. No raw events, customer/order/seller identifiers,
database, model, or private inputs are included. Counts below 100 orders are suppressed
in displayed group tables; seller-level rows are aggregated by seller state
(minimum 10 eligible sellers). Headline cohort totals remain those of the saved run.
Use `python export_demo.py` after a completed real run to regenerate the aggregate snapshot.
No metric is synthesized or recalculated from the public sample except filtered weighted rates.
