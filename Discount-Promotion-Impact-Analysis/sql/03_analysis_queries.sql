SELECT
    CASE WHEN f.Is_Promotional = 1 THEN 'Promotional' ELSE 'Non-Promotional' END AS Segment,
    COUNT(*)                                                                     AS Transactions,
    SUM(f.Quantity_Sold)                                                         AS Total_Quantity_Sold,
    ROUND(SUM(f.Total_Sales), 2)                                                 AS Gross_Sales,
    ROUND(SUM(f.Discount_Amount), 2)                                             AS Total_Discount_Given,
    ROUND(SUM(f.Net_Revenue), 2)                                                 AS Total_Net_Revenue,
    ROUND(SUM(f.Gross_Profit), 2)                                                AS Total_Gross_Profit,
    ROUND(AVG(f.Discount_Percentage), 2)                                         AS Avg_Discount_Pct_Overall,
    ROUND(SUM(f.Discount_Amount) * 100.0 / NULLIF(SUM(f.Total_Sales), 0), 2)     AS Realized_Discount_Rate_Pct,
    ROUND(SUM(CASE WHEN f.Is_Outlier = 0 THEN f.Net_Revenue ELSE 0 END), 2)      AS Net_Revenue_Excl_Outliers,
    ROUND(SUM(f.Net_Revenue) * 100.0 / SUM(SUM(f.Net_Revenue)) OVER (), 2)       AS Share_Of_Total_Revenue_Pct
FROM FACT_SALES f
GROUP BY f.Is_Promotional
ORDER BY f.Is_Promotional DESC;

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
        Promotion_ID,
        Promotion_Name,
        Target_Categories,
        Start_Date,
        End_Date,
        (End_Date - Start_Date) + 1 AS Promo_Days
    FROM DIM_PROMOTION
    WHERE Is_Active_Flag = 1
      AND Start_Date IS NOT NULL
      AND End_Date IS NOT NULL
),
Pre_Window_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(DISTINCT d.Full_Date) AS Before_Days,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Net_Revenue ELSE 0
        END), 0) AS Before_Rev,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Quantity_Sold ELSE 0
        END), 0) AS Before_Qty
    FROM Valid_Promos vp
    JOIN DIM_DATE d
      ON d.Full_Date BETWEEN (vp.Start_Date - 21) AND (vp.Start_Date - 1)
    LEFT JOIN FACT_SALES f
      ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p
      ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
),
During_Stats AS (
    SELECT
        vp.Promotion_ID,
        NVL(SUM(f.Net_Revenue), 0)   AS During_Rev,
        NVL(SUM(f.Quantity_Sold), 0) AS During_Qty
    FROM Valid_Promos vp
    LEFT JOIN FACT_SALES f
      ON f.Promotion_ID = vp.Promotion_ID
    GROUP BY vp.Promotion_ID
),
Post_Window_Stats AS (
    SELECT
        vp.Promotion_ID,
        COUNT(DISTINCT d.Full_Date) AS After_Days,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Net_Revenue ELSE 0
        END), 0) AS After_Rev,
        NVL(SUM(CASE
            WHEN f.Is_Promotional = 0
             AND (vp.Target_Categories = 'All'
                  OR INSTR(';' || vp.Target_Categories || ';', ';' || p.Category || ';') > 0)
            THEN f.Quantity_Sold ELSE 0
        END), 0) AS After_Qty
    FROM Valid_Promos vp
    JOIN DIM_DATE d
      ON d.Full_Date BETWEEN (vp.End_Date + 1) AND (vp.End_Date + 14)
    LEFT JOIN FACT_SALES f
      ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p
      ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
)
SELECT
    vp.Promotion_ID,
    vp.Promotion_Name,
    ROUND(pre.Before_Rev / NULLIF(pre.Before_Days, 0), 2) AS Before_Daily_Rev,
    ROUND(dur.During_Rev / NULLIF(vp.Promo_Days, 0), 2)   AS During_Daily_Rev,
    ROUND(pst.After_Rev  / NULLIF(pst.After_Days, 0), 2)  AS After_Daily_Rev,
    ROUND(pre.Before_Qty / NULLIF(pre.Before_Days, 0), 2) AS Before_Daily_Qty,
    ROUND(dur.During_Qty / NULLIF(vp.Promo_Days, 0), 2)   AS During_Daily_Qty,
    ROUND(pst.After_Qty  / NULLIF(pst.After_Days, 0), 2)  AS After_Daily_Qty,
    ROUND(
        ((pst.After_Rev / NULLIF(pst.After_Days, 0)) - (pre.Before_Rev / NULLIF(pre.Before_Days, 0)))
        * 100.0 / NULLIF(pre.Before_Rev / NULLIF(pre.Before_Days, 0), 0),
        2
    ) AS Post_vs_Pre_Rev_Change_Pct
