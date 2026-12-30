# Olist Delivery Intelligence

**[Launch the live demo](https://ayush-olist-intelligence.streamlit.app/)** · Free public aggregate dashboard · No login required

An analysis of late deliveries and customer review scores using the Brazilian Olist e-commerce dataset.

The pipeline validates nine source tables, joins them at order level with SQLite, estimates the relationship between lateness and reviews, and compares models for flagging late orders using information available at purchase time. A Streamlit dashboard displays the results.

**Stack:** Python 3.11, pandas, SQLite, SciPy, scikit-learn, Streamlit.

## Public interactive demo (no dataset download)

Run the recruiter-facing, read-only dashboard with the historical aggregate snapshot:

    python -m pip install -r requirements.txt
    python -m streamlit run demo.py --server.address localhost

On Streamlit Community Cloud, deploy from the main branch with `demo.py` as the
entry point and Python 3.11. The demo requires no secrets, accounts for visitors,
raw dataset, model artifact, or external service. It exposes interactive month
filters, regional/category risk, review evidence, model audit, and actual SQL.
The model audit reports saved held-out performance and deliberately does not
score live orders. See [snapshot provenance and license](SNAPSHOT.md).

The original `app.py` remains a local dashboard for the full pipeline.

## Run locally (Windows)

From the project root, with 64-bit Python 3.11 installed:

    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Download the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and extract all nine CSV files to data/raw/. Dataset files are not included.

    .\.venv\Scripts\python.exe run_pipeline.py
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
    .\.venv\Scripts\python.exe -m pytest -q

### Synthetic demo

No dataset download is needed to try the included fixture. Outputs go to demo_output/ rather than overwriting the real analysis.

    .\.venv\Scripts\python.exe run_pipeline.py --data-dir tests/fixtures/synthetic
    $env:OLIST_OUTPUT_DIR = "demo_output"
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost

## Method

- Analyse delivered orders with usable purchase, delivery and estimated delivery dates; same-day delivery is on time.
- Use Mann-Whitney U, effect sizes and 95% confidence intervals for review scores, plus sensitivity checks for review timing.
- Compare dummy, logistic regression and random forest models with chronological splits. Drop outcomes not yet known at each cutoff, then select by validation PR-AUC and evaluate on the held-out test period.

## Results from the saved local run

| Measure | Result |
| --- | --- |
| Delivered orders / late rate | 96,470 / 6.8% |
| Mean review (late vs on time) | 2.27 vs 4.29 |
| Mean difference (95% CI) | -2.02 (-2.06 to -1.98) |
| Mean difference, reviews created on/after delivery | -0.76 |
| Selected model | Random Forest |
| Validation PR-AUC | 0.178 |
| Test PR-AUC / late rate | 0.069 / 0.035 |
| Test precision / recall | 7.8% / 49.9% |

The model is not suitable for automated order decisions: about 92% of flagged test orders arrived on time. The data is historical and observational, so the review association does not establish causation. For more detail, see [business memo](reports/business_memo.md).

Data is published under CC BY-NC-SA 4.0; check the terms before commercial use. Only load joblib model files you trust.
