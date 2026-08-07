# E-commerce Customer Analytics

Customer analysis of two years of transactions from a UK online gift wholesaler:
who the customers are, when they stop buying, and what it is worth to keep them.

£19.0m of revenue, 48,355 orders, 5,877 identified customers, December 2009 to
December 2011.

**[Interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/jeremy.zhang2829/viz/E-commercecustomeranalyticswhotocontactandwhythatorder/Dashboard1)**
— the targeting result, the customer base behind it, and the contact list it
produces. Select customers in the scatter and the list narrows to them.

[![Dashboard](outputs/figures/14_dashboard.png)](https://public.tableau.com/app/profile/jeremy.zhang2829/viz/E-commercecustomeranalyticswhotocontactandwhythatorder/Dashboard1)

## What the analysis found

**Nearly half the revenue comes from 9% of customers.** 542 customers order about
every week or two and account for 48.6% of revenue. Add the next tier and 36.6%
of customers produce 75.1% of revenue.

**Customers are lost at the second order, not gradually.** Retention falls from
100% to 24.8% in the first month after a customer's first order, then drifts from
24.8% to 14.2% over the following nine months. A win-back campaign aimed at
customers silent for six months is working on people who left five months
earlier.

![Retention curve](outputs/figures/09_retention_curve.png)

**One-off customers are 24% of the base and 2.7% of revenue.** The money is in
retention, not acquisition — which is what makes the churn work worth doing.

**A churn model is only half the answer; ranking is the other half.** Logistic
regression scores ROC AUC 0.793 on a held-out quarter, so the model works. Using
it the obvious way does not. Ranking a contact list by churn probability alone
covers 8.5% of the revenue at risk at a 10% list size — worse than the 10% a
list drawn at random would cover, and it stays behind a random list at every
list size below 50%, by as much as 6.1 points. The model is most confident about
customers who ordered once and never came back, and those customers are worth
almost nothing.

Ranking by probability × customer value covers 33.4% from the same budget. Same
model, same list size, four times the revenue.

![Churn targeting](outputs/figures/11_churn_targeting.png)

**1,213 customers with a real buying habit have gone quiet.** At Risk and Cannot
Lose customers have ordered a median of six and nine times respectively, then
stopped. They hold £2.93m of historical spend. That figure is what they have
spent, not what is about to be lost — the difference matters and is stated
wherever the number appears.

## What the analysis could not establish

**Whether contacting them works.** The transaction data contains no experiment,
so [6 · A/B test design](notebooks/06_ab_design.ipynb) designs the test rather
than reporting one. Its finding is uncomfortable and worth stating: at £2 per
contact the campaign breaks even at a lift of 0.3 percentage points, but 1,213
customers can only reliably detect 7.8 points. Every effect in between is worth
having and invisible to the test. No lift is claimed anywhere, because none was
measured.

**Why December halves after a November peak.** November is the annual peak in
both years; December falls by about half, which looks backwards for a business
selling Christmas decorations. A wholesaler supplying shops fits the shape — the
shops stock up in autumn and sell through in December — but these columns cannot
prove it.

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii).
1,067,371 raw rows, one per line item.

The file needs real work before it can be used. Three examples:

- It ships as two sheets that overlap by nine days. Concatenating them adds
  22,523 duplicate rows and double-counts 1,088 invoices — silently, with no
  error.
- The largest order in the data, 80,995 units for £168,470, was cancelled twelve
  minutes later. Delete the cancellation rows and that customer moves from
  5,866th to 8th by spend, on a real net spend of £2.90.
- An accounting entry (`ADJUST2`, "Adjustment by Peter on Jun 25 2010") was
  reaching the customer table as though someone had bought something. It was
  caught because the pipeline reports every stock code no rule accounts for.

Under 4% of rows were removed. Every rule, what it removed, and what it cost in
revenue is in [docs/DECISIONS.md](docs/DECISIONS.md), alongside the reasoning for
each choice that had a real alternative.

## Notebooks

