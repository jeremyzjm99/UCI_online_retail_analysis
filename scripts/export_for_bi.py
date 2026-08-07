"""Export the cleaned tables as a star schema for Tableau or Power BI.

The notebooks answer questions. A dashboard lets someone else ask them, which
needs a different shape: a few fact tables at a fixed grain, dimension tables to
slice by, and no analysis baked in. This script produces that shape and nothing
else - every number in it comes from data/processed/, unchanged.

Seven files, written to data/processed/bi/:

    fact_orders.csv            one row per invoice          48,355
    fact_product_month.csv     one row per product-month
    fact_cohort.csv            one row per cohort-month     long format
    fact_targeting_curve.csv   one row per list size x ranking rule
    dim_customer.csv           one row per customer          5,877
    dim_product.csv            one row per product
    dim_date.csv               one row per calendar day

Joins: fact_orders.CustomerID -> dim_customer.CustomerID
       fact_orders.DateKey    -> dim_date.DateKey
       fact_product_month.StockCode -> dim_product.StockCode

fact_targeting_curve is the only table here that is not a reshape of a stored
table. It is a cumulative curve, which a BI tool can compute but not reliably -
the ranking changes with every filter the user applies, and a chart that silently
re-ranks is worse than one that cannot. It is computed once, here, off the
held-out set.

Run from the project root:
    python scripts/export_for_bi.py
"""

import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = PROCESSED / "bi"

# Notebook 04 drops this cohort: the data starts mid-month, so its "first order"
# month is not a first order for customers who were already buying (D-016).
LEFT_CENSORED_COHORT = pd.Period("2009-12", freq="M")

# Roughly what a BI tool reads before deciding a column's type. Used only by the
# check at the end, which fails loudly rather than letting a mis-typed column
# through quietly.
SAMPLE_ROWS = 1024


def load():
    tx = pd.read_parquet(PROCESSED / "transactions_clean.parquet")
    cu = pd.read_parquet(PROCESSED / "customers_clean.parquet")
    rfm = pd.read_parquet(PROCESSED / "rfm_segments.parquet")
    churn = pd.read_parquet(PROCESSED / "churn_scores.parquet")
    ranked = pd.read_parquet(PROCESSED / "churn_ranked_test.parquet")
    return tx, cu, rfm, churn, ranked


def build_fact_targeting_curve(ranked):
    """Grain: list size x ranking rule. The comparison behind D-018.

    Built from the held-out set, not from churn_scores.parquet. Those scores come
    from a model refitted on every customer, so a curve drawn from them would be
    in-sample and would overstate what the ranking buys. The dashboard shows the
    out-of-sample version or it shows nothing.
    """
    ranked = ranked.copy()
    ranked["expected_loss"] = ranked["churn_probability"] * ranked["feature_window_value"]
    at_risk = ranked.loc[ranked["churned"] == 1, "feature_window_value"].sum()

    rows = []
    for pct in range(1, 101):
        # int() truncates, matching notebook 05. round() would put one extra
        # customer in the 10% list and report 8.6% where the case study says 8.5%.
        k = max(1, int(len(ranked) * pct / 100))
        for rule, column in [("Probability", "churn_probability"),
                             ("Probability x value", "expected_loss")]:
            top = ranked.nlargest(k, column)
            covered = top.loc[top["churned"] == 1, "feature_window_value"].sum()
            rows.append({
                "list_pct": pct,
                "ranking_rule": rule,
                "customers_contacted": k,
                "churners_caught": int(top["churned"].sum()),
                "revenue_covered": covered,
                "revenue_covered_pct": covered / at_risk * 100,
            })

    # A random list covers revenue in proportion to its size. Carried as a third
    # series so the chart has a baseline without a reference line to explain.
    rows += [{"list_pct": p, "ranking_rule": "Random list", "customers_contacted": None,
              "churners_caught": None, "revenue_covered": at_risk * p / 100,
              "revenue_covered_pct": float(p)} for p in range(1, 101)]
    return pd.DataFrame(rows)


