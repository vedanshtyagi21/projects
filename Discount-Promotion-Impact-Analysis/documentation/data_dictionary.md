# Data Dictionary — Discount and Promotion Impact Analysis

## Dataset Provenance

- **Origin**: Realistic Synthetic Retail Dataset (generated via `python/generate_raw_data.py`, deterministic seed `42`).
- **Time Span**: January 1, 2025 – December 31, 2025 (365 calendar days, FY 2025).
- **Scope**: 6 retail stores across 5 Indian cities, 24 products across 4 categories (`Electronics`, `Apparel`, `Home & Kitchen`, `Groceries`), 8 active promotional campaigns + 1 incomplete draft campaign (`PROMO-99`) for validation testing.
- **Currency**: Indian Rupee (`INR`, `₹`).
- **Intentional Raw Imperfections**: `raw_sales.csv` intentionally contains ~115 duplicate records, mixed date formats (`YYYY-MM-DD`, `DD-MM-YYYY`, `YYYY/MM/DD`), inconsistent `Category` casing/whitespace, missing `Unit_Price`/`Product_Name`/`Discount_Percentage` values, inconsistent `Discount_Flag` representations (`Yes`/`No`/`Y`/`N`/`1`/`0`/mismatches), 12 negative quantity records, 8 out-of-range discounts (`115%`), 24 B2B bulk-order outliers, 12 intentional zero-sales store-days, and an overlapping promotion window (`PROMO-05` & `PROMO-06` during June 18–25, 2025).

---

## 1. `dataset/raw_sales.csv` & `dataset/cleaned_sales.csv`

| Column Name | Data Type (Cleaned) | Nullable | Description | Validation / Business Rule |
|---|---|---|---|---|
| `Transaction_ID` | `VARCHAR2(20)` / `str` | No | Unique transaction identifier (`TXN-000001`). | Primary Key after duplicate removal. |
| `Date` | `DATE` (`YYYY-MM-DD`) | No | Transaction calendar date. | Standardized from mixed formats; valid range `2025-01-01` to `2025-12-31`. |
| `Product_ID` | `VARCHAR2(10)` / `str` | No | Foreign key referencing `products.csv` (`P001`–`P024`). | Must exist in `DIM_PRODUCT`. |
| `Product_Name` | `VARCHAR2(100)` / `str` | No | Product display name. | Imputed from `products.csv` if missing in raw data. |
| `Category` | `VARCHAR2(50)` / `str` | No | Product category (`Electronics`, `Apparel`, `Home & Kitchen`, `Groceries`). | Trimmed and title-cased during cleaning. |
| `Store_ID` | `VARCHAR2(10)` / `str` | No | Foreign key referencing `stores.csv` (`S01`–`S06`). | Must exist in `DIM_STORE`. |
| `Quantity_Sold` | `NUMBER(10)` / `int` | No | Number of units purchased in transaction. | Negative values quarantined/removed from clean fact (`Quantity_Sold > 0`). |
| `Unit_Price` | `NUMBER(12,2)` / `float` | No | Unit selling price before discount. | Imputed from `products.Base_Unit_Price` when missing. |
| `Discount_Percentage` | `NUMBER(5,2)` / `float` | No | Discount rate applied (`0.00` to `100.00`). | Values >100% or <0% quarantined/corrected; missing values imputed from active campaign or `0.0`. |
| `Discount_Flag` | `VARCHAR2(3)` / `str` | No | Standardized indicator (`Yes` / `No`). | Derived deterministically as `Yes` iff `Discount_Percentage > 0`. |
| `Promotion_ID` | `VARCHAR2(20)` / `str` | No | Primary attributed promotion (`PROMO-01`..`PROMO-08`, or `PROMO-00` for non-promotional). | Pipe-delimited overlaps in raw data resolved via deterministic attribution rule (no double counting). |
| `Promotion_Name` | `VARCHAR2(100)` / `str` | No | Name of primary attributed promotion (`No Promotion` for `PROMO-00`). | Matches `DIM_PROMOTION.Promotion_Name`. |
| `Total_Sales` | `NUMBER(14,2)` / `float` | No | Gross sales before discount (`Quantity_Sold * Unit_Price`). | Recalculated in cleaning to ensure arithmetic integrity. |
| `Discount_Amount` | `NUMBER(14,2)` / `float` | No | Monetary discount (`Total_Sales * Discount_Percentage / 100`). | Recalculated in cleaning (`>= 0`). |
| `Net_Revenue` | `NUMBER(14,2)` / `float` | No | Net revenue collected (`Total_Sales - Discount_Amount`). | Recalculated in cleaning (`>= 0`). |

### Additional Analytical & Audit Columns in `cleaned_sales.csv`

