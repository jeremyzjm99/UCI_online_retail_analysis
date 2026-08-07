# Project Log

How this project was built and why each choice was made.

The route comes first, then what happened at each stage, then the decision
records the stages link to. Choices with a real alternative get a numbered
record. Routine coding steps do not.

---

## The route

```mermaid
flowchart TD
    S1["1 · Frame the project<br/>five gaps to close · D-001"]
    S2["2 · Choose the data<br/>Online Retail II · D-002 · D-003"]
    S3["3 · Download<br/>scripts/download_data.py"]
    S4["4 · Health check — measure only"]
    S5["5 · Verify, and price every rule — measure only"]
    S6["6 · Clean<br/>notebooks/01_cleaning.ipynb · D-004 … D-011"]

    TX[("transactions_clean<br/>1,027,003 rows · 19.0M")]
    CU[("customers_clean<br/>796,436 rows · 16.5M")]

    E1["7 · Exploratory analysis<br/>notebooks/02_eda.ipynb"]
    E2["8 · RFM segmentation<br/>notebooks/03_rfm.ipynb · D-012 … D-014"]
    E3["9 · Cohort retention<br/>notebooks/04_cohort.ipynb · D-015 · D-016"]
    E4["10 · Churn prediction<br/>notebooks/05_churn.ipynb · D-017 … D-019"]
    E5["11 · Recommendation engine<br/>notebooks/07_recommendations.ipynb · D-022 · D-023"]
    E6["12 · LLM segment personas<br/>notebooks/08_personas.ipynb · D-024 · D-025"]
    AB["13 · A/B test design<br/>notebooks/06_ab_design.ipynb · D-020 · D-021"]
    OUT["14 · Written case study<br/>README.md"]
    BI["15 · Dashboard export<br/>scripts/export_for_bi.py · D-026"]
    TAB["Tableau Public<br/>built by hand · DASHBOARD.md"]
    AUD["16 · Number audit<br/>D-027"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6
    S6 --> TX
    S6 --> CU
    TX --> E1
    TX --> E5
    CU --> E2
    CU --> E3
    CU --> E4
    E2 --> E6
    E1 --> OUT
    E3 --> OUT
    E4 --> OUT
    E5 --> OUT
    E6 --> OUT
    AB --> OUT
    TX --> BI
    CU --> BI
    E4 --> BI
    BI --> TAB
    OUT --> AUD

    classDef done fill:#dff5e1,stroke:#3d7a4e,color:#12331d
    classDef todo fill:#f5f5f5,stroke:#a1a1aa,color:#3f3f46,stroke-dasharray:4 3
    classDef data fill:#e3edfb,stroke:#3b6ea8,color:#12283f

    class S1,S2,S3,S4,S5,S6,E1,E2,E3,E4,AB,E5,E6,OUT,BI,AUD done
    class TX,CU data
    class TAB todo
```

Green is built, blue is data, dashed grey is not built yet. Everything in this
repository is complete; the dashed box is the Tableau workbook, which is
assembled by hand in Tableau Desktop from the exported tables and the
specification in [DASHBOARD.md](DASHBOARD.md).

