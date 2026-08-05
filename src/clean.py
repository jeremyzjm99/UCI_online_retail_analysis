"""Turn the raw Online Retail II workbook into two analysis-ready tables.

Every rule here comes from a numbered entry in docs/DECISIONS.md, and each one
runs as its own function that reports what it removed, in rows and in revenue.
The audit trail is the point: a reader should be able to see the cost of each
cleaning rule rather than take the final row count on trust.

Outputs
    data/processed/transactions_clean.parquet   every surviving row
    data/processed/customers_clean.parquet      rows with a Customer ID
    outputs/tables/cleaning_audit.csv           the step-by-step audit trail

Run from the project root:
    python src/clean.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "online_retail_II.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
TABLES_DIR = ROOT / "outputs" / "tables"

# D-004: the first sheet repeats 2010-12-01 to 2010-12-09, which the second
# sheet also covers, in full. Trim the first sheet, not the second.
OVERLAP_CUT = pd.Timestamp("2010-12-01")

# D-010: the data stops mid-month on 2011-12-09.
ANALYSIS_END = pd.Timestamp("2011-12-01")

# D-008: stock codes that are not products.
#
# These started as fixed lists and missed TEST002, ADJUST2 and C3, which the
# unclassified report caught. Anything that comes in numbered families is
# matched by pattern now, so a TEST003 would not slip through either.
ADJUSTMENT_CODES = {"M", "B", "D", "S", "BANK CHARGES", "AMAZONFEE", "CRUK"}
POSTAGE_CODES = {"POST", "DOT"}
PRODUCT_CODES = {"PADS"}             # PADS TO MATCH ALL CUSHIONS - a real item

PRODUCT_PATTERN = r"^\d{5}[A-Z]*$"   # 85123A and friends
DCGS_PATTERN = r"^DCGS"              # DCGS0058, DCGSSGIRL - real catalogue items
SP_PATTERN = r"^SP\d+$"              # SP1002 KID'S CHALKBOARD/EASEL
VOUCHER_PATTERN = r"^GIFT"           # gift_0001_20, and one bare GIFT row
CARRIAGE_PATTERN = r"^C\d+$"         # C2, C3 - carriage, no clash with 5-digit codes
ADJUST_PATTERN = r"^ADJUST\d*$"      # ADJUST, ADJUST2
TEST_PATTERN = r"^TEST\d*$"          # TEST001, TEST002


class Audit:
    """Record rows and revenue after each cleaning step."""

    def __init__(self):
        self.steps = []

    def record(self, label, df, note=""):
        revenue = (df["Quantity"] * df["Price"]).sum() if "Quantity" in df else float("nan")
        prev = self.steps[-1] if self.steps else None
        self.steps.append({
            "step": label,
            "rows": len(df),
            "rows_removed": prev["rows"] - len(df) if prev else 0,
            "revenue": revenue,
            "revenue_removed": prev["revenue"] - revenue if prev else 0.0,
            "note": note,
        })

    def to_frame(self):
        out = pd.DataFrame(self.steps)
        out["rows_removed_pct"] = out["rows_removed"] / out["rows"].iloc[0] * 100
        out["revenue_removed_pct"] = out["revenue_removed"] / out["revenue"].iloc[0] * 100
        return out

    def print(self):
        f = self.to_frame()
        print(f"\n{'step':<38}{'rows':>12}{'-rows':>10}{'-rows%':>9}"
              f"{'revenue':>15}{'-revenue':>13}{'-rev%':>8}")
        print("-" * 105)
        for _, r in f.iterrows():
            print(f"{r['step']:<38}{r['rows']:>12,}{r['rows_removed']:>10,}"
                  f"{r['rows_removed_pct']:>8.2f}%{r['revenue']:>15,.0f}"
                  f"{r['revenue_removed']:>13,.0f}{r['revenue_removed_pct']:>7.2f}%")


def load_and_deoverlap(audit):
    """D-004: read both sheets and drop the nine days the first sheet repeats."""
    sheets = pd.read_excel(RAW_PATH, sheet_name=None)
    first, second = list(sheets.values())
    for d in (first, second):
        d["InvoiceDate"] = pd.to_datetime(d["InvoiceDate"])

    naive = pd.concat([first, second], ignore_index=True)
    audit.record("0. raw, both sheets concatenated", naive)

    trimmed = pd.concat([first[first["InvoiceDate"] < OVERLAP_CUT], second], ignore_index=True)
    audit.record("1. D-004 de-overlap Dec 2010", trimmed,
                 "trimmed the first sheet at 2010-12-01")
    return trimmed


def drop_exact_duplicates(df, audit):
    """D-005: identical invoice, product, quantity, price and timestamp."""
    out = df.drop_duplicates().reset_index(drop=True)
    audit.record("2. D-005 drop exact duplicates", out)
    return out


def classify_stock_codes(df):
    """D-008: label every row product / postage / voucher / adjustment / test."""
    code = df["StockCode"].astype(str).str.strip().str.upper()
    df = df.assign(StockCode=code)

    # Later assignments win, so the specific rules come after the general ones.
    item_type = pd.Series("other", index=df.index, dtype="object")
    item_type[code.str.match(PRODUCT_PATTERN)] = "product"
    item_type[code.str.match(DCGS_PATTERN)] = "product"
    item_type[code.str.match(SP_PATTERN)] = "product"
    item_type[code.isin(PRODUCT_CODES)] = "product"
    item_type[code.str.match(VOUCHER_PATTERN)] = "voucher"
    item_type[code.str.match(CARRIAGE_PATTERN)] = "postage"
    item_type[code.isin(POSTAGE_CODES)] = "postage"
    item_type[code.isin(ADJUSTMENT_CODES)] = "adjustment"
    item_type[code.str.match(ADJUST_PATTERN)] = "adjustment"
    item_type[code.str.match(TEST_PATTERN)] = "test"
    return df.assign(item_type=item_type)


def report_unclassified(df):
    """Anything left as 'other' is a code no rule covers. Say so loudly.

    This report is why TEST002, ADJUST2 and C3 were caught: the first version of
    the rules used fixed lists and silently let them through as 'other'.
    """
    other = df[df["item_type"] == "other"]
    print("\n--- stock codes not covered by any rule (D-008) ---")
    if other.empty:
        print("  none - every stock code matched a rule")
        return
    summary = (other.assign(revenue=other["Quantity"] * other["Price"])
                    .groupby("StockCode")
                    .agg(rows=("Invoice", "size"),
                         revenue=("revenue", "sum"),
                         example=("Description", "first"))
                    .sort_values("rows", ascending=False))
    print(summary.to_string())
    print("  -> left as item_type 'other'. They are kept in transactions_clean but")
    print("     held out of customers_clean, since we cannot say they are purchases.")


def drop_test_rows(df, audit):
    """D-008: TEST001 is described as 'This is a test product.'"""
    out = df[df["item_type"] != "test"].reset_index(drop=True)
    audit.record("3. D-008 drop test rows", out)
    return out


def drop_nonpositive_price(df, audit):
    """D-009: zero prices are giveaways or blanks, negatives are bad-debt entries."""
    out = df[df["Price"] > 0].reset_index(drop=True)
    audit.record("4. D-009 drop Price <= 0", out)
    return out


def recover_descriptions(df):
    """Fill a blank Description from the most common one for that stock code.

    Runs before the row drops. Placed after them it reported nothing to do,
    because blank descriptions and zero prices turn out to be almost the same
    rows - both are write-off entries rather than sales.
    """
    missing_before = int(df["Description"].isna().sum())
    lookup = (df.dropna(subset=["Description"])
                .groupby("StockCode")["Description"]
                .agg(lambda s: s.mode().iloc[0]))
    filled = df["Description"].fillna(df["StockCode"].map(lookup))
    missing_after = int(filled.isna().sum())
    print(f"\n--- description recovery ---")
    print(f"  missing before : {missing_before:,}")
    print(f"  recovered      : {missing_before - missing_after:,}")
    print(f"  still missing  : {missing_after:,}")
    return df.assign(Description=filled.str.strip())


def add_derived_columns(df):
    """Revenue, invoice type and the analysis-window flag (D-007, D-010)."""
    inv = df["Invoice"].astype(str).str.strip().str.upper()
    invoice_type = pd.Series("sale", index=df.index, dtype="object")
    invoice_type[inv.str.startswith("C")] = "cancellation"
    invoice_type[inv.str.startswith("A")] = "adjustment"

    return df.assign(
        Invoice=inv,
        CustomerID=df["Customer ID"].astype("Int64"),
        Revenue=(df["Quantity"] * df["Price"]).round(2),
        invoice_type=invoice_type,
        is_return=df["Quantity"] < 0,
        InvoiceMonth=df["InvoiceDate"].dt.to_period("M").astype(str),
        in_analysis_window=df["InvoiceDate"] < ANALYSIS_END,
    ).drop(columns=["Customer ID"])


def build_customer_table(df, audit):
    """D-006 + D-008: rows that describe a real purchase by a known customer.

    'other' is excluded along with 'adjustment'. An unrecognised stock code is
    not evidence that a customer bought something, and ADJUST2 showed what it
    costs to assume otherwise - it is an accounting entry that reached the
    customer table because no rule had claimed it.
    """
    not_a_purchase = df["item_type"].isin(["adjustment", "other"])
    out = df[df["CustomerID"].notna() & ~not_a_purchase]
    audit.record("5. D-006 customer table: known ID, purchases only",
                 out.reset_index(drop=True))
    return out.reset_index(drop=True)


def summarise(name, df):
    print(f"\n--- {name} ---")
    print(f"  rows            : {len(df):,}")
    print(f"  date range      : {df['InvoiceDate'].min():%Y-%m-%d} -> "
          f"{df['InvoiceDate'].max():%Y-%m-%d}")
    print(f"  invoices        : {df['Invoice'].nunique():,}")
    print(f"  customers       : {df['CustomerID'].nunique():,}")
    print(f"  products        : {df.loc[df['item_type'] == 'product', 'StockCode'].nunique():,}")
    print(f"  revenue (net)   : {df['Revenue'].sum():,.0f}")
    print(f"  returns         : {int(df['is_return'].sum()):,} rows, "
          f"{df.loc[df['is_return'], 'Revenue'].sum():,.0f}")
    print("\n  by item_type:")
    by_type = (df.groupby("item_type")
                 .agg(rows=("Invoice", "size"), revenue=("Revenue", "sum")))
    by_type["rows_pct"] = by_type["rows"] / len(df) * 100
    by_type["revenue_pct"] = by_type["revenue"] / df["Revenue"].sum() * 100
    print(by_type.to_string())


def main():
    pd.set_option("display.width", 200)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    audit = Audit()
    df = load_and_deoverlap(audit)
    df = drop_exact_duplicates(df, audit)
    df = recover_descriptions(df)
    df = classify_stock_codes(df)
    report_unclassified(df)
    df = drop_test_rows(df, audit)
    df = drop_nonpositive_price(df, audit)
    df = add_derived_columns(df)

    customers = build_customer_table(df, audit)

    audit.print()
    summarise("transactions_clean", df)
    summarise("customers_clean", customers)

    print("\n--- what the analysis window drops (D-010) ---")
    out_of_window = df[~df["in_analysis_window"]]
    print(f"  rows after 2011-11-30: {len(out_of_window):,} "
          f"({len(out_of_window) / len(df) * 100:.2f}%), "
          f"revenue {out_of_window['Revenue'].sum():,.0f}")
    print("  kept in the file, flagged by in_analysis_window, excluded from trends")

    tx_path = PROCESSED_DIR / "transactions_clean.parquet"
    cu_path = PROCESSED_DIR / "customers_clean.parquet"
    audit_path = TABLES_DIR / "cleaning_audit.csv"
    df.to_parquet(tx_path, index=False)
    customers.to_parquet(cu_path, index=False)
    audit.to_frame().to_csv(audit_path, index=False)

    print(f"\nwrote {tx_path.relative_to(ROOT)}  ({tx_path.stat().st_size / 1e6:.1f} MB)")
    print(f"wrote {cu_path.relative_to(ROOT)}  ({cu_path.stat().st_size / 1e6:.1f} MB)")
    print(f"wrote {audit_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()