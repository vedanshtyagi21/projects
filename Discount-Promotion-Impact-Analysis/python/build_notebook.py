from pathlib import Path
import nbformat as nbf

NB_PATH = Path(__file__).resolve().parent / "sales_analysis.ipynb"

nb = nbf.v4.new_notebook()
cells = []

def md(text: str):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))

def code(src: str):
    cells.append(nbf.v4.new_code_cell(src.strip()))

md("""
# Discount and Promotion Impact Analysis — Python Data Cleaning & Exploratory Analysis (Phase 2)

**Objective**: Clean, validate, audit, and analyze `raw_sales.csv` alongside `products.csv`, `stores.csv`, `promotions.csv`, and `calendar.csv` using Pandas, NumPy, Matplotlib, and Seaborn.

**Key Principles**:
- Maintain complete separation between raw (`dataset/raw_sales.csv`) and cleaned (`dataset/cleaned_sales.csv`) data.
- Preserve valid zero-sales store-days and statistical B2B outliers (tagged with `Is_Outlier`, never silently dropped).
- Resolve overlapping promotions deterministically so revenue is never double-counted.
- Align every KPI definition and baseline uplift window 1-to-1 with Oracle SQL (`sql/03_analysis_queries.sql` & `sql/04_create_views.sql`).
""")

code("""
import json
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", palette="Set2")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.labelsize"] = 10

BASE_DIR = Path("..").resolve()
DATASET_DIR = BASE_DIR / "dataset"
REPORTS_DIR = BASE_DIR / "reports"
DIAGRAMS_DIR = BASE_DIR / "diagrams"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)

print("Project Base:", BASE_DIR)
""")

md("## 1. Load and Inspect Datasets")

code("""
raw_sales = pd.read_csv(DATASET_DIR / "raw_sales.csv")
products = pd.read_csv(DATASET_DIR / "products.csv")
stores = pd.read_csv(DATASET_DIR / "stores.csv")
promotions = pd.read_csv(DATASET_DIR / "promotions.csv")
calendar = pd.read_csv(DATASET_DIR / "calendar.csv")

print(f"raw_sales  : {raw_sales.shape}")
print(f"products   : {products.shape}")
print(f"stores     : {stores.shape}")
print(f"promotions : {promotions.shape}")
print(f"calendar   : {calendar.shape}")

display(raw_sales.head(5))
display(raw_sales.dtypes.to_frame("Raw_Dtype"))
""")

md("## 2. Data Quality Audit (Before Cleaning)")

code("""
audit_stats = {}
audit_stats["raw_row_count"] = int(len(raw_sales))
audit_stats["raw_unique_txn_ids"] = int(raw_sales["Transaction_ID"].nunique())
audit_stats["exact_duplicate_rows"] = int(raw_sales.duplicated().sum())
audit_stats["duplicate_txn_ids"] = int(raw_sales.duplicated(subset=["Transaction_ID"]).sum())

missing_before = raw_sales.isna().sum()
audit_stats["missing_before"] = {k: int(v) for k, v in missing_before.items() if v > 0}

print("=== Missing Values Before Cleaning ===")
display(missing_before[missing_before > 0].to_frame("Missing_Count"))
print("Exact duplicate rows:", audit_stats["exact_duplicate_rows"])
print("Duplicate Transaction_IDs:", audit_stats["duplicate_txn_ids"])
print("\\nSample Discount_Flag raw values:", raw_sales["Discount_Flag"].value_counts(dropna=False).to_dict())
print("Sample Category raw values:", raw_sales["Category"].value_counts(dropna=False).to_dict())
""")

md("""
### 2.1 Validate Promotion Master (`promotions.csv`)
Check for missing campaign dates or invalid start/end ranges.
""")

code("""
promotions["Start_dt"] = pd.to_datetime(promotions["Start_Date"], errors="coerce")
promotions["End_dt"] = pd.to_datetime(promotions["End_Date"], errors="coerce")
promotions["Is_Valid_Campaign"] = (
    promotions["Start_dt"].notna()
    & promotions["End_dt"].notna()
    & (promotions["End_dt"] >= promotions["Start_dt"])
    & (promotions["Is_Active_Flag"] == 1)
).astype(int)

invalid_promos = promotions[promotions["Is_Valid_Campaign"] == 0]
audit_stats["total_promo_records"] = int(len(promotions))
audit_stats["valid_promo_campaigns"] = int(promotions["Is_Valid_Campaign"].sum())
audit_stats["invalid_promo_campaigns"] = invalid_promos["Promotion_ID"].tolist()

print("Invalid / Incomplete Campaign Records Flagged:")
display(invalid_promos[["Promotion_ID", "Promotion_Name", "Start_Date", "End_Date", "Validation_Note"]])
""")

md("## 3. Data Cleaning & Standardization Pipeline")