def build_fact_orders(tx):
    """Grain: one invoice. Built from every transaction row, so total revenue
    matches the headline figure rather than a filtered subset.

    Verified upstream: no invoice spans two countries, two customers, two
    invoice types or two dates, so first() is safe for those columns.
    """
    by_type = (tx.pivot_table(index="Invoice", columns="item_type", values="Revenue",
                              aggfunc="sum", fill_value=0.0)
                 .add_suffix("_revenue"))

    orders = tx.groupby("Invoice").agg(
        InvoiceDate=("InvoiceDate", "first"),
        CustomerID=("CustomerID", "first"),
        Country=("Country", "first"),
        invoice_type=("invoice_type", "first"),
        is_return=("is_return", "first"),
        in_analysis_window=("in_analysis_window", "first"),
        n_lines=("Revenue", "size"),
        n_units=("Quantity", "sum"),
        revenue=("Revenue", "sum"),
    )
    orders = orders.join(by_type).reset_index()

    orders["DateKey"] = orders["InvoiceDate"].dt.date
    orders["customer_identified"] = orders["CustomerID"].notna()

    # Sorted by date, which matters more than it looks. CSV carries no types, so
    # a BI tool guesses them from the first rows it reads. Grouped by invoice,
    # the first `C` cancellation lands at row 40,066 and every tool tested reads
    # Invoice as a number, turning 8,289 cancellations into nulls without saying
    # so. Date order puts a cancellation in the first few hundred rows.
    return orders.sort_values("InvoiceDate").reset_index(drop=True)


def build_dim_customer(cu, rfm, churn):
    """Grain: one identified customer. RFM and churn are left-joined, so the
    columns are blank for customers those steps excluded rather than dropping
    the customer from the dashboard.
    """
    window = cu[cu["in_analysis_window"]]

    base = cu.groupby("CustomerID").agg(
        country=("Country", lambda s: s.mode().iat[0]),
        first_order_date=("InvoiceDate", "min"),
        last_order_date=("InvoiceDate", "max"),
        orders_all_time=("Invoice", "nunique"),
        units_all_time=("Quantity", "sum"),
        revenue_all_time=("Revenue", "sum"),
    )
    base["avg_order_value"] = base["revenue_all_time"] / base["orders_all_time"]
    base["tenure_days"] = (base["last_order_date"] - base["first_order_date"]).dt.days

    # Cohort is defined on the analysis window, the same basis notebook 04 uses.
    cohort = (window.groupby("CustomerID")["InvoiceDate"].min()
                    .dt.to_period("M").rename("cohort_month"))
    base = base.join(cohort)
    base["cohort_month"] = base["cohort_month"].astype("string")

    # RFM measures the analysis window; the all-time columns measure everything.
    # They differ for 653 customers because the last nine days of data sit outside
    # the window. Prefixing makes it obvious which family a field belongs to, so
    # nobody drags the wrong revenue column onto a chart and quietly disagrees
    # with the case study by £342,639.
    rfm = rfm.rename(columns={"recency": "rfm_recency_days",
                              "frequency": "rfm_frequency",
                              "monetary": "rfm_monetary"})

    dim = (base.join(rfm.set_index("CustomerID"), how="left")
               .join(churn.set_index("CustomerID")[["churn_probability", "expected_loss"]], how="left"))
    dim["segment"] = dim["segment"].fillna("Not scored")
    dim["churn_scored"] = dim["churn_probability"].notna()
    return dim.reset_index()


def build_dim_product(cu):
    """Grain: one stock code. Product rows only - postage and vouchers are not
    products and would sit oddly in a "top products" chart.
    """
    prod = cu[cu["item_type"] == "product"]
    dim = prod.groupby("StockCode").agg(
        Description=("Description", lambda s: s.mode().iat[0] if len(s.mode()) else ""),
        total_units=("Quantity", "sum"),
        total_revenue=("Revenue", "sum"),
        n_orders=("Invoice", "nunique"),
        n_customers=("CustomerID", "nunique"),
        first_sold=("InvoiceDate", "min"),
        last_sold=("InvoiceDate", "max"),
    )
    dim["avg_price"] = dim["total_revenue"] / dim["total_units"].where(dim["total_units"] != 0)
    return dim.reset_index()


def build_fact_product_month(cu):
    """Grain: product x calendar month."""
    prod = cu[cu["item_type"] == "product"].copy()
    prod["year_month"] = prod["InvoiceDate"].dt.to_period("M").astype("string")
    fact = prod.groupby(["StockCode", "year_month"]).agg(
        units=("Quantity", "sum"),
        revenue=("Revenue", "sum"),
        n_orders=("Invoice", "nunique"),
    ).reset_index()
    return fact


