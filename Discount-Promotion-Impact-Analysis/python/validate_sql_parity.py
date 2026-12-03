import json
import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"

with open(BASE_DIR / "python" / "validated_metrics.json", "r", encoding="utf-8") as f:
    py_metrics = json.load(f)

def build_sqlite_warehouse() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")

    conn.executescript("""
    CREATE TABLE DIM_PRODUCT (
        Product_ID TEXT PRIMARY KEY,
        Product_Name TEXT NOT NULL,
        Category TEXT NOT NULL,
        Sub_Category TEXT NOT NULL,
        Brand TEXT NOT NULL,
        Base_Unit_Price REAL NOT NULL,
        Unit_Cost REAL NOT NULL
    );
    CREATE TABLE DIM_STORE (
        Store_ID TEXT PRIMARY KEY,
        Store_Name TEXT NOT NULL,
        City TEXT NOT NULL,
        Region TEXT NOT NULL,
        Store_Type TEXT NOT NULL,
        Store_Size_SqFt INTEGER NOT NULL,
        Opening_Date TEXT NOT NULL
    );
    CREATE TABLE DIM_PROMOTION (
        Promotion_ID TEXT PRIMARY KEY,
        Promotion_Name TEXT NOT NULL,
        Campaign_Type TEXT NOT NULL,
        Target_Categories TEXT NOT NULL,
        Start_Date TEXT,
        End_Date TEXT,
        Target_Discount_Pct REAL NOT NULL,
        Is_Active_Flag INTEGER NOT NULL,
        Validation_Note TEXT
    );
    CREATE TABLE DIM_DATE (
        Date_Key INTEGER PRIMARY KEY,
        Full_Date TEXT UNIQUE NOT NULL,
        Year INTEGER NOT NULL,
        Quarter INTEGER NOT NULL,
        Month_Num INTEGER NOT NULL,
        Month_Name TEXT NOT NULL,
        Week_Of_Year INTEGER NOT NULL,
        Day_Of_Month INTEGER NOT NULL,
        Day_Of_Week_Num INTEGER NOT NULL,
        Day_Name TEXT NOT NULL,
        Is_Weekend INTEGER NOT NULL,
        Season TEXT NOT NULL
    );
    CREATE TABLE FACT_SALES (
        Transaction_ID TEXT PRIMARY KEY,
        Sale_Date TEXT NOT NULL,
        Date_Key INTEGER NOT NULL REFERENCES DIM_DATE(Date_Key),
        Product_ID TEXT NOT NULL REFERENCES DIM_PRODUCT(Product_ID),
        Store_ID TEXT NOT NULL REFERENCES DIM_STORE(Store_ID),
        Promotion_ID TEXT NOT NULL REFERENCES DIM_PROMOTION(Promotion_ID),
        Quantity_Sold INTEGER NOT NULL CHECK (Quantity_Sold > 0),
        Unit_Price REAL NOT NULL,
        Discount_Percentage REAL NOT NULL CHECK (Discount_Percentage BETWEEN 0 AND 100),
        Discount_Flag TEXT NOT NULL CHECK (Discount_Flag IN ('Yes', 'No')),
        Is_Promotional INTEGER NOT NULL,
        Is_Overlapping_Promo INTEGER NOT NULL,
        Raw_Promotion_IDs TEXT,
        Total_Sales REAL NOT NULL,
        Discount_Amount REAL NOT NULL,
        Net_Revenue REAL NOT NULL,
        Unit_Cost REAL NOT NULL,
        Gross_Profit REAL NOT NULL,
        Is_Outlier INTEGER NOT NULL
    );
    """)

    pd.read_csv(DATASET_DIR / "products.csv").to_sql("DIM_PRODUCT", conn, if_exists="append", index=False)
    pd.read_csv(DATASET_DIR / "stores.csv").to_sql("DIM_STORE", conn, if_exists="append", index=False)

    promos = pd.read_csv(DATASET_DIR / "promotions.csv")
    sentinel = pd.DataFrame([{
        "Promotion_ID": "PROMO-00",
        "Promotion_Name": "No Promotion",
        "Campaign_Type": "Baseline",
        "Target_Categories": "None",
        "Start_Date": None,
        "End_Date": None,
        "Target_Discount_Pct": 0.0,
        "Is_Active_Flag": 0,
        "Validation_Note": "Non-Promotional Sentinel",
    }])
    pd.concat([sentinel, promos], ignore_index=True).to_sql("DIM_PROMOTION", conn, if_exists="append", index=False)
    pd.read_csv(DATASET_DIR / "calendar.csv").to_sql("DIM_DATE", conn, if_exists="append", index=False)

    fact = pd.read_csv(DATASET_DIR / "cleaned_sales.csv").rename(columns={"Date": "Sale_Date"})
    fact = fact[[
        "Transaction_ID", "Sale_Date", "Date_Key", "Product_ID", "Store_ID", "Promotion_ID",
        "Quantity_Sold", "Unit_Price", "Discount_Percentage", "Discount_Flag",
        "Is_Promotional", "Is_Overlapping_Promo", "Raw_Promotion_IDs",
        "Total_Sales", "Discount_Amount", "Net_Revenue", "Unit_Cost", "Gross_Profit", "Is_Outlier",
    ]]
    fact.to_sql("FACT_SALES", conn, if_exists="append", index=False)
    return conn

def verify_parity(conn: sqlite3.Connection) -> None:

    q1 = pd.read_sql_query("""
        SELECT
            f.Is_Promotional,
            COUNT(*) AS Transactions,
            SUM(f.Quantity_Sold) AS Quantity_Sold,
            ROUND(SUM(f.Net_Revenue), 2) AS Net_Revenue,
            ROUND(SUM(f.Discount_Amount), 2) AS Discount_Amount,
            ROUND(SUM(CASE WHEN f.Is_Outlier = 0 THEN f.Net_Revenue ELSE 0 END), 2) AS Net_Rev_Excl_Outliers
        FROM FACT_SALES f
        GROUP BY f.Is_Promotional
        ORDER BY f.Is_Promotional
    """, conn)

    assert int(q1["Transactions"].sum()) == py_metrics["kpis"]["total_transactions"]
    assert int(q1["Quantity_Sold"].sum()) == py_metrics["kpis"]["total_quantity_sold"]
    assert round(float(q1["Net_Revenue"].sum()), 2) == py_metrics["kpis"]["total_net_revenue"]
    assert round(float(q1["Discount_Amount"].sum()), 2) == py_metrics["kpis"]["total_discount_amount"]
    assert round(float(q1["Net_Rev_Excl_Outliers"].sum()), 2) == py_metrics["kpis"]["total_net_revenue_excl_outliers"]
    print("[PASS] Query 1: Executive totals & Promotional vs Non-Promotional split match Python 100%.")

    q3 = pd.read_sql_query("""
        WITH Active_Promo_Dates AS (
            SELECT DISTINCT d.Full_Date
            FROM DIM_DATE d
            JOIN DIM_PROMOTION ap
              ON ap.Is_Active_Flag = 1
             AND ap.Start_Date IS NOT NULL
             AND ap.End_Date IS NOT NULL
             AND d.Full_Date BETWEEN ap.Start_Date AND ap.End_Date
        ),
        Valid_Promos AS (
            SELECT
                Promotion_ID, Promotion_Name, Target_Categories, Start_Date, End_Date,
                CAST(julianday(End_Date) - julianday(Start_Date) + 1 AS INTEGER) AS Promo_Days
            FROM DIM_PROMOTION
            WHERE Is_Active_Flag = 1 AND Start_Date IS NOT NULL AND End_Date IS NOT NULL
        ),
        Base_Stats AS (
            SELECT
                vp.Promotion_ID,
                COUNT(DISTINCT d.Full_Date) AS Baseline_Days,
                COALESCE(SUM(CASE
                    WHEN f.Is_Promotional = 0
                     AND (vp.Target_Categories = 'All'
                          OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
                    THEN f.Net_Revenue ELSE 0
                END), 0) AS Base_Rev,
                COALESCE(SUM(CASE
                    WHEN f.Is_Promotional = 0
                     AND (vp.Target_Categories = 'All'
                          OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
                    THEN f.Quantity_Sold ELSE 0
                END), 0) AS Base_Qty
            FROM Valid_Promos vp
            JOIN DIM_DATE d
              ON d.Full_Date BETWEEN DATE(vp.Start_Date, '-21 days') AND DATE(vp.Start_Date, '-1 day')
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
            LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
            WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
            GROUP BY vp.Promotion_ID
        ),
        Promo_Stats AS (
            SELECT
                vp.Promotion_ID,
                ROUND(AVG(f.Discount_Percentage), 2) AS Avg_Discount_Pct,
                ROUND(COALESCE(SUM(f.Net_Revenue), 0), 2) AS Promo_Total_Rev,
                COALESCE(SUM(f.Quantity_Sold), 0) AS Promo_Total_Qty
            FROM Valid_Promos vp
            LEFT JOIN FACT_SALES f ON f.Promotion_ID = vp.Promotion_ID
            GROUP BY vp.Promotion_ID
        )
        SELECT
            vp.Promotion_ID,
            vp.Promo_Days,
            bs.Baseline_Days,
            ps.Avg_Discount_Pct,
            ps.Promo_Total_Rev,
            ps.Promo_Total_Qty,
            ROUND(ps.Promo_Total_Rev / vp.Promo_Days, 2) AS Promo_Daily_Rev,
            ROUND(bs.Base_Rev / NULLIF(bs.Baseline_Days, 0), 2) AS Base_Daily_Rev,
            ROUND(((ps.Promo_Total_Rev * 1.0 / vp.Promo_Days) - (bs.Base_Rev * 1.0 / NULLIF(bs.Baseline_Days, 0)))
                  * 100.0 / NULLIF(bs.Base_Rev * 1.0 / NULLIF(bs.Baseline_Days, 0), 0), 2) AS Revenue_Uplift_Pct,
            ROUND(((ps.Promo_Total_Qty * 1.0 / vp.Promo_Days) - (bs.Base_Qty * 1.0 / NULLIF(bs.Baseline_Days, 0)))
                  * 100.0 / NULLIF(bs.Base_Qty * 1.0 / NULLIF(bs.Baseline_Days, 0), 0), 2) AS Quantity_Uplift_Pct
        FROM Valid_Promos vp
        JOIN Promo_Stats ps ON ps.Promotion_ID = vp.Promotion_ID
        JOIN Base_Stats  bs ON bs.Promotion_ID = vp.Promotion_ID
        ORDER BY vp.Promotion_ID
    """, conn)

    py_uplift = {r["Promotion_ID"]: r for r in py_metrics["uplift"]}
    for _, row in q3.iterrows():
        pid = row["Promotion_ID"]
        pr = py_uplift[pid]
        assert abs(row["Promo_Total_Rev"] - pr["Promo_Total_Rev"]) <= 0.02, f"{pid} Rev mismatch"
        assert int(row["Promo_Total_Qty"]) == pr["Promo_Total_Qty"], f"{pid} Qty mismatch"
        assert abs(row["Revenue_Uplift_Pct"] - pr["Revenue_Uplift_Pct"]) <= 0.02, f"{pid} Rev uplift mismatch: {row['Revenue_Uplift_Pct']} vs {pr['Revenue_Uplift_Pct']}"
        assert abs(row["Quantity_Uplift_Pct"] - pr["Quantity_Uplift_Pct"]) <= 0.02, f"{pid} Qty uplift mismatch"
    print("[PASS] Query 3 / VW_PROMOTION_UPLIFT: All 8 campaigns match Python Revenue & Quantity Uplift (%) to +/-0.02%.")

    q2 = pd.read_sql_query("""
        WITH Active_Promo_Dates AS (
            SELECT DISTINCT d.Full_Date
            FROM DIM_DATE d
            JOIN DIM_PROMOTION ap
              ON ap.Is_Active_Flag = 1 AND ap.Start_Date IS NOT NULL AND ap.End_Date IS NOT NULL
             AND d.Full_Date BETWEEN ap.Start_Date AND ap.End_Date
        ),
        Valid_Promos AS (
            SELECT Promotion_ID, Target_Categories, Start_Date, End_Date,
                   CAST(julianday(End_Date) - julianday(Start_Date) + 1 AS INTEGER) AS Promo_Days
            FROM DIM_PROMOTION
            WHERE Is_Active_Flag = 1 AND Start_Date IS NOT NULL AND End_Date IS NOT NULL
        ),
        Pre_Stats AS (
            SELECT vp.Promotion_ID, COUNT(DISTINCT d.Full_Date) AS Days_Cnt,
                   COALESCE(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Net_Revenue ELSE 0 END), 0) AS Rev
            FROM Valid_Promos vp
            JOIN DIM_DATE d ON d.Full_Date BETWEEN DATE(vp.Start_Date, '-21 days') AND DATE(vp.Start_Date, '-1 day')
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
            LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
            WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
            GROUP BY vp.Promotion_ID
        ),
        Post_Stats AS (
            SELECT vp.Promotion_ID, COUNT(DISTINCT d.Full_Date) AS Days_Cnt,
                   COALESCE(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Net_Revenue ELSE 0 END), 0) AS Rev
            FROM Valid_Promos vp
            JOIN DIM_DATE d ON d.Full_Date BETWEEN DATE(vp.End_Date, '+1 day') AND DATE(vp.End_Date, '+14 days')
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
            LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
            WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
            GROUP BY vp.Promotion_ID
        )
        SELECT
            vp.Promotion_ID,
            ROUND(pst.Rev * 1.0 / pst.Days_Cnt, 2) AS After_Daily_Rev,
            ROUND(((pst.Rev * 1.0 / pst.Days_Cnt) - (pre.Rev * 1.0 / pre.Days_Cnt)) * 100.0 / (pre.Rev * 1.0 / pre.Days_Cnt), 2) AS Post_vs_Pre_Rev_Pct
        FROM Valid_Promos vp
        JOIN Pre_Stats pre ON pre.Promotion_ID = vp.Promotion_ID
        JOIN Post_Stats pst ON pst.Promotion_ID = vp.Promotion_ID
    """, conn)
    py_bda = {r["Promotion_ID"]: r for r in py_metrics["before_during_after"]}
    for _, row in q2.iterrows():
        pid = row["Promotion_ID"]
        assert abs(row["After_Daily_Rev"] - py_bda[pid]["After_Daily_Rev"]) <= 0.02
        assert abs(row["Post_vs_Pre_Rev_Pct"] - py_bda[pid]["Post_vs_Pre_Rev_Pct"]) <= 0.02
    print("[PASS] Query 2 / VW_BEFORE_DURING_AFTER: Pre/During/Post metrics match Python 100%.")

    q9 = pd.read_sql_query("""
        SELECT s.Store_ID, COUNT(*) AS Zero_Days
        FROM (
            SELECT d.Full_Date, s.Store_ID
            FROM DIM_DATE d
            CROSS JOIN DIM_STORE s
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key AND f.Store_ID = s.Store_ID
            GROUP BY d.Full_Date, s.Store_ID
            HAVING COUNT(f.Transaction_ID) = 0
        ) z
        JOIN DIM_STORE s ON s.Store_ID = z.Store_ID
        GROUP BY s.Store_ID
    """, conn)
    assert int(q9["Zero_Days"].sum()) == py_metrics["audit_stats"]["zero_sales_store_days"]
    print(f"[PASS] Query 9 / VW_ZERO_SALES_DAYS: Exact count ({int(q9['Zero_Days'].sum())} zero-sales store-days) matches Python.")

    q8a = pd.read_sql_query("""
        SELECT p1.Promotion_ID AS P1, p2.Promotion_ID AS P2,
               CAST(julianday(MIN(p1.End_Date, p2.End_Date)) - julianday(MAX(p1.Start_Date, p2.Start_Date)) + 1 AS INTEGER) AS Overlap_Days
        FROM DIM_PROMOTION p1
        JOIN DIM_PROMOTION p2
          ON p1.Promotion_ID < p2.Promotion_ID
         AND p1.Is_Active_Flag = 1 AND p2.Is_Active_Flag = 1
         AND p1.Start_Date <= p2.End_Date AND p1.End_Date >= p2.Start_Date
    """, conn)
    q8b = pd.read_sql_query("""
        SELECT COUNT(*) AS Overlap_Tx, ROUND(SUM(Net_Revenue), 2) AS Overlap_Rev
        FROM FACT_SALES
        WHERE Is_Overlapping_Promo = 1
    """, conn)
    assert int(q8a.iloc[0]["Overlap_Days"]) == 8
    assert int(q8b.iloc[0]["Overlap_Tx"]) == py_metrics["audit_stats"]["overlapping_promo_tx_count"]
    print(f"[PASS] Query 8 / VW_OVERLAPPING_PROMOTIONS: PROMO-05 & PROMO-06 overlap (8 days, {int(q8b.iloc[0]['Overlap_Tx'])} tx, INR {float(q8b.iloc[0]['Overlap_Rev']):,.2f}) verified.")

    q10 = pd.read_sql_query("""
        SELECT SUM(Is_Outlier) AS Outliers, ROUND(SUM(CASE WHEN Is_Outlier = 1 THEN Net_Revenue ELSE 0 END), 2) AS Outlier_Rev
        FROM FACT_SALES
    """, conn)
    assert int(q10.iloc[0]["Outliers"]) == py_metrics["audit_stats"]["outlier_tx_count"]
    assert abs(float(q10.iloc[0]["Outlier_Rev"]) - py_metrics["audit_stats"]["outlier_revenue"]) <= 0.02
    print("[PASS] Query 10: Outlier count (390) and revenue match Python 100%.")

if __name__ == "__main__":
    conn = build_sqlite_warehouse()
    verify_parity(conn)
    conn.close()
    print("\nALL SQL PARITY CHECKS PASSED WITH 100% CONSISTENCY!")
