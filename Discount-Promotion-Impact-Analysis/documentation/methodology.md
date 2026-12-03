# Analytical Methodology — Discount and Promotion Impact Analysis

## 1. Baseline Selection & Uplift Calculation Rules

Measuring promotional impact requires comparing campaign performance against what sales *would likely have been* without the promotion. Naive comparisons against full-year averages distort results due to seasonality and product mix differences.

### Comparable Baseline Definition
For each valid promotion $p$ with active dates $[S_p, E_p]$ and `Target_Categories` $C_p$:
1. **Promotional Window**: All calendar days $d \in [S_p, E_p]$ across all 6 stores.
   $$\text{Promo\_Daily\_Rev}_p = \frac{\sum_{\text{tx} \in p} \text{Net\_Revenue}}{E_p - S_p + 1}$$
2. **Pre-Promotion Comparable Baseline Window**:
   - Up to **21 calendar days immediately preceding $S_p$**: $[S_p - 21, S_p - 1]$.
   - **Contamination Exclusion**: Any date within that 21-day lookback that overlaps with *another* active promotion is excluded so the baseline reflects pure non-promotional demand.
   - **Category Matching**: Baseline transactions are filtered to the **same target categories** ($C_p$, or all categories when `Target_Categories = 'All'`) and `Is_Promotional = 0`.
   - **Store Matching**: Both numerator and denominator cover the full 6-store network (and store-level drill-downs match on the same `Store_ID`).
   - **Zero-Sales Day Preservation**: Baseline daily averages divide by the **count of eligible non-promotional calendar days** in the baseline window (`Baseline_Days`), *not* by the count of days with $>0$ sales.

### Post-Promotion Comparison Window (Before / During / After)
To measure post-campaign **halo** (sustained lift) vs **hangover/pantry-loading** (post-promo dip):
- **After Window**: Up to **14 calendar days immediately following $E_p$**: $[E_p + 1, E_p + 14]$, excluding any dates belonging to subsequent active promotions, matched on the same `Target_Categories` and `Is_Promotional = 0`.

### Limitations of Pre-Promotion Baselines
- **Year-Start Truncation**: `PROMO-01` (Jan 10–20, 2025) has only 9 prior days in FY 2025 (Jan 1–9), giving a shorter 9-day baseline.
- **Seasonality Drift**: Comparing late-October festive demand (`PROMO-08`) against late-September/early-October non-promo weeks captures both promotional effect and natural festive seasonal buildup.
- **Causation vs. Correlation**: Observed uplift reflects *association* under an observational pre/post design, **not** proven causal isolation (which would require randomized holdout stores or synthetic control).

---

## 2. Edge-Case Handling Protocols

| Edge Case | Detection Rule | Analytical Treatment |
|---|---|---|
| **Overlapping Promotions** | Date-range intersection `p1.Start_Date <= p2.End_Date AND p1.End_Date >= p2.Start_Date` (`PROMO-05` & `PROMO-06` overlap Jun 18–25, 2025), plus pipe-delimited raw IDs (`PROMO-05\|PROMO-06`). | **Deterministic Single-Campaign Attribution**: Category-specific flash campaign (`PROMO-06`) receives primary attribution for Electronics during the overlap; `PROMO-05` retains Apparel, Home & Kitchen, and Groceries. `Is_Overlapping_Promo = 1` and `Raw_Promotion_IDs` preserve full auditability while ensuring **zero double-counting** of revenue. |
| **Zero-Sales Days** | Cross-join `DIM_DATE × DIM_STORE` (`365 × 6 = 2,190` store-days) left-joined to `FACT_SALES`; any store-day with `COUNT(Transaction_ID) = 0`. | Preserved in daily average denominators; explicitly distinguished from missing data using calendar coverage validation. |
| **Statistical Outliers** | Category-level IQR upper fence (`Q3 + 1.5 × IQR`) combined with `|z-score| > 3.0` on `Net_Revenue`. | **Never auto-deleted**. Tagged with `Is_Outlier = 1` in `cleaned_sales.csv` / `FACT_SALES`. All executive KPIs and promotion uplifts are calculated **both with and without outliers** to quantify sensitivity. |
| **Zero / Null Baseline** | `Baseline_Avg_Daily_Revenue <= 0` or `NULL` (e.g., if a filtered store-category slice had no pre-promo sales). | Guarded with `NULLIF(..., 0)` in SQL and conditional checks in Python/DAX to return `NULL` (`N/A`) instead of division-by-zero errors. |
| **Invalid Campaign Dates** | `Start_Date IS NULL`, `End_Date IS NULL`, or `End_Date < Start_Date` (`PROMO-99`). | Flagged with `Is_Active_Flag = 0` / `Validation_Note = 'Missing End Date'`; excluded from uplift calculations while retained in dimension audit logs. |
| **Causation Claims** | Observational pre/post design without randomized control stores. | Reports strictly frame findings as *"observed uplift relative to comparable pre-promotion baseline"* and highlight seasonal confounders. |