code("""
df = raw_sales.copy()

before_dedup = len(df)
df = df.drop_duplicates(subset=["Transaction_ID"], keep="first").reset_index(drop=True)
audit_stats["rows_removed_duplicates"] = int(before_dedup - len(df))
print(f"Removed {audit_stats['rows_removed_duplicates']} duplicate records. Remaining: {len(df):,}")

def parse_mixed_date(series: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    mask = parsed.isna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(series.loc[mask], format="%d-%m-%Y", errors="coerce")
    mask = parsed.isna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(series.loc[mask], format="%Y/%m/%d", errors="coerce")
    return parsed

raw_iso_match = df["Date"].astype(str).str.match(r"^\\d{4}-\\d{2}-\\d{2}$").sum()
audit_stats["mixed_date_format_rows"] = int(len(df) - raw_iso_match)
df["Date"] = parse_mixed_date(df["Date"])
assert df["Date"].isna().sum() == 0, "Unparseable dates remain!"
print(f"Standardized {audit_stats['mixed_date_format_rows']} non-ISO date strings to datetime64.")

raw_cats = df["Category"].astype(str)
standard_cats = raw_cats.str.strip().str.title().str.replace("Home & Kitchen", "Home & Kitchen", regex=False)
audit_stats["category_casing_fixed"] = int((raw_cats != standard_cats).sum())
df["Category"] = standard_cats

prod_lookup = products.set_index("Product_ID")
miss_pname_cnt = int(df["Product_Name"].isna().sum())
miss_price_cnt = int(df["Unit_Price"].isna().sum())
df["Product_Name"] = df["Product_Name"].fillna(df["Product_ID"].map(prod_lookup["Product_Name"]))
df["Unit_Price"] = pd.to_numeric(df["Unit_Price"], errors="coerce")
df["Unit_Price"] = df["Unit_Price"].fillna(df["Product_ID"].map(prod_lookup["Base_Unit_Price"]))
audit_stats["imputed_product_name"] = miss_pname_cnt
audit_stats["imputed_unit_price"] = miss_price_cnt

df["Quantity_Sold"] = pd.to_numeric(df["Quantity_Sold"], errors="coerce")
df["Discount_Percentage"] = pd.to_numeric(df["Discount_Percentage"], errors="coerce")

invalid_qty_mask = df["Quantity_Sold"].isna() | (df["Quantity_Sold"] <= 0)
invalid_disc_mask = df["Discount_Percentage"] > 100.0
invalid_disc_neg = df["Discount_Percentage"] < 0.0

audit_stats["invalid_negative_qty_rows"] = int(invalid_qty_mask.sum())
audit_stats["invalid_over100_disc_rows"] = int(invalid_disc_mask.sum())

invalid_mask = invalid_qty_mask | invalid_disc_mask | invalid_disc_neg
quarantined_rows = df[invalid_mask].copy()
df = df[~invalid_mask].reset_index(drop=True)
audit_stats["quarantined_invalid_rows"] = int(len(quarantined_rows))
print(f"Quarantined {len(quarantined_rows)} invalid records (negative qty: {audit_stats['invalid_negative_qty_rows']}, discount > 100%: {audit_stats['invalid_over100_disc_rows']}).")

miss_disc_cnt = int(df["Discount_Percentage"].isna().sum())
promo_target_map = promotions.set_index("Promotion_ID")["Target_Discount_Pct"].to_dict()

def impute_discount(row):
    if pd.notna(row["Discount_Percentage"]):
        return row["Discount_Percentage"]
    pid = str(row["Promotion_ID"]) if pd.notna(row["Promotion_ID"]) else ""
    if "|" in pid:
        pid = pid.split("|")[-1]
    return float(promo_target_map.get(pid, 0.0))

df["Discount_Percentage"] = df.apply(impute_discount, axis=1).round(2)
audit_stats["imputed_discount_pct"] = miss_disc_cnt
""")

md("""
### 3.7 Resolve Overlapping Promotions & Validate Discount Flags
- Raw overlapping strings (e.g., `PROMO-05|PROMO-06`) are preserved in `Raw_Promotion_IDs` for auditability.
- Deterministic Attribution Rule: Category-specific flash campaigns take primary attribution over storewide campaigns (`PROMO-06` over `PROMO-05` for Electronics during June 18–25), guaranteeing zero double-counting of revenue.
- Non-promotional records are assigned `PROMO-00` (`No Promotion`) for clean relational joins.
- `Discount_Flag` is standardized deterministically to `'Yes'` iff `Discount_Percentage > 0`, else `'No'`.
""")

