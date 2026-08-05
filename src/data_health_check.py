"""Data health check for the UCI Online Retail II dataset.

This script only measures. It makes no cleaning decisions and writes no files.
The point is to replace assumptions about this dataset with numbers we have
actually seen, before any cleaning rules are chosen.

Run from the project root:
    python src/data_health_check.py
"""

from pathlib import Path

import pandas as pd

XLSX_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "online_retail_II.xlsx"


def rule(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def pct(part, whole):
    return f"{part:,} ({part / whole * 100:.2f}%)" if whole else f"{part:,}"


def main():
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 50)

    rule("1. SHEETS")
    sheets = pd.read_excel(XLSX_PATH, sheet_name=None)
    for name, df in sheets.items():
        print(f"  {name!r}: {len(df):,} rows, {len(df.columns)} columns")
        print(f"    columns: {list(df.columns)}")
        print(f"    dtypes : {dict(df.dtypes.astype(str))}")

    rule("2. DATE RANGE PER SHEET (does the boundary overlap?)")
    for name, df in sheets.items():
        d = pd.to_datetime(df["InvoiceDate"])
        print(f"  {name!r}: {d.min()}  ->  {d.max()}")

    names = list(sheets)
    if len(names) == 2:
        a, b = sheets[names[0]], sheets[names[1]]
        a_dates = pd.to_datetime(a["InvoiceDate"])
        b_dates = pd.to_datetime(b["InvoiceDate"])
        overlap_lo = max(a_dates.min(), b_dates.min())
        overlap_hi = min(a_dates.max(), b_dates.max())
        if overlap_lo <= overlap_hi:
            print(f"\n  OVERLAPPING DATE WINDOW: {overlap_lo} -> {overlap_hi}")
            print(f"    rows in sheet {names[0]!r} inside window: "
                  f"{((a_dates >= overlap_lo) & (a_dates <= overlap_hi)).sum():,}")
            print(f"    rows in sheet {names[1]!r} inside window: "
                  f"{((b_dates >= overlap_lo) & (b_dates <= overlap_hi)).sum():,}")
            a_inv = set(a.loc[(a_dates >= overlap_lo) & (a_dates <= overlap_hi), "Invoice"].astype(str))
            b_inv = set(b.loc[(b_dates >= overlap_lo) & (b_dates <= overlap_hi), "Invoice"].astype(str))
            print(f"    invoices present in BOTH sheets: {len(a_inv & b_inv):,}")
        else:
            print("\n  No overlapping date window between the two sheets.")

    df = pd.concat(sheets.values(), ignore_index=True)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    n = len(df)

    rule("3. COMBINED SHAPE")
    print(f"  rows after naive concat : {n:,}")
    print(f"  date range              : {df['InvoiceDate'].min()} -> {df['InvoiceDate'].max()}")
    months = df["InvoiceDate"].dt.to_period("M")
    print(f"  distinct months         : {months.nunique()}")

    rule("4. FULLY DUPLICATED ROWS")
    dup = df.duplicated().sum()
    print(f"  exact duplicate rows: {pct(dup, n)}")
    print("  (a duplicate here may be a genuine repeated line item, or a concat artefact)")

    rule("5. MISSING VALUES")
    miss = df.isna().sum()
    for col in df.columns:
        print(f"  {col:<15} {pct(int(miss[col]), n)}")

    rule("6. CANCELLATIONS AND NEGATIVE QUANTITIES")
    inv = df["Invoice"].astype(str)
    is_cancel = inv.str.startswith("C")
    neg_qty = df["Quantity"] < 0
    print(f"  invoices starting with 'C' : {pct(int(is_cancel.sum()), n)}")
    print(f"  rows with Quantity < 0     : {pct(int(neg_qty.sum()), n)}")
    print(f"  rows negative but NOT 'C'  : {pct(int((neg_qty & ~is_cancel).sum()), n)}")
    print(f"  rows 'C' but NOT negative  : {pct(int((is_cancel & ~neg_qty).sum()), n)}")

    rule("7. PRICE ANOMALIES")
    print(f"  Price == 0   : {pct(int((df['Price'] == 0).sum()), n)}")
    print(f"  Price < 0    : {pct(int((df['Price'] < 0).sum()), n)}")
    print("\n  Price distribution:")
    print(df["Price"].describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.99, 0.999]).to_string())
    print("\n  Quantity distribution:")
    print(df["Quantity"].describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.99, 0.999]).to_string())

    rule("8. NON-PRODUCT STOCK CODES")
    code = df["StockCode"].astype(str).str.strip()
    # Real product codes are 5 digits, sometimes with a letter suffix (e.g. 85123A).
    looks_like_product = code.str.match(r"^\d{5}[A-Za-z]*$")
    odd = df.loc[~looks_like_product]
    print(f"  rows whose StockCode is not 5-digit-style: {pct(len(odd), n)}")
    print("\n  top 25 such codes:")
    summary = (odd.assign(_code=code[~looks_like_product])
                  .groupby("_code")
                  .agg(rows=("Invoice", "size"),
                       revenue=("Price", lambda s: 0))  # placeholder, replaced below
                  .drop(columns="revenue"))
    odd_rev = (odd.assign(_code=code[~looks_like_product],
                          _rev=odd["Quantity"] * odd["Price"])
                  .groupby("_code")["_rev"].sum())
    summary["revenue"] = odd_rev
    summary["example_desc"] = (odd.assign(_code=code[~looks_like_product])
                                  .groupby("_code")["Description"].first())
    print(summary.sort_values("rows", ascending=False).head(25).to_string())

    rule("9. CUSTOMERS AND REPEAT PURCHASE")
    cust_col = "Customer ID"
    known = df[df[cust_col].notna()]
    print(f"  rows with a Customer ID   : {pct(len(known), n)}")
    print(f"  distinct customers        : {known[cust_col].nunique():,}")
    orders_per_cust = known.groupby(cust_col)["Invoice"].nunique()
    print(f"  distinct invoices         : {known['Invoice'].nunique():,}")
    print("\n  orders per customer:")
    print(orders_per_cust.describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.99]).to_string())
    for k in (2, 3, 5, 10):
        share = (orders_per_cust >= k).mean() * 100
        print(f"  customers with >= {k:>2} orders : {(orders_per_cust >= k).sum():,} ({share:.1f}%)")

    months_per_cust = known.groupby(cust_col)["InvoiceDate"].apply(
        lambda s: s.dt.to_period("M").nunique()
    )
    print(f"\n  customers active in >= 2 distinct months: "
          f"{(months_per_cust >= 2).sum():,} ({(months_per_cust >= 2).mean() * 100:.1f}%)")

    rule("10. COUNTRIES")
    by_country = (df.assign(rev=df["Quantity"] * df["Price"])
                    .groupby("Country")
                    .agg(rows=("Invoice", "size"), revenue=("rev", "sum"))
                    .sort_values("rows", ascending=False))
    by_country["rows_pct"] = by_country["rows"] / n * 100
    print(by_country.head(15).to_string())
    print(f"\n  distinct countries: {df['Country'].nunique()}")

    rule("11. MONTHLY VOLUME (sanity check for gaps / partial months)")
    monthly = (df.assign(rev=df["Quantity"] * df["Price"], m=months)
                 .groupby("m")
                 .agg(rows=("Invoice", "size"),
                      invoices=("Invoice", "nunique"),
                      revenue=("rev", "sum")))
    print(monthly.to_string())

    print("\nDone. No files written, no rows dropped.")


if __name__ == "__main__":
    main()
