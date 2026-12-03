MERGE INTO DIM_PROMOTION tgt
USING (
    SELECT 'PROMO-00' AS Promotion_ID FROM DUAL
) src
ON (tgt.Promotion_ID = src.Promotion_ID)
WHEN NOT MATCHED THEN
    INSERT (
        Promotion_ID, Promotion_Name, Campaign_Type, Target_Categories,
        Start_Date, End_Date, Target_Discount_Pct, Is_Active_Flag, Validation_Note
    )
    VALUES (
        'PROMO-00', 'No Promotion', 'Baseline', 'None',
        NULL, NULL, 0.00, 0, 'Non-Promotional Sentinel'
    );

COMMIT;

SELECT 'DIM_PRODUCT'   AS Table_Name, COUNT(*) AS Row_Count FROM DIM_PRODUCT
UNION ALL
SELECT 'DIM_STORE'     AS Table_Name, COUNT(*) AS Row_Count FROM DIM_STORE
UNION ALL
SELECT 'DIM_PROMOTION' AS Table_Name, COUNT(*) AS Row_Count FROM DIM_PROMOTION
UNION ALL
SELECT 'DIM_DATE'      AS Table_Name, COUNT(*) AS Row_Count FROM DIM_DATE
UNION ALL
SELECT 'FACT_SALES'    AS Table_Name, COUNT(*) AS Row_Count FROM FACT_SALES;

SELECT
    COUNT(*)                                                                AS Total_Loaded_Rows,
    SUM(CASE WHEN ABS((Total_Sales - Discount_Amount) - Net_Revenue) > 0.05 THEN 1 ELSE 0 END) AS Arithmetic_Mismatches,
    SUM(CASE WHEN Is_Outlier = 1 THEN 1 ELSE 0 END)                         AS Flagged_Outliers,
    SUM(CASE WHEN Is_Overlapping_Promo = 1 THEN 1 ELSE 0 END)               AS Overlapping_Promo_Rows,
    ROUND(SUM(Net_Revenue), 2)                                              AS Total_Net_Revenue,
    SUM(Quantity_Sold)                                                      AS Total_Quantity_Sold
FROM FACT_SALES;