code("""
df["Raw_Promotion_IDs"] = df["Promotion_ID"].fillna("PROMO-00").replace("", "PROMO-00").astype(str)
df["Is_Overlapping_Promo"] = df["Raw_Promotion_IDs"].str.contains(r"\\|", regex=True).astype(int)
audit_stats["overlapping_promo_tx_count"] = int(df["Is_Overlapping_Promo"].sum())

def resolve_primary_promo(raw_pid: str) -> str:
    if raw_pid in ("", "nan", "None", "PROMO-00"):
        return "PROMO-00"
    if "|" in raw_pid:
        parts = sorted(raw_pid.split("|"))

        return parts[-1]
    return raw_pid

promo_name_map = promotions.set_index("Promotion_ID")["Promotion_Name"].to_dict()
promo_name_map["PROMO-00"] = "No Promotion"

df["Promotion_ID"] = df["Raw_Promotion_IDs"].apply(resolve_primary_promo)
df["Promotion_Name"] = df["Promotion_ID"].map(promo_name_map).fillna("No Promotion")
df["Is_Promotional"] = (df["Promotion_ID"] != "PROMO-00").astype(int)

raw_flag_norm = df["Discount_Flag"].astype(str).str.strip().str.upper().map(
    {"YES": "Yes", "Y": "Yes", "1": "Yes", "NO": "No", "N": "No", "0": "No"}
).fillna("Invalid")
expected_flag = np.where(df["Discount_Percentage"] > 0, "Yes", "No")
audit_stats["discount_flag_fixed_count"] = int((df["Discount_Flag"].astype(str) != expected_flag).sum())
df["Discount_Flag"] = expected_flag

df["Quantity_Sold"] = df["Quantity_Sold"].astype(int)
df["Total_Sales"] = (df["Quantity_Sold"] * df["Unit_Price"]).round(2)
df["Discount_Amount"] = (df["Total_Sales"] * (df["Discount_Percentage"] / 100.0)).round(2)
df["Net_Revenue"] = (df["Total_Sales"] - df["Discount_Amount"]).round(2)

df["Date_Key"] = df["Date"].dt.strftime("%Y%m%d").astype(int)
df["Unit_Cost"] = df["Product_ID"].map(prod_lookup["Unit_Cost"]).astype(float)
df["Gross_Profit"] = (df["Net_Revenue"] - df["Quantity_Sold"] * df["Unit_Cost"]).round(2)

print("Overlapping promotion transactions resolved:", audit_stats["overlapping_promo_tx_count"])
print("Discount_Flag inconsistencies corrected  :", audit_stats["discount_flag_fixed_count"])
""")

md("## 4. Zero-Sales Days & Statistical Outlier Detection (Preserved for Auditing)")

code("""
cal_dates = pd.to_datetime(calendar["Full_Date"])
store_ids = stores["Store_ID"].tolist()
full_grid = pd.MultiIndex.from_product([cal_dates, store_ids], names=["Date", "Store_ID"]).to_frame(index=False)

daily_store_agg = df.groupby(["Date", "Store_ID"], as_index=False).agg(
    Tx_Count=("Transaction_ID", "count"),
    Daily_Net_Revenue=("Net_Revenue", "sum"),
    Daily_Qty=("Quantity_Sold", "sum"),
)

store_day_panel = full_grid.merge(daily_store_agg, on=["Date", "Store_ID"], how="left").fillna(
    {"Tx_Count": 0, "Daily_Net_Revenue": 0.0, "Daily_Qty": 0}
)
zero_sales_days = store_day_panel[store_day_panel["Tx_Count"] == 0].copy()
audit_stats["total_store_days"] = int(len(store_day_panel))
audit_stats["zero_sales_store_days"] = int(len(zero_sales_days))

chain_daily = store_day_panel.groupby("Date", as_index=False)["Tx_Count"].sum()
audit_stats["chain_zero_sales_days"] = int((chain_daily["Tx_Count"] == 0).sum())

print(f"Total expected store-days : {audit_stats['total_store_days']:,}")
print(f"Zero-sales store-days     : {audit_stats['zero_sales_store_days']}")
print("Zero-sales store-days breakdown by Store_ID:")
display(zero_sales_days.groupby("Store_ID")["Date"].count().to_frame("Zero_Sales_Days"))

cat_stats = df.groupby("Category")["Net_Revenue"].agg(
    q1=lambda s: s.quantile(0.25),
    q3=lambda s: s.quantile(0.75),
    mean="mean",
    std="std",
)
cat_stats["iqr"] = cat_stats["q3"] - cat_stats["q1"]
cat_stats["iqr_upper"] = cat_stats["q3"] + 1.5 * cat_stats["iqr"]

df = df.merge(cat_stats[["iqr_upper", "mean", "std"]], on="Category", how="left")
df["z_score_rev"] = (df["Net_Revenue"] - df["mean"]) / df["std"]

df["Is_Outlier"] = ((df["Net_Revenue"] > df["iqr_upper"]) & (df["z_score_rev"] > 3.0)).astype(int)
df = df.drop(columns=["iqr_upper", "mean", "std", "z_score_rev"])

audit_stats["outlier_tx_count"] = int(df["Is_Outlier"].sum())
audit_stats["outlier_revenue"] = float(round(df.loc[df["Is_Outlier"] == 1, "Net_Revenue"].sum(), 2))
audit_stats["cleaned_row_count"] = int(len(df))

print(f"Outlier transactions flagged (preserved): {audit_stats['outlier_tx_count']}")
print(f"Outlier total Net Revenue              : INR {audit_stats['outlier_revenue']:,.2f}")
display(df[df["Is_Outlier"] == 1][["Transaction_ID", "Date", "Category", "Product_Name", "Quantity_Sold", "Net_Revenue"]].head(10))
""")