| | |
| --- | --- |
| [1 · Data cleaning](notebooks/01_cleaning.ipynb) | What was wrong with the raw file and what each fix cost |
| [2 · Exploratory analysis](notebooks/02_eda.ipynb) | What kind of business this is, in six questions |
| [3 · RFM segmentation](notebooks/03_rfm.ipynb) | 5,849 customers scored and grouped into eight segments |
| [4 · Cohort retention](notebooks/04_cohort.ipynb) | When customers stop buying, by month since their first order |
| [5 · Churn prediction](notebooks/05_churn.ipynb) | Which active customers are about to leave, and who is worth contacting |
| [6 · A/B test design](notebooks/06_ab_design.ipynb) | Whether contacting them would work — designed on this project's own data, not run |
| [7 · Product recommendations](notebooks/07_recommendations.ipynb) | Market basket analysis — 603 rules covering 234 products |
| [8 · Segment personas](notebooks/08_personas.ipynb) | Each segment written up, and a draft retention email, via the Claude API |

## Methods

| | |
| --- | --- |
| Cleaning | pandas; every rule reports its cost in rows and revenue to an audit trail |
| Segmentation | RFM, quintiles for recency and monetary, fixed bands for frequency |
| Retention | Monthly cohorts, first-order month, left-censored cohort excluded |
| Churn | Logistic regression and random forest, scikit-learn, time-split feature and label windows |
| Experiment design | statsmodels power analysis against a measured baseline |
| Recommendations | FP-Growth association rules, mlxtend |
| Personas | Claude API with a JSON schema constraining the response shape |

Three habits run through all of them, and they are the point of the project as
much as the results are:

**Verify before asserting.** The overlapping sheets were compared row by row
before being called duplicates. Netting returns was adopted only after checking
that 92% of returns match a purchase of the same product by the same customer. A
recovery at month 12 of the retention curve looked like an anniversary effect and
turned out to be seasonal — the check is in the notebook.

**Report what the numbers cost.** Accounting adjustments are 0.18% of rows and
−1.83% of revenue; non-UK rows are 8.25% of rows and 15.09% of revenue. Both
decisions changed once the money was attached to the row count.

**Say what was not established.** An ablation shows the churn model's eleven
features carry no more signal than the three RFM features do — reported rather
than left implied. The wholesaler explanation for the December drop is marked as
a hypothesis. The A/B module reports that its own test is underpowered.

## Reproducing

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt

python scripts/download_data.py     # fetch the raw workbook into data/raw/
jupyter lab                         # then run notebooks/ in order
```

Run `notebooks/01_cleaning.ipynb` first — it writes the tables the others read.
Data files are not committed; `download_data.py` fetches them from the source.

`notebooks/08_personas.ipynb` reads a committed JSON file and needs no API key.
Regenerating those personas does: copy `.env.example` to `.env`, add an
`ANTHROPIC_API_KEY`, and run `python scripts/generate_personas.py`.

For the dashboard, `python scripts/export_for_bi.py` writes a seven-table star
schema to `data/processed/bi/` and reconciles its totals against the source
tables on every run. [docs/DASHBOARD.md](docs/DASHBOARD.md) specifies what to
build on it.

## Layout

```
data/raw/          the workbook as downloaded
data/processed/    cleaned tables, RFM segments, churn scores, bi/ export
notebooks/         the analysis, in order
scripts/           download_data.py, viz_style.py, generate_personas.py, export_for_bi.py
outputs/           14 figures, 8 exported tables, and the Tableau workbook
docs/DECISIONS.md  the project log — route, stages, and 27 decision records
docs/DASHBOARD.md  the Tableau build, sheet by sheet
```

`outputs/ecommerce_analytics.twb` is the workbook behind the published dashboard.
It stores an absolute path to its CSVs, so opening it elsewhere means running
`scripts/export_for_bi.py` and repointing the data source.

Files are split by what they produce. Notebooks produce findings, so the analysis
lives there, cleaning included. Scripts produce a file or a function other code
imports.

## Roadmap

- [x] Data health check and overlap verification
- [x] Cleaning, with a record of what each rule removed
- [x] Exploratory analysis
- [x] RFM segmentation
- [x] Cohort retention
- [x] Churn prediction
- [x] A/B test module (designed, not run)
- [x] Product recommendation engine
- [x] LLM-generated segment personas
- [x] Written case study
- [x] Dashboard export and build specification ([docs/DASHBOARD.md](docs/DASHBOARD.md))
- [x] Audit of every quoted number against a live output
- [x] [Tableau workbook published](https://public.tableau.com/app/profile/jeremy.zhang2829/viz/E-commercecustomeranalyticswhotocontactandwhythatorder/Dashboard1)