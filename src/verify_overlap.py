"""Verify the sheet overlap, and quantify what each candidate cleaning rule costs.

Still measurement only: nothing is dropped for real and no files are written.
The goal is to choose cleaning rules against numbers instead of intuition.

Run from the project root:
    python src/verify_overlap.py
"""

from pathlib import Path

import pandas as pd

XLSX_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "online_retail_II.xlsx"
CUT = pd.Timestamp("2010-12-01")


def rule(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def main():
    pd.set_option("display.width", 200)
    sheets = pd.read_excel(XLSX_PATH, sheet_name=None)
    names = list(sheets)
    s1, s2 = sheets[names[0]].copy(), sheets[names[1]].copy()
    for d in (s1, s2):
        d["InvoiceDate"] = pd.to_datetime(d["InvoiceDate"])

    rule("A. IS THE OVERLAP WINDOW A TRUE DUPLICATE?")
    a = s1[s1["InvoiceDate"] >= CUT].copy()
    b = s2[s2["InvoiceDate"] < pd.Timestamp("2010-12-10")].copy()
    print(f"  sheet1 rows on/after {CUT.date()} : {len(a):,}")
    print(f"  sheet2 rows before 2010-12-10     : {len(b):,}")

    cols = list(s1.columns)
    a_sorted = a[cols].sort_values(cols, na_position="last").reset_index(drop=True)
    b_sorted = b[cols].sort_values(cols, na_position="last").reset_index(drop=True)

    if len(a_sorted) == len(b_sorted):
        identical = a_sorted.equals(b_sorted)
        print(f"  same row count and byte-identical after sorting: {identical}")
        if not identical:
            diff_mask = ~(a_sorted.fillna("__NA__") == b_sorted.fillna("__NA__")).all(axis=1)
            print(f"  rows that differ: {diff_mask.sum():,}")
            print(a_sorted[diff_mask].head(10).to_string())
    else:
        print("  row counts differ - the overlap is NOT a clean duplicate")

    rule("B. DUPLICATE BREAKDOWN (where do the 34,335 dupes come from?)")
    naive = pd.concat([s1, s2], ignore_index=True)
    trimmed = pd.concat([s1[s1["InvoiceDate"] < CUT], s2], ignore_index=True)
    print(f"  naive concat rows                    : {len(naive):,}")
    print(f"  naive concat exact duplicate rows    : {naive.duplicated().sum():,}")
    print(f"  duplicates within sheet1 alone       : {s1.duplicated().sum():,}")
    print(f"  duplicates within sheet2 alone       : {s2.duplicated().sum():,}")
    print(f"\n  after cutting sheet1 at {CUT.date()}:")
    print(f"  trimmed rows                         : {len(trimmed):,}")
    print(f"  trimmed exact duplicate rows         : {trimmed.duplicated().sum():,}")
    print(f"  rows removed by the cut              : {len(naive) - len(trimmed):,}")

    df = trimmed
    df["Revenue"] = df["Quantity"] * df["Price"]
    n, rev = len(df), df["Revenue"].sum()
    print(f"\n  baseline after de-overlap: {n:,} rows, revenue {rev:,.0f}")

    rule("C. COST OF EACH CANDIDATE CLEANING RULE (on the de-overlapped data)")
    code = df["StockCode"].astype(str).str.strip().str.upper()
    inv = df["Invoice"].astype(str)

    ADJUSTMENT_CODES = {"M", "B", "D", "S", "BANK CHARGES", "AMAZONFEE", "ADJUST", "CRUK", "TEST001"}
    SERVICE_CODES = {"POST", "DOT", "C2", "PADS"}

    candidates = {
        "remaining exact duplicate rows": df.duplicated(),
        "rows with missing Customer ID": df["Customer ID"].isna(),
        "cancellation rows (Invoice starts with C)": inv.str.startswith("C"),
        "negative Quantity rows": df["Quantity"] < 0,
        "Price <= 0 rows": df["Price"] <= 0,
        "accounting adjustment codes": code.isin(ADJUSTMENT_CODES),
        "postage / service codes": code.isin(SERVICE_CODES),
        "gift voucher codes": code.str.startswith("GIFT_"),
        "partial month 2011-12": df["InvoiceDate"] >= pd.Timestamp("2011-12-01"),
        "non-UK rows": df["Country"] != "United Kingdom",
    }

    print(f"  {'rule':<45}{'rows':>10}{'row %':>9}{'revenue':>15}{'rev %':>9}")
    print("  " + "-" * 86)
    for label, mask in candidates.items():
        r = int(mask.sum())
        v = df.loc[mask, "Revenue"].sum()
        print(f"  {label:<45}{r:>10,}{r / n * 100:>8.2f}%{v:>15,.0f}{v / rev * 100:>8.2f}%")

    rule("D. DO RETURNS MATCH BACK TO AN ORIGINAL PURCHASE?")
    known = df[df["Customer ID"].notna()].copy()
    known["_code"] = known["StockCode"].astype(str).str.strip().str.upper()
    neg = known[known["Quantity"] < 0]
    pos_keys = set(zip(known.loc[known["Quantity"] > 0, "Customer ID"],
                       known.loc[known["Quantity"] > 0, "_code"]))
    neg_keys = list(zip(neg["Customer ID"], neg["_code"]))
    matched = sum(1 for k in neg_keys if k in pos_keys)
    print(f"  negative rows with a known customer          : {len(neg):,}")
    print(f"  of those, same customer+product also bought  : {matched:,} ({matched / len(neg) * 100:.1f}%)")
    print("  (a high share means returns can be netted against purchases)")

    rule("E. REPEAT PURCHASE AFTER DE-OVERLAP (redo of health check section 9)")
    k = df[df["Customer ID"].notna()]
    opc = k.groupby("Customer ID")["Invoice"].nunique()
    mpc = k.groupby("Customer ID")["InvoiceDate"].apply(lambda s: s.dt.to_period("M").nunique())
    print(f"  distinct customers : {k['Customer ID'].nunique():,}")
    print(f"  distinct invoices  : {k['Invoice'].nunique():,}")
    print(f"  median orders/cust : {opc.median():.0f}")
    for t in (2, 3, 5, 10):
        print(f"  customers with >= {t:>2} orders : {(opc >= t).sum():,} ({(opc >= t).mean() * 100:.1f}%)")
    print(f"  active in >= 2 months        : {(mpc >= 2).sum():,} ({(mpc >= 2).mean() * 100:.1f}%)")

    rule("F. MONTHLY VOLUME AFTER DE-OVERLAP (check 2010-12 comes back down)")
    m = (df.groupby(df["InvoiceDate"].dt.to_period("M"))
           .agg(rows=("Invoice", "size"), invoices=("Invoice", "nunique"), revenue=("Revenue", "sum")))
    print(m.to_string())

    rule("G. THE ODD ONES - worth eyeballing")
    print("  'C' invoice with non-negative quantity:")
    print(df[inv.str.startswith("C") & (df["Quantity"] >= 0)].to_string())
    print("\n  largest 5 positive and 5 negative revenue rows:")
    print(df.nlargest(5, "Revenue")[["Invoice", "StockCode", "Description", "Quantity", "Price", "Revenue"]].to_string())
    print(df.nsmallest(5, "Revenue")[["Invoice", "StockCode", "Description", "Quantity", "Price", "Revenue"]].to_string())

    print("\nDone. Nothing written, nothing dropped.")


if __name__ == "__main__":
    main()