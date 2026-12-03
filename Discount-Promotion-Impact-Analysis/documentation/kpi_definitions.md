# KPI Definitions — Discount and Promotion Impact Analysis

All KPIs below are defined once and implemented identically across **Python (`python/sales_analysis.ipynb`)**, **Oracle SQL (`sql/03_analysis_queries.sql`, `sql/04_create_views.sql`)**, and **Power BI DAX (`powerbi/dax_measures.dax`)**.

---

## 1. Primary Business KPIs

### 1.1 Total Revenue (Net Revenue)
- **Formula**:
  $$\text{Total Revenue} = \sum_{i=1}^{N} \text{Net\_Revenue}_i = \sum_{i=1}^{N} \left(\text{Total\_Sales}_i - \text{Discount\_Amount}_i\right)$$
- **SQL Expression**: `SUM(f.Net_Revenue)`
- **DAX Measure**: `Total Net Revenue = SUM(FACT_SALES[Net_Revenue])`
- **Notes**: Reported both **including all valid transactions** and **excluding flagged statistical outliers** (`Is_Outlier = 0`) to prevent bulk B2B spikes from distorting regular retail trend interpretation.

### 1.2 Total Quantity Sold
- **Formula**:
  $$\text{Total Quantity Sold} = \sum_{i=1}^{N} \text{Quantity\_Sold}_i$$
- **SQL Expression**: `SUM(f.Quantity_Sold)`
- **DAX Measure**: `Total Quantity Sold = SUM(FACT_SALES[Quantity_Sold])`

### 1.3 Total Discount Amount
- **Formula**:
  $$\text{Total Discount Amount} = \sum_{i=1}^{N} \text{Discount\_Amount}_i = \sum_{i=1}^{N} \left(\text{Quantity\_Sold}_i \times \text{Unit\_Price}_i \times \frac{\text{Discount\_Percentage}_i}{100}\right)$$
- **SQL Expression**: `SUM(f.Discount_Amount)`
- **DAX Measure**: `Total Discount Given = SUM(FACT_SALES[Discount_Amount])`

### 1.4 Average Daily Revenue
- **Chain-Level Daily Average**:
  $$\text{Avg Daily Revenue (Chain)} = \frac{\sum \text{Net\_Revenue}}{\text{Total Calendar Days in Scope}}$$
- **Store-Day Average**:
  $$\text{Avg Daily Revenue (Store-Day)} = \frac{\sum \text{Net\_Revenue}}{\text{Total Active Store-Days in Scope}}$$
- **Zero-Sales Day Rule**: The denominator counts **all calendar days (or store-days)** in the period (`365` calendar days / `2,190` store-days for FY 2025), **not** only days with transactions. Valid zero-sales days reduce the daily average appropriately.

### 1.5 Average Discount Percentage
Three complementary aggregations are maintained and explicitly labeled:
1. **Eligible Transaction Average Discount (%)** *(primary campaign intensity metric)*:
   $$\text{Avg Discount \% (Eligible)} = \frac{\sum_{i:\,\text{Discount\_Pct}_i > 0} \text{Discount\_Percentage}_i}{\text{Count}(i:\,\text{Discount\_Pct}_i > 0)}$$
2. **Overall Transaction Average Discount (%)**:
   $$\text{Avg Discount \% (Overall)} = \frac{1}{N}\sum_{i=1}^{N} \text{Discount\_Percentage}_i$$
3. **Realized (Revenue-Weighted) Discount Rate (%)**:
   $$\text{Realized Discount Rate (\%)} = \frac{\sum \text{Discount\_Amount}}{\sum \text{Total\_Sales}} \times 100$$

---

## 2. Promotional Uplift KPIs

### 2.1 Revenue Uplift Percentage
$$\text{Revenue Uplift (\%)} = \left(\frac{\text{Promotion Avg Daily Revenue} - \text{Baseline Avg Daily Revenue}}{\text{Baseline Avg Daily Revenue}}\right) \times 100$$

- **Edge Case — Zero or Missing Baseline**:
  - If `Baseline Avg Daily Revenue <= 0` or `NULL`, return `NULL` (rendered as `N/A — Zero Baseline`) rather than raising a division-by-zero error.

### 2.2 Quantity Uplift Percentage
$$\text{Quantity Uplift (\%)} = \left(\frac{\text{Promotion Avg Daily Quantity} - \text{Baseline Avg Daily Quantity}}{\text{Baseline Avg Daily Quantity}}\right) \times 100$$

- **Edge Case — Zero or Missing Baseline**:
  - If `Baseline Avg Daily Quantity <= 0` or `NULL`, return `NULL` (`N/A — Zero Baseline`).

### 2.3 Gross Profit & Margin Diagnostics
- **Gross Profit**: $\text{Net\_Revenue} - (\text{Quantity\_Sold} \times \text{Unit\_Cost})$
- **Gross Margin (%)**: $\frac{\sum \text{Gross\_Profit}}{\sum \text{Net\_Revenue}} \times 100$
- Used to evaluate whether high-discount volume surges actually generate incremental profit or erode margin.