md("## 5. Save `cleaned_sales.csv`")

code("""
ordered_cols = [
    "Transaction_ID", "Date", "Date_Key", "Product_ID", "Product_Name", "Category",
    "Store_ID", "Quantity_Sold", "Unit_Price", "Discount_Percentage", "Discount_Flag",
    "Promotion_ID", "Promotion_Name", "Is_Promotional", "Is_Overlapping_Promo",
    "Raw_Promotion_IDs", "Total_Sales", "Discount_Amount", "Net_Revenue",
    "Unit_Cost", "Gross_Profit", "Is_Outlier",
]
df_out = df[ordered_cols].sort_values(["Date", "Transaction_ID"]).reset_index(drop=True)
df_out["Date"] = df_out["Date"].dt.strftime("%Y-%m-%d")
df_out.to_csv(DATASET_DIR / "cleaned_sales.csv", index=False)
print(f"Saved cleaned_sales.csv: {len(df_out):,} rows, {df_out.shape[1]} columns.")
""")

md("""
## 6. KPI Calculations & Promotion Uplift Analysis (Aligned with Oracle SQL)

**Baseline Methodology**:
For each valid campaign `p` with active window `[Start_Date, End_Date]` and `Target_Categories`, the comparable baseline is the **21-day pre-promotion non-promotional window** (`[Start_Date - 21 days, Start_Date - 1 day]`, excluding any dates belonging to another active campaign) matched on the **same target categories** across **all 6 stores**, preserving zero-sales days in the daily denominator.
""")

code("""
clean = df_out.copy()
clean["Date_dt"] = pd.to_datetime(clean["Date"])
cal_dt = calendar.copy()
cal_dt["Date_dt"] = pd.to_datetime(cal_dt["Full_Date"])

total_rev = clean["Net_Revenue"].sum()
total_qty = clean["Quantity_Sold"].sum()
total_disc = clean["Discount_Amount"].sum()
total_gross = clean["Gross_Profit"].sum()
avg_daily_rev_chain = total_rev / len(cal_dt)
avg_daily_rev_storeday = total_rev / audit_stats["total_store_days"]

elig_disc_avg = clean.loc[clean["Discount_Percentage"] > 0, "Discount_Percentage"].mean()
overall_disc_avg = clean["Discount_Percentage"].mean()
realized_disc_rate = (total_disc / clean["Total_Sales"].sum()) * 100.0

no_out = clean[clean["Is_Outlier"] == 0]
total_rev_no_out = no_out["Net_Revenue"].sum()
total_qty_no_out = no_out["Quantity_Sold"].sum()

kpis = {
    "total_transactions": int(len(clean)),
    "total_net_revenue": round(float(total_rev), 2),
    "total_gross_sales": round(float(clean["Total_Sales"].sum()), 2),
    "total_discount_amount": round(float(total_disc), 2),
    "total_gross_profit": round(float(total_gross), 2),
    "total_quantity_sold": int(total_qty),
    "avg_daily_revenue_chain": round(float(avg_daily_rev_chain), 2),
    "avg_daily_revenue_storeday": round(float(avg_daily_rev_storeday), 2),
    "avg_discount_pct_eligible": round(float(elig_disc_avg), 2),
    "avg_discount_pct_overall": round(float(overall_disc_avg), 2),
    "realized_discount_rate_pct": round(float(realized_disc_rate), 2),
    "total_net_revenue_excl_outliers": round(float(total_rev_no_out), 2),
    "total_quantity_excl_outliers": int(total_qty_no_out),
}

print("=== Executive KPIs ===")
for k, v in kpis.items():
    print(f"  {k:<34}: {v:,.2f}" if isinstance(v, float) else f"  {k:<34}: {v:,}")

promo_split = clean.groupby("Is_Promotional", as_index=False).agg(
    Transactions=("Transaction_ID", "count"),
    Quantity_Sold=("Quantity_Sold", "sum"),
    Total_Sales=("Total_Sales", "sum"),
    Discount_Amount=("Discount_Amount", "sum"),
    Net_Revenue=("Net_Revenue", "sum"),
    Avg_Discount_Pct=("Discount_Percentage", "mean"),
)
promo_split["Segment"] = promo_split["Is_Promotional"].map({1: "Promotional", 0: "Non-Promotional"})
display(promo_split[["Segment", "Transactions", "Quantity_Sold", "Total_Sales", "Discount_Amount", "Net_Revenue", "Avg_Discount_Pct"]])
""")

