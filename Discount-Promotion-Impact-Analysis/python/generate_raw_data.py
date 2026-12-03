from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATASET_DIR.mkdir(parents=True, exist_ok=True)

def build_products() -> pd.DataFrame:
    rows = [

        ("P001", "AeroSound Wireless Earbuds", "Electronics", "Audio", "SonicPulse", 2499.0, 1450.0),
        ("P002", "VisionTab 11-inch Tablet", "Electronics", "Tablets", "LuminaTech", 18999.0, 12800.0),
        ("P003", "PulseFit Smart Watch", "Electronics", "Wearables", "ChronoFit", 4999.0, 2900.0),
        ("P004", "VoltMax 20000mAh Power Bank", "Electronics", "Accessories", "VoltMax", 1699.0, 920.0),
        ("P005", "HyperType Mechanical Keyboard", "Electronics", "Peripherals", "KeyCraft", 3499.0, 1950.0),
        ("P006", "ClearView 27-inch Monitor", "Electronics", "Displays", "LuminaTech", 14499.0, 9900.0),

        ("P007", "Classic Oxford Casual Shirt", "Apparel", "Men's Wear", "UrbanThread", 1499.0, 680.0),
        ("P008", "FlexFit Stretch Denim Jeans", "Apparel", "Men's Wear", "DenimWorks", 2199.0, 980.0),
        ("P009", "BreezeLinen Summer Kurta", "Apparel", "Women's Wear", "AuraEthnics", 1799.0, 790.0),
        ("P010", "StridePro Running Sneakers", "Apparel", "Footwear", "StridePro", 3299.0, 1650.0),
        ("P011", "CloudKnit Hooded Sweatshirt", "Apparel", "Winter Wear", "UrbanThread", 1999.0, 890.0),
        ("P012", "ActiveDry Sports T-Shirt", "Apparel", "Activewear", "StridePro", 899.0, 390.0),

        ("P013", "BrewMaster Drip Coffee Maker", "Home & Kitchen", "Appliances", "HomeCraft", 3999.0, 2250.0),
        ("P014", "ChefPro Non-Stick Cookware Set", "Home & Kitchen", "Cookware", "ChefPro", 2999.0, 1550.0),
        ("P015", "PureAir HEPA Room Purifier", "Home & Kitchen", "Appliances", "BreezeWell", 8999.0, 5600.0),
        ("P016", "ComfyWeave Cotton Bedsheet Set", "Home & Kitchen", "Bedding", "LoomLux", 1599.0, 760.0),
        ("P017", "QuickBoil Electric Kettle 1.5L", "Home & Kitchen", "Appliances", "HomeCraft", 1299.0, 650.0),
        ("P018", "AromaGlass Spice Jar Organizer", "Home & Kitchen", "Storage", "LoomLux", 999.0, 440.0),

        ("P019", "HarvestGold Basmati Rice 5kg", "Groceries", "Staples", "HarvestGold", 649.0, 470.0),
        ("P020", "ColdPress Extra Virgin Olive Oil 1L", "Groceries", "Oils", "PureVeda", 1199.0, 820.0),
        ("P021", "RoastBean Arabica Coffee 500g", "Groceries", "Beverages", "RoastBean", 549.0, 340.0),
        ("P022", "NutriCrunch Roasted Almonds 500g", "Groceries", "Snacks", "NutriCrunch", 699.0, 460.0),
        ("P023", "MorningOats Rolled Oats 1kg", "Groceries", "Breakfast", "HarvestGold", 299.0, 185.0),
        ("P024", "GreenLeaf Darjeeling Tea 250g", "Groceries", "Beverages", "GreenLeaf", 399.0, 240.0),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "Product_ID",
            "Product_Name",
            "Category",
            "Sub_Category",
            "Brand",
            "Base_Unit_Price",
            "Unit_Cost",
        ],
    )