def build_fact_cohort(cu):
    """Grain: cohort month x months since first order. Long format, because a
    wide retention triangle is a presentation of the data, not a table a BI
    tool can pivot.
    """
    window = cu[cu["in_analysis_window"]].copy()
    window["order_month"] = window["InvoiceDate"].dt.to_period("M")
    first = window.groupby("CustomerID")["order_month"].min().rename("cohort")

    activity = (window[["CustomerID", "order_month"]].drop_duplicates()
                       .join(first, on="CustomerID"))
    activity = activity[activity["cohort"] != LEFT_CENSORED_COHORT]
    activity["months_since_first"] = (
        (activity["order_month"] - activity["cohort"]).apply(lambda x: x.n)
    )

    sizes = activity[activity["months_since_first"] == 0].groupby("cohort").size()
    fact = (activity.groupby(["cohort", "months_since_first"])["CustomerID"].nunique()
                    .rename("customers").reset_index())
    fact["cohort_size"] = fact["cohort"].map(sizes)
    fact["retention_pct"] = fact["customers"] / fact["cohort_size"] * 100
    fact["cohort"] = fact["cohort"].astype("string")
    return fact


def build_dim_date(tx):
    """Grain: one calendar day across the full transaction range. A BI tool
    needs a date table with no gaps to do time intelligence correctly.
    """
    days = pd.date_range(tx["InvoiceDate"].min().normalize(),
                         tx["InvoiceDate"].max().normalize(), freq="D")
    dim = pd.DataFrame({"DateKey": days.date, "date": days})
    dim["year"] = days.year
    dim["quarter"] = "Q" + days.quarter.astype(str)
    dim["month_number"] = days.month
    dim["month_name"] = days.strftime("%b")
    dim["year_month"] = days.to_period("M").astype(str)
    dim["day_of_week"] = days.strftime("%a")
    dim["is_weekend"] = days.dayofweek >= 5
    return dim


def curve_at(curve, pct, rule):
    row = curve[(curve["list_pct"] == pct) & (curve["ranking_rule"] == rule)]
    return round(row["revenue_covered_pct"].iat[0], 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tx, cu, rfm, churn, ranked = load()

    tables = {
        "fact_orders": build_fact_orders(tx),
        "fact_product_month": build_fact_product_month(cu),
        "fact_cohort": build_fact_cohort(cu),
        "fact_targeting_curve": build_fact_targeting_curve(ranked),
        "dim_customer": build_dim_customer(cu, rfm, churn),
        "dim_product": build_dim_product(cu),
        "dim_date": build_dim_date(tx),
    }

    for name, df in tables.items():
        path = OUT / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        size_mb = path.stat().st_size / 1024 ** 2
        print(f"{name:<20} {len(df):>8,} rows x {df.shape[1]:>2} cols   {size_mb:>5.1f} MB")

    # Reconciliation. A dashboard that disagrees with the case study is worse
    # than no dashboard, so the totals are checked here rather than by eye later.
    print("\nreconciliation")
    checks = [
        ("orders revenue vs transactions", tables["fact_orders"]["revenue"].sum(), tx["Revenue"].sum()),
        ("orders count vs transactions", tables["fact_orders"].shape[0], tx["Invoice"].nunique()),
        ("customer revenue vs customers_clean", tables["dim_customer"]["revenue_all_time"].sum(), cu["Revenue"].sum()),
        ("customer count vs customers_clean", tables["dim_customer"].shape[0], cu["CustomerID"].nunique()),
        ("segmented customers vs rfm", tables["dim_customer"]["churn_scored"].sum(), len(churn)),
        # D-018's headline: the two rankings at a 10% list, 8.5% against 33.4%.
        ("curve @10% by probability", curve_at(tables["fact_targeting_curve"], 10, "Probability"), 8.5),
        ("curve @10% by prob x value", curve_at(tables["fact_targeting_curve"], 10, "Probability x value"), 33.4),
    ]
    for label, got, want in checks:
        ok = "ok" if abs(got - want) < 0.05 else "MISMATCH"
        print(f"  {label:<38} {got:>15,.2f}  vs {want:>15,.2f}  {ok}")

    # Type inference reads the top of the file. If no cancellation appears there,
    # Invoice reads as a number and 17% of orders go null in the BI tool.
    head = tables["fact_orders"]["Invoice"].head(SAMPLE_ROWS).astype(str)
    first_c = head.str.startswith("C").idxmax() if head.str.startswith("C").any() else None
    print(f"  {'cancellation within first ' + str(SAMPLE_ROWS) + ' rows':<38} "
          f"{'row ' + str(first_c) if first_c is not None else 'NONE':>15}  "
          f"{'':>18} {'ok' if first_c is not None else 'WOULD MIS-TYPE Invoice'}")

    print(f"\nwrote {len(tables)} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()