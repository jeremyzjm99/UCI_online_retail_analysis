# Building the Tableau dashboard

Three dashboards on the exported star schema. The notebooks answer the questions;
this lets someone else ask them.

Everything below refers to files written by
[`scripts/export_for_bi.py`](../scripts/export_for_bi.py). Run it first:

```bash
python scripts/export_for_bi.py     # writes data/processed/bi/
```

The script reconciles its output against the source tables every run. If the
totals at the bottom do not all say `ok`, stop and fix that before opening
Tableau.

## Before anything else: four things about this data

These cause wrong numbers rather than error messages, so they are worth reading
once.

**There are two revenue columns per customer and they disagree.** In
`dim_customer`, `revenue_all_time` covers the whole file; `rfm_monetary` covers
the analysis window, which stops at 2011-11-30. They differ for 653 customers by
£342,639 in total. Use `rfm_monetary` for anything segment-related, so the
dashboard agrees with the case study. Use `revenue_all_time` only when you mean
all time and say so on the chart.

**December 2011 is nine days, not a month.** Any trend over time needs
`in_analysis_window = True` in the filter shelf, or December 2011 will read as a
collapse. `fact_orders` carries the flag.

**Not every order has a customer.** `fact_orders` holds all £19,014,006, of which
£2,724,219 sits on orders with no customer ID. Those rows will show a null
segment. That is correct — the revenue was earned, the customer is unknown. Use
`customer_identified` to split them rather than filtering them away silently.

**The targeting curve is already computed.** `fact_targeting_curve` comes from
the held-out test set. Do not rebuild it from `dim_customer`, which carries
probabilities from a model refitted on every customer. That version is in-sample
and reads better than the model deserves.

## Connecting the data

Tableau needs every table in one data source to be related to another. Three of
these tables share no key, so this is four separate data sources rather than one.

| Data source | Tables | Relationship |
| --- | --- | --- |
| Orders | `fact_orders`, `dim_customer`, `dim_date` | `CustomerID` and `DateKey` |
| Products | `fact_product_month`, `dim_product` | `StockCode` |
| Cohort | `fact_cohort` | — |
| Targeting | `fact_targeting_curve` | — |

For each: **Connect → To a File → Text file**, pick the first CSV, then drag the
others onto the canvas and set the matching field. Relationships (the noodle),
not joins — a join would drop orders that have no customer ID.

Tableau reads `DateKey` as a date and `InvoiceDate` as a datetime. If either
comes in as a string, change the type on the data source page before building
anything.

## Calculated fields

Create these once per data source. Field names below are the CSV column names;
Tableau may display them with spaces.

**Orders**

```
Orders                = COUNTD([Invoice])
Customers             = COUNTD([CustomerID])
Avg Order Value       = SUM([revenue]) / COUNTD([Invoice])
Identified Revenue    = SUM(IIF([customer_identified], [revenue], 0))
```

**Orders — for the Pareto chart** (both are table calculations)

```
Customer Rank %       = INDEX() / SIZE()
Cumulative Revenue %  = RUNNING_SUM(SUM([rfm_monetary])) / TOTAL(SUM([rfm_monetary]))
```

**Orders — for the contact list**

```
Days Since Last Order = DATEDIFF('day', MAX([last_order_date]), #2011-12-01#)
```

The snapshot date is hard-coded on purpose. `TODAY()` would make every recency
number grow for as long as the workbook exists.

## The sheets

Ten sheets across three dashboards. Build them in this order — each dashboard
stands on its own, so you can publish after the first if you want something up
early.

### Dashboard 1 — Where the money is

**1.1 KPI tiles.** Four sheets, each one number. Marks card → Text, drag the
measure to Text, no rows or columns. `SUM(revenue)`, `Orders`, `Customers`,
`Avg Order Value`. Format the revenue ones as currency with no decimals.

**1.2 Revenue by month.** Line.

- Columns: `InvoiceDate`, set to continuous **Month**
- Rows: `SUM(revenue)`
- Filters: `in_analysis_window = True`

November is the peak in both years and December drops by about half. That is the
chart's whole job — someone will ask about it, and the answer (a wholesaler
supplying shops that stock up in autumn) is a hypothesis, not a finding. Label it
that way in the caption.

**1.3 Revenue concentration.** Line, and the least obvious sheet here.

- Detail: `CustomerID`
- Columns: `Customer Rank %` → Compute Using → `CustomerID`, sorted descending by
  `SUM(rfm_monetary)`
- Rows: `Cumulative Revenue %` → same Compute Using
- Format both axes as percentages, fix them 0–100%

The curve rises almost vertically at the left. Add a reference line at x = 5% to
land the point: the top 5% of customers hold about half the revenue.