FROM Valid_Promos vp
JOIN Pre_Window_Stats  pre ON pre.Promotion_ID = vp.Promotion_ID
JOIN During_Stats      dur ON dur.Promotion_ID = vp.Promotion_ID
JOIN Post_Window_Stats pst ON pst.Promotion_ID = vp.Promotion_ID
ORDER BY vp.Promotion_ID;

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
        Promotion_ID,
        Promotion_Name,
        Target_Categories,
        Start_Date,
        End_Date,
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
    LEFT JOIN FACT_SALES f
      ON f.Date_Key = d.Date_Key
    LEFT JOIN DIM_PRODUCT p
      ON p.Product_ID = f.Product_ID
    WHERE NOT EXISTS (SELECT 1 FROM Active_Promo_Dates apd WHERE apd.Full_Date = d.Full_Date)
    GROUP BY vp.Promotion_ID
),
Promo_Stats AS (
    SELECT
        vp.Promotion_ID,
        ROUND(AVG(f.Discount_Percentage), 2)                             AS Avg_Discount_Pct,
        ROUND(NVL(SUM(f.Net_Revenue), 0), 2)                             AS Promo_Total_Rev,
        NVL(SUM(f.Quantity_Sold), 0)                                     AS Promo_Total_Qty,
        ROUND(NVL(SUM(f.Discount_Amount), 0), 2)                         AS Promo_Discount_Amt,
        NVL(SUM(CASE WHEN f.Is_Outlier = 0 THEN f.Net_Revenue ELSE 0 END), 0) AS Promo_Rev_Excl_Outlier
    FROM Valid_Promos vp
    LEFT JOIN FACT_SALES f
      ON f.Promotion_ID = vp.Promotion_ID
    GROUP BY vp.Promotion_ID
)
SELECT
    vp.Promotion_ID,
    vp.Promotion_Name,
    vp.Target_Categories,
    vp.Promo_Days,
    bs.Baseline_Days,
    ps.Avg_Discount_Pct,
    ps.Promo_Total_Rev,
    ps.Promo_Total_Qty,
    ps.Promo_Discount_Amt,
    ROUND(ps.Promo_Total_Rev / vp.Promo_Days, 2)                         AS Promo_Daily_Rev,
    ROUND(bs.Base_Rev / NULLIF(bs.Baseline_Days, 0), 2)                  AS Base_Daily_Rev,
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
    ROUND(ps.Promo_Total_Qty / vp.Promo_Days, 2)                         AS Promo_Daily_Qty,
    ROUND(bs.Base_Qty / NULLIF(bs.Baseline_Days, 0), 2)                  AS Base_Daily_Qty,
    ROUND(
        ((ps.Promo_Total_Qty / vp.Promo_Days) - (bs.Base_Qty / NULLIF(bs.Baseline_Days, 0)))
        * 100.0 / NULLIF(bs.Base_Qty / NULLIF(bs.Baseline_Days, 0), 0),
        2
    ) AS Quantity_Uplift_Pct,
    RANK() OVER (
        ORDER BY ((ps.Promo_Total_Rev / vp.Promo_Days) - (bs.Base_Rev / NULLIF(bs.Baseline_Days, 0)))
                 / NULLIF(bs.Base_Rev / NULLIF(bs.Baseline_Days, 0), 0) DESC
    ) AS Uplift_Rank
FROM Valid_Promos vp
JOIN Promo_Stats ps ON ps.Promotion_ID = vp.Promotion_ID
JOIN Base_Stats  bs ON bs.Promotion_ID = vp.Promotion_ID
ORDER BY Revenue_Uplift_Pct DESC;

SELECT
    s.Store_ID,
    s.Store_Name,
    s.City,
    s.Store_Type,
    COUNT(f.Transaction_ID)                                                         AS Transactions,
    SUM(f.Quantity_Sold)                                                            AS Total_Quantity_Sold,
    ROUND(SUM(f.Net_Revenue), 2)                                                    AS Total_Net_Revenue,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END), 2)     AS Promo_Revenue,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 0 THEN f.Net_Revenue ELSE 0 END), 2)     AS Non_Promo_Revenue,
    ROUND(SUM(f.Discount_Amount), 2)                                                AS Total_Discount_Amount,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END)
          * 100.0 / NULLIF(SUM(f.Net_Revenue), 0), 2)                               AS Promo_Share_Pct,
    ROUND(SUM(f.Net_Revenue) / 365.0, 2)                                            AS Avg_Daily_Rev_All_Days,
    RANK() OVER (ORDER BY SUM(f.Net_Revenue) DESC)                                  AS Revenue_Rank
FROM DIM_STORE s
LEFT JOIN FACT_SALES f ON f.Store_ID = s.Store_ID
GROUP BY s.Store_ID, s.Store_Name, s.City, s.Store_Type
ORDER BY Total_Net_Revenue DESC;

SELECT
    p.Category,
    COUNT(f.Transaction_ID)                                                         AS Transactions,
    SUM(f.Quantity_Sold)                                                            AS Total_Quantity_Sold,
    ROUND(SUM(f.Net_Revenue), 2)                                                    AS Total_Net_Revenue,
    ROUND(SUM(f.Gross_Profit), 2)                                                   AS Total_Gross_Profit,
    ROUND(SUM(f.Gross_Profit) * 100.0 / NULLIF(SUM(f.Net_Revenue), 0), 2)           AS Gross_Margin_Pct,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END), 2)     AS Promo_Revenue,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 0 THEN f.Net_Revenue ELSE 0 END), 2)     AS Non_Promo_Revenue,
    ROUND(AVG(f.Discount_Percentage), 2)                                            AS Avg_Discount_Pct,
    ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END)
          * 100.0 / NULLIF(SUM(f.Net_Revenue), 0), 2)                               AS Promo_Share_Pct,
    ROUND(SUM(f.Net_Revenue) * 100.0 / SUM(SUM(f.Net_Revenue)) OVER (), 2)          AS Revenue_Mix_Pct
FROM DIM_PRODUCT p
JOIN FACT_SALES f ON f.Product_ID = p.Product_ID
GROUP BY p.Category
ORDER BY Total_Net_Revenue DESC;

WITH Monthly_Agg AS (
    SELECT
        d.Year,
        d.Month_Num,
        d.Month_Name,
        COUNT(f.Transaction_ID)                                                     AS Transactions,
        SUM(f.Quantity_Sold)                                                        AS Total_Quantity,
        ROUND(SUM(f.Net_Revenue), 2)                                                AS Monthly_Net_Revenue,
        ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END), 2) AS Promo_Revenue,
        ROUND(SUM(CASE WHEN f.Is_Promotional = 0 THEN f.Net_Revenue ELSE 0 END), 2) AS Non_Promo_Revenue
    FROM DIM_DATE d
    LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
    GROUP BY d.Year, d.Month_Num, d.Month_Name
)
SELECT
    Year,
    Month_Num,
    Month_Name,
    Transactions,
    Total_Quantity,
    Monthly_Net_Revenue,
    Promo_Revenue,
    Non_Promo_Revenue,
    ROUND(SUM(Monthly_Net_Revenue) OVER (ORDER BY Month_Num), 2)                    AS Running_YTD_Revenue,
    ROUND(
        (Monthly_Net_Revenue - LAG(Monthly_Net_Revenue) OVER (ORDER BY Month_Num))
        * 100.0 / NULLIF(LAG(Monthly_Net_Revenue) OVER (ORDER BY Month_Num), 0),
        2
    )                                                                               AS MoM_Growth_Pct
FROM Monthly_Agg
ORDER BY Month_Num;

SELECT
    CASE
        WHEN f.Discount_Percentage = 0  THEN '0% (No Discount)'
        WHEN f.Discount_Percentage <= 10 THEN '1% - 10% (Low)'
        WHEN f.Discount_Percentage <= 20 THEN '11% - 20% (Moderate)'
        WHEN f.Discount_Percentage <= 30 THEN '21% - 30% (High)'
        ELSE '> 30% (Deep)'
    END                                                                         AS Discount_Tier,
    COUNT(*)                                                                    AS Transactions,
    ROUND(AVG(f.Net_Revenue), 2)                                                AS Avg_Net_Rev_Per_Tx,
    ROUND(AVG(f.Quantity_Sold), 2)                                              AS Avg_Qty_Per_Tx,
    ROUND(SUM(f.Net_Revenue), 2)                                                AS Total_Net_Revenue,
    ROUND(SUM(f.Gross_Profit), 2)                                               AS Total_Gross_Profit,
    ROUND(SUM(f.Gross_Profit) * 100.0 / NULLIF(SUM(f.Net_Revenue), 0), 2)       AS Gross_Margin_Pct
FROM FACT_SALES f
GROUP BY
    CASE
        WHEN f.Discount_Percentage = 0  THEN '0% (No Discount)'
        WHEN f.Discount_Percentage <= 10 THEN '1% - 10% (Low)'
        WHEN f.Discount_Percentage <= 20 THEN '11% - 20% (Moderate)'
        WHEN f.Discount_Percentage <= 30 THEN '21% - 30% (High)'
        ELSE '> 30% (Deep)'
    END
ORDER BY MIN(f.Discount_Percentage);

SELECT
    p1.Promotion_ID   AS Promo_1_ID,
    p1.Promotion_Name AS Promo_1_Name,
    p2.Promotion_ID   AS Promo_2_ID,
    p2.Promotion_Name AS Promo_2_Name,
    GREATEST(p1.Start_Date, p2.Start_Date) AS Overlap_Start_Date,
    LEAST(p1.End_Date, p2.End_Date)        AS Overlap_End_Date,
    (LEAST(p1.End_Date, p2.End_Date) - GREATEST(p1.Start_Date, p2.Start_Date)) + 1 AS Overlap_Days
FROM DIM_PROMOTION p1
JOIN DIM_PROMOTION p2
  ON p1.Promotion_ID < p2.Promotion_ID
 AND p1.Is_Active_Flag = 1
 AND p2.Is_Active_Flag = 1
 AND p1.Start_Date <= p2.End_Date
 AND p1.End_Date   >= p2.Start_Date;

SELECT
    CASE
        WHEN f.Is_Overlapping_Promo = 1 THEN 'Overlap Window (Attributed to PROMO-06)'
        ELSE 'Single Campaign Attribution'
    END                                    AS Attribution_Status,
    f.Promotion_ID,
    COUNT(*)                               AS Transactions,
    SUM(f.Quantity_Sold)                   AS Total_Quantity,
    ROUND(SUM(f.Net_Revenue), 2)           AS Net_Revenue,
    ROUND(AVG(f.Discount_Percentage), 2)   AS Avg_Discount_Pct
FROM FACT_SALES f
WHERE f.Promotion_ID IN ('PROMO-05', 'PROMO-06')
GROUP BY
    CASE
        WHEN f.Is_Overlapping_Promo = 1 THEN 'Overlap Window (Attributed to PROMO-06)'
        ELSE 'Single Campaign Attribution'
    END,
    f.Promotion_ID
ORDER BY f.Promotion_ID, Attribution_Status;

WITH Zero_Store_Days AS (
    SELECT
        d.Full_Date,
        d.Month_Name,
        d.Day_Name,
        s.Store_ID,
        s.Store_Name,
        s.Store_Type,
        COUNT(f.Transaction_ID) AS Tx_Count
    FROM DIM_DATE d
    CROSS JOIN DIM_STORE s
    LEFT JOIN FACT_SALES f
      ON f.Date_Key = d.Date_Key
     AND f.Store_ID = s.Store_ID
    GROUP BY d.Full_Date, d.Month_Name, d.Day_Name, s.Store_ID, s.Store_Name, s.Store_Type
    HAVING COUNT(f.Transaction_ID) = 0
)
SELECT
    Store_ID,
    Store_Name,
    Store_Type,
    COUNT(*)                                                        AS Zero_Sales_Days,
    LISTAGG(TO_CHAR(Full_Date, 'YYYY-MM-DD'), ', ')
        WITHIN GROUP (ORDER BY Full_Date)                           AS Zero_Sales_Dates
FROM Zero_Store_Days
GROUP BY Store_ID, Store_Name, Store_Type
ORDER BY Zero_Sales_Days DESC, Store_ID;

WITH Category_Stats AS (
    SELECT
        f.Transaction_ID,
        f.Sale_Date,
        p.Category,
        p.Product_Name,
        f.Store_ID,
        f.Quantity_Sold,
        f.Net_Revenue,
        f.Is_Outlier,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY f.Net_Revenue) OVER (PARTITION BY p.Category) AS Q1_Rev,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY f.Net_Revenue) OVER (PARTITION BY p.Category) AS Q3_Rev,
        AVG(f.Net_Revenue)    OVER (PARTITION BY p.Category)                                      AS Mean_Rev,
        STDDEV(f.Net_Revenue) OVER (PARTITION BY p.Category)                                      AS Std_Rev
    FROM FACT_SALES f
    JOIN DIM_PRODUCT p ON p.Product_ID = f.Product_ID
)
SELECT
    Category,
    COUNT(*)                                                                  AS Total_Tx,
    SUM(CASE WHEN Is_Outlier = 1 THEN 1 ELSE 0 END)                           AS Flagged_Outliers,
    ROUND(SUM(CASE WHEN Is_Outlier = 1 THEN Net_Revenue ELSE 0 END), 2)       AS Outlier_Revenue,
    ROUND(SUM(Net_Revenue), 2)                                                AS Total_Revenue_Incl_Outliers,
    ROUND(SUM(CASE WHEN Is_Outlier = 0 THEN Net_Revenue ELSE 0 END), 2)       AS Total_Revenue_Excl_Outliers,
    ROUND(MAX(Q3_Rev + 1.5 * (Q3_Rev - Q1_Rev)), 2)                           AS Category_IQR_Upper_Fence
FROM Category_Stats
GROUP BY Category
ORDER BY Flagged_Outliers DESC;
