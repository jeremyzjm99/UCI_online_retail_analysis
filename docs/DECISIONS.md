# Decision Log

Why this project is built the way it is. One entry per choice that had a real
alternative. Routine coding steps are not recorded here — only decisions where a
different answer would have changed the results.

Every entry states what the decision cost, in rows and in money, so the trade-off
is visible rather than asserted.

| Status | Meaning |
| --- | --- |
| Decided | Settled, with the reasoning below |
| Open | Still being decided |
| Revised | Changed later; the original reasoning is kept, with the reason for the change |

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

**Noted.** Negative-quantity rows that are not cancellations net to roughly zero
revenue, because most of them are priced at zero. They are write-offs and
breakages rather than customer returns, and D-009 removes them anyway.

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