| Column Name | Data Type | Description |
|---|---|---|
| `Date_Key` | `NUMBER(8)` / `int` | Surrogate integer date key (`YYYYMMDD`) linking to `DIM_DATE`. |
| `Is_Promotional` | `NUMBER(1)` / `int` | `1` if `Promotion_ID != 'PROMO-00'`, else `0`. |
| `Is_Overlapping_Promo` | `NUMBER(1)` / `int` | `1` if transaction occurred during overlapping active campaigns (`PROMO-05` & `PROMO-06`), else `0`. |
| `Raw_Promotion_IDs` | `VARCHAR2(60)` | Preserved original raw promotion string (e.g., `PROMO-05|PROMO-06`) for auditability. |
| `Is_Outlier` | `NUMBER(1)` / `int` | `1` if transaction `Net_Revenue` or `Quantity_Sold` exceeds category-level IQR (`Q3 + 1.5*IQR`) / Z-score (`|z| > 3`) threshold; preserved (not deleted). |
| `Unit_Cost` | `NUMBER(12,2)` | Product cost per unit joined from `products.csv` for gross margin diagnostics. |
| `Gross_Profit` | `NUMBER(14,2)` | `Net_Revenue - (Quantity_Sold * Unit_Cost)`. |

---

## 2. `dataset/products.csv` (`DIM_PRODUCT`)

| Column Name | Data Type | Description |
|---|---|---|
| `Product_ID` | `VARCHAR2(10)` (PK) | Unique product identifier (`P001`–`P024`). |
| `Product_Name` | `VARCHAR2(100)` | Product name. |
| `Category` | `VARCHAR2(50)` | High-level category. |
| `Sub_Category` | `VARCHAR2(50)` | Granular sub-category. |
| `Brand` | `VARCHAR2(50)` | Product brand. |
| `Base_Unit_Price` | `NUMBER(12,2)` | Standard list price in INR. |
| `Unit_Cost` | `NUMBER(12,2)` | Wholesale/COGS unit cost in INR. |

---

## 3. `dataset/stores.csv` (`DIM_STORE`)

| Column Name | Data Type | Description |
|---|---|---|
| `Store_ID` | `VARCHAR2(10)` (PK) | Unique store identifier (`S01`–`S06`). |
| `Store_Name` | `VARCHAR2(100)` | Store name. |
| `City` | `VARCHAR2(50)` | Store city. |
| `Region` | `VARCHAR2(30)` | Geographic region (`North`, `South`, `West`). |
| `Store_Type` | `VARCHAR2(30)` | Store format (`Flagship`, `Highstreet`, `Mall`, `Outlet`). |
| `Store_Size_SqFt` | `NUMBER(10)` | Floor area in square feet. |
| `Opening_Date` | `DATE` | Store launch date. |

---

## 4. `dataset/promotions.csv` (`DIM_PROMOTION`)

| Column Name | Data Type | Description |
|---|---|---|
| `Promotion_ID` | `VARCHAR2(20)` (PK) | Campaign ID (`PROMO-01`..`PROMO-08`, `PROMO-99`, plus `PROMO-00` added in warehouse). |
| `Promotion_Name` | `VARCHAR2(100)` | Campaign title. |
| `Campaign_Type` | `VARCHAR2(40)` | Classification (`Seasonal`, `Category Flash`, `Clearance`, `Storewide`, `Festival`, `Category Focus`). |
| `Target_Categories` | `VARCHAR2(100)` | Semicolon-delimited eligible categories or `All`. |
| `Start_Date` | `DATE` | Campaign start date (inclusive). |
| `End_Date` | `DATE` | Campaign end date (inclusive); `NULL` triggers validation flag (`Is_Valid_Campaign = 0`). |
| `Target_Discount_Pct` | `NUMBER(5,2)` | Planned campaign discount percentage. |
| `Is_Active_Flag` | `NUMBER(1)` | `1` for active valid campaigns, `0` for draft/invalid campaigns. |
| `Validation_Note` | `VARCHAR2(100)` | Quality validation status (`Valid`, `Missing End Date`, etc.). |

---

## 5. `dataset/calendar.csv` (`DIM_DATE`)

| Column Name | Data Type | Description |
|---|---|---|
| `Date_Key` | `NUMBER(8)` (PK) | Integer key (`YYYYMMDD`). |
| `Full_Date` | `DATE` | Calendar date (`YYYY-MM-DD`). |
| `Year` | `NUMBER(4)` | Calendar year (`2025`). |
| `Quarter` | `NUMBER(1)` | Calendar quarter (`1`–`4`). |
| `Month_Num` | `NUMBER(2)` | Month number (`1`–`12`). |
| `Month_Name` | `VARCHAR2(20)` | Full month name. |
| `Week_Of_Year` | `NUMBER(2)` | ISO week number (`1`–`52`). |
| `Day_Of_Month` | `NUMBER(2)` | Day of month (`1`–`31`). |
| `Day_Of_Week_Num` | `NUMBER(1)` | ISO weekday (`1` = Monday .. `7` = Sunday). |
| `Day_Name` | `VARCHAR2(15)` | Day name (`Monday`..`Sunday`). |
| `Is_Weekend` | `NUMBER(1)` | `1` for Saturday/Sunday, else `0`. |
| `Season` | `VARCHAR2(20)` | Retail season (`Winter`, `Spring/Summer`, `Monsoon`, `Festive/Autumn`). |
