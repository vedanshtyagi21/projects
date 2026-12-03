import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

from validate_sql_parity import build_sqlite_warehouse

BASE_DIR = Path(__file__).resolve().parent.parent
DIAGRAMS_DIR = BASE_DIR / "diagrams"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

with open(BASE_DIR / "python" / "validated_metrics.json", "r", encoding="utf-8") as f:
    M = json.load(f)

AUDIT = M["audit_stats"]
KPIS = M["kpis"]
UPLIFT = pd.DataFrame(M["uplift"])
BDA = pd.DataFrame(M["before_during_after"])
STORE_U = pd.DataFrame(M["store_uplift"])
CAT_P = pd.DataFrame(M["category_performance"])
CAT_U = pd.DataFrame(M["category_uplift"])
TIERS = pd.DataFrame(M["discount_tiers"])
OVL = M["overlap_diagnostics"]


def new_page(title: str, subtitle: str, page_num: int, total_pages: int):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.patch.set_facecolor("#FFFFFF")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.autoscale(False)
    ax.axis("off")
    ax.add_patch(patches.Rectangle((0, 0.925), 1, 0.075, fc="#0F172A", ec="none"))
    ax.text(0.05, 0.968, title, fontsize=13.5, fontweight="bold", color="#FFFFFF", va="center")
    ax.text(0.05, 0.941, subtitle, fontsize=8.8, color="#CBD5E1", va="center")
    ax.plot([0.05, 0.95], [0.045, 0.045], color="#CBD5E1", lw=0.8)
    ax.text(0.05, 0.025, "Discount & Promotion Impact Analysis  |  Final Output Report", fontsize=8, color="#64748B")
    ax.text(0.95, 0.025, f"Page {page_num} of {total_pages}", fontsize=8, color="#64748B", ha="right")
    return fig, ax


def heading(ax, x, y, text):
    ax.text(x, y, text, fontsize=11.0, fontweight="bold", color="#1E3A8A", va="top")
    ax.plot([x, 0.95], [y - 0.016, y - 0.016], color="#1E3A8A", lw=1.0)


def body_text(ax, x, y, text, width=94, fontsize=8.8, lh=0.016, color="#1E293B"):
    cy = y
    for para in text.split("\n"):
        if not para.strip():
            cy -= lh * 0.55
            continue
        for ln in textwrap.wrap(para, width=width):
            ax.text(x, cy, ln, fontsize=fontsize, color=color, va="top")
            cy -= lh
    return cy


