CREATE OR REPLACE VIEW VW_SALES_ENRICHED AS
SELECT
    f.Transaction_ID,
    f.Sale_Date,
    f.Date_Key,
    d.Year,
    d.Quarter,
    d.Month_Num,
    d.Month_Name,
    d.Week_Of_Year,
    d.Day_Name,
    d.Is_Weekend,
    d.Season,
    f.Store_ID,
    s.Store_Name,
    s.City,
    s.Region,
    s.Store_Type,
    f.Product_ID,
    p.Product_Name,
    p.Category,
    p.Sub_Category,
    p.Brand,
    f.Promotion_ID,
    pr.Promotion_Name,
    pr.Campaign_Type,
    pr.Target_Categories,
    f.Quantity_Sold,
    f.Unit_Price,
    f.Discount_Percentage,
    f.Discount_Flag,
    CASE
        WHEN f.Discount_Percentage = 0  THEN '0% (No Discount)'
        WHEN f.Discount_Percentage <= 10 THEN '1% - 10% (Low)'
        WHEN f.Discount_Percentage <= 20 THEN '11% - 20% (Moderate)'
        WHEN f.Discount_Percentage <= 30 THEN '21% - 30% (High)'
        ELSE '> 30% (Deep)'
    END AS Discount_Tier,
    f.Is_Promotional,
    f.Is_Overlapping_Promo,
    f.Raw_Promotion_IDs,
    f.Total_Sales,
    f.Discount_Amount,
    f.Net_Revenue,
    f.Unit_Cost,
    f.Gross_Profit,
    f.Is_Outlier
FROM FACT_SALES f
JOIN DIM_DATE      d  ON d.Date_Key     = f.Date_Key
JOIN DIM_PRODUCT   p  ON p.Product_ID   = f.Product_ID
JOIN DIM_STORE     s  ON s.Store_ID     = f.Store_ID
JOIN DIM_PROMOTION pr ON pr.Promotion_ID = f.Promotion_ID;

CREATE OR REPLACE VIEW VW_PROMOTION_UPLIFT AS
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
        Promotion_ID, Promotion_Name, Campaign_Type, Target_Categories,
        Start_Date, End_Date, Target_Discount_Pct,
        (End_Date - Start_Date) + 1 AS Promo_Days
    FROM DIM_PROMOTION
    WHERE Is_Active_Flag = 1
      AND Start_Date IS NOT NULL
      AND End_Date IS NOT NULL
),
Base_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(DISTINCT d.Full_Date) AS Baseline_Days,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Net_Revenue ELSE 0
        END), 0) AS Base_Rev,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0 AND f.Is_Outlier = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Net_Revenue ELSE 0
        END), 0) AS Base_Rev_Excl_Outlier,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Quantity_Sold ELSE 0
        END), 0) AS Base_Qty
    FROM Valid_Promos vp
    JOIN DIM_DATE d
      ON d.Full_Date BETWEEN (vp.Start_Date - 21) AND (vp.Start_Date - 1)
    LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
),
Promo_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(f.Transaction_ID)                                              AS Promo_Transactions,
        ROUND(AVG(f.Discount_Percentage), 2)                                 AS Avg_Discount_Pct,
        ROUND(NVL(SUM(f.Net_Revenue), 0), 2)                                 AS Promo_Total_Rev,
        NVL(SUM(f.Quantity_Sold), 0)                                         AS Promo_Total_Qty,
        ROUND(NVL(SUM(f.Discount_Amount), 0), 2)                             AS Promo_Discount_Amt,
        ROUND(NVL(SUM(f.Gross_Profit), 0), 2)                                AS Promo_Gross_Profit,
        NVL(SUM(CASE WHEN f.Is_Outlier = 0 THEN f.Net_Revenue ELSE 0 END), 0) AS Promo_Rev_Excl_Outlier
    FROM Valid_Promos vp
    LEFT JOIN FACT_SALES f ON f.Promotion_ID = vp.Promotion_ID
    GROUP BY vp.Promotion_ID
)
SELECT
    vp.Promotion_ID,
    vp.Promotion_Name,
    vp.Campaign_Type,
    vp.Target_Categories,
    vp.Start_Date,
    vp.End_Date,
    vp.Target_Discount_Pct,
    vp.Promo_Days,
    bs.Baseline_Days,
    ps.Promo_Transactions,
    ps.Avg_Discount_Pct,
    ps.Promo_Total_Rev,
    ps.Promo_Total_Qty,
    ps.Promo_Discount_Amt,
    ps.Promo_Gross_Profit,
    ROUND(ps.Promo_Total_Rev / vp.Promo_Days, 2)                        AS Promo_Daily_Rev,
    ROUND(bs.Base_Rev / NULLIF(bs.Baseline_Days, 0), 2)                 AS Base_Daily_Rev,
    ROUND(
        ((ps.Promo_Total_Rev / vp.Promo_Days) - (bs.Base_Rev / NULLIF(bs.Baseline_Days, 0)))
        * 100.0 / NULLIF(bs.Base_Rev / NULLIF(bs.Baseline_Days, 0), 0),
        2
    ) AS Revenue_Uplift_Pct,
    ROUND(
        ((ps.Promo_Rev_Excl_Outlier / vp.Promo_Days) - (bs.Base_Rev_Excl_Outlier / NULLIF(bs.Baseline_Days, 0)))
        * 100.0 / NULLIF(bs.Base_Rev_Excl_Outlier / NULLIF(bs.Baseline_Days, 0), 0),
        2
    ) AS Rev_Uplift_Excl_Outlier_Pct,
    ROUND(ps.Promo_Total_Qty / vp.Promo_Days, 2)                        AS Promo_Daily_Qty,
    ROUND(bs.Base_Qty / NULLIF(bs.Baseline_Days, 0), 2)                 AS Base_Daily_Qty,
    ROUND(
        ((ps.Promo_Total_Qty / vp.Promo_Days) - (bs.Base_Qty / NULLIF(bs.Baseline_Days, 0)))
        * 100.0 / NULLIF(bs.Base_Qty / NULLIF(bs.Baseline_Days, 0), 0),
        2
    ) AS Quantity_Uplift_Pct