Two things to note in the diagram. Stage 6 produces two tables, and which one an
analysis reads decides what it can say ([D-006](#d-006--keep-rows-with-no-customer-id-in-a-separate-table)).
Stage 13 sits off to the side because a transaction log contains no experiment.
It was designed rather than run, on this project's own churn output rather than
an imported dataset ([D-020](#d-020--design-the-ab-test-on-this-projects-own-data-instead-of-importing-an-unrelated-dataset)) — see [D-002](#d-002--use-uci-online-retail-rather-than-olist-instacart-or-a-behaviour-dataset)).

---

## Stage by stage

### 1 · Frame the project

Two earlier portfolio projects left five things uncovered: quantified business
impact, a commercial domain, statistical inference, individual-level analytics,
and predictive modelling. The scope was set to cover all five —
[D-001](#d-001--build-a-customer-analytics-project-on-e-commerce-transaction-data).

### 2 · Choose the data

Cohort retention and churn need customers who buy more than once over a long
enough period to watch them leave. That requirement ruled the candidates in and
out ([D-002](#d-002--use-uci-online-retail-rather-than-olist-instacart-or-a-behaviour-dataset)).
Of the two editions of the chosen dataset, the longer one won: 25 months can be
split into a feature window and a label window, 13 months cannot
([D-003](#d-003--use-online-retail-ii-rather-than-the-original-online-retail)).

### 3 · Download

`scripts/download_data.py` fetches and unpacks the workbook. The data is not
committed, so this script is what makes the project reproducible from a clone.

### 4 · Health check, changing nothing

The raw file was measured before any cleaning rule was written, so the rules
could be chosen against real numbers.

Findings: the two sheets overlap by nine days, 22.77% of rows have no customer,
2.15% carry a negative quantity, and some stock codes are not products. The
number that mattered most was repeat purchasing — **75.4% of customers order more
than once and 70.9% are active in two or more months.** A low figure here would
have forced the dataset choice in stage 2 to be reversed.

### 5 · Verify, and price every rule

Two more checks, still measure-only. The first compared the overlapping window
row by row and found it identical, which decides how to fix it. The second
attached a row count and a revenue figure to every candidate rule.

Pricing the rules changed two answers. Accounting adjustments are 0.18% of rows
but −1.83% of revenue, so they are not noise. Non-UK rows are 8.25% of rows but
15.09% of revenue, so the analysis keeps all 43 countries
([D-011](#d-011--keep-all-countries)) rather than taking the usual UK-only
shortcut.

These checks ran as throwaway scripts at the time. They now sit inside
[`notebooks/01_cleaning.ipynb`](../notebooks/01_cleaning.ipynb) next to the rules
they support, so they re-run whenever the cleaning does.

### 6 · Clean

[`notebooks/01_cleaning.ipynb`](../notebooks/01_cleaning.ipynb). Five steps, each
one decision, each reporting what it removed in rows and in revenue. Running the
notebook writes the two cleaned tables and `outputs/tables/cleaning_audit.csv`,
which is where these counts come from.

| Step | What it removes | Decision | Rows | Revenue |
| --- | --- | --- | ---: | ---: |
| | Raw workbook, both sheets concatenated | | 1,067,371 | 19,287,251 |
| 1 | The nine days of December 2010 both sheets contain | [D-004](#d-004--remove-the-duplicated-december-2010-window-by-trimming-the-first-sheet) | −22,523 | −377,488 |
| 2 | Rows identical on every field, timestamp included | [D-005](#d-005--drop-remaining-exact-duplicate-rows) | −11,812 | −54,228 |
| 3 | Test products `TEST001`, `TEST002` | [D-008](#d-008--split-non-product-stock-codes-three-ways) | −17 | −204 |
| 4 | Rows priced at or below zero | [D-009](#d-009--drop-rows-priced-at-or-below-zero) | −6,016 | +158,676 |
| | **`transactions_clean`** — revenue, products, seasonality | | **1,027,003** | **19,014,006** |
| 5 | Rows with no `Customer ID`, and accounting entries | [D-006](#d-006--keep-rows-with-no-customer-id-in-a-separate-table), [D-008](#d-008--split-non-product-stock-codes-three-ways) | −230,567 | −2,520,898 |
| | **`customers_clean`** — RFM, cohort retention, churn | | **796,436** | **16,493,109** |

Step 4 raises revenue because the rows it drops carry negative money: five
bad-debt entries priced below zero, two of them at −53,594 and −44,031.

Two rules remove no rows and are not in the table.
[D-007](#d-007--net-returns-against-purchases-but-exclude-them-from-basket-analysis)
leaves returns in place so they net off when customer value is summed.
[D-010](#d-010--cut-the-analysis-at-2011-11-30) keeps December 2011 but flags it,
so trends can exclude the part month without losing the rows.

The notebook also lists every stock code no rule accounts for. That list caught
`ADJUST2`, an accounting entry that was reaching the customer table as a
purchase. See the revision note in
[D-008](#d-008--split-non-product-stock-codes-three-ways).

### 7 · Exploratory analysis

[`notebooks/02_eda.ipynb`](../notebooks/02_eda.ipynb). Six questions about the
business before any modelling starts.

Four findings carry forward. The top 5% of customers hold 51% of revenue, which
is the case for segmenting. One-off customers are 24% of the base and 2.7% of
revenue, so the money is in retention rather than acquisition. November peaks in
both years and December halves, which fits a wholesaler supplying shops rather
than a retailer selling to households — the data shows the shape but cannot prove
the explanation. And 76% of customers order more than once, which is the
behaviour cohort and churn analysis need.

### 8 · RFM segmentation

[`notebooks/03_rfm.ipynb`](../notebooks/03_rfm.ipynb). 5,849 customers scored on
recency, frequency and monetary value, then grouped into eight segments.
D-012 to D-014.

Champions and Loyal are 36.7% of customers and 75.1% of revenue. At Risk and
Cannot Lose are 1,213 customers with a median of six and nine orders who have
gone quiet, which makes them the retention target. Lost and Hibernating are 28.4%
of the list and 4.4% of revenue.

Writes `data/processed/rfm_segments.parquet` for the churn model and the LLM
personas.

### 9 · Cohort retention

[`notebooks/04_cohort.ipynb`](../notebooks/04_cohort.ipynb). Customers grouped by
first order month and followed forward. D-015 and D-016.

The curve is almost entirely its first step: 100% to 24.8% between the first
order and the next month, then 24.8% to 14.2% over the following nine months. The
second order is where customers are won or lost, not month six, which is where a
typical win-back campaign aims.

The December 2009 cohort had to be dropped as left-censored (D-015), costing
17.8% of the customer base. A rise at month 12 turned out to be the autumn
restock rather than an anniversary effect (D-016).

### 10 · Churn prediction

[`notebooks/05_churn.ipynb`](../notebooks/05_churn.ipynb). Features from
2009-12-01 to 2010-11-30, label from the twelve months after. D-017 to D-019.

4,270 customers, 35.8% churn. Logistic regression scores ROC AUC 0.793 on a
held-out quarter and the random forest does not beat it. An ablation shows the
three RFM features carry the whole score; the other eight add nothing.

The useful part is what happens to the probability afterwards. Ranking a contact
list by probability alone covers 8.5% of the revenue lost to churn at a 10% list.
Ranking by probability times customer value covers 33.4% from the same budget
(D-018).

Writes `data/processed/churn_scores.parquet` and, for the dashboard,
`data/processed/churn_ranked_test.parquet` — the held-out set, so the targeting
curve on the dashboard is the out-of-sample one (D-026).

### 11 · A/B test design

[`notebooks/06_ab_design.ipynb`](../notebooks/06_ab_design.ipynb). Designs the
retention experiment the churn model implies rather than running one, because
transaction data holds no experiment. D-020 and D-021.

Population: the 1,213 At Risk and Cannot Lose customers. Baseline reactivation,
measured on the same customer state a year earlier: 32.3% return within 90 days
with no contact. The design's finding is that the two relevant numbers do not
meet: the campaign breaks even at a lift of about 0.3 points, but this sample can
only detect 7.8 points or more. No lift is reported, because none was measured.

### 12 · Product recommendations

[`notebooks/07_recommendations.ipynb`](../notebooks/07_recommendations.ipynb).
Association rule mining (FP-Growth) on positive-quantity product rows. D-022 and
D-023.

603 rules covering 234 of 4,725 products. The rules that survive are genuine
matched sets — dollhouse rooms, paired mugs, front/back-door key fobs — checked
by eye before being trusted. Four of the five best-selling products have no
qualifying rule: a best seller sells on broad independent demand, and a strong
association instead marks products usually bought as a pair. The method finds
cross-sell in the middle of the catalogue, not more reasons to buy the top
seller.

Writes `outputs/tables/recommendation_rules.csv`.

### 13 · Segment personas

[`notebooks/08_personas.ipynb`](../notebooks/08_personas.ipynb). Each RFM segment
written up as a behavioural description plus a draft retention email, generated
via the Claude API from the segment's aggregate statistics. D-024 and D-025.

Generation runs in a script and writes a committed JSON file; the notebook only
reads it, so re-running costs nothing and the personas stay stable. The prompt
forbids invented demographics, the response shape is fixed with a JSON schema
rather than requested in prose, and the notebook checks figures quoted in the
generated text against the segment table — all four spot-checks match.

### 14 · Written case study

The [README](../README.md). Leads with what the analysis found, then what it
could not establish, then the data problems and the method table. The order is
deliberate — a reader who stops after the first screen should still have the
findings.

### 15 · Dashboard

[`scripts/export_for_bi.py`](../scripts/export_for_bi.py) exports a seven-table
star schema; [DASHBOARD.md](DASHBOARD.md) specifies three dashboards on it, sheet
by sheet. Tableau rather than Power BI, because a `.pbix` in a repository cannot
be opened without the software and a Tableau Public workbook is a link anyone can
click. D-026.

The build itself happens in Tableau Desktop and is not in this repository. What
is here is the data it runs on and the specification it follows. Published at
[public.tableau.com](https://public.tableau.com/app/profile/jeremy.zhang2829/viz/E-commercecustomeranalyticswhotocontactandwhythatorder/Dashboard1).

### 16 · Number audit

Every figure quoted in the notebooks, the README and this log, checked against a
live notebook output. Ten stale numbers, one misread coefficient and three
unsourced figures were found and fixed; where a number had no output behind it,
the notebook was changed to print it rather than the prose corrected. D-027.

---

## How to read the decision records

| Status | Meaning |
| --- | --- |
| Decided | Settled, with the reasoning below |
| Open | Still being decided |
| Revised | Changed later; the original reasoning is kept along with the reason for the change |

Each record states what the decision cost in rows and in money. Where something
was assumed rather than checked, the record says so.

---

## D-001 — Build a customer analytics project on e-commerce transaction data

**Status:** Decided (2026-08-04)

**Context.** Two earlier portfolio projects covered SQL/pandas/Power BI analysis
and an automated LLM pipeline. Five things were missing: quantified business
impact, a commercial domain, statistical inference, individual-level analytics,
and predictive modelling.

**Decision.** Build a customer analytics case study covering RFM segmentation,
cohort retention, churn prediction, an A/B test module, and quantified
recommendations, with a product recommendation engine and LLM-generated segment
personas on top.

**Why.** Transaction data with repeat purchases supports segmentation, retention
and churn from one table, so a single dataset covers four of the five gaps. A/B
testing is the exception. It is not present in transaction data and is handled
separately (D-002).

---

## D-002 — Use UCI Online Retail rather than Olist, Instacart, or a behaviour dataset

**Status:** Decided (2026-08-04)

**Context.** Cohort retention and churn modelling both need customers who buy
more than once, over a period long enough to observe them leaving. That
requirement rules datasets out, not size or recency.

**Decision.** Use the UCI Online Retail data as the main dataset. Source a
separate public A/B test dataset for the experimentation module.

**Alternatives rejected.**

- *Olist (Brazilian e-commerce, 2016–2018).* Richer schema and product reviews,
  but very few customers order more than once, so retention, cohort and churn
  analysis would all have had too little signal. Reviews only mattered for
  sentiment analysis, which is out of scope.
- *Instacart.* Strong basket data, but no price field and anonymised timestamps.
  No money means no monetary value in RFM and no revenue impact to quantify. No
  real dates means no cohorts.
- *REES46 behaviour data (2019–2020).* More recent, real, and would have allowed
  a conversion funnel. Rejected because its repeat-purchase rate was unverified,
  its seven-month span is short for cohort work, and its size is a burden. The
  recency gain was judged smaller than the risk of repeating the Olist problem.
- *Sample Superstore.* Around 10k rows and too clean to be credible.

**Known cost.** The data runs from 2009 to 2011, so it is roughly fifteen years
old, and it is a widely used dataset. Public transaction data with customer-level
purchase histories is rarely released and recent alternatives are mostly
synthetic, so recency was traded for real repeat-purchase behaviour. Depth of
analysis is what separates this from other work on the same dataset (D-001).

**Verified afterwards.** Repeat purchasing was measured before any analysis was
written: 5,942 customers, 75.4% with two or more orders, 70.9% active in two or
more distinct months. Olist could not offer this.

---

## D-003 — Use Online Retail II rather than the original Online Retail

**Status:** Decided (2026-08-04)

**Context.** Two versions of the same retailer's data exist. The original covers
2010-12 to 2011-12, about 13 months and 542k rows. Online Retail II adds a year
in front, covering 2009-12 to 2011-12, about 25 months and 1.07M rows. The schema
is the same. Three columns are renamed: `InvoiceNo`→`Invoice`,
`UnitPrice`→`Price`, `CustomerID`→`Customer ID`.

**Decision.** Use Online Retail II.

**Why.** The extra year makes a clean churn design possible. 25 months splits
into a 12-month feature window and a 12-month label window, so features come only
from behaviour that precedes the outcome. 13 months forces the feature window
down to a few months, which weakens the features and shrinks the modelling
population. Cohort analysis also gains 24 monthly cohorts instead of 12.

**Not claimed.** Online Retail II has not been verified as a strict superset of
the original. The overlapping period was never compared against the older file.
Only the two sheets inside Online Retail II were compared (D-004).

---

## D-004 — Remove the duplicated December 2010 window by trimming the first sheet

**Status:** Decided (2026-08-04)

**Context.** Online Retail II ships as two sheets, `Year 2009-2010` (2009-12-01 to
2010-12-09) and `Year 2010-2011` (2010-12-01 to 2011-12-09). The nine days from
2010-12-01 to 2010-12-09 are in both. Concatenating the sheets without checking
adds 22,523 duplicate rows and 1,088 double-counted invoices, which inflates
December 2010 and everything derived from it.

**Decision.** Drop rows dated on or after 2010-12-01 from the first sheet, then
concatenate.

**Why not `drop_duplicates()` on the combined frame.** It would also remove the
11,812 within-sheet duplicates, which are a separate question with a separate
answer (D-005). Trimming removes only what the concatenation created.

**Why trim the first sheet and not the second.** The first sheet stops on
2010-12-09. The second covers December 2010 in full. Trimming the second would
discard 10–31 December 2010.

**Verification.** The two overlapping slices were sorted and compared row by row
and are identical, so this is a duplication rather than a revision. The
arithmetic closes: 34,335 duplicates before the trim minus 11,812 after equals
the 22,523 rows removed. December 2010 falls from 65,004 rows to 42,481 and
remains a complete month.

**Cost.** 22,523 rows removed. Combined data: 1,044,848 rows, 18,909,762 in
revenue before any further cleaning.

---

## D-005 — Drop remaining exact duplicate rows

**Status:** Decided (2026-08-05)

**Context.** After D-004, 11,812 rows remain that are exact duplicates within a
single sheet: same invoice, product, quantity, price and timestamp. That is 1.13%
of rows and 0.29% of revenue.

**Decision.** Drop them.

**Why.** A repeated line item on one invoice is possible, but an identical
timestamp to the minute suggests a write that happened twice. The revenue at
stake is small enough that either answer leaves the headline numbers intact.
Keeping them would overstate how often two products appear on the same invoice,
which feeds the recommendation engine.

**Acknowledged.** This cannot be proven from the data. Some of these rows may be
genuine.

---

## D-006 — Keep rows with no Customer ID, in a separate table

**Status:** Decided (2026-08-05)

**Context.** 229,202 rows (22.32% of rows, 14.33% of revenue) have no
`Customer ID`. They cannot support customer-level analysis. The revenue on them
was still earned.

**Decision.** Keep them, and produce two tables:

- `transactions_clean` — every row that survives cleaning. Used for revenue,
  product and seasonality work.
- `customers_clean` — the subset with a `Customer ID`. Used for RFM, cohort
  retention and churn.

**Why.** Dropping them would understate revenue by 13.57%, and every business
number in the case study would be wrong by that margin. Restricting the
customer-level work instead keeps each analysis on the population it can support.

**Cost.** The two tables report different figures, so every number has to name
which one it came from.

---

## D-007 — Net returns against purchases, but exclude them from basket analysis

**Status:** Decided (2026-08-05)

**Context.** 19,165 rows carry a cancellation invoice (prefix `C`) and 22,557 rows
have a negative quantity. Both come to about −1.47M, or −7.75% of revenue. Two
further invoices use an `A` prefix for bad-debt adjustments. The largest order in
the dataset, invoice 581483 for 80,995 units of PAPER CRAFT, LITTLE BIRDIE at
168,470, is cancelled in full by invoice C581484 twelve minutes later.

**Decision.** Keep negative rows, labelled by invoice type. Customer-level
monetary value is the sum of signed revenue, so returns net off. Basket and
recommendation work uses positive-quantity rows only.

**Why.** Deleting the negative rows moves the 581483 customer from 5,866th to 8th
by spend, on a real net spend of £2.90. The same distortion, smaller, would run
through every segment. Netting was checked before being adopted: 92.0% of
negative rows match a positive purchase of the same product by the same customer,
so the two sides pair up.

Basket analysis is excluded because a returned product is not evidence of
preference. Feeding returns into the recommendation engine would teach it to
recommend things people sent back.

**Confirmed later.** Negative-quantity rows that are not cancellations were
expected to carry roughly no revenue, since most are priced at zero and are
write-offs rather than customer returns. The raw file makes it exact rather than
roughly: of 22,950 negative rows, the 3,457 without a `C` invoice prefix are
every one priced at zero and carry £0 between them. The other 19,493 are
cancellations and account for the whole −1,527,041.

After cleaning, 19,099 negative rows remain at −1,462,402. The gap of 3,851 rows
and −64,640 is de-overlapping and de-duplication removing cancellation rows, not
write-offs.

**Revised (2026-08-06).** This paragraph previously gave the drop as 3,458 rows
and −3,275, which conflated the zero-priced write-offs with rows removed by
earlier steps, and quoted pre-cleaning totals from a superseded run. The
conclusion is unchanged and the evidence for it is stronger than stated.

---

## D-008 — Split non-product stock codes three ways

**Status:** Decided (2026-08-05)

**Context.** `StockCode` is not always a product. On the cleaned transaction
table, accounting adjustments (`M`, `B`, `D`, `S`, `BANK CHARGES`, `AMAZONFEE`,
`ADJUST`, `CRUK`) are 1,882 rows, 0.18% of rows but −1.83% of revenue. Postage
codes (`POST`, `DOT`, `C2`) are 3,771 rows carrying +2.28% of revenue. Gift
vouchers are 78 rows. `TEST001` is described as "This is a test product."

Three signs mark the accounting rows: quantity is always ±1, the price holds a
whole transaction value such as 6,706.71 or −53,594.36, and there is no customer
attached. Postage rows have none of these — they have customers, ordinary
quantities and ordinary prices.

**Decision.** Classify every row as `product`, `postage`, `voucher` or
`adjustment`, and treat each on its own terms:

- `postage` — counts as revenue, because the customer paid it. Excluded from
  product and basket analysis.
- `adjustment` — excluded from customer-level analysis, because it records an
  accounting event. Reported separately so the −507k does not disappear.
- `voucher` — treated as a product. Too small to matter either way.
- `TEST001` — dropped everywhere.

**Why not one rule for all of them.** By row count these codes are half a percent.
By money they are not: 36 AMAZONFEE rows carry −221,520. One rule would either
delete several hundred thousand pounds of real accounting or leave non-purchases
inside customer purchase histories.

**Revised (2026-08-05) — fixed lists were the wrong approach.** The first version
used exact code lists. The notebook reports any code no rule claims, and that
report caught six: `TEST002`, `ADJUST2`, `C3`, `SP1002`, `PADS` and `GIFT`.

`ADJUST2` mattered most. It is an accounting entry, "Adjustment by Peter on Jun 25
2010", and because no rule claimed it, it took the default label and passed into
the customer table as a purchase. `TEST002` is the same test product as `TEST001`
and survived for the same reason.

Two changes followed:

- Codes that come in numbered families are matched by pattern rather than listed:
  `^TEST\d*$`, `^ADJUST\d*$`, `^C\d+$`. A future `TEST003` cannot slip through.
  `SP1002` and `PADS` were filed as unknown when they are ordinary products.
- The customer table now excludes unclassified rows as well as adjustments. An
  unrecognised stock code is not evidence that a purchase happened.

The default label was the real problem. Unclassified rows were being treated as
purchases, so a gap in the rules quietly contaminated the customer data. Printing
the unclassified codes is what surfaced it. A catch-all `else` branch would not
have.

**Result.** Every stock code matches a rule and the unclassified bucket is empty.
Product count rose from 4,737 to 4,739 (`SP1002` and `PADS`), adjustment rows from
1,879 to 1,882, and dropped test rows from 15 to 17.

**Known imprecision.** `PADS` is classified as a product on the strength of its
description, "PADS TO MATCH ALL CUSHIONS". Its price is 0.001 and its quantity is
always 1, which looks more like an internal placeholder than a sale. It is 18 rows
and about zero revenue, so it was left as is rather than given its own rule.

---

## D-009 — Drop rows priced at or below zero

**Status:** Decided (2026-08-05)

**Context.** 6,016 rows, 0.58% of rows and −0.84% of revenue. Zero prices look
like giveaways, samples or a price left blank. The five negative prices are
bad-debt adjustments.

**Decision.** Drop them.

**Why.** A row recording units shipped at no charge pulls down average order value
and average unit price without describing a sale.

**Side effect.** Removing them raises total revenue by 158,676, because the
negative-price rows carry that much between them.

---

## D-010 — Cut the analysis at 2011-11-30

**Status:** Decided (2026-08-05)

**Context.** The data stops on 2011-12-09, so December 2011 is a part month:
25,193 rows against 59,731 in October and 83,077 in November.

**Decision.** Keep the rows in `transactions_clean` but flag them, exclude them
from any monthly trend, and cut the analysis at 2011-11-30.

**Why.** Plotted as a full month, the part month shows a fall in sales that did
not happen.

**Consequence for the churn model.** The 24 usable months split evenly:

| Window | Period | Use |
| --- | --- | --- |
| Feature | 2009-12-01 → 2010-11-30 | Build RFM and behavioural features |
| Label | 2010-12-01 → 2011-11-30 | Observe whether the customer bought again |

Features come only from behaviour that precedes the outcome, so nothing about the
label leaks into the inputs. This split is why Online Retail II was chosen over
the original (D-003). 13 months cannot be halved this way.

---

## D-011 — Keep all countries

**Status:** Decided (2026-08-04)

**Context.** The United Kingdom is 91.9% of rows. Restricting the analysis to one
country is a common simplification.

**Decision.** Keep all 43 countries.

**Why.** Non-UK rows are 8.25% of rows but 15.09% of revenue, close to twice the
revenue per row, which fits larger export wholesale orders. Dropping them would
discard the highest-value customers.

**Confirmed in the EDA.** The UK averages £368 per order, the lowest of the ten
largest markets. Everywhere else averages £635, and the Netherlands £2,202. Order
counts outside the UK are small — Denmark is 53 orders — so those averages are
unstable and are treated as a lead rather than a finding.
---

## D-012 — Use 2011-12-01 as the RFM snapshot date

**Status:** Decided (2026-08-06)

**Context.** Recency is measured against a fixed date. The data runs to
2011-12-09, but D-010 cuts the analysis at 2011-11-30 because December 2011 is a
part month.

**Decision.** Snapshot = 2011-12-01. Recency is days between a customer's last
order and that date.

**Why.** Using the true last date would mix in nine days of a month that is
excluded everywhere else, so recency would disagree with every other figure in
the project.

**Cost.** 5,849 customers are scored instead of 5,877. The missing 28 only
ordered during the excluded part month, so they have no history to score.

---

## D-013 — Score frequency with fixed bands, not quintiles

**Status:** Decided (2026-08-06)

**Context.** Recency and monetary split cleanly into quintiles, about 1,170
customers each. Frequency does not: 1,452 customers, 24.8% of the base, have
exactly one order, so the 20th percentile is 1.

**Decision.** Score frequency on fixed bands — 1, 2, 3–4, 5–9, 10+ — and keep
quintiles for recency and monetary.

**Why.** Forcing five equal groups puts customers with one order into both score
1 and score 2. Two customers with identical behaviour get different scores, and
the split between them is arbitrary. Fixed bands each mean something that can be
stated in a sentence.

**Result.** Bands hold 24.8%, 15.0%, 18.8%, 20.9% and 20.5% of customers, so the
groups stay reasonably even without the arbitrary split. The top band, 10 or more
orders, is 20.5% of customers and 72.5% of revenue.

---

## D-014 — Define segments on recency and frequency, not monetary

**Status:** Decided (2026-08-06)

**Context.** RFM scores can be combined many ways. A common approach concatenates
all three into a code such as 555, which produces 125 groups — too many to act on.

**Decision.** Assign each of the 25 recency-by-frequency cells to one of eight
segments. Monetary is carried alongside for prioritising within a segment rather
than defining membership.

| | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| **R5** | New | New | Loyal | Loyal | Champions |
| **R4** | New | New | Loyal | Loyal | Loyal |
| **R3** | Cooling | Cooling | Loyal | At Risk | At Risk |
| **R2** | Hibernating | Hibernating | At Risk | At Risk | Cannot Lose |
| **R1** | Lost | Lost | Hibernating | Cannot Lose | Cannot Lose |

**Why.** Recency and frequency describe behaviour: whether someone is still
active and whether buying is a habit. Two customers with the same recency and
frequency need the same treatment whatever they spent, so spend ranks them inside
a group instead of splitting the group. Every cell has exactly one label, so the
segments do not overlap and the counts add up.

**Why Cannot Lose is separate from At Risk.** Both have gone quiet. A customer
with nine orders behind them going quiet for 417 days means something different
from one with six going quiet for 176, and the response is different — a direct
conversation rather than a campaign.

**Result.** Champions 542 customers and 48.6% of revenue; Loyal 1,600 and 26.5%;
At Risk 1,011 and 13.7%; Cannot Lose 202 and 4.4%; Hibernating 782 and 2.4%; Lost
876 and 2.0%; New 481 and 1.4%; Cooling 355 and 1.1%.

**Not claimed.** The £2.93m held by At Risk and Cannot Lose is historical spend
over two years, not revenue about to be lost. What is at stake depends on how
much those customers would have bought next, which the churn model estimates.

---

## D-015 — Drop the December 2009 cohort from retention analysis

**Status:** Decided (2026-08-06)

**Context.** Cohorts are defined by a customer's first order month. December 2009
holds 1,042 customers, 17.8% of the base and two and a half times the next
largest month. December 2010, the same calendar month a year later, holds 77.

The data starts in December 2009, so every customer already buying before that
date has their first *observed* order in that month. The group mixes genuine
first-timers with an established customer base.

**Decision.** Exclude the December 2009 cohort. Retention is measured on the 23
cohorts from January 2010 onward, 4,807 customers.

**Why.** The contamination shows in the numbers. Month 1 retention is 36.9% for
that cohort against 24.8% for the rest, and it holds between 34% and 50% through
month 11 while every other cohort falls to 10–20%. Left in, it would pull the
average retention curve up and make the business look better at keeping customers
than it is.

**Cost.** 17.8% of customers cannot be used for retention work. The same
customers are still in the RFM segments, which do not depend on a first-order
date.

---

## D-016 — Compare cohort columns only against cohorts that reach them

**Status:** Decided (2026-08-06)

**Context.** Cohorts joined at different times, so they have been observed for
different lengths. The November 2011 cohort has one month of history; the January
2010 cohort has 22. A retention matrix is therefore triangular, and a column
average taken over all cohorts is drawn from a shrinking, increasingly early set.

**Decision.** Keep the triangle rather than truncating to a common window, and
compute any column comparison only over cohorts present in both columns.

**Why.** Truncating to a common window would throw away most of the observed
data. The risk is comparing a late column against an early one and reading a
composition change as a behaviour change.

**Where it mattered.** Mean retention rises from 14.6% at month 11 to 18.2% at
month 12, which looks like customers returning after a year. Restricted to the 11
cohorts that reach both months, month 11 is 14.1% and month 12 is 18.2%, and 9 of
11 rise — so the rise is real rather than a composition effect.

The cause is not what it first appears. The three cohorts whose month 12 lands in
September, October or November gain 9.9 points. The other eight gain 2.0. The
recovery is mostly the autumn restock showing through the cohort table, the same
seasonality found in monthly revenue during the EDA, rather than customers
returning on the anniversary of their first order. A small anniversary effect may
sit underneath; two points across eight cohorts is not enough to claim one.

---

## D-017 — Split the data by time, not at random

**Status:** Decided (2026-08-06)

**Context.** A churn model needs a period to learn from and a period to be judged
against. The usual `train_test_split` on a single table splits customers at
random, and every row already contains behaviour from the whole time span.

**Decision.** Split by date first. Features come from 2009-12-01 to 2010-11-30.
The label is whether the customer ordered at all between 2010-12-01 and
2011-11-30. The random train/test split then happens inside the feature window,
on customers rather than time.

**Why.** A random split over one period lets the model see a customer's later
behaviour while predicting their earlier behaviour. Scores come out high and mean
nothing, because in production the future is not available. Splitting by time
reproduces the real situation: everything the model sees precedes what it
predicts.

**Cost.** 4,270 customers are modelled instead of 5,849, because only customers
active in the feature window can be scored. Half the data is spent on the label.

This is the design that required Online Retail II over the original 13-month file
(D-003).

---

## D-018 — Rank customers by probability times value, not probability

**Status:** Decided (2026-08-06)

**Context.** The model returns a churn probability per customer. A retention
campaign has a budget, so the probability has to become a ranked contact list.
The obvious ranking is by probability.

**Decision.** Rank by churn probability multiplied by the customer's
feature-window revenue.

**Why.** Ranking by probability alone puts the budget on the cheapest customers
to lose. The model is most confident about customers who ordered once and left,
and those customers are worth almost nothing. On the held-out set, contacting the
riskiest 10% covers £20.1k of the £237.3k lost, 8.5%. Ranking by probability
times value covers £79.3k, 33.4%, from a list the same size.

| Contacted | By probability | By probability × value | A random list |
| --- | --- | --- | --- |
| 10% | £20.1k (8.5%) | £79.3k (33.4%) | 10.0% |
| 20% | £37.4k (15.7%) | £104.9k (44.2%) | 20.0% |
| 30% | £59.2k (24.9%) | £134.3k (56.6%) | 30.0% |

**The random column is the part worth stopping on.** A list drawn at random
covers revenue in proportion to its size, so it sits at 10% for a 10% list. That
is the floor, and ranking by probability is *below* it — at every list size from
1% to 49%, and by as much as 6.1 points at a 42% list. Using the model the
obvious way is worse than not using it at all, on the measure the campaign is
actually judged by.

The model itself is fine: ROC AUC 0.793, and it does identify who leaves. What it
identifies best is customers who ordered once and never came back, because they
are the easiest to predict. They are also worth almost nothing, so a
probability-ranked list fills up with cheap losses. Multiplying by value is what
turns a working model into a useful one.

**Cost.** Fewer churners are caught: 36 against 83 at a 10% list. The trade is
deliberate — 36 valuable customers over 83 who spent a few hundred pounds each —
and it only holds while contact costs something.

**Not claimed.** This ranks customers by what is at risk. It does not say
contacting them changes the outcome. Whether a retention offer works is a
separate question and needs an experiment, which is what the A/B module is for.

---

## D-019 — Keep the logistic regression over the random forest

**Status:** Decided (2026-08-06)

**Context.** Both models were fitted on the same features and the same split.
Logistic regression scored ROC AUC 0.793, the random forest 0.790.

**Decision.** Use the logistic regression.

**Why.** No accuracy is given up, the coefficients can be read, and there is
nothing to explain about a black box disagreeing with a simple model.

**Related finding — the features are RFM.** An ablation shows where the score
comes from:

| Features | Count | AUC |
| --- | ---: | ---: |
| recency only | 1 | 0.744 |
| recency, frequency, monetary | 3 | 0.794 |
| plus five behavioural features | 8 | 0.791 |
| all | 11 | 0.793 |

The eight extra features add nothing, because they restate the same three: units
and product counts track frequency, average order tracks monetary, days between
orders tracks recency. The model is kept at eleven features because the ablation
is the finding; a production version would use three.

**Caveat on the coefficients.** Most signs read the way the raw rates do:
`recency` is the strongest positive at +0.614, `monetary` the strongest negative
at −1.130. Two do not. `frequency` (+0.287) and `units` (+0.397) come out
positive, implying that customers who order more churn more, which contradicts
the raw rates directly — 62% of one-order customers never return against 5% of
those with ten or more. Those two are absorbing correlation with the features
they overlap. The coefficient signs are read as direction only, not as effect
sizes, and the two that disagree with the data are not read at all.

**Revised (2026-08-06).** This record originally attributed the sign problem to
`monetary`, calling it "a small positive coefficient". It is neither positive nor
small — it is −1.130, the largest coefficient in the model. The claim was written
from an earlier run and never re-checked after the cleaning pipeline changed
(D-008) and the notebooks were re-executed. The caveat itself survives; it
attaches to different features. The targeting figures in D-018 were stale from
the same cause and were corrected at the same time.

---

## D-020 — Design the A/B test on this project's own data instead of importing an unrelated dataset

**Status:** Decided (2026-08-06)

**Context.** D-002 already established that transaction data contains no
experiment and that the A/B module needs a separate dataset. The first attempt at
this used a public mobile-game A/B dataset (Cookie Cats, gate placement vs
retention) because it tests retention and a script to fetch it was already
working.

**Decision.** Drop the mobile-game dataset. Design, rather than run, an A/B test
using the churn model's own output: the population, baseline, and economics come
from this business's real customers.

**Why.** A game's day-1 retention has nothing to do with a wholesaler's
repurchase behaviour, and the switch from a wholesale case study to a mobile game
would read as evidence hunting rather than analysis. Designing a test on the
churn model's At Risk and Cannot Lose segments keeps the module inside the same
story: segmentation finds who is valuable, cohort analysis finds when they leave,
churn prediction finds who is leaving now, and the experiment design asks whether
contacting them would help.

**Cost.** No experiment actually ran, so there is no lift to report. Every number
in the module is a design parameter, not a result, and D-021 states that
distinction so it cannot be read as one.

---

## D-021 — Report the experiment design, not a result, and state that the test is underpowered for the profitable range

**Status:** Decided (2026-08-06)

**Context.** The eligible population is 1,213 customers (At Risk + Cannot Lose),
606 per arm at a 50/50 split. Their baseline 90-day reactivation rate, measured
on the same customer state a year earlier, is 32.3%. A reactivated customer
spends £591 on average in the 90 days that follow.

**Decision.** Report four things, and no lift: the population and metric
definitions, the measured baseline, the minimum detectable effect at 80%
power/alpha 0.05, and the break-even lift implied by a range of contact costs.
State plainly that no campaign was run.

**Why.** The two numbers do not meet. At £2 per contact the campaign is
profitable from a lift of 0.3 percentage points. The test, at this sample size,
can only reliably detect a lift of 7.8 points or more. Every effect between 0.3
and 7.8 points is worth having and invisible to the test as scoped.

Enlarging the pool does not close the gap at any size this business can supply:
adding Hibernating customers brings the detectable effect to about 6.3 points,
pooling every inactive customer to about 4.4, and none of these reach the 1–3
point range where a low-cost campaign is actually decided.

**What this is not.** Not a claim that a retention campaign would fail. A null
result under this design would only rule out an 7.8-point effect or larger; nothing
about a 2-point lift, which would still be profitable, would be learned from it.

**Recommendation.** Run it anyway, because email contact is cheap and an 8-point
effect is worth knowing about, but decide in advance that a null result means
"no effect this large," not "retention campaigns do not work here."

**Not addressed.** Contact cost was assumed rather than sourced, and the
break-even figure is on revenue rather than margin, which is likely several times
smaller on a wholesale business. Redoing the break-even with a real margin figure
would raise it and narrow the profitable range further.

---

## D-022 — Build baskets from positive-quantity product rows only

**Status:** Decided (2026-08-06)

**Context.** `transactions_clean` includes returns, postage and accounting rows
alongside products (D-007, D-008). A basket built from every row would treat a
refunded item as evidence of preference and a postage line as something bought
alongside a product.

**Decision.** Restrict basket rows to `item_type == "product"` and
`Quantity > 0`, then drop orders left with only one distinct product, since a
single-item order has no second item to associate it with.

**Why.** This follows directly from D-007, which reserved positive-quantity rows
for basket work when returns were netted rather than dropped. Feeding a return
in would teach the model to recommend items people sent back.

**Cost.** 8.1% of orders (3,208) are single-product and contribute nothing to the
rule set, though they still count in every revenue and customer figure elsewhere.

---

## D-023 — Use FP-Growth with `min_support = 0.01`, and report coverage as a limitation rather than hide it

**Status:** Decided (2026-08-06)

**Context.** FP-Growth finds itemsets appearing in at least a given share of
baskets. Tested at four thresholds on 36,308 baskets: 0.02 gave 397 itemsets,
0.01 gave 1,631, 0.005 gave 10,246, 0.003 gave 56,483. All ran in under 15
seconds even at the lowest threshold, so speed did not decide this.

**Decision.** `min_support = 0.01` — a combination must appear in at least 363
baskets. Rules are further cut to confidence ≥ 0.3 and lift ≥ 3 for the usable
set, with one product predicting one other so each rule reads as a sentence.

**Why.** Lower thresholds mostly added pairs seen a handful of times — support
without evidence, not a stronger signal. The top rules by lift at this threshold
were checked by eye before trusting the method: dollhouse room sets, matched
mug pairs, front/back door key fobs, colourways of the same cup. These are
genuine deliberate pairs, which is what association rules are supposed to find.

**Result.** 603 usable rules covering 234 of 4,725 products, 5%. Four of the five
best-selling products by revenue (D-004's top-products table) have no rule
clearing the threshold; only the spotty jumbo bag does, paired with other
colourways of itself.

**Why this is reported as a finding, not adjusted away.** A best seller is
popular because it sells broadly and independently — that is what makes it a
best seller. A strong association instead marks products usually bought *as a
pair*. Lowering the threshold to force the top sellers to show a partner would
manufacture a signal that is not there. The honest statement is that basket
analysis finds cross-sell opportunities in the middle of the catalogue, not
additional reasons to buy what is already the top seller.

---

## D-024 — Generate personas in a script, not in the notebook

**Status:** Decided (2026-08-06)

**Context.** The persona module calls the Claude API. Unlike every other cell in
this project, that call costs money and returns different text each time it runs.
A reader who re-runs the notebook would be billed for it and would see different
personas than the ones described in the surrounding markdown.

**Decision.** Generation lives in
[`scripts/generate_personas.py`](../scripts/generate_personas.py) and writes
`data/processed/segment_personas.json`. The notebook only reads that file.

**Why.** It makes the notebook free and deterministic to re-run, and it keeps the
committed output stable so the commentary about it stays accurate.

**Why the JSON is committed.** `data/processed/` is otherwise git-ignored, because
everything in it regenerates for free. This file does not — it costs an API call
and needs a key. It is small text, so `.gitignore` carries an explicit exception
for it and reviewers can read the generated personas without an API key of their
own.

**Cost.** The committed personas can drift from the segment statistics if the RFM
segmentation changes and the script is not re-run. The notebook mitigates this by
checking quoted figures against the current data rather than assuming.

---

## D-025 — Constrain the model at the API level, and check what it wrote

**Status:** Decided (2026-08-06)

**Context.** Asked for a customer "persona", a language model reliably invents a
named individual with an age, a location, and values — none of which exist in a
transaction table. Fluent output also invites being taken on trust.

**Decision.** Three constraints in the prompt, one at the API level, and a
verification cell in the notebook.

Prompt constraints:

- **No invented people.** Explicitly: no fictional named individual, no age, no
  household, no demographic detail the data does not contain. Behaviour only.
- **Wholesale framing.** The model is told these are shops restocking, which
  comes from the EDA rather than being assumed — a median order of £231 across
  dozens of units is a trade order.
- **Plain copy.** No exclamation marks, no "exclusive", no fake urgency, and no
  thanking a lapsed customer for their "continued loyalty".

API-level: the response shape is fixed with a JSON schema
(`output_config.format`) rather than asked for in prose. An earlier run returned
the four fields as four *separate* JSON objects, which is not parseable; a schema
makes that shape impossible rather than merely unlikely.

Verification: the notebook checks figures quoted in the generated text against
the segment table. All four spot-checks match.

**Model.** `claude-opus-5`. An earlier draft used `claude-sonnet-5` to save cost;
that was reversed — the saving is negligible across eight short calls, and the
model choice is not one to make quietly on the user's behalf.

**Known limitation, stated in the notebook.** The model sees aggregate statistics
only, so a persona describes the median customer and nothing else. "Orders every
week or two" is true of the median and false of the customer who ordered nine
times in a month and stopped. The generated emails are also *draft* copy: nobody
at the business has reviewed them, and they reference stock counts and
attachments that would have to actually exist.

**Subject-line collisions.** Each segment is generated in its own request, so the
model cannot see what it wrote for the others, and near-identical subject lines
across similar segments are the predictable result rather than a failure. A
dedupe pass detects collisions and rewrites only the affected lines. It found
none on the final run, having caught a real collision between At Risk and Lost on
an earlier one.

---

## D-026 — Build the dashboard in Tableau, and export a star schema for it

**Status:** Decided (2026-08-06)

**Context.** The roadmap listed a Power BI dashboard. It is the one item that
does not close a gap the project was built to close — the earlier immigration
project already covers Power BI (D-001). The choice was Power BI again, Tableau,
or dropping it.

**Decision.** Tableau Public, fed by
[`scripts/export_for_bi.py`](../scripts/export_for_bi.py). The build is specified
in [DASHBOARD.md](DASHBOARD.md).

**Why.** Two reasons, in order of weight.

A `.pbix` file in a repository cannot be opened without Power BI Desktop
installed. A Tableau Public workbook is a URL that anyone can click and
interact with. For a portfolio piece, whether the reader can see it decides
everything else.

Second, a Tableau dashboard adds a tool to the portfolio rather than repeating
one. The gap analysis in D-001 does not list a BI tool, so this is
diversification rather than remediation, and the diversifying option costs the
same as the repeating one.

**Not claimed.** Power BI is not the worse tool. If the target roles all name
Power BI, a second Power BI artifact with real DAX would be more directly
relevant. That is a judgement about a job search, not about software.

**Shape of the export.** Seven files, star schema, in `data/processed/bi/`.
Three points where it does more than reshape:

- `fact_orders` is built from every transaction row, so the dashboard's total
  revenue is the £19,014,006 in the case study rather than a filtered subset.
  Orders with no customer ID stay in and are flagged, not dropped.
- `dim_customer` prefixes the two revenue families, `revenue_all_time` against
  `rfm_monetary`. They differ for 653 customers by £342,639, because RFM stops at
  the analysis window. Unprefixed, someone drags the wrong one onto a chart and
  disagrees with the case study by that amount without noticing.
- `fact_targeting_curve` is computed rather than reshaped, off the held-out test
  set exported by notebook 5. Rebuilding it in Tableau from `dim_customer` would
  use probabilities from a model refitted on every customer, which is in-sample
  and flatters the result.

**Cost.** The CSVs are 7.4 MB and are not committed, the same rule the rest of
`data/processed/` follows. The script rebuilds them in a few seconds and
reconciles five totals against the source tables every run.

---

## D-027 — Check every quoted number against a live output, and keep the check

**Status:** Decided (2026-08-06)

**Context.** While reconciling the dashboard's targeting curve, one figure came
out at 8.5% where the README said 8.7%. The committed notebook already said 8.5%,
so the prose had been written from an earlier run and never re-checked after the
cleaning pipeline changed (D-008) and the notebooks were re-executed. One
disagreement of that kind implies others.

**Decision.** Audit every number in the notebooks, the README and this log
against live notebook outputs. Where a quoted number had no output behind it at
all, add the code that prints it rather than correcting the prose.

**What the audit found.** Ten stale figures, one misread coefficient, three
numbers with no source.

| | Said | Actually |
| --- | --- | --- |
| Targeting, 10% list, by probability | 8.7% / £20.7k | 8.5% / £20.1k |
| Targeting, 20% list, by probability | 17.4% / £41.4k | 15.7% / £37.4k |
| Targeting, 20% list, by probability × value | 45.6% / £108.1k | 44.2% / £104.9k |
| Churners caught at a 10% list | 34 against 81 | 36 against 83 |
| `AMAZONFEE` | 43 rows, −£260,764 | 36 rows, −£221,520 |
| Customer 16446's rank | 5,837 of 5,939 | 5,866 of 5,942 |
| Accounting adjustments, revenue | −2.68% | −1.83% |
| Non-UK | 8.12% / 15.18% | 8.25% / 15.09% |
| Rows with no `Customer ID` | 235,287 / 13.57% | 229,202 / 14.33% |
| December 2011 against Oct/Nov | 25,526 / 60,742 / 84,711 | 25,193 / 59,731 / 83,077 |

The misread coefficient is recorded in D-019: `monetary` was described as
carrying "a small positive coefficient" when it is −1.130, the largest in the
model. The caveat it supported was real but attached to the wrong features.

The three unsourced numbers were correct. They had been written from memory
rather than from an output, which is the same failure with a luckier result.

**Why fix the code rather than the prose.** A corrected sentence is right until
the next pipeline change. A printed number moves with the pipeline. Notebook 1
now prints the rank comparison, the rows dropped by the price filter, and the
row-and-revenue share of adjustments, postage, vouchers and non-UK rows on one
stated basis. Notebook 7 prints the single-to-single rule count it had been
quoting from nowhere.

**The check itself.** The audit is a short script: pull every number out of the
markdown, pull every number out of that notebook's outputs, report what does not
appear in both, allowing for rounding. It is crude and it flags derived values
that are fine — four survive and are correct by hand — but it found ten errors
that reading had not.

**Cost.** Nothing was wrong with the analysis. Every headline finding survived:
the concentration, the second-order loss point, the ablation, the ranking result.
What was wrong was the reporting of it, which for a case study is not a smaller
problem.

**Not claimed.** This does not make the numbers verified in any strong sense. It
checks that quoted figures match a printed output. An output can be wrong in ways
this never sees.