def styled_table(fig, bbox, col_labels, rows, col_widths=None, font_size=7.6, row_scale=1.32):
    ax_t = fig.add_axes(bbox)
    ax_t.patch.set_alpha(0.0)
    ax_t.axis("off")
    tbl = ax_t.table(
        cellText=rows,
        colLabels=col_labels,
        colWidths=col_widths,
        loc="upper center",
        cellLoc="left",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(font_size)
    tbl.scale(1, row_scale)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        cell.set_linewidth(0.55)
        if r == 0:
            cell.set_facecolor("#1E3A8A")
            cell.set_text_props(color="#FFFFFF", fontweight="bold")
        elif r % 2 == 1:
            cell.set_facecolor("#F8FAFC")
        else:
            cell.set_facecolor("#FFFFFF")
    return tbl


def build_final_output_pdf():
    conn = build_sqlite_warehouse()

    q_monthly = pd.read_sql_query("""
        WITH Monthly_Agg AS (
            SELECT
                d.Month_Num,
                d.Month_Name,
                COUNT(f.Transaction_ID) AS Tx_Count,
                SUM(f.Quantity_Sold) AS Total_Qty,
                ROUND(SUM(f.Net_Revenue), 2) AS Monthly_Rev,
                ROUND(SUM(CASE WHEN f.Is_Promotional = 1 THEN f.Net_Revenue ELSE 0 END), 2) AS Promo_Rev
            FROM DIM_DATE d
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key
            GROUP BY d.Month_Num, d.Month_Name
        )
        SELECT
            Month_Num,
            Month_Name,
            Tx_Count,
            Total_Qty,
            Monthly_Rev,
            Promo_Rev,
            ROUND(SUM(Monthly_Rev) OVER (ORDER BY Month_Num), 2) AS Running_YTD_Rev,
            ROUND((Monthly_Rev - LAG(Monthly_Rev) OVER (ORDER BY Month_Num)) * 100.0
                  / NULLIF(LAG(Monthly_Rev) OVER (ORDER BY Month_Num), 0), 2) AS MoM_Growth_Pct
        FROM Monthly_Agg
        ORDER BY Month_Num
    """, conn)

    q_zero = pd.read_sql_query("""
        SELECT
            s.Store_ID,
            s.Store_Name,
            COUNT(*) AS Zero_Sales_Days
        FROM (
            SELECT d.Full_Date, s.Store_ID
            FROM DIM_DATE d
            CROSS JOIN DIM_STORE s
            LEFT JOIN FACT_SALES f ON f.Date_Key = d.Date_Key AND f.Store_ID = s.Store_ID
            GROUP BY d.Full_Date, s.Store_ID
            HAVING COUNT(f.Transaction_ID) = 0
        ) z
        JOIN DIM_STORE s ON s.Store_ID = z.Store_ID
        GROUP BY s.Store_ID, s.Store_Name
        ORDER BY Zero_Sales_Days DESC, s.Store_ID
    """, conn)

    conn.close()

    out_path = REPORTS_DIR / "final_output_report.pdf"
    total_pages = 6

    with PdfPages(out_path) as pdf:
        fig, ax = new_page(
            "Discount & Promotion Impact Analysis — Complete Output Report",
            "End-to-End Analytics Output | Python, Oracle SQL Star Schema & Power BI Architecture (FY 2025)",
            1, total_pages
        )
        heading(ax, 0.05, 0.895, "1. Executive Summary & KPI Output")
        overview = (
            "This consolidated output report presents the verified numerical results, SQL star-schema outputs, "
            "exploratory visualizations, data quality audits, and business recommendations for FY 2025 "
            "(24,779 raw records -> 24,644 validated transactions across 6 stores, 24 products, and 8 campaigns)."
        )
        y = body_text(ax, 0.05, 0.870, overview)

        kpi_rows = [
            ["Total Net Revenue (All Valid)", f"INR {KPIS['total_net_revenue']:,.2f}", f"Excl. Outliers: INR {KPIS['total_net_revenue_excl_outliers']:,.2f}"],
            ["Total Gross Sales & Profit", f"INR {KPIS['total_gross_sales']:,.2f}", f"Gross Profit: INR {KPIS['total_gross_profit']:,.2f}"],
            ["Total Quantity Sold", f"{KPIS['total_quantity_sold']:,} units", f"Excl. Outliers: {KPIS['total_quantity_excl_outliers']:,} units"],
            ["Total Discount Given", f"INR {KPIS['total_discount_amount']:,.2f}", f"Realized Rate: {KPIS['realized_discount_rate_pct']:.2f}%"],
            ["Average Discount %", f"{KPIS['avg_discount_pct_eligible']:.2f}% (Eligible Tx)", f"Overall Avg: {KPIS['avg_discount_pct_overall']:.2f}%"],
            ["Avg Daily Revenue", f"INR {KPIS['avg_daily_revenue_chain']:,.2f} / chain-day", f"INR {KPIS['avg_daily_revenue_storeday']:,.2f} / store-day"],
            ["Promotional vs Non-Promo", "INR 22,081,702.09 (20.14%)", "Non-Promo: INR 87,564,333.53 (79.86%)"],
        ]
        styled_table(
            fig, [0.05, 0.56, 0.90, 0.23],
            ["Executive Metric", "Primary Value", "Sensitivity / Comparison"],
            kpi_rows, col_widths=[0.30, 0.34, 0.36]
        )

        heading(ax, 0.05, 0.525, "2. Executive KPI Dashboard Preview")
        img_prev = plt.imread(DIAGRAMS_DIR / "dashboard_preview.png")
        ax_p = fig.add_axes([0.05, 0.07, 0.90, 0.43])
        ax_p.imshow(img_prev)
        ax_p.axis("off")
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_page(
            "Data Cleaning & Quality Audit Output",
            "Before vs After Remediation Scorecard, Edge Cases & Star Schema",
            2, total_pages
        )
        heading(ax, 0.05, 0.895, "3. Data Quality Before vs After Summary")
        dq_rows = [
            ["Total Transaction Records", f"{AUDIT['raw_row_count']:,}", f"{AUDIT['cleaned_row_count']:,}", "-115 dups, -20 invalid"],
            ["Missing Product_Name / Unit_Price", "123 / 147", "0 / 0", "Imputed via products.csv"],
            ["Missing Discount_Percentage", f"{AUDIT['missing_before']['Discount_Percentage']}", "0", "Imputed via campaign/0%"],
            ["Mixed Date & Category Formats", f"{AUDIT['mixed_date_format_rows']} / {AUDIT['category_casing_fixed']}", "0 / 0", "ISO YYYY-MM-DD & Title Case"],
            ["Discount_Flag Inconsistencies", f"{AUDIT['discount_flag_fixed_count']}", "0", "Standardized Yes/No"],
            ["Overlapping Promo Tags", f"{AUDIT['overlapping_promo_tx_count']}", "0 (Resolved)", "Primary FK PROMO-06"],
            ["Outliers & Zero-Sales Store-Days", f"{AUDIT['outlier_tx_count']} / {AUDIT['zero_sales_store_days']}", "Preserved", "Flagged Is_Outlier / Grid"],
            ["Invalid Campaign Record", "1 (PROMO-99)", "Flagged Inactive", "Excluded from uplift views"],
        ]
        styled_table(
            fig, [0.05, 0.56, 0.90, 0.28],
            ["Quality Check", "Raw Data", "Cleaned Data", "Action Taken"],
            dq_rows, col_widths=[0.32, 0.16, 0.18, 0.34]
        )

        heading(ax, 0.05, 0.53, "4. Oracle Star Schema Architecture")
        img_ss = plt.imread(DIAGRAMS_DIR / "star_schema.png")
        ax_ss = fig.add_axes([0.05, 0.06, 0.90, 0.44])
        ax_ss.imshow(img_ss)
        ax_ss.axis("off")
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_page(
            "Promotion Uplift & Before/During/After Outputs",
            "Validated Python & Oracle SQL Parity Outputs Across All 8 Campaigns",
            3, total_pages
        )
        heading(ax, 0.05, 0.895, "5. Promotion-Wise Revenue & Quantity Uplift (%)")
        u_rows = [
            [
                r["Promotion_ID"], r["Promotion_Name"], f"{r['Avg_Discount_Pct']:.1f}%",
                f"INR {r['Promo_Daily_Rev']:,.0f}", f"INR {r['Base_Daily_Rev']:,.0f}",
                f"{r['Revenue_Uplift_Pct']:+.2f}%", f"{r['Revenue_Uplift_Excl_Outlier_Pct']:+.2f}%",
                f"{r['Quantity_Uplift_Pct']:+.2f}%"
            ]
            for _, r in UPLIFT.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.59, 0.90, 0.27],
            ["ID", "Promotion Name", "Disc %", "Promo/Day", "Base/Day", "Rev Uplift", "Excl Out", "Qty Uplift"],
            u_rows, col_widths=[0.09, 0.23, 0.08, 0.12, 0.12, 0.12, 0.12, 0.12], font_size=7.3
        )

        heading(ax, 0.05, 0.56, "6. Before / During / After Campaign Daily Comparison")
        b_rows = [
            [
                r["Promotion_ID"], r["Promotion_Name"],
                f"INR {r['Before_Daily_Rev']:,.0f}", f"INR {r['During_Daily_Rev']:,.0f}",
                f"INR {r['After_Daily_Rev']:,.0f}", f"{r['Before_Daily_Qty']:.1f}",
                f"{r['During_Daily_Qty']:.1f}", f"{r['Post_vs_Pre_Rev_Pct']:+.2f}%"
            ]
            for _, r in BDA.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.27, 0.90, 0.25],
            ["ID", "Promotion Name", "Before/Day", "During/Day", "After/Day", "Pre Qty", "Dur Qty", "Post vs Pre"],
            b_rows, col_widths=[0.09, 0.24, 0.12, 0.12, 0.12, 0.09, 0.09, 0.13], font_size=7.3
        )

        heading(ax, 0.05, 0.235, "7. Overlapping Promotion Diagnostics (Jun 12-30, 2025)")
        ovl_rows = [
            ["PROMO-05 Isolated (Jun 12-17, 6 days)", f"INR {OVL['promo05_isolated_daily_rev']:,.2f} / day", "All 4 categories attributed to PROMO-05"],
            ["PROMO-05 Overlap (Jun 18-25, 8 days)", f"INR {OVL['promo05_overlap_daily_rev']:,.2f} / day", "Non-Electronics only (Electronics -> PROMO-06)"],
            ["PROMO-06 Overlap (Jun 18-25, 8 days)", f"INR {OVL['promo06_overlap_daily_rev']:,.2f} / day", "212 Electronics tx (INR 1,983,119.84)"],
            ["Combined Overlap Window Daily Total", f"INR {OVL['combined_overlap_window_daily_rev']:,.2f} / day", "Zero double-counting enforced via primary FK"],
        ]
        styled_table(
            fig, [0.05, 0.07, 0.90, 0.13],
            ["Campaign Window", "Daily Net Revenue", "Attribution Rule"],
            ovl_rows, col_widths=[0.33, 0.24, 0.43], font_size=7.4
        )
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_page(
            "Store, Category, Discount Tier & Monthly SQL Outputs",
            "Granular Dimensional Breakdowns Verified Across Python & SQL",
            4, total_pages
        )
        heading(ax, 0.05, 0.895, "8. Store-Wise Performance & Promotional Lift")
        st_rows = [
            [
                r["Store_ID"], r["Store_Name"], f"INR {r['Net_Revenue']:,.0f}",
                f"{r['Promo_Share_Pct']:.2f}%", f"INR {r['Promo_Date_Daily_Rev']:,.0f}",
                f"INR {r['Non_Promo_Date_Daily_Rev']:,.0f}", f"{r['Store_Promo_Day_Lift_Pct']:+.2f}%",
                f"{r['Mean_Campaign_Rev_Uplift_Pct']:+.2f}%"
            ]
            for _, r in STORE_U.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.65, 0.90, 0.21],
            ["ID", "Store Name", "Total Rev", "Promo %", "Promo-Day/d", "NonPromo/d", "Day Lift", "Mean Uplift"],
            st_rows, col_widths=[0.06, 0.23, 0.13, 0.09, 0.13, 0.13, 0.11, 0.12], font_size=7.2
        )

        heading(ax, 0.05, 0.615, "9. Category Performance & Discount Tier Effectiveness")
        cat_u_map = CAT_U.set_index("Category")
        cat_rows = [
            [
                r["Category"], f"{r['Transactions']:,}", f"{r['Quantity_Sold']:,}",
                f"INR {r['Net_Revenue']:,.0f}", f"{r['Promo_Share_Pct']:.2f}%",
                f"{cat_u_map.loc[r['Category'], 'Category_Rev_Lift_Pct']:+.2f}%",
                f"{cat_u_map.loc[r['Category'], 'Category_Qty_Lift_Pct']:+.2f}%"
            ]
            for _, r in CAT_P.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.42, 0.90, 0.16],
            ["Category", "Transactions", "Units Sold", "Net Revenue", "Promo Share", "Promo Rev Lift", "Promo Qty Lift"],
            cat_rows, col_widths=[0.17, 0.12, 0.11, 0.18, 0.13, 0.14, 0.15], font_size=7.3
        )

        tier_rows = [
            [
                r["Discount_Tier"], f"{r['Transactions']:,}", f"INR {r['Avg_Net_Rev_Per_Tx']:,.2f}",
                f"{r['Avg_Qty_Per_Tx']:.2f}", f"INR {r['Total_Net_Revenue']:,.0f}",
                f"INR {r['Total_Gross_Profit']:,.0f}",
                f"{(r['Total_Gross_Profit'] / r['Total_Net_Revenue'] * 100):.2f}%"
            ]
            for _, r in TIERS.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.24, 0.90, 0.16],
            ["Discount Tier", "Tx Count", "Avg Rev / Tx", "Avg Qty", "Total Net Rev", "Gross Profit", "Margin %"],
            tier_rows, col_widths=[0.21, 0.10, 0.15, 0.09, 0.16, 0.17, 0.12], font_size=7.3
        )

        heading(ax, 0.05, 0.215, "10. Zero-Sales Store-Days Audit Output (Query 9)")
        z_rows = [[r["Store_ID"], r["Store_Name"], str(r["Zero_Sales_Days"])] for _, r in q_zero.iterrows()]
        styled_table(
            fig, [0.05, 0.06, 0.90, 0.12],
            ["Store_ID", "Store_Name", "Zero-Sales Days (Out of 365)"],
            z_rows, col_widths=[0.15, 0.55, 0.30], font_size=7.5
        )
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_page(
            "Monthly SQL Trend & Visual Evidence Charts",
            "Monthly Net Revenue, Running YTD, MoM Growth & Exploratory Plots",
            5, total_pages
        )
        heading(ax, 0.05, 0.895, "11. Monthly Sales Trend & Running YTD Output (Query 6)")
        m_rows = [
            [
                r["Month_Name"], f"{int(r['Tx_Count']):,}", f"{int(r['Total_Qty']):,}",
                f"INR {r['Monthly_Rev']:,.0f}", f"INR {r['Promo_Rev']:,.0f}",
                f"INR {r['Running_YTD_Rev']:,.0f}",
                "N/A" if pd.isna(r["MoM_Growth_Pct"]) else f"{r['MoM_Growth_Pct']:+.2f}%"
            ]
            for _, r in q_monthly.iterrows()
        ]
        styled_table(
            fig, [0.05, 0.51, 0.90, 0.35],
            ["Month", "Transactions", "Quantity", "Monthly Rev", "Promo Rev", "Running YTD", "MoM %"],
            m_rows, col_widths=[0.13, 0.12, 0.11, 0.16, 0.15, 0.21, 0.12], font_size=7.2, row_scale=1.22
        )

        ax_c1 = fig.add_axes([0.05, 0.07, 0.44, 0.38])
        ax_c1.imshow(plt.imread(DIAGRAMS_DIR / "eda_promo_uplift.png"))
        ax_c1.axis("off")

        ax_c2 = fig.add_axes([0.51, 0.07, 0.44, 0.38])
        ax_c2.imshow(plt.imread(DIAGRAMS_DIR / "eda_before_during_after.png"))
        ax_c2.axis("off")
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_page(
            "Key Business Insights & Strategic Recommendations",
            "Evidence-Based Answers to All 8 Business Questions & Analytical Caveats",
            6, total_pages
        )
        ax_d1 = fig.add_axes([0.05, 0.59, 0.44, 0.30])
        ax_d1.imshow(plt.imread(DIAGRAMS_DIR / "eda_discount_effectiveness.png"))
        ax_d1.axis("off")

        ax_d2 = fig.add_axes([0.51, 0.59, 0.44, 0.30])
        ax_d2.imshow(plt.imread(DIAGRAMS_DIR / "eda_monthly_trend.png"))
        ax_d2.axis("off")

        heading(ax, 0.05, 0.565, "12. Answers to Core Business Questions & Recommendations")
        conclusions = (
            "1. Highest Revenue Uplift: Gadget Bonanza (PROMO-06, 19.21% avg discount) led at +157.03% revenue uplift "
            "(+183.65% quantity uplift), followed by Tech Flash Week (PROMO-02) at +111.41%.\n"
            "2. Worst Performing Promotion: Deep Summer Blowout (PROMO-04, 44.90% avg discount) returned -10.13% revenue "
            "uplift despite +68.45% volume lift, proving deep markdowns erode net revenue.\n"
            "3. Do Higher Discounts Help? No. The 11%-20% band delivered INR 4,503/tx and 27.9% gross margin, while >30% "
            "discounts fell to INR 2,797/tx and 5.50% gross margin.\n"
            "4. Best Category: Electronics achieved +82.99% promo revenue lift (+128.21% qty lift), ahead of Apparel (+48.48%).\n"
            "5. Best Store: Mumbai Flagship Mall (S01) led with 21.51% promo share and +41.74% promo-day revenue lift.\n"
            "6. Overlapping Promotions: PROMO-05 & PROMO-06 overlapped 8 days (212 tx, INR 1.98M); deterministic single-FK "
            "attribution prevented double-counting while revealing dilution of PROMO-05 daily revenue.\n"
            "7. Post-Promo Impact: Groceries (PROMO-07, -10.60%) and Electronics (PROMO-02, -11.40%) dipped post-promo due to "
            "demand pull-forward, whereas Festive Diwali (+11.04%) and New Year Clearance (+20.99%) retained momentum.\n"
            "8. Recommended Strategy: Focus 15%-20% targeted flash deals on elastic Electronics & Apparel in flagship urban "
            "stores, enforce non-overlapping schedules, and cap discounts at 25% outside dead-stock liquidation."
        )
        y_end = body_text(ax, 0.05, 0.540, conclusions, width=95, fontsize=8.4, lh=0.0155)

        caveat = (
            "Limitation: Findings come from synthetic FY 2025 retail data evaluated via pre/post observational baselines; "
            "uplift reflects association alongside seasonal demand rather than randomized causal testing."
        )
        body_text(ax, 0.05, y_end - 0.012, caveat, width=95, fontsize=8.0, lh=0.014, color="#475569")
        pdf.savefig(fig)
        plt.close(fig)

    print(f"Saved {out_path}")


if __name__ == "__main__":
    build_final_output_pdf()
