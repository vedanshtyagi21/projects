# Project Demonstration Script & Viva Preparation (Phase 9)

---

## Part A: 5–7 Minute Project Demonstration Script

### 1. Business Problem (0:00 – 0:45)
> "Good morning/afternoon. Today I am presenting **Discount and Promotion Impact Analysis**, an end-to-end retail analytics project built with **Python, Oracle SQL, and Power BI**.
> Retail businesses frequently run discounts assuming higher discounts automatically drive higher revenue. In reality, deep markdowns can erode net revenue and profit margins, overlapping campaigns can cannibalize one another or get double-counted, and post-promotion pull-forward can depress subsequent sales.
> Our goal is to evaluate 8 promotional campaigns across FY 2025 against comparable non-promotional baselines so management can make profitable, data-driven pricing decisions."

### 2. Dataset & Star-Schema Database Design (0:45 – 1:45)
> "The project uses a realistic synthetic FY 2025 retail dataset (`24,779` raw transactions across 6 Indian stores, 24 products in 4 categories, and 365 calendar days). I deliberately included real-world data challenges: duplicates, mixed date formats, missing values, mismatched discount flags, negative quantities, an incomplete campaign record (`PROMO-99`), 13 zero-sales store-days, 390 statistical bulk-order outliers, and an 8-day overlapping campaign window between `PROMO-05` and `PROMO-06`.
> In Oracle Database (`01_create_tables.sql`), I designed a 5-table Star Schema: a central `FACT_SALES` table linked via foreign keys and indexes to `DIM_PRODUCT`, `DIM_STORE`, `DIM_DATE`, and `DIM_PROMOTION`—including a `PROMO-00` sentinel row so inner joins never lose non-promotional sales."

### 3. Python Data Cleaning & Auditing (1:45 – 2:45)
> "In `python/sales_analysis.ipynb`, I separated raw and cleaned layers (`raw_sales.csv` → `cleaned_sales.csv`). The pipeline removed `115` exact duplicates, standardized `616` non-ISO date strings, imputed `123` product names and `147` unit prices from the product master, quarantined `20` invalid negative-quantity or >100%-discount rows, corrected `183` inconsistent `Discount_Flag` entries, and flagged `PROMO-99` as inactive.
> Crucially, I did **not** delete zero-sales days or outliers. Using category-level IQR (`Q3 + 1.5*IQR`) and `Z-score > 3.0`, `390` bulk-order spikes (`₹9.16M`) were tagged with `Is_Outlier = 1` so every KPI can be audited both with and without outliers."

### 4. Uplift Calculation Methodology & Edge Cases (2:45 – 3:45)
> "To avoid biased comparisons against full-year averages, each promotion's daily revenue and quantity are compared against a clean **21-day pre-promotion baseline window**, excluding any other active campaign dates and matched on the exact `Target_Categories` and stores, while preserving zero-sales days in the denominator.
> For overlapping promotions (`PROMO-05` and `PROMO-06` during June 18–25), transactions are deterministically attributed to a single primary campaign (`PROMO-06` for Electronics) while storing `Is_Overlapping_Promo = 1`, guaranteeing zero double-counting. All division operations are guarded against zero baselines."

### 5. Oracle SQL Analysis & Parity Validation (3:45 – 4:45)
> "All KPIs and baseline rules were implemented in Oracle SQL (`03_analysis_queries.sql` and `04_create_views.sql`) using CTEs, `CASE WHEN`, conditional aggregation, `LAG()`, `RANK()`, and `PERCENTILE_CONT` window functions, plus reusable views like `VW_PROMOTION_UPLIFT` and `VW_DAILY_STORE_PERFORMANCE`.
> Using `validate_sql_parity.py`, I cross-checked SQL results against Python and confirmed 100% parity down to `±0.02%` across all 8 campaigns, zero-sales days, overlaps, and outlier totals."

### 6. Power BI Dashboard Architecture (4:45 – 5:30)
> "For BI reporting (`powerbi/`), I designed a 4-page Power BI semantic model connected to the Oracle views, backed by `dax_measures.dax` and `theme.json`:
> 1. **Executive Overview**: Total Net Revenue (`₹109.65M`), Quantity (`44,593`), Discounts (`₹6.34M`), and Promo vs Non-Promo mix (`20.1%` vs `79.9%`).
> 2. **Promotion Performance**: Campaign Uplift rankings and Discount Tier vs Gross Margin curve.
> 3. **Sales Trend Analysis**: Daily trajectories and Before/During/After comparisons.
> 4. **Detailed Analysis**: Store-Category heatmaps, overlapping campaigns, zero-sales days, and outlier toggles."

