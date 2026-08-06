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
    E4["10 · Churn prediction"]
    E5["11 · Recommendation engine"]
    E6["12 · LLM segment personas"]
    AB["13 · A/B test module<br/>separate public dataset"]
    OUT["14 · Dashboard and written case study"]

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

    classDef done fill:#dff5e1,stroke:#3d7a4e,color:#12331d
    classDef todo fill:#f5f5f5,stroke:#a1a1aa,color:#3f3f46,stroke-dasharray:4 3
    classDef data fill:#e3edfb,stroke:#3b6ea8,color:#12283f

    class S1,S2,S3,S4,S5,S6,E1,E2,E3 done
    class TX,CU data
    class E4,E5,E6,AB,OUT todo
```

Green is built, blue is data, dashed grey is not written yet. Stages 1 to 9 are
complete.

Two things to note in the diagram. Stage 6 produces two tables, and which one an
analysis reads decides what it can say ([D-006](#d-006--keep-rows-with-no-customer-id-in-a-separate-table)).
Stage 13 sits off to the side because a transaction log contains no experiment,
so the A/B module needs its own dataset ([D-002](#d-002--use-uci-online-retail-rather-than-olist-instacart-or-a-behaviour-dataset)).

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
but −2.68% of revenue, so they are not noise. Non-UK rows are 8.12% of rows but
15.18% of revenue, so the analysis keeps all 43 countries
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

### 10 onward

Not built yet. The README roadmap tracks what is finished. This log gains a stage
section and its decision records as each one lands.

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

**Context.** 235,287 rows (22.52% of rows, 13.57% of revenue) have no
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

**Why.** Deleting the negative rows moves the 581483 customer from 5,837th to 8th
by spend, on a real net spend of £2.90. The same distortion, smaller, would run
through every segment. Netting was checked before being adopted: 92.0% of
negative rows match a positive purchase of the same product by the same customer,
so the two sides pair up.

Basket analysis is excluded because a returned product is not evidence of
preference. Feeding returns into the recommendation engine would teach it to
recommend things people sent back.

**Confirmed later.** Negative-quantity rows that are not cancellations were
expected to net to roughly zero revenue, since most are priced at zero and are
write-offs rather than customer returns. The pipeline bears this out: 22,557
negative rows before cleaning become 19,099 after, a drop of 3,458 rows, while
the return total moves only from −1,465,677 to −1,462,402, a difference of 3,275.

---

## D-008 — Split non-product stock codes three ways

**Status:** Decided (2026-08-05)

**Context.** `StockCode` is not always a product. Accounting adjustments (`M`,
`B`, `D`, `S`, `BANK CHARGES`, `AMAZONFEE`, `ADJUST`, `CRUK`) are 1,918 rows,
0.18% of rows but −2.68% of revenue. Postage codes (`POST`, `DOT`, `C2`) carry
+2.29% of revenue. Gift vouchers are 100 rows. `TEST001` is described as "This is
a test product."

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
By money they are not: 43 AMAZONFEE rows carry −260,764. One rule would either
delete half a million pounds of real accounting or leave non-purchases inside
customer purchase histories.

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
25,526 rows against 60,742 in October and 84,711 in November.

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

**Why.** Non-UK rows are 8.12% of rows but 15.18% of revenue, close to twice the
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