FROM Valid_Promos vp
JOIN Promo_Stats ps ON ps.Promotion_ID = vp.Promotion_ID
JOIN Base_Stats  bs ON bs.Promotion_ID = vp.Promotion_ID;

CREATE OR REPLACE VIEW VW_BEFORE_DURING_AFTER AS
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
    SELECT Promotion_ID, Promotion_Name, Target_Categories, Start_Date, End_Date,
           (End_Date - Start_Date) + 1 AS Promo_Days
    FROM DIM_PROMOTION
    WHERE Is_Active_Flag = 1 AND Start_Date IS NOT NULL AND End_Date IS NOT NULL
),
Pre_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(DISTINCT d.Full_Date) AS Days_Cnt,
        NVL(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Net_Revenue ELSE 0 END), 0) AS Rev,
        NVL(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Quantity_Sold ELSE 0 END), 0) AS Qty
    FROM Valid_Promos vp
    JOIN DIM_DATE d ON d.Full_Date BETWEEN (vp.Start_Date - 21) AND (vp.Start_Date - 1)
    LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
),
During_Stats AS (
    SELECT vp.Promotion_ID, vp.Promo_Days AS Days_Cnt,
           NVL(SUM(f.Net_Revenue), 0) AS Rev, NVL(SUM(f.Quantity_Sold), 0) AS Qty
    FROM Valid_Promos vp
    LEFT JOIN FACT_SALES f ON f.Promotion_ID = vp.Promotion_ID
    GROUP BY vp.Promotion_ID, vp.Promo_Days
),
Post_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(DISTINCT d.Full_Date) AS Days_Cnt,
        NVL(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Net_Revenue ELSE 0 END), 0) AS Rev,
        NVL(SUM(CASE WHEN f.Is_Promotional = 0 AND (vp.Target_Categories = 'All' OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0) THEN f.Quantity_Sold ELSE 0 END), 0) AS Qty
    FROM Valid_Promos vp
    JOIN DIM_DATE d ON d.Full_Date BETWEEN (vp.End_Date + 1) AND (vp.End_Date + 14)
    LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
)
SELECT
    vp.Promotion_ID,
    vp.Promotion_Name,
    ROUND(pre.Rev / NULLIF(pre.Days_Cnt, 0), 2) AS Before_Daily_Rev,
    ROUND(dur.Rev / NULLIF(dur.Days_Cnt, 0), 2) AS During_Daily_Rev,
    ROUND(pst.Rev / NULLIF(pst.Days_Cnt, 0), 2) AS After_Daily_Rev,
    ROUND(pre.Qty / NULLIF(pre.Days_Cnt, 0), 2) AS Before_Daily_Qty,
    ROUND(dur.Qty / NULLIF(dur.Days_Cnt, 0), 2) AS During_Daily_Qty,
    ROUND(pst.Qty / NULLIF(pst.Days_Cnt, 0), 2) AS After_Daily_Qty,
    ROUND(((pst.Rev / NULLIF(pst.Days_Cnt, 0)) - (pre.Rev / NULLIF(pre.Days_Cnt, 0))) * 100.0
          / NULLIF(pre.Rev / NULLIF(pre.Days_Cnt, 0), 0), 2) AS Post_vs_Pre_Rev_Pct