def build_stores() -> pd.DataFrame:
    rows = [
        ("S01", "Mumbai Flagship Mall", "Mumbai", "West", "Flagship", 18500, "2020-03-15", 1.35, 1.25),
        ("S02", "Delhi Metro Plaza", "New Delhi", "North", "Highstreet", 14200, "2021-06-01", 1.18, 1.12),
        ("S03", "Bengaluru Tech Hub", "Bengaluru", "South", "Flagship", 16800, "2020-11-10", 1.30, 1.28),
        ("S04", "Pune Central Avenue", "Pune", "West", "Mall", 11500, "2022-02-20", 0.95, 1.00),
        ("S05", "Hyderabad Jubilee Store", "Hyderabad", "South", "Mall", 12400, "2021-09-05", 1.05, 1.08),
        ("S06", "Jaipur Heritage Outlet", "Jaipur", "North", "Outlet", 8600, "2023-04-12", 0.72, 0.82),
    ]
    df = pd.DataFrame(
        rows,
        columns=[
            "Store_ID",
            "Store_Name",
            "City",
            "Region",
            "Store_Type",
            "Store_Size_SqFt",
            "Opening_Date",
            "_traffic_mult",
            "_promo_resp",
        ],
    )
    return df

def build_promotions() -> pd.DataFrame:
    rows = [
        ("PROMO-01", "New Year Clearance", "Seasonal", "Apparel;Home & Kitchen", "2025-01-10", "2025-01-20", 20.0, 1, "Valid"),
        ("PROMO-02", "Tech Flash Week", "Category Flash", "Electronics", "2025-02-14", "2025-02-21", 15.0, 1, "Valid"),
        ("PROMO-03", "Spring Essentials", "Seasonal", "Apparel;Groceries", "2025-03-15", "2025-03-28", 12.0, 1, "Valid"),
        ("PROMO-04", "Deep Summer Blowout", "Clearance", "Apparel;Home & Kitchen", "2025-05-05", "2025-05-18", 45.0, 1, "Valid"),
        ("PROMO-05", "Mid-Year Mega Event", "Storewide", "All", "2025-06-12", "2025-06-25", 22.0, 1, "Valid"),
        ("PROMO-06", "Gadget Bonanza", "Category Flash", "Electronics", "2025-06-18", "2025-06-30", 18.0, 1, "Valid"),
        ("PROMO-07", "Monsoon Grocery Saver", "Category Focus", "Groceries", "2025-08-08", "2025-08-20", 14.0, 1, "Valid"),
        ("PROMO-08", "Festive Diwali Spectacular", "Festival", "All", "2025-10-18", "2025-10-31", 20.0, 1, "Valid"),

        ("PROMO-99", "Winter Draft Campaign", "Seasonal", "Apparel", "2025-12-10", None, 25.0, 0, "Missing End Date"),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "Promotion_ID",
            "Promotion_Name",
            "Campaign_Type",
            "Target_Categories",
            "Start_Date",
            "End_Date",
            "Target_Discount_Pct",
            "Is_Active_Flag",
            "Validation_Note",
        ],
    )

def build_calendar() -> pd.DataFrame:
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")

    def get_season(m: int) -> str:
        if m in (12, 1, 2):
            return "Winter"
        if m in (3, 4, 5):
            return "Spring/Summer"
        if m in (6, 7, 8, 9):
            return "Monsoon"
        return "Festive/Autumn"

    df = pd.DataFrame({"Full_Date": dates.strftime("%Y-%m-%d")})
    df["Date_Key"] = dates.strftime("%Y%m%d").astype(int)
    df["Year"] = dates.year
    df["Quarter"] = dates.quarter
    df["Month_Num"] = dates.month
    df["Month_Name"] = dates.strftime("%B")
    df["Week_Of_Year"] = dates.isocalendar().week.to_numpy(dtype=int)
    df["Day_Of_Month"] = dates.day
    df["Day_Of_Week_Num"] = dates.dayofweek + 1
    df["Day_Name"] = dates.strftime("%A")
    df["Is_Weekend"] = (dates.dayofweek >= 5).astype(int)
    df["Season"] = [get_season(m) for m in dates.month]
    return df[
        [
            "Date_Key",
            "Full_Date",
            "Year",
            "Quarter",
            "Month_Num",
            "Month_Name",
            "Week_Of_Year",
            "Day_Of_Month",
            "Day_Of_Week_Num",
            "Day_Name",
            "Is_Weekend",
            "Season",
        ]
    ]