### 7. Key Business Insights & Conclusion (5:30 – 6:30)
> "Three findings stand out from our calculated results:
> 1. **Moderate targeted discounts win**: `Gadget Bonanza` (`19.2%` discount) delivered **`+157.0%` revenue uplift**, whereas `Deep Summer Blowout` (`44.9%` discount) suffered **`-10.1%` revenue uplift** and collapsed gross margin to just `5.5%`.
> 2. **Category & Store differences**: `Electronics` (`+83.0%` promo lift) and `Mumbai Flagship` (`+41.7%` promo-day lift) responded best, while `Groceries` showed a `-10.6%` post-promo dip due to pantry loading.
> 3. **Overlaps dilute attribution**: Overlapping `PROMO-05` and `PROMO-06` split attribution across `212` transactions (`₹1.98M`).
> In conclusion, the business should replace blanket 40%+ clearances with targeted 15%–20% flash campaigns on elastic categories and enforce non-overlapping campaign calendars. Thank you—I'm happy to take questions."

---

## Part B: Viva Questions & Technically Accurate Answers

**Q1. Why did you compare promotions against a 21-day pre-promotion baseline instead of the full-year average?**  
**A:** Full-year averages mix multiple seasons and other promotional spikes, distorting the counterfactual. A 21-day pre-promotion window—excluding any active promo dates and matched on the exact `Target_Categories`—provides a clean, seasonally adjacent non-promotional benchmark.

**Q2. Why did you not delete outliers and zero-sales days during Python cleaning?**  
**A:** Deleting genuine B2B bulk spikes (`390` transactions worth `₹9.16M`) would understate actual revenue, while ignoring `13` zero-sales store-days would artificially inflate daily average revenue. Instead, I preserved both: tagging outliers with `Is_Outlier = 1` for sensitivity reporting and using a `DIM_DATE × DIM_STORE` cross-join to include zero-sales days in denominators.

**Q3. How did you handle overlapping promotions without double-counting revenue?**  
**A:** In `raw_sales.csv`, overlapping June 18–25 Electronics transactions had `PROMO-05|PROMO-06`. During cleaning, I applied deterministic single-campaign attribution (assigning primary FK `PROMO-06`, the category-specific flash campaign) while preserving `Is_Overlapping_Promo = 1` and `Raw_Promotion_IDs` for auditability. That guarantees `SUM(Net_Revenue)` across promotions equals exact total revenue.

**Q4. Why did `Deep Summer Blowout` (`PROMO-04`) have `+68.5%` quantity uplift yet `-10.1%` revenue uplift?**  
**A:** Because a `44.9%` average discount cut realized price per unit nearly in half, the `68.5%` increase in daily units was insufficient to offset the price reduction—causing daily net revenue to drop (`₹117,089` vs `₹130,289` baseline) and gross margin to compress to `5.50%`.

**Q5. Why did you add a `PROMO-00` ('No Promotion') row to `DIM_PROMOTION` in Oracle SQL?**  
**A:** Leaving `Promotion_ID` as `NULL` on non-promotional rows in `FACT_SALES` causes standard `INNER JOIN` queries and BI slicers to exclude non-promotional sales. Using a sentinel dimension key (`PROMO-00`) preserves referential integrity (`NOT NULL` foreign key) and supports seamless `Promo vs Non-Promo` slicing.

**Q6. Which Oracle SQL features did you use, and why are views important for Power BI?**  
**A:** I used CTEs (`WITH`), `CASE WHEN`, conditional aggregation, `INSTR`, `NULLIF` (zero-baseline safety), `LISTAGG`, and window functions (`RANK() OVER`, `LAG() OVER`, `SUM() OVER`, `PERCENTILE_CONT`). Creating views like `VW_PROMOTION_UPLIFT` centralizes complex baseline SQL logic inside Oracle so Power BI consumes validated KPIs consistently without duplicating complex transformations in M/DAX.

**Q7. How do you ensure Python and SQL numbers stay identical?**  
**A:** Both layers implement identical KPI formulas, date-window exclusions, zero-sales denominators, and outlier flags, verified automatically by `python/validate_sql_parity.py`, which checks totals, all 8 campaign uplifts, before/during/after windows, overlaps, zero-sales days, and outliers to within `±0.02%`.

**Q8. Does positive revenue uplift prove that a promotion *caused* the sales increase?**  
**A:** No. Pre/post observational analysis measures *association*, not strict randomized causation. Seasonal factors (such as festive demand rising in late October during `PROMO-08`) can contribute alongside discounts. Establishing causal lift would require A/B holdout stores or synthetic control modeling.