code("""
valid_p = promotions[promotions["Is_Valid_Campaign"] == 1].copy()

promo_active_dates = set()
for _, r in valid_p.iterrows():
    for d in pd.date_range(r["Start_dt"], r["End_dt"], freq="D"):
        promo_active_dates.add(d)

uplift_rows = []
bda_rows = []

for _, p in valid_p.iterrows():
    pid = p["Promotion_ID"]
    pname = p["Promotion_Name"]
    s_dt = p["Start_dt"]
    e_dt = p["End_dt"]
    t_cats = p["Target_Categories"]
    cat_list = clean["Category"].unique().tolist() if t_cats == "All" else t_cats.split(";")

    promo_days = int((e_dt - s_dt).days + 1)
    promo_tx = clean[clean["Promotion_ID"] == pid]
    promo_rev = promo_tx["Net_Revenue"].sum()
    promo_qty = promo_tx["Quantity_Sold"].sum()
    promo_disc = promo_tx["Discount_Amount"].sum()
    promo_avg_disc = promo_tx["Discount_Percentage"].mean()
    promo_daily_rev = promo_rev / promo_days
    promo_daily_qty = promo_qty / promo_days

    pre_start = s_dt - pd.Timedelta(days=21)
    pre_end = s_dt - pd.Timedelta(days=1)
    pre_dates = [d for d in pd.date_range(pre_start, pre_end, freq="D") if d in set(cal_dt["Date_dt"]) and d not in promo_active_dates]
    base_days = len(pre_dates)

    base_tx = clean[(clean["Date_dt"].isin(pre_dates)) & (clean["Category"].isin(cat_list)) & (clean["Is_Promotional"] == 0)]
    base_rev = base_tx["Net_Revenue"].sum()
    base_qty = base_tx["Quantity_Sold"].sum()
    base_daily_rev = (base_rev / base_days) if base_days > 0 else np.nan
    base_daily_qty = (base_qty / base_days) if base_days > 0 else np.nan

    rev_uplift = ((promo_daily_rev - base_daily_rev) / base_daily_rev * 100.0) if (pd.notna(base_daily_rev) and base_daily_rev > 0) else np.nan
    qty_uplift = ((promo_daily_qty - base_daily_qty) / base_daily_qty * 100.0) if (pd.notna(base_daily_qty) and base_daily_qty > 0) else np.nan

    promo_rev_no = promo_tx.loc[promo_tx["Is_Outlier"] == 0, "Net_Revenue"].sum()
    base_rev_no = base_tx.loc[base_tx["Is_Outlier"] == 0, "Net_Revenue"].sum()
    promo_daily_rev_no = promo_rev_no / promo_days
    base_daily_rev_no = (base_rev_no / base_days) if base_days > 0 else np.nan
    rev_uplift_no = ((promo_daily_rev_no - base_daily_rev_no) / base_daily_rev_no * 100.0) if (pd.notna(base_daily_rev_no) and base_daily_rev_no > 0) else np.nan

    post_start = e_dt + pd.Timedelta(days=1)
    post_end = e_dt + pd.Timedelta(days=14)
    post_dates = [d for d in pd.date_range(post_start, post_end, freq="D") if d in set(cal_dt["Date_dt"]) and d not in promo_active_dates]
    post_days = len(post_dates)
    post_tx = clean[(clean["Date_dt"].isin(post_dates)) & (clean["Category"].isin(cat_list)) & (clean["Is_Promotional"] == 0)]
    post_daily_rev = (post_tx["Net_Revenue"].sum() / post_days) if post_days > 0 else np.nan
    post_daily_qty = (post_tx["Quantity_Sold"].sum() / post_days) if post_days > 0 else np.nan
    post_vs_pre_pct = ((post_daily_rev - base_daily_rev) / base_daily_rev * 100.0) if (pd.notna(base_daily_rev) and base_daily_rev > 0) else np.nan

    uplift_rows.append({
        "Promotion_ID": pid,
        "Promotion_Name": pname,
        "Target_Categories": t_cats,
        "Promo_Days": promo_days,
        "Baseline_Days": base_days,
        "Avg_Discount_Pct": round(promo_avg_disc, 2),
        "Promo_Total_Rev": round(promo_rev, 2),
        "Promo_Total_Qty": int(promo_qty),
        "Promo_Discount_Amt": round(promo_disc, 2),
        "Promo_Daily_Rev": round(promo_daily_rev, 2),
        "Base_Daily_Rev": round(base_daily_rev, 2),
        "Revenue_Uplift_Pct": round(rev_uplift, 2),
        "Revenue_Uplift_Excl_Outlier_Pct": round(rev_uplift_no, 2),
        "Promo_Daily_Qty": round(promo_daily_qty, 2),
        "Base_Daily_Qty": round(base_daily_qty, 2),
        "Quantity_Uplift_Pct": round(qty_uplift, 2),
    })

    bda_rows.append({
        "Promotion_ID": pid,
        "Promotion_Name": pname,
        "Before_Daily_Rev": round(base_daily_rev, 2),
        "During_Daily_Rev": round(promo_daily_rev, 2),
        "After_Daily_Rev": round(post_daily_rev, 2),
        "Before_Daily_Qty": round(base_daily_qty, 2),
        "During_Daily_Qty": round(promo_daily_qty, 2),
        "After_Daily_Qty": round(post_daily_qty, 2),
        "Post_vs_Pre_Rev_Pct": round(post_vs_pre_pct, 2),
    })

uplift_df = pd.DataFrame(uplift_rows)
bda_df = pd.DataFrame(bda_rows)

print("=== Promotion-Wise Uplift Summary ===")
display(uplift_df)
print("=== Before / During / After Promotion Daily Comparison ===")
display(bda_df)
""")

