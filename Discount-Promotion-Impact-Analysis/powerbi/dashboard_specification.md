# Power BI Dashboard Specification — Discount and Promotion Impact Analysis

> **Environment Note**: Power BI Desktop (`PBIDesktop.exe`) is not installed in the build environment, so no `.pbix` binary file was fabricated. This specification provides the exact data model, relationships, DAX measures ([dax_measures.dax](file:///E:/HCL%20Project/Discount-Promotion-Impact-Analysis/powerbi/dax_measures.dax)), theme ([theme.json](file:///E:/HCL%20Project/Discount-Promotion-Impact-Analysis/powerbi/theme.json)), and 4-page visual architecture to build `powerbi/promotion_dashboard.pbix` directly from the Oracle views.

---

## 1. Data Model & Relationships

### Tables Loaded from Oracle Database
1. `FACT_SALES` (Fact table — 24,644 rows)
2. `DIM_DATE` (Date table — mark as Date Table on `Full_Date`, 365 rows)
3. `DIM_PRODUCT` (Product dimension — 24 rows)
4. `DIM_STORE` (Store dimension — 6 rows)
5. `DIM_PROMOTION` (Promotion dimension — 10 rows including `PROMO-00` & `PROMO-99`)
6. `VW_PROMOTION_UPLIFT` (Pre-computed campaign uplift view — 8 rows)
7. `VW_BEFORE_DURING_AFTER` (Pre/During/Post view — 8 rows)
8. `VW_DAILY_STORE_PERFORMANCE` (Calendar × Store grid preserving 13 zero-sales store-days — 2,190 rows)
9. `VW_OVERLAPPING_PROMOTIONS` (Overlap audit view — 1 overlap pair)

### Model Relationships (Single-Direction `1 -> *`)
- `DIM_DATE[Date_Key]` (1) ──► (*) `FACT_SALES[Date_Key]`
- `DIM_PRODUCT[Product_ID]` (1) ──► (*) `FACT_SALES[Product_ID]`
- `DIM_STORE[Store_ID]` (1) ──► (*) `FACT_SALES[Store_ID]`
- `DIM_PROMOTION[Promotion_ID]` (1) ──► (*) `FACT_SALES[Promotion_ID]`
- `DIM_PROMOTION[Promotion_ID]` (1) ──► (1) `VW_PROMOTION_UPLIFT[Promotion_ID]`
- `DIM_PROMOTION[Promotion_ID]` (1) ──► (1) `VW_BEFORE_DURING_AFTER[Promotion_ID]`
- `DIM_DATE[Date_Key]` (1) ──► (*) `VW_DAILY_STORE_PERFORMANCE[Date_Key]`
- `DIM_STORE[Store_ID]` (1) ──► (*) `VW_DAILY_STORE_PERFORMANCE[Store_ID]`

### Hierarchies
- **Date Hierarchy**: `Year` → `Quarter` → `Month_Name` → `Full_Date`
- **Product Hierarchy**: `Category` → `Sub_Category` → `Product_Name`
- **Store Hierarchy**: `Region` → `City` → `Store_Name`

---

## 2. Global Interactive Controls (Persistent Header & Left Filter Rail)

- **Page Navigation Bar** (Top Horizontal Button Navigator): `Overview` | `Promotion Performance` | `Sales Trends` | `Detailed Analysis`
- **Synced Slicers Across All 4 Pages**:
  1. **Date Range Slicer** (`DIM_DATE[Full_Date]`, Between slider)
  2. **Store Slicer** (`DIM_STORE[Store_Name]`, Multi-select dropdown)
  3. **Product Category Slicer** (`DIM_PRODUCT[Category]`, Multi-select tile/dropdown)
  4. **Promotion Slicer** (`DIM_PROMOTION[Promotion_Name]`, Dropdown excluding `PROMO-99`)
  5. **Outlier Sensitivity Filter** (`FACT_SALES[Is_Outlier]`, Toggle: `All Valid Sales` vs `Excl. Bulk Outliers`)
- **Custom Tooltip Page (`TT_Promo_Summary`)**: Hidden tooltip page (320×240 px) displaying `Promotion_Name`, `Target_Categories`, `Avg_Discount_Pct`, `Promo_Daily_Rev`, `Base_Daily_Rev`, `Revenue_Uplift_Pct`, `Quantity_Uplift_Pct`, and `Uplift Status Label` on hover over any promotion bar/card.
- **Drill-Through**: Right-click any promotion bar on Page 1 or Page 2 → Drill through to **Page 2 / Page 4** filtered by `DIM_PROMOTION[Promotion_ID]`.

---

## 3. Page-by-Page Visual Specifications

### PAGE 1: Executive Overview
**Purpose**: High-level business health, promotional contribution, and category mix.
- **Top KPI Row (6 Cards)**:
  1. `Total Net Revenue` (₹109.65M) — subtitle: `Excl. Outliers: ₹100.49M`
  2. `Total Quantity Sold` (44,593 units)
  3. `Total Discount Given` (₹6.34M)
  4. `Avg Discount % (Eligible)` (19.49%)
  5. `Average Revenue Uplift %` (+70.79% across 8 campaigns)
  6. `Total Valid Promotions` (8)
- **Visual 1.1 — Monthly Net Revenue Trend (Line & Clustered Column Chart)**:
  - X-Axis: `DIM_DATE[Month_Name]` (sorted by `Month_Num`, drill-down enabled to `Full_Date`)
  - Columns: `Promotional Revenue`, `Non-Promotional Revenue`
  - Line: `Running YTD Net Revenue`
- **Visual 1.2 — Promotional vs Non-Promotional Sales Split (Donut Chart)**:
  - Legend: `Is_Promotional` (`Promotional` ₹22.08M / 20.1% vs `Non-Promotional` ₹87.56M / 79.9%)
  - Values: `[Total Net Revenue]`
- **Visual 1.3 — Net Revenue & Gross Margin by Category (Clustered Bar Chart)**:
  - Y-Axis: `Product Hierarchy` (`Category` → `Sub_Category` → `Product_Name`)
  - X-Axis: `[Total Net Revenue]`, Tooltips: `[Gross Margin %]`, `[Promotional Revenue Share %]`
- **Visual 1.4 — Promotion Performance Summary Matrix (Table)**:
  - Rows: `VW_PROMOTION_UPLIFT[Promotion_Name]`
  - Columns: `Avg_Discount_Pct`, `Promo_Total_Rev`, `Revenue_Uplift_Pct` (conditional data bars green/red), `Quantity_Uplift_Pct`

---

### PAGE 2: Promotion Performance
**Purpose**: Rank campaigns, expose margin-eroding deep discounts, and compare discount % vs revenue.
- **Top KPI Callout Cards**:
  1. Top Revenue Uplift Campaign (`Gadget Bonanza: +157.0%`)
  2. Lowest Revenue Uplift Campaign (`Deep Summer Blowout: -10.1%`)
  3. Optimal Discount Band (`11%–20% Moderate`)
  4. Realized Discount Rate (`5.47%`)
- **Visual 2.1 — Promotion-Wise Revenue Uplift % (Clustered Horizontal Bar Chart)**:
  - Y-Axis: `Promotion_Name` (sorted desc by `Revenue_Uplift_Pct`)
  - X-Axis: `VW_PROMOTION_UPLIFT[Revenue_Uplift_Pct]` (green `#2E7D32` for >0%, red `#C62828` for <0%)
  - Reference Line: Constant `0%` baseline
- **Visual 2.2 — Promotion-Wise Quantity Uplift % (Clustered Column Chart)**:
  - X-Axis: `Promotion_Name`
  - Y-Axis: `VW_PROMOTION_UPLIFT[Quantity_Uplift_Pct]`
- **Visual 2.3 — Discount % vs Revenue Uplift Scatter (Scatter Chart)**:
  - X-Axis: `Avg_Discount_Pct`
  - Y-Axis: `Revenue_Uplift_Pct`
  - Size: `Promo_Total_Rev`
  - Details: `Promotion_Name` (clearly highlights `PROMO-04` at 44.9% discount sitting below 0% uplift!)
- **Visual 2.4 — Best vs Lowest Performing Campaigns & Discount Tier Table**:
  - Clustered column comparing `Avg_Net_Rev_Per_Tx` and `Gross Margin %` across `Discount_Tier` (`0%`, `1-10%`, `11-20%`, `21-30%`, `>30%`).

---

### PAGE 3: Sales Trend Analysis
**Purpose**: Inspect daily trajectories, before/during/after halo vs hangover, and seasonality.
- **Visual 3.1 — Daily Net Revenue Trend (Area / Line Chart)**:
  - X-Axis: `DIM_DATE[Full_Date]` (with campaign shaded event markers / `Is_Promotional` legend)
  - Y-Axis: `[Total Net Revenue]`
- **Visual 3.2 — Before / During / After Promotion Comparison (Grouped Column Chart)**:
  - Source: `VW_BEFORE_DURING_AFTER`
  - X-Axis: `Promotion_Name`
  - Values: `Before_Daily_Rev`, `During_Daily_Rev`, `After_Daily_Rev`
- **Visual 3.3 — Monthly Revenue & MoM Growth % (Combo Chart)**:
  - X-Axis: `Month_Name`
  - Column: `[Total Net Revenue]`
  - Line: `[MoM Revenue Growth %]`
- **Visual 3.4 — Daily Quantity Sold Trend by Segment (Stacked Area Chart)**:
  - X-Axis: `Week_Of_Year` / `Full_Date`
  - Legend: `Promotional` vs `Non-Promotional`
  - Y-Axis: `[Total Quantity Sold]`

---

### PAGE 4: Detailed Analysis
**Purpose**: Granular store/category diagnostics, overlapping campaign audit, zero-sales days, and outlier inspection.
- **Visual 4.1 — Store-Wise Performance & Promo Share (Clustered Bar + Table)**:
  - Axis: `Store Hierarchy` (`Region` → `City` → `Store_Name`)
  - Values: `[Promotional Revenue]`, `[Non-Promotional Revenue]`, `[Promotional Revenue Share %]`
- **Visual 4.2 — Category × Store Revenue Matrix (Heatmap Matrix)**:
  - Rows: `DIM_STORE[Store_Name]`, Columns: `DIM_PRODUCT[Category]`
  - Values: `[Total Net Revenue]` with conditional background color scale
- **Visual 4.3 — Overlapping Promotion Analysis Card & Table (`VW_OVERLAPPING_PROMOTIONS`)**:
  - Shows overlap window (`2025-06-18` to `2025-06-25`, 8 days), `212` overlapping transactions (`₹1,983,119.84`), and deterministic attribution split (`PROMO-05` isolated vs overlap daily revenue).
- **Visual 4.4 — Zero-Sales Store-Days Audit Table (`VW_ZERO_SALES_DAYS`)**:
  - KPI Card: `[Zero-Sales Store-Days]` (`13` out of `2,190` store-days)
  - Table listing exact dates & stores (`S06`: 6 days, `S04`: 3 days, `S05`: 2 days, `S02`: 1 day, plus 1 natural day)
- **Visual 4.5 — Outlier Sensitivity Card & Transaction Log (`FACT_SALES[Is_Outlier] = 1`)**:
  - KPI Card: `[Outlier Transaction Count]` (`390`) & `[Outlier Revenue]` (`₹9.16M`)
  - Side-by-side comparison: Revenue Incl. Outliers (`₹109.65M`) vs Excl. Outliers (`₹100.49M`).
