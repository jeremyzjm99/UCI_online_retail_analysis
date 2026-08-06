# E-commerce Customer Analytics

Customer analytics on two years of transactions from a UK online gift wholesaler:
who the customers are, when they stop buying, and what it is worth to keep them.

**Status: in progress.** Data cleaning is done. Everything below it is being
built — see [Roadmap](#roadmap) for what is and is not finished yet.

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) —
1,067,371 rows covering 2009-12-01 to 2011-12-09, one row per line item.

The dataset needs real work before it can be analysed. Two examples:

- The workbook ships as two sheets whose date ranges overlap by nine days. A
  straight concatenation adds 22,523 duplicated rows and double-counts 1,088
  invoices, which inflates December 2010 and everything derived from it.
- The largest order in the data — 80,995 units, 168,470 — was cancelled in full
  the same day. Drop the cancellation rows and that customer becomes the biggest
  account in the business, having spent nothing.

Every cleaning rule, what it removed, and what it cost in revenue is recorded in
[docs/DECISIONS.md](docs/DECISIONS.md), alongside the reasoning for the choices
that had a real alternative.

## Reproducing

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt

python scripts/download_data.py     # fetch the raw workbook into data/raw/
jupyter lab                         # then run notebooks/ in order
```

`notebooks/01_cleaning.ipynb` writes the cleaned tables the rest of the notebooks
read, so run it first.

The raw and processed data files are not committed. `download_data.py` fetches
them from the original source.

## Notebooks

| | |
| --- | --- |
| [1 · Data cleaning](notebooks/01_cleaning.ipynb) | What was wrong with the raw file and what each fix cost |
| [2 · Exploratory analysis](notebooks/02_eda.ipynb) | What kind of business this is, in six questions |

## Layout

```
data/raw/          the workbook as downloaded
data/processed/    transactions_clean.parquet, customers_clean.parquet
notebooks/         the analysis, in order
scripts/           download_data.py, viz_style.py
outputs/           figures and exported tables
docs/DECISIONS.md  why the project is built the way it is
```

The split is by what a file produces. A notebook produces findings, so the
analysis lives there — including the cleaning, which has to argue for its rules
as much as apply them. A script produces a file or a function other code calls,
which is why only two are left: one fetches the raw data, one holds the chart
style every figure imports.

## Roadmap

- [x] Data health check and overlap verification
- [x] Cleaning pipeline with a per-rule audit trail
- [x] Exploratory analysis
- [ ] RFM segmentation
- [ ] Cohort retention
- [ ] Churn prediction
- [ ] A/B test module (separate public dataset — experiments are not present in
      transaction data)
- [ ] Product recommendation engine
- [ ] LLM-generated segment personas
- [ ] Dashboard and written case study