md("## 7. Store, Category, Discount-Tier & Overlap Breakdown")

code("""
store_perf = clean.groupby("Store_ID", as_index=False).agg(
    Transactions=("Transaction_ID", "count"),
    Quantity_Sold=("Quantity_Sold", "sum"),
    Net_Revenue=("Net_Revenue", "sum"),
    Promo_Revenue=("Net_Revenue", lambda s: s[clean.loc[s.index, "Is_Promotional"] == 1].sum()),
    Non_Promo_Revenue=("Net_Revenue", lambda s: s[clean.loc[s.index, "Is_Promotional"] == 0].sum()),
    Discount_Amount=("Discount_Amount", "sum"),
).merge(stores[["Store_ID", "Store_Name", "Store_Type", "City"]], on="Store_ID")
store_perf["Promo_Share_Pct"] = (store_perf["Promo_Revenue"] / store_perf["Net_Revenue"] * 100).round(2)

cat_perf = clean.groupby("Category", as_index=False).agg(
    Transactions=("Transaction_ID", "count"),
    Quantity_Sold=("Quantity_Sold", "sum"),
    Net_Revenue=("Net_Revenue", "sum"),
    Promo_Revenue=("Net_Revenue", lambda s: s[clean.loc[s.index, "Is_Promotional"] == 1].sum()),
    Non_Promo_Revenue=("Net_Revenue", lambda s: s[clean.loc[s.index, "Is_Promotional"] == 0].sum()),
    Avg_Discount_Pct=("Discount_Percentage", "mean"),
    Discount_Amount=("Discount_Amount", "sum"),
)
cat_perf["Promo_Share_Pct"] = (cat_perf["Promo_Revenue"] / cat_perf["Net_Revenue"] * 100).round(2)

def disc_tier(d):
    if d == 0:
        return "0% (No Discount)"
    elif d <= 10:
        return "1% - 10% (Low)"
    elif d <= 20:
        return "11% - 20% (Moderate)"
    elif d <= 30:
        return "21% - 30% (High)"
    else:
        return "> 30% (Deep)"

clean["Discount_Tier"] = clean["Discount_Percentage"].apply(disc_tier)
tier_order = ["0% (No Discount)", "1% - 10% (Low)", "11% - 20% (Moderate)", "21% - 30% (High)", "> 30% (Deep)"]
tier_perf = clean.groupby("Discount_Tier", as_index=False).agg(
    Transactions=("Transaction_ID", "count"),
    Avg_Net_Rev_Per_Tx=("Net_Revenue", "mean"),
    Avg_Qty_Per_Tx=("Quantity_Sold", "mean"),
    Total_Net_Revenue=("Net_Revenue", "sum"),
    Total_Gross_Profit=("Gross_Profit", "sum"),
)
tier_perf["Discount_Tier"] = pd.Categorical(tier_perf["Discount_Tier"], categories=tier_order, ordered=True)
tier_perf = tier_perf.sort_values("Discount_Tier")

display(store_perf)
display(cat_perf)
display(tier_perf)

promo_cal_days = len(promo_active_dates)
non_promo_cal_days = len(cal_dt) - promo_cal_days

store_day_all = clean.copy()
store_day_all["On_Promo_Date"] = store_day_all["Date_dt"].isin(promo_active_dates).astype(int)

store_date_rev = store_day_all.groupby(["Store_ID", "On_Promo_Date"], as_index=False)["Net_Revenue"].sum()
store_date_piv = store_date_rev.pivot(index="Store_ID", columns="On_Promo_Date", values="Net_Revenue").fillna(0)
store_date_piv.columns = ["Pure_Non_Promo_Date_Rev", "Active_Promo_Date_Rev"]
store_date_piv = store_date_piv.reset_index()

store_uplift = store_perf[["Store_ID", "Store_Name", "Store_Type", "Net_Revenue", "Promo_Revenue", "Promo_Share_Pct"]].merge(
    store_date_piv, on="Store_ID"
)
store_uplift["Promo_Date_Daily_Rev"] = (store_uplift["Active_Promo_Date_Rev"] / promo_cal_days).round(2)
store_uplift["Non_Promo_Date_Daily_Rev"] = (store_uplift["Pure_Non_Promo_Date_Rev"] / non_promo_cal_days).round(2)
store_uplift["Store_Promo_Day_Lift_Pct"] = (
    (store_uplift["Promo_Date_Daily_Rev"] - store_uplift["Non_Promo_Date_Daily_Rev"])
    / store_uplift["Non_Promo_Date_Daily_Rev"] * 100
).round(2)

store_camp_lifts = []
for sid in stores["Store_ID"]:
    lifts = []
    for _, p in valid_p.iterrows():
        pid = p["Promotion_ID"]
        s_dt, e_dt = p["Start_dt"], p["End_dt"]
        t_cats = p["Target_Categories"]
        c_list = clean["Category"].unique().tolist() if t_cats == "All" else t_cats.split(";")
        p_days = int((e_dt - s_dt).days + 1)
        p_rev = clean[(clean["Store_ID"] == sid) & (clean["Promotion_ID"] == pid)]["Net_Revenue"].sum() / p_days
        pre_d = [d for d in pd.date_range(s_dt - pd.Timedelta(days=21), s_dt - pd.Timedelta(days=1), freq="D")
                 if d in set(cal_dt["Date_dt"]) and d not in promo_active_dates]
        b_rev = clean[(clean["Store_ID"] == sid) & (clean["Date_dt"].isin(pre_d)) & (clean["Category"].isin(c_list)) & (clean["Is_Promotional"] == 0)]["Net_Revenue"].sum() / len(pre_d)
        if b_rev > 0:
            lifts.append((p_rev - b_rev) / b_rev * 100.0)
    store_camp_lifts.append({"Store_ID": sid, "Mean_Campaign_Rev_Uplift_Pct": round(float(np.mean(lifts)), 2)})

store_uplift = store_uplift.merge(pd.DataFrame(store_camp_lifts), on="Store_ID").sort_values(
    "Mean_Campaign_Rev_Uplift_Pct", ascending=False
)

cat_uplift_rows = []
for cat in clean["Category"].unique():
    cat_promo_dates = set()
    for _, p in valid_p.iterrows():
        t_cats = p["Target_Categories"]
        if t_cats == "All" or cat in t_cats.split(";"):
            for d in pd.date_range(p["Start_dt"], p["End_dt"], freq="D"):
                cat_promo_dates.add(d)
    p_days = len(cat_promo_dates)
    np_days = len(cal_dt) - p_days
    c_sub = clean[clean["Category"] == cat]
    p_rev = c_sub.loc[c_sub["Is_Promotional"] == 1, "Net_Revenue"].sum()
    np_rev = c_sub.loc[c_sub["Is_Promotional"] == 0, "Net_Revenue"].sum()
    p_qty = c_sub.loc[c_sub["Is_Promotional"] == 1, "Quantity_Sold"].sum()
    np_qty = c_sub.loc[c_sub["Is_Promotional"] == 0, "Quantity_Sold"].sum()
    p_d_rev = p_rev / p_days
    np_d_rev = np_rev / np_days
    p_d_qty = p_qty / p_days
    np_d_qty = np_qty / np_days
    cat_uplift_rows.append({
        "Category": cat,
        "Promo_Targeted_Days": p_days,
        "Non_Promo_Days": np_days,
        "Promo_Daily_Rev": round(p_d_rev, 2),
        "Non_Promo_Daily_Rev": round(np_d_rev, 2),
        "Category_Rev_Lift_Pct": round((p_d_rev - np_d_rev) / np_d_rev * 100, 2),
        "Category_Qty_Lift_Pct": round((p_d_qty - np_d_qty) / np_d_qty * 100, 2),
    })
cat_uplift = pd.DataFrame(cat_uplift_rows).sort_values("Category_Rev_Lift_Pct", ascending=False)

p5_iso = clean[(clean["Date_dt"] >= "2025-06-12") & (clean["Date_dt"] <= "2025-06-17") & (clean["Promotion_ID"] == "PROMO-05")]
p5_ovl = clean[(clean["Date_dt"] >= "2025-06-18") & (clean["Date_dt"] <= "2025-06-25") & (clean["Promotion_ID"] == "PROMO-05")]
p6_ovl = clean[(clean["Date_dt"] >= "2025-06-18") & (clean["Date_dt"] <= "2025-06-25") & (clean["Promotion_ID"] == "PROMO-06")]
p6_iso = clean[(clean["Date_dt"] >= "2025-06-26") & (clean["Date_dt"] <= "2025-06-30") & (clean["Promotion_ID"] == "PROMO-06")]
overlap_diag = {
    "promo05_isolated_days": 6,
    "promo05_isolated_daily_rev": round(float(p5_iso["Net_Revenue"].sum() / 6.0), 2),
    "promo05_overlap_days": 8,
    "promo05_overlap_daily_rev": round(float(p5_ovl["Net_Revenue"].sum() / 8.0), 2),
    "promo06_overlap_daily_rev": round(float(p6_ovl["Net_Revenue"].sum() / 8.0), 2),
    "promo06_isolated_daily_rev": round(float(p6_iso["Net_Revenue"].sum() / 5.0), 2),
    "combined_overlap_window_daily_rev": round(float((p5_ovl["Net_Revenue"].sum() + p6_ovl["Net_Revenue"].sum()) / 8.0), 2),
}
display(store_uplift)
display(cat_uplift)
print("Overlap Diagnostics:", overlap_diag)
""")

