# E-commerce Customer Analytics

Customer analysis of two years of transactions from a UK online gift wholesaler.

**Status: in progress.** Cleaning and exploratory analysis are done. The roadmap
below lists what is not.

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii).
1,067,371 rows, 2009-12-01 to 2011-12-09, one row per line item.

The file needs fixing before it can be used. Two examples:

- It has two sheets that overlap by nine days. Concatenating them adds 22,523
  duplicate rows and double-counts 1,088 invoices.
- The largest order, 80,995 units for £168,470, was cancelled 12 minutes later.
  Drop the cancellation rows and that customer moves from 5,837th to 8th by spend.

Every rule, what it removed, and what it cost in revenue is in
[docs/DECISIONS.md](docs/DECISIONS.md).

## Reproducing

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt

python scripts/download_data.py     # fetch the raw workbook into data/raw/
jupyter lab                         # then run notebooks/ in order
```

Run `notebooks/01_cleaning.ipynb` first. It writes the tables the other notebooks
read.

Data files are not committed. `download_data.py` fetches them from the source.

## Notebooks

| | |
| --- | --- |
| [1 · Data cleaning](notebooks/01_cleaning.ipynb) | What was wrong with the raw file and what each fix cost |
| [2 · Exploratory analysis](notebooks/02_eda.ipynb) | What kind of business this is, in six questions |
| [3 · RFM segmentation](notebooks/03_rfm.ipynb) | 5,849 customers scored and grouped into eight segments |
| [4 · Cohort retention](notebooks/04_cohort.ipynb) | When customers stop buying, by month since their first order |

## Layout

```
data/raw/          the workbook as downloaded
data/processed/    transactions_clean.parquet, customers_clean.parquet
notebooks/         the analysis, in order
scripts/           download_data.py, viz_style.py
outputs/           figures and exported tables
docs/DECISIONS.md  why the project is built the way it is
```

Files are split by what they produce. Notebooks produce findings, so the analysis
lives there, cleaning included. Scripts produce a file or a function other code
imports, which is why there are only two.

## Roadmap

- [x] Data health check and overlap verification
- [x] Cleaning, with a record of what each rule removed
- [x] Exploratory analysis
- [x] RFM segmentation
- [x] Cohort retention
- [ ] Churn prediction
- [ ] A/B test module (uses a separate public dataset; transaction data contains
      no experiment)
- [ ] Product recommendation engine
- [ ] LLM-generated segment personas
- [ ] Dashboard and written case study