FROM Valid_Promos vp
JOIN Pre_Stats    pre ON pre.Promotion_ID = vp.Promotion_ID
JOIN During_Stats dur ON dur.Promotion_ID = vp.Promotion_ID
JOIN Post_Stats   pst ON pst.Promotion_ID = vp.Promotion_ID;

CREATE OR REPLACE VIEW VW_DAILY_STORE_PERFORMANCE AS
SELECT
    d.Date_Key,
    d.Full_Date,
    d.Year,
    d.Month_Num,
    d.Month_Name,
    d.Day_Name,
    d.Is_Weekend,
    s.Store_ID,
    s.Store_Name,
    s.City,
    s.Region,
    s.Store_Type,
    COUNT(f.Transaction_ID)                                                     AS Transactions,
    NVL(SUM(f.Quantity_Sold), 0)                                                AS Total_Quantity,
    ROUND(NVL(SUM(f.Net_Revenue), 0), 2)                                        AS Net_Revenue,
    ROUND(NVL(SUM(f.Discount_Amount), 0), 2)                                    AS Discount_Amount,
    ROUND(NVL(SUM(f.Gross_Profit), 0), 2)                                       AS Gross_Profit,
    CASE WHEN COUNT(f.Transaction_ID) = 0 THEN 1 ELSE 0 END                     AS Is_Zero_Sales_Day
FROM DIM_DATE d
CROSS JOIN DIM_STORE s
LEFT JOIN FACT_SALES f
  ON f.Date_Key = d.Date_Key
 AND f.Store_ID = s.Store_ID
GROUP BY
    d.Date_Key, d.Full_Date, d.Year, d.Month_Num, d.Month_Name,
    d.Day_Name, d.Is_Weekend, s.Store_ID, s.Store_Name, s.City, s.Region, s.Store_Type;

CREATE OR REPLACE VIEW VW_ZERO_SALES_DAYS AS
SELECT
    Full_Date,
    Month_Name,
    Day_Name,
    Store_ID,
    Store_Name,
    City,
    Store_Type
FROM VW_DAILY_STORE_PERFORMANCE
WHERE Is_Zero_Sales_Day = 1;

CREATE OR REPLACE VIEW VW_OVERLAPPING_PROMOTIONS AS
SELECT
    p1.Promotion_ID   AS Promo_1_ID,
    p1.Promotion_Name AS Promo_1_Name,
    p2.Promotion_ID   AS Promo_2_ID,
    p2.Promotion_Name AS Promo_2_Name,
    GREATEST(p1.Start_Date, p2.Start_Date)                                     AS Overlap_Start_Date,
    LEAST(p1.End_Date, p2.End_Date)                                            AS Overlap_End_Date,
    (LEAST(p1.End_Date, p2.End_Date) - GREATEST(p1.Start_Date, p2.Start_Date)) + 1 AS Overlap_Days
FROM DIM_PROMOTION p1
JOIN DIM_PROMOTION p2
  ON p1.Promotion_ID < p2.Promotion_ID
 AND p1.Is_Active_Flag = 1
 AND p2.Is_Active_Flag = 1
 AND p1.Start_Date <= p2.End_Date
 AND p1.End_Date   >= p2.Start_Date;
