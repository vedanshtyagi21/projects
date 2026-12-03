# Power BI to Oracle Database Connection Guide

## 1. Prerequisites
1. **Oracle Database** (12c, 19c, 21c, or 23ai / Oracle XE) with scripts executed in order:
   - `sql/01_create_tables.sql`
   - `sql/02_load_data.sql` (load `products.csv`, `stores.csv`, `promotions.csv`, `calendar.csv`, `cleaned_sales.csv`)
   - `sql/04_create_views.sql`
2. **Power BI Desktop** (64-bit Windows).
3. **Oracle Data Access Components (ODAC / ODP.NET)**:
   - Install **64-bit ODAC** matching your Power BI Desktop architecture (managed ODP.NET or Oracle Client 19c+ with `tnsnames.ora` / EZCONNECT).
   - Restart Power BI Desktop after ODAC installation.

---

## 2. Connecting Power BI Desktop to Oracle Views

1. Open Power BI Desktop → **Home** → **Get Data** → **Database** → **Oracle database**.
2. Enter the **Server** connection string using EZCONNECT syntax:
   ```text
   localhost:1521/XEPDB1
   ```
   *(Replace `localhost`, `1521`, and `XEPDB1` with your Oracle host, listener port, and PDB service name.)*
3. Choose **Data Connectivity mode**:
   - **Import** *(recommended for 24,644 rows — enables full DAX time-intelligence like `DATESYTD`, `PREVIOUSMONTH`, and fast interactive slicing)*.
   - **DirectQuery** *(optional for live multi-million-row enterprise tables)*.
4. Enter Oracle database username and password (use **Database** authentication) and click **Connect**.
5. In the **Navigator**, select the schema owner and check these tables & analytical views:
   - `FACT_SALES`
   - `DIM_DATE`
   - `DIM_PRODUCT`
   - `DIM_STORE`
   - `DIM_PROMOTION`
   - `VW_PROMOTION_UPLIFT`
   - `VW_BEFORE_DURING_AFTER`
   - `VW_DAILY_STORE_PERFORMANCE`
   - `VW_OVERLAPPING_PROMOTIONS`
   - `VW_ZERO_SALES_DAYS`
6. Click **Load** (data is already cleaned in Python and validated in Oracle).

---

## 3. Post-Load Configuration in Power BI Desktop

1. **Mark Date Table**: Select `DIM_DATE` → **Table tools** → **Mark as date table** → select `Full_Date`.
2. **Verify Relationships**: In **Model view**, confirm all 1-to-Many (`1 -> *`) relationships match `powerbi/dashboard_specification.md` (set `DIM_DATE` ↔ `FACT_SALES` on `Date_Key`).
3. **Import DAX Measures**: Create a dedicated `_Measures` calculation table (via `Enter Data`) and copy the measures from `powerbi/dax_measures.dax`.
4. **Apply Theme**: Go to **View** → **Themes** → **Browse for themes** → select `powerbi/theme.json`.
5. **Build Pages 1–4**: Follow the visual layout and synced slicer configuration in `powerbi/dashboard_specification.md`.
6. **Security**: Never save Oracle database passwords inside `.pbix` connection strings pushed to GitHub; configure credentials via Power BI Service Gateway or Data Source Settings locally.