**1.4 Country.** Two bar charts side by side, not one with two axes.

- Left: `Country` on Rows, `SUM(revenue)` on Columns, sorted descending, Top 10
  filter by `SUM(revenue)`
- Right: same rows, `Avg Order Value` on Columns

The UK is 85% of revenue on the *lowest* average order of the ten. Two panels
show that; a dual axis would hide it.

### Dashboard 2 — Customers

**2.1 Segments.** Bar.

- Rows: `segment`, sorted descending by `SUM(rfm_monetary)`
- Columns: `SUM(rfm_monetary)`
- Label: `COUNTD([CustomerID])`
- Filter out `segment = "Not scored"` (28 customers who only appear in the last
  nine days)

**2.2 RFM grid.** Heatmap, reproducing the crosstab from notebook 3.

- Rows: `R_score`, sorted descending
- Columns: `F_score`
- Marks: Square
- Color and Label: `COUNTD([CustomerID])`

**2.3 Cohort retention.** Heatmap, on the Cohort data source.

- Rows: `cohort`
- Columns: `months_since_first`
- Marks: Square
- Color and Label: `AVG(retention_pct)`

The triangle is right-censored — later cohorts have fewer columns because they
have had less time, not because they behaved differently. Say so in the caption.
The December 2009 cohort is missing on purpose; the data starts mid-month, so its
"first orders" were not first orders.

### Dashboard 3 — Who to contact

This is the one worth spending time on. The first two describe the business;
this one produces a list someone could act on tomorrow.

**3.1 Targeting curve.** Line, on the Targeting data source.

- Columns: `list_pct`, continuous
- Rows: `AVG(revenue_covered_pct)`
- Color: `ranking_rule`
- Fix both axes 0–100

Three lines. At a list of 10% of customers, ranking by probability alone covers
8.5% of the revenue at risk; ranking by probability × value covers 33.4%. The
random line sits at 45°. Same model, same budget, four times the revenue.

**3.2 Risk against value.** Scatter, on Orders.

- Columns: `AVG(churn_probability)`
- Rows: `AVG(rfm_monetary)`, log scale
- Detail: `CustomerID`
- Color: `segment`
- Size: `AVG(expected_loss)`
- Filter: `churn_scored = True`

The top-right quadrant is the target list. The dense cloud at high probability
and low value is what ranking by probability alone would buy.

**3.3 The contact list.** Text table, on Orders.

- Rows: `CustomerID`, `country`, `segment`
- Measures: `orders_all_time`, `rfm_monetary`, `Days Since Last Order`,
  `AVG(churn_probability)`, `AVG(expected_loss)`
- Sort descending by `AVG(expected_loss)`, Top 100 filter

This table is the deliverable. Everything above it is the argument for why it is
ordered the way it is.

## Assembling the dashboards

Size: **1200 × 900, fixed.** Tableau Public renders at the size you set, and
automatic sizing tends to break on other people's screens.

Layout for each: a title bar, KPI tiles or a lead chart across the top, two
charts below. Keep one idea per dashboard.

Add a filter action so dashboard 3 is interactive:

**Dashboard → Actions → Add Action → Filter**, source sheet 3.2 (the scatter),
target sheet 3.3 (the list), run on **Select**, and on clearing the selection
**Show all values**. Clicking a segment in the scatter then filters the contact
list to it.

Every dashboard needs a caption that says what the reader is looking at and what
it does not show. A dashboard with no caption gets misread, and the misreading is
usually confident.

## Publishing

**File → Save to Tableau Public As...**, sign in, name it.

Two things to know before you click. Tableau Public workbooks are **public** —
there is no private option on the free tier. And the data is packaged into the
workbook, so whatever is in those CSVs is downloadable by anyone who opens it.
For this project both are fine: the data is a public UCI dataset and the point is
for people to see it.

Then:

1. Copy the URL into the README, at the top, above the findings
2. Screenshot each dashboard into `outputs/figures/` and link the first one from
   the README, so the repo shows something without a click

## What to say about it in an interview

The dashboard is not the analysis. The analysis is in the notebooks, and the
dashboard is a way of handing three of its conclusions to someone who will not
read them.

The part worth talking about is the targeting curve: the model was not the hard
part, ranking by the right thing was. Ranking by probability is the obvious
choice and it spends the whole budget on customers who are cheap to lose.

The other thing worth mentioning is that the export script reconciles itself
against the source tables on every run. That check exists because the case study
prose once drifted out of step with the notebook outputs and nobody noticed until
a number was computed twice (D-027). A dashboard that quietly disagrees with the
report behind it is worse than no dashboard.