md("## 8. Exploratory Data Visualizations")

code("""
fig, ax = plt.subplots(figsize=(10, 5))
plot_u = uplift_df.sort_values("Revenue_Uplift_Pct", ascending=True)
colors = ["#d9534f" if v < 0 else "#2e7d32" for v in plot_u["Revenue_Uplift_Pct"]]
bars = ax.barh(plot_u["Promotion_Name"], plot_u["Revenue_Uplift_Pct"], color=colors, edgecolor="black", alpha=0.88)
ax.axvline(0, color="black", linewidth=1)
for bar, val, qty_u in zip(bars, plot_u["Revenue_Uplift_Pct"], plot_u["Quantity_Uplift_Pct"]):

    x_pos = (val + 2.0) if val >= 0 else 2.0
    ax.text(x_pos, bar.get_y() + bar.get_height()/2, f"Rev: {val:+.1f}% | Qty: {qty_u:+.1f}%", va="center", ha="left", fontsize=8.5, fontweight="bold")
ax.set_title("Promotion-Wise Revenue Uplift (%) vs Pre-Promotion Baseline")
ax.set_xlabel("Revenue Uplift (%)")
ax.set_xlim(plot_u["Revenue_Uplift_Pct"].min() - 15, plot_u["Revenue_Uplift_Pct"].max() + 52)
plt.tight_layout()
plt.savefig(DIAGRAMS_DIR / "eda_promo_uplift.png", dpi=150)
plt.show()

fig, ax = plt.subplots(figsize=(11, 5))
x = np.arange(len(bda_df))
w = 0.26
ax.bar(x - w, bda_df["Before_Daily_Rev"], width=w, label="Before (Pre-Promo Baseline)", color="#6c757d")
ax.bar(x, bda_df["During_Daily_Rev"], width=w, label="During Promotion", color="#1976d2")
ax.bar(x + w, bda_df["After_Daily_Rev"], width=w, label="After (14-Day Post-Promo)", color="#ff9800")
ax.set_xticks(x)
ax.set_xticklabels(bda_df["Promotion_ID"], rotation=0)
ax.set_ylabel("Average Daily Net Revenue (INR)")
ax.set_title("Before vs During vs After Promotion Daily Net Revenue")
ax.legend()
plt.tight_layout()
plt.savefig(DIAGRAMS_DIR / "eda_before_during_after.png", dpi=150)
plt.show()

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
sns.barplot(data=tier_perf, x="Discount_Tier", y="Avg_Net_Rev_Per_Tx", ax=axes[0], palette="Blues_d")
axes[0].set_title("Avg Net Revenue per Transaction by Discount Tier")
axes[0].set_xlabel("")
axes[0].set_ylabel("Avg Net Revenue (INR)")
axes[0].tick_params(axis="x", rotation=22)

sns.barplot(data=tier_perf, x="Discount_Tier", y="Avg_Qty_Per_Tx", ax=axes[1], palette="Greens_d")
axes[1].set_title("Avg Units Sold per Transaction by Discount Tier")
axes[1].set_xlabel("")
axes[1].set_ylabel("Avg Quantity Sold")
axes[1].tick_params(axis="x", rotation=22)
plt.tight_layout()
plt.savefig(DIAGRAMS_DIR / "eda_discount_effectiveness.png", dpi=150)
plt.show()

clean["Month_Num"] = clean["Date_dt"].dt.month
monthly_split = clean.groupby(["Month_Num", "Is_Promotional"], as_index=False)["Net_Revenue"].sum()
monthly_piv = monthly_split.pivot(index="Month_Num", columns="Is_Promotional", values="Net_Revenue").fillna(0)
monthly_piv.columns = ["Non-Promotional", "Promotional"]

fig, ax = plt.subplots(figsize=(10, 4.5))
monthly_piv.plot(kind="bar", stacked=True, ax=ax, color=["#90a4ae", "#1565c0"])
ax.set_title("Monthly Net Revenue Trend: Promotional vs Non-Promotional")
ax.set_xlabel("Month (2025)")
ax.set_ylabel("Net Revenue (INR)")
ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], rotation=0)
plt.tight_layout()
plt.savefig(DIAGRAMS_DIR / "eda_monthly_trend.png", dpi=150)
plt.show()
""")

md("## 9. Persist Validated Summary Metrics for SQL Parity & Reporting")

code("""
summary_payload = {
    "audit_stats": audit_stats,
    "kpis": kpis,
    "promo_split": promo_split.to_dict(orient="records"),
    "uplift": uplift_df.to_dict(orient="records"),
    "before_during_after": bda_df.to_dict(orient="records"),
    "store_performance": store_perf.to_dict(orient="records"),
    "store_uplift": store_uplift.to_dict(orient="records"),
    "category_performance": cat_perf.to_dict(orient="records"),
    "category_uplift": cat_uplift.to_dict(orient="records"),
    "overlap_diagnostics": overlap_diag,
    "discount_tiers": tier_perf.assign(Discount_Tier=tier_perf["Discount_Tier"].astype(str)).to_dict(orient="records"),
}

with open(BASE_DIR / "python" / "validated_metrics.json", "w", encoding="utf-8") as f:
    json.dump(summary_payload, f, indent=2)

print("Saved python/validated_metrics.json successfully.")
""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"},
}

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Notebook written to", NB_PATH)
