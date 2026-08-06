# Project Log

How this project was built, end to end, and why each choice was made.

Read it in order: the route first, then what happened at each stage, then the
decision records the stages link into. Anything with a real alternative gets a
numbered record; routine coding steps do not.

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

    E1["7 · Exploratory analysis"]
    E2["8 · RFM segmentation"]
    E3["9 · Cohort retention"]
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

    class S1,S2,S3,S4,S5,S6 done
    class TX,CU data
    class E1,E2,E3,E4,E5,E6,AB,OUT todo
```

Green is built, blue is data, dashed grey is not written yet. Stages 1 to 6 are
complete.

Two things the diagram is meant to make obvious. Stage 6 produces **two** tables
rather than one, and which one an analysis draws from decides what it can say —
the reason is [D-006](#d-006--keep-rows-with-no-customer-id-in-a-separate-table).
And stage 13 hangs off to the side, because a transaction log contains no
experiment; the A/B module needs its own dataset ([D-002](#d-002--use-uci-online-retail-rather-than-olist-instacart-or-a-behaviour-dataset)).

---

## Stage by stage

### 1 · Frame the project

Two earlier portfolio projects left five things uncovered: quantified business
impact, a commercial domain, statistical inference, individual-level analytics,
and predictive modelling. The scope was set to close all five — see
[D-001](#d-001--build-a-customer-analytics-project-on-e-commerce-transaction-data).

### 2 · Choose the data

Cohort retention and churn both need customers who buy more than once over a long
enough period to watch them leave. That requirement, not size or recency, ruled
the candidates in and out ([D-002](#d-002--use-uci-online-retail-rather-than-olist-instacart-or-a-behaviour-dataset)).
Between the two editions of the chosen dataset, the longer one was picked because
25 months can be halved into a feature window and a label window and 13 months
cannot ([D-003](#d-003--use-online-retail-ii-rather-than-the-original-online-retail)).

### 3 · Download

`scripts/download_data.py` fetches and unpacks the workbook. The data is not
committed; the script is what makes the project reproducible from a clone.

### 4 · Health check, changing nothing

Before writing a single cleaning rule, the raw file was measured. The point was
to choose the rules against real numbers instead of the assumptions that circulate
about this dataset.

What it found: the two sheets overlap by nine days; 22.77% of rows have no
customer; 2.15% carry a negative quantity; a handful of stock codes are not
products at all. And the number the whole project rested on — **75.4% of
customers order more than once, 70.9% are active in two or more months.** Had
that come back low, the dataset choice in stage 2 would have had to be reversed.

### 5 · Verify, and price every rule

Two checks followed, both still measure-only. The first compared the overlapping
window row by row and found it byte-identical — a duplication rather than a
revision, which decides the fix. The second attached a row count *and* a revenue
figure to every candidate rule.

Pricing the rules changed two answers. Accounting adjustments are 0.18% of rows
but −2.68% of revenue, so they could not be waved away as noise. Non-UK rows are
8.12% of rows but 15.18% of revenue, which is why the analysis keeps all 43
countries ([D-011](#d-011--keep-all-countries)) instead of taking the usual
shortcut of UK-only.

These checks ran as throwaway scripts at the time. They now live inside
[`notebooks/01_cleaning.ipynb`](../notebooks/01_cleaning.ipynb) next to the rules
they justify, so the evidence re-runs whenever the cleaning does rather than
sitting in a file nobody executes again.

### 6 · Clean

[`notebooks/01_cleaning.ipynb`](../notebooks/01_cleaning.ipynb). Five steps, each
one decision, each reporting what it removed in rows and in revenue. The notebook
both argues for the rules and applies them: running it writes the two cleaned
tables and `outputs/tables/cleaning_audit.csv`, which is where these counts come
from.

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

Step 4 raises revenue instead of lowering it, because the rows it drops carry
negative money — five bad-debt entries priced below zero, two of them at −53,594
and −44,031.

Two rules remove no rows and so do not appear in the table.
[D-007](#d-007--net-returns-against-purchases-but-exclude-them-from-basket-analysis)
leaves returns in place and lets them net off when customer value is summed.
[D-010](#d-010--cut-the-analysis-at-2011-11-30) keeps December 2011 but flags it,
so trends can exclude the part month without the rows being lost.

The pipeline also reports every stock code no rule accounts for. That report is
what caught `ADJUST2` — an accounting entry that had been reaching the customer
table as though it were a purchase. See the revision note in
[D-008](#d-008--split-non-product-stock-codes-three-ways).

### 7 onward

Not built yet. The roadmap in the README tracks what is finished; this log gains
a stage section and its decision records as each one lands.

---

## How to read the decision records

| Status | Meaning |
| --- | --- |
| Decided | Settled, with the reasoning below |
| Open | Still being decided |
| Revised | Changed later; the original reasoning is kept, along with the reason for the change |

Every record states what the decision cost, in rows and in money, so the
trade-off is visible rather than asserted. Where something was assumed rather
than checked, the record says so.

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
personas layered on top.

**Why.** Transaction data with repeat purchases supports segmentation, retention
and churn from a single table, so one dataset covers four of the five gaps. A/B
testing is the exception — it is not present in transaction data and is handled
separately (see D-002).

---

## D-002 — Use UCI Online Retail rather than Olist, Instacart, or a behaviour dataset

**Status:** Decided (2026-08-04)

**Context.** Cohort retention and churn modelling both require the same thing:
customers who buy more than once, over a period long enough to observe them
leaving. That requirement, not size or recency, is what rules datasets out.

**Decision.** Use the UCI Online Retail data as the main dataset. Source a
separate public A/B test dataset for the experimentation module.

**Alternatives rejected.**

- *Olist (Brazilian e-commerce, 2016–2018).* Richer schema and product reviews,
  but very few customers order more than once. Retention, cohort and churn
  analysis would all have had too little signal. Reviews only mattered for
  sentiment analysis, which is out of scope.
- *Instacart.* Strong basket data, but no price field and anonymised timestamps.
  Without money there is no monetary value in RFM and no revenue impact to
  quantify; without real dates there are no cohorts.
- *REES46 behaviour data (2019–2020).* More recent, real, and would have allowed
  a conversion funnel. Rejected on the grounds that its repeat-purchase rate was
  unverified, its seven-month span is short for cohort work, and its size is a
  burden. The recency gain was judged smaller than the risk of repeating the
  Olist problem.
- *Sample Superstore.* Around 10k rows and too clean to be credible.

**Known cost.** The data runs from 2009 to 2011, so it is roughly fifteen years
old, and it is a widely used dataset. Public transaction data with customer-level
purchase histories is rarely released and recent alternatives are mostly
synthetic, so recency was traded for real repeat-purchase behaviour. The dataset
being well known is addressed by depth of analysis rather than by switching
datasets — see the analysis scope in D-001.

**Verified afterwards.** The repeat-purchase rate was measured before any
analysis was written: 5,942 customers, 75.4% with two or more orders, 70.9%
active in two or more distinct months. This is what Olist could not offer.

---

## D-003 — Use Online Retail II rather than the original Online Retail

**Status:** Decided (2026-08-04)

**Context.** Two versions of the same retailer's data exist. The original covers
2010-12 to 2011-12 (about 13 months, 542k rows). Online Retail II prepends a
year, covering 2009-12 to 2011-12 (about 25 months, 1.07M rows). The schema is
the same; three columns are renamed (`InvoiceNo`→`Invoice`, `UnitPrice`→`Price`,
`CustomerID`→`Customer ID`).

**Decision.** Use Online Retail II.

**Why.** The extra year is what makes a clean churn design possible. With 25
months the data splits into a 12-month feature window and a 12-month label
window, so features are built only from behaviour that precedes the outcome being
predicted. With 13 months the feature window has to be squeezed to a few months,
which weakens the features and shrinks the modelling population. Cohort analysis
also improves: 24 monthly cohorts instead of 12.

**Not claimed.** Online Retail II has not been verified to be a strict superset
of the original — the overlapping period was not compared against the older file,
only the two sheets within Online Retail II were compared (D-004).

---

## D-004 — Remove the duplicated December 2010 window by trimming the first sheet

**Status:** Decided (2026-08-04)

**Context.** Online Retail II ships as two sheets, `Year 2009-2010`
(2009-12-01 to 2010-12-09) and `Year 2010-2011` (2010-12-01 to 2011-12-09). The
nine days from 2010-12-01 to 2010-12-09 appear in both. Concatenating the sheets
without checking adds 22,523 duplicated rows and 1,088 double-counted invoices,
which inflates December 2010 and every metric derived from it.

**Decision.** Drop rows dated on or after 2010-12-01 from the first sheet, then
concatenate.

**Why not `drop_duplicates()` on the combined frame.** It would also remove
11,812 within-sheet duplicate rows that are a separate question with a separate
answer (D-005). Trimming removes exactly the rows the concatenation created and
nothing else.

**Why trim the first sheet and not the second.** The first sheet stops on
2010-12-09 while the second covers December 2010 in full. Trimming the second
sheet instead would silently discard 10–31 December 2010.

**Verification.** The two overlapping slices were sorted and compared row by row
and are identical, so the window is a true duplication rather than a revision.
The arithmetic closes: 34,335 duplicates before the trim minus 11,812 after
equals the 22,523 rows removed. December 2010 falls from 65,004 rows to 42,481
and stays a complete month.

**Cost.** 22,523 rows removed. Combined data: 1,044,848 rows, 18,909,762 in
revenue before any cleaning.

---

## D-005 — Drop remaining exact duplicate rows

**Status:** Decided (2026-08-05)

**Context.** After the December 2010 window is fixed (D-004), 11,812 rows remain
that are exact duplicates within a single sheet — same invoice, product,
quantity, price and timestamp. That is 1.13% of rows and 0.29% of revenue.

**Decision.** Drop them.

**Why.** A repeated line item on one invoice is possible, but an identical
timestamp to the minute points at a write that happened twice rather than a
customer buying the same thing twice. The revenue at stake is small enough that
either answer leaves the headline numbers intact, while keeping them would
overstate how often two products appear on the same invoice — which is the input
to the recommendation engine.

**Acknowledged.** This cannot be proven from the data alone. Some of these rows
may be genuine.

---

## D-006 — Keep rows with no Customer ID, in a separate table

**Status:** Decided (2026-08-05)

**Context.** 235,287 rows (22.52% of rows, 13.57% of revenue) have no
`Customer ID`. They cannot carry customer-level analysis, but the revenue on them
was really earned.

**Decision.** Do not drop them. Produce two tables:

- `transactions_clean` — every row that survives cleaning. Used for revenue,
  product and seasonality work.
- `customers_clean` — the subset with a `Customer ID`. Used for RFM, cohort
  retention and churn.

**Why.** Dropping them outright would understate revenue by 13.57%, and every
business number in the case study would be wrong by that margin. Restricting the
customer-level work instead of the whole dataset keeps each analysis on the
population it can actually support.

**Cost.** Any figure quoted from the two tables differs, so every reported number
has to name which table it came from.

---

## D-007 — Net returns against purchases, but exclude them from basket analysis

**Status:** Decided (2026-08-05)

**Context.** 19,165 rows carry a cancellation invoice (prefix `C`), 22,557 rows
have a negative quantity, and both come to about −1.47M, or −7.75% of revenue.
Two further invoices use an `A` prefix for bad-debt adjustments. The largest
order in the dataset, invoice 581483 — 80,995 units of PAPER CRAFT, LITTLE
BIRDIE, 168,470 — is cancelled in full by invoice C581484 the same day.

**Decision.** Keep negative rows, labelled by invoice type. Let customer-level
monetary value be the sum of signed revenue, so returns net off. Use only
positive-quantity rows for basket and recommendation work.

**Why.** Deleting the negative rows alone would leave the 581483 customer looking
like the single largest account in the business, having in fact spent nothing —
and the same distortion, smaller, would run through every segment. Netting was
checked before being adopted: 92.0% of negative rows match a positive purchase of
the same product by the same customer, so the two sides genuinely pair up.

Basket analysis is excluded from the netting because a returned product is not
evidence of preference; feeding returns into the recommendation engine would
teach it to recommend things people sent back.

**Noted, then confirmed.** Negative-quantity rows that are not cancellations were
expected to net to roughly zero revenue, because most of them are priced at zero
— write-offs and breakages rather than customer returns. Running the pipeline
bears this out: 22,557 negative rows before cleaning become 19,099 after, a drop
of 3,458 rows, but the return total moves only from −1,465,677 to −1,462,402, a
difference of 3,275. The rows D-009 removed were carrying almost no money, which
is what a write-off looks like.

---

## D-008 — Split non-product stock codes three ways

**Status:** Decided (2026-08-05)

**Context.** `StockCode` is not always a product. Accounting adjustments (`M`,
`B`, `D`, `S`, `BANK CHARGES`, `AMAZONFEE`, `ADJUST`, `CRUK`) are 1,918 rows —
0.18% of rows but −2.68% of revenue. Postage codes (`POST`, `DOT`, `C2`) carry
+2.29% of revenue. Gift vouchers are 100 rows and negligible. `TEST001` is
described as "This is a test product."

**Decision.** Classify every row into `product`, `postage`, `voucher` or
`adjustment`, and treat each on its own terms:

- `postage` — counts as revenue, because the customer paid it. Excluded from
  product and basket analysis, because it is not a product.
- `adjustment` — excluded from customer-level analysis, because it records an
  accounting event rather than a purchase. Reported separately so the −507k does
  not silently disappear.
- `voucher` — treated as a product; too small to matter either way.
- `TEST001` — dropped everywhere.

**Why not one rule for all of them.** By row count these codes look like noise at
half a percent. By money they are not: 43 AMAZONFEE rows alone carry −260,764.
A single rule would either delete half a million pounds of real accounting or
leave non-purchases sitting inside customer purchase histories.

**Revised (2026-08-05) — fixed lists were the wrong shape.** The first version of
this rule used exact code lists, and the pipeline reports any code no rule claims.
That report caught six: `TEST002`, `ADJUST2`, `C3`, `SP1002`, `PADS` and `GIFT`.

`ADJUST2` was the one that mattered. It is an accounting entry — "Adjustment by
Peter on Jun 25 2010" — and because no rule claimed it, it fell to the default
label and passed into the customer table as though a customer had bought
something. `TEST002` is the same test product as `TEST001` and survived for the
same reason.

Two changes followed:

- Codes that come in numbered families are matched by pattern rather than listed:
  `^TEST\d*$`, `^ADJUST\d*$`, `^C\d+$`. A future `TEST003` cannot slip through.
  `SP1002` and `PADS` were misfiled as unknown when they are ordinary products.
- The customer table now excludes unclassified rows as well as adjustments. An
  unrecognised stock code is not evidence that a purchase happened, so the safe
  default is to hold it out rather than let it in.

The lesson is about the default, not the six codes: an unclassified row was
being treated as a purchase, so a gap in the rules turned into silent
contamination of the customer data. Reporting unclassified codes is what made
that visible — with a catch-all `else` branch it would not have been.

**Result.** Every stock code now matches a rule and the unclassified bucket is
empty. Product count rose from 4,737 to 4,739 (`SP1002` and `PADS`), adjustment
rows from 1,879 to 1,882, and dropped test rows from 15 to 17.

---

## D-009 — Drop rows priced at or below zero

**Status:** Decided (2026-08-05)

**Context.** 6,029 rows (0.58% of rows, −0.84% of revenue). Zero prices look like
giveaways, samples or a price left blank; the five negative prices are bad-debt
adjustments.

**Decision.** Drop them.

**Why.** A row recording units shipped at no charge pulls down average order
value and average unit price without describing a sale. Keeping them would make
every per-unit figure in the case study slightly wrong in a way that is hard to
explain.

---

## D-010 — Cut the analysis at 2011-11-30

**Status:** Decided (2026-08-05)

**Context.** The data stops on 2011-12-09, so December 2011 is a part month:
25,526 rows against 60,742 in October and 84,711 in November.

**Decision.** Keep the rows in `transactions_clean` but flag them, exclude them
from any monthly trend, and set the analysis cut-off at 2011-11-30.

**Why.** Plotted as a full month, the part month draws a collapse in sales that
did not happen — the kind of chart error that is difficult to spot once it is in
a dashboard.

**Consequence for the churn model.** The 24 usable months split evenly:

| Window | Period | Use |
| --- | --- | --- |
| Feature | 2009-12-01 → 2010-11-30 | Build RFM and behavioural features |
| Label | 2010-12-01 → 2011-11-30 | Observe whether the customer bought again |

Features are drawn only from behaviour that precedes the outcome, so nothing
about the label leaks into the inputs. This split is the reason for choosing
Online Retail II over the original (D-003): 13 months cannot be halved this way.

---

## D-011 — Keep all countries

**Status:** Decided (2026-08-04)

**Context.** The United Kingdom is 91.9% of rows, and restricting the analysis to
one country is a common simplification.

**Decision.** Keep all 43 countries.

**Why.** Non-UK rows are 8.12% of rows but 15.18% of revenue — close to twice the
revenue per row, consistent with larger export wholesale orders. Dropping them
would discard the highest-value customers, which is the opposite of what a
customer analytics project should do.