def generate_transactions(
    products: pd.DataFrame, stores: pd.DataFrame, promotions: pd.DataFrame
) -> pd.DataFrame:
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    valid_promos = promotions[promotions["End_Date"].notna()].copy()
    valid_promos["Start_dt"] = pd.to_datetime(valid_promos["Start_Date"])
    valid_promos["End_dt"] = pd.to_datetime(valid_promos["End_Date"])

    zero_sales_store_days = {
        ("S04", "2025-04-07"),
        ("S04", "2025-04-08"),
        ("S04", "2025-04-09"),
        ("S06", "2025-02-03"),
        ("S06", "2025-04-21"),
        ("S06", "2025-07-14"),
        ("S06", "2025-09-15"),
        ("S06", "2025-09-16"),
        ("S06", "2025-11-24"),
        ("S02", "2025-08-25"),
        ("S05", "2025-03-04"),
        ("S05", "2025-09-29"),
    }

    promo_tx_lift = {
        "PROMO-01": 1.48,
        "PROMO-02": 1.88,
        "PROMO-03": 1.28,
        "PROMO-04": 1.24,
        "PROMO-05": 1.42,
        "PROMO-06": 1.68,
        "PROMO-07": 1.26,
        "PROMO-08": 1.82,
    }

    post_promo_windows = [
        ("PROMO-07", pd.Timestamp("2025-08-21"), pd.Timestamp("2025-08-31"), "Groceries", 0.82),
        ("PROMO-04", pd.Timestamp("2025-05-19"), pd.Timestamp("2025-05-28"), "Apparel", 0.86),
        ("PROMO-02", pd.Timestamp("2025-02-22"), pd.Timestamp("2025-03-02"), "Electronics", 1.06),
        ("PROMO-08", pd.Timestamp("2025-11-01"), pd.Timestamp("2025-11-10"), "All", 1.12),
    ]

    cat_weights = {
        "Electronics": 0.22,
        "Apparel": 0.28,
        "Home & Kitchen": 0.22,
        "Groceries": 0.28,
    }
    products_by_cat = {
        cat: grp.reset_index(drop=True) for cat, grp in products.groupby("Category")
    }

    records = []
    tx_counter = 1

    for dt in dates:
        dt_str = dt.strftime("%Y-%m-%d")
        month = dt.month
        dow = dt.dayofweek
        weekend_mult = 1.28 if dow >= 5 else (1.08 if dow == 4 else 0.94)

        seasonal_mult = {
            1: 0.96, 2: 0.92, 3: 0.97, 4: 0.98, 5: 1.00, 6: 1.02,
            7: 0.94, 8: 0.98, 9: 1.01, 10: 1.16, 11: 1.14, 12: 1.12,
        }[month]

        active_today = valid_promos[
            (valid_promos["Start_dt"] <= dt) & (valid_promos["End_dt"] >= dt)
        ]

        for _, store in stores.iterrows():
            sid = store["Store_ID"]
            if (sid, dt_str) in zero_sales_store_days:
                continue

            base_daily_tx = 8.8 * store["_traffic_mult"] * weekend_mult * seasonal_mult

            max_lift = 1.0
            if not active_today.empty:
                for _, pr in active_today.iterrows():
                    l_val = promo_tx_lift[pr["Promotion_ID"]]
                    scaled_l = 1.0 + (l_val - 1.0) * store["_promo_resp"]
                    if scaled_l > max_lift:
                        max_lift = scaled_l

            n_tx = int(rng.poisson(base_daily_tx * (0.35 + 0.65 * max_lift)))
            if n_tx == 0:
                continue

            for _ in range(n_tx):

                weights = cat_weights.copy()
                for _, pr in active_today.iterrows():
                    t_cats = pr["Target_Categories"]
                    if t_cats == "All":
                        for c in weights:
                            weights[c] *= 1.15
                    else:
                        for c in t_cats.split(";"):
                            weights[c] *= 1.55

                for _, p_start, p_end, p_cat, p_mult in post_promo_windows:
                    if p_start <= dt <= p_end:
                        if p_cat == "All":
                            for c in weights:
                                weights[c] *= p_mult
                        else:
                            weights[p_cat] *= p_mult

                cats = list(weights.keys())
                probs = np.array([weights[c] for c in cats])
                probs = probs / probs.sum()
                chosen_cat = rng.choice(cats, p=probs)

                cat_prods = products_by_cat[chosen_cat]
                prod = cat_prods.iloc[rng.integers(0, len(cat_prods))]

                matching_promos = []
                for _, pr in active_today.iterrows():
                    t_cats = pr["Target_Categories"]
                    if t_cats == "All" or chosen_cat in t_cats.split(";"):
                        matching_promos.append(pr)

                if len(matching_promos) == 0:
                    promo_id = ""
                    promo_name = "No Promotion"

                    if rng.random() < 0.04:
                        disc_pct = float(rng.choice([5.0, 8.0]))
                        disc_flag = "Yes"
                    else:
                        disc_pct = 0.0
                        disc_flag = "No"
                elif len(matching_promos) == 1:
                    pr = matching_promos[0]
                    promo_id = pr["Promotion_ID"]
                    promo_name = pr["Promotion_Name"]
                    target_d = float(pr["Target_Discount_Pct"])

                    disc_pct = float(np.clip(round(target_d + rng.choice([-2.0, 0.0, 0.0, 2.0]), 2), 0.0, 60.0))
                    disc_flag = "Yes" if disc_pct > 0 else "No"
                else:

                    matching_sorted = sorted(matching_promos, key=lambda r: r["Promotion_ID"])
                    promo_id = "|".join(r["Promotion_ID"] for r in matching_sorted)
                    promo_name = "|".join(r["Promotion_Name"] for r in matching_sorted)

                    disc_pct = float(rng.choice([18.0, 20.0, 22.0]))
                    disc_flag = "Yes"

                if chosen_cat == "Groceries":
                    qty = int(rng.choice([1, 2, 2, 3, 4, 5], p=[0.20, 0.30, 0.20, 0.15, 0.10, 0.05]))
                elif chosen_cat == "Electronics":
                    qty = int(rng.choice([1, 1, 1, 2, 3], p=[0.65, 0.15, 0.08, 0.09, 0.03]))
                else:
                    qty = int(rng.choice([1, 1, 2, 2, 3, 4], p=[0.40, 0.15, 0.22, 0.10, 0.08, 0.05]))

                if promo_id != "" and rng.random() < 0.35:
                    qty += 1

                unit_price = float(prod["Base_Unit_Price"])
                total_sales = round(qty * unit_price, 2)
                disc_amt = round(total_sales * (disc_pct / 100.0), 2)
                net_rev = round(total_sales - disc_amt, 2)

                records.append(
                    {
                        "Transaction_ID": f"TXN-{tx_counter:06d}",
                        "Date": dt_str,
                        "Product_ID": prod["Product_ID"],
                        "Product_Name": prod["Product_Name"],
                        "Category": prod["Category"],
                        "Store_ID": sid,
                        "Quantity_Sold": qty,
                        "Unit_Price": unit_price,
                        "Discount_Percentage": disc_pct,
                        "Discount_Flag": disc_flag,
                        "Promotion_ID": promo_id,
                        "Promotion_Name": promo_name,
                        "Total_Sales": total_sales,
                        "Discount_Amount": disc_amt,
                        "Net_Revenue": net_rev,
                    }
                )
                tx_counter += 1

    df = pd.DataFrame(records)

    outlier_idx = rng.choice(df.index, size=24, replace=False)
    for idx in outlier_idx:
        cat = df.loc[idx, "Category"]
        mult = rng.integers(10, 22) if cat != "Electronics" else rng.integers(6, 14)
        new_qty = int(df.loc[idx, "Quantity_Sold"] * mult)
        df.loc[idx, "Quantity_Sold"] = new_qty
        up = float(df.loc[idx, "Unit_Price"])
        dp = float(df.loc[idx, "Discount_Percentage"])
        df.loc[idx, "Total_Sales"] = round(new_qty * up, 2)
        df.loc[idx, "Discount_Amount"] = round(df.loc[idx, "Total_Sales"] * (dp / 100.0), 2)
        df.loc[idx, "Net_Revenue"] = round(df.loc[idx, "Total_Sales"] - df.loc[idx, "Discount_Amount"], 2)

    date_mess_idx = rng.choice(df.index, size=int(len(df) * 0.025), replace=False)
    half = len(date_mess_idx) // 2
    df.loc[date_mess_idx[:half], "Date"] = pd.to_datetime(df.loc[date_mess_idx[:half], "Date"]).dt.strftime("%d-%m-%Y")
    df.loc[date_mess_idx[half:], "Date"] = pd.to_datetime(df.loc[date_mess_idx[half:], "Date"]).dt.strftime("%Y/%m/%d")

    cat_mess_idx = rng.choice(df.index, size=int(len(df) * 0.012), replace=False)
    df.loc[cat_mess_idx, "Category"] = df.loc[cat_mess_idx, "Category"].apply(
        lambda x: f" {x.lower()} " if x == "Electronics" else f"{x.upper()} "
    )

    miss_price_idx = rng.choice(df.index, size=int(len(df) * 0.006), replace=False)
    df.loc[miss_price_idx, "Unit_Price"] = np.nan

    miss_pname_idx = rng.choice(df.index, size=int(len(df) * 0.005), replace=False)
    df.loc[miss_pname_idx, "Product_Name"] = np.nan

    miss_disc_idx = rng.choice(df.index, size=int(len(df) * 0.004), replace=False)
    df.loc[miss_disc_idx, "Discount_Percentage"] = np.nan

    flag_mess_idx = rng.choice(df.index, size=180, replace=False)
    df.loc[flag_mess_idx[:60], "Discount_Flag"] = df.loc[flag_mess_idx[:60], "Discount_Flag"].map({"Yes": "Y", "No": "N"})
    df.loc[flag_mess_idx[60:120], "Discount_Flag"] = df.loc[flag_mess_idx[60:120], "Discount_Flag"].map({"Yes": "1", "No": "0"})

    promo_rows = df[df["Discount_Percentage"].fillna(0) > 0].index
    mismatch_a = rng.choice(promo_rows, size=35, replace=False)
    df.loc[mismatch_a, "Discount_Flag"] = "No"
    non_disc_rows = df[df["Discount_Percentage"].fillna(0) == 0].index
    mismatch_b = rng.choice(non_disc_rows, size=25, replace=False)
    df.loc[mismatch_b, "Discount_Flag"] = "Yes"

    err_qty_idx = rng.choice(df.index, size=12, replace=False)
    df.loc[err_qty_idx, "Quantity_Sold"] = -df.loc[err_qty_idx, "Quantity_Sold"].abs()

    err_disc_idx = rng.choice(df.index.difference(err_qty_idx), size=8, replace=False)
    df.loc[err_disc_idx, "Discount_Percentage"] = 115.0

    dup_rows = df.sample(n=115, random_state=SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)

    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    return df

def main():
    products = build_products()
    stores_full = build_stores()
    stores = stores_full.drop(columns=["_traffic_mult", "_promo_resp"])
    promotions = build_promotions()
    calendar = build_calendar()
    raw_sales = generate_transactions(products, stores_full, promotions)

    products.to_csv(DATASET_DIR / "products.csv", index=False)
    stores.to_csv(DATASET_DIR / "stores.csv", index=False)
    promotions.to_csv(DATASET_DIR / "promotions.csv", index=False)
    calendar.to_csv(DATASET_DIR / "calendar.csv", index=False)
    raw_sales.to_csv(DATASET_DIR / "raw_sales.csv", index=False)

    print(f"products.csv   : {len(products):,} rows")
    print(f"stores.csv     : {len(stores):,} rows")
    print(f"promotions.csv : {len(promotions):,} rows")
    print(f"calendar.csv   : {len(calendar):,} rows")
    print(f"raw_sales.csv  : {len(raw_sales):,} rows")

if __name__ == "__main__":
    main()
