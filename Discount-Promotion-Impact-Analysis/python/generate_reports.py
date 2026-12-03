import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DIAGRAMS_DIR = BASE_DIR / "diagrams"
REPORTS_DIR = BASE_DIR / "reports"
DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)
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

def draw_table_box(ax, x, y, w, h, title, header_color, fields):

    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        linewidth=1.5, edgecolor="#334155", facecolor="#FFFFFF", zorder=2
    )
    ax.add_patch(box)

    hdr_h = 0.55
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        linewidth=1.2, edgecolor="#334155", facecolor=header_color, zorder=3
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
            fontsize=10.5, fontweight="bold", color="#FFFFFF", zorder=4)

    row_step = (h - hdr_h - 0.15) / max(len(fields), 1)
    for i, (key_tag, col_name, dtype) in enumerate(fields):
        fy = y + h - hdr_h - 0.22 - i * row_step
        tag_color = "#B91C1C" if key_tag == "PK" else ("#1D4ED8" if key_tag == "FK" else "#64748B")
        if key_tag:
            ax.text(x + 0.12, fy, key_tag, ha="left", va="center",
                    fontsize=7.5, fontweight="bold", color=tag_color, zorder=4)
        ax.text(x + 0.55, fy, col_name, ha="left", va="center",
                fontsize=8.0, fontweight="bold" if key_tag == "PK" else "normal",
                color="#0F172A", zorder=4)
        ax.text(x + w - 0.12, fy, dtype, ha="right", va="center",
                fontsize=7.3, color="#475569", family="monospace", zorder=4)

def generate_star_schema():
    fig, ax = plt.subplots(figsize=(15, 10))
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 10)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(7.5, 9.6, "Oracle Star Schema — Discount & Promotion Impact Analysis",
            ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A")
    ax.text(7.5, 9.25, "4 Normalized Dimension Tables (1)  -->  (N) Central Fact Table (FACT_SALES)",
            ha="center", va="center", fontsize=10, color="#475569")

    draw_table_box(
        ax, x=5.0, y=1.9, w=5.0, h=6.4,
        title="FACT_SALES (24,644 rows)", header_color="#1E3A8A",
        fields=[
            ("PK", "Transaction_ID", "VARCHAR2(20)"),
            ("FK", "Date_Key", "NUMBER(8)"),
            ("FK", "Product_ID", "VARCHAR2(10)"),
            ("FK", "Store_ID", "VARCHAR2(10)"),
            ("FK", "Promotion_ID", "VARCHAR2(20)"),
            ("", "Sale_Date", "DATE"),
            ("", "Quantity_Sold", "NUMBER(10)"),
            ("", "Unit_Price", "NUMBER(12,2)"),
            ("", "Discount_Percentage", "NUMBER(5,2)"),
            ("", "Discount_Flag", "VARCHAR2(3)"),
            ("", "Is_Promotional", "NUMBER(1)"),
            ("", "Is_Overlapping_Promo", "NUMBER(1)"),
            ("", "Raw_Promotion_IDs", "VARCHAR2(60)"),
            ("", "Total_Sales", "NUMBER(14,2)"),
            ("", "Discount_Amount", "NUMBER(14,2)"),
            ("", "Net_Revenue", "NUMBER(14,2)"),
            ("", "Unit_Cost", "NUMBER(12,2)"),
            ("", "Gross_Profit", "NUMBER(14,2)"),
            ("", "Is_Outlier", "NUMBER(1)"),
        ]
    )

    draw_table_box(
        ax, x=0.4, y=5.5, w=3.6, h=3.1,
        title="DIM_PRODUCT (24 rows)", header_color="#0F766E",
        fields=[
            ("PK", "Product_ID", "VARCHAR2(10)"),
            ("", "Product_Name", "VARCHAR2(100)"),
            ("", "Category", "VARCHAR2(50)"),
            ("", "Sub_Category", "VARCHAR2(50)"),
            ("", "Brand", "VARCHAR2(50)"),
            ("", "Base_Unit_Price", "NUMBER(12,2)"),
            ("", "Unit_Cost", "NUMBER(12,2)"),
        ]
    )

    draw_table_box(
        ax, x=0.4, y=1.1, w=3.6, h=3.1,
        title="DIM_STORE (6 rows)", header_color="#0F766E",
        fields=[
            ("PK", "Store_ID", "VARCHAR2(10)"),
            ("", "Store_Name", "VARCHAR2(100)"),
            ("", "City", "VARCHAR2(50)"),
            ("", "Region", "VARCHAR2(30)"),
            ("", "Store_Type", "VARCHAR2(30)"),
            ("", "Store_Size_SqFt", "NUMBER(10)"),
            ("", "Opening_Date", "DATE"),
        ]
    )

    draw_table_box(
        ax, x=11.0, y=5.1, w=3.6, h=3.7,
        title="DIM_DATE (365 rows)", header_color="#0F766E",
        fields=[
            ("PK", "Date_Key", "NUMBER(8)"),
            ("UQ", "Full_Date", "DATE"),
            ("", "Year", "NUMBER(4)"),
            ("", "Quarter", "NUMBER(1)"),
            ("", "Month_Num", "NUMBER(2)"),
            ("", "Month_Name", "VARCHAR2(20)"),
            ("", "Week_Of_Year", "NUMBER(2)"),
            ("", "Day_Name", "VARCHAR2(15)"),
            ("", "Is_Weekend", "NUMBER(1)"),
            ("", "Season", "VARCHAR2(20)"),
        ]
    )

    draw_table_box(
        ax, x=11.0, y=0.9, w=3.6, h=3.4,
        title="DIM_PROMOTION (10 rows)", header_color="#0F766E",
        fields=[
            ("PK", "Promotion_ID", "VARCHAR2(20)"),
            ("", "Promotion_Name", "VARCHAR2(100)"),
            ("", "Campaign_Type", "VARCHAR2(40)"),
            ("", "Target_Categories", "VARCHAR2(100)"),
            ("", "Start_Date", "DATE"),
            ("", "End_Date", "DATE"),
            ("", "Target_Discount_Pct", "NUMBER(5,2)"),
            ("", "Is_Active_Flag", "NUMBER(1)"),
            ("", "Validation_Note", "VARCHAR2(100)"),
        ]
    )

    conns = [
        ((4.02, 7.05), (4.98, 6.7), "1", "N", "Product_ID"),
        ((4.02, 2.75), (4.98, 5.9), "1", "N", "Store_ID"),
        ((10.98, 7.2), (10.02, 7.1), "1", "N", "Date_Key"),
        ((10.98, 2.8), (10.02, 5.7), "1", "N", "Promotion_ID"),
    ]
    for (x1, y1), (x2, y2), c1, c2, lbl in conns:
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color="#1E293B", lw=1.6, shrinkA=2, shrinkB=2),
            zorder=1
        )
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.16, lbl, ha="center", va="center", fontsize=8,
                bbox=dict(boxstyle="round,pad=0.15", fc="#E2E8F0", ec="none"), zorder=5)
        ax.text(x1 + (0.18 if x2 > x1 else -0.18), y1 + 0.14, c1,
                fontsize=8.5, fontweight="bold", color="#0F766E", ha="center")
        ax.text(x2 + (-0.18 if x2 > x1 else 0.18), y2 + 0.14, c2,
                fontsize=8.5, fontweight="bold", color="#1E3A8A", ha="center")

    ax.text(7.5, 0.35,
            "Note: DIM_PROMOTION includes PROMO-00 ('No Promotion') sentinel and PROMO-99 (flagged inactive draft). "
            "Power BI views: VW_SALES_ENRICHED, VW_PROMOTION_UPLIFT, VW_BEFORE_DURING_AFTER, VW_DAILY_STORE_PERFORMANCE.",
            ha="center", va="center", fontsize=8.5, color="#475569", style="italic")

    plt.tight_layout()
    plt.savefig(DIAGRAMS_DIR / "star_schema.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("Saved diagrams/star_schema.png")

def generate_dashboard_preview():
    fig = plt.figure(figsize=(15.5, 9.2), facecolor="#F5F7FA")
    gs = fig.add_gridspec(3, 12, height_ratios=[0.65, 1.4, 1.4], hspace=0.45, wspace=0.35)

    ax_hdr = fig.add_subplot(gs[0, :])
    ax_hdr.axis("off")
    ax_hdr.text(0.0, 0.85, "Discount & Promotion Impact Analysis — Validated Executive KPI Preview",
                fontsize=16, fontweight="bold", color="#0F172A")
    ax_hdr.text(0.0, 0.55,
                "Python-rendered summary of validated Oracle/Power BI metrics (FY 2025 | 24,644 Cleaned Transactions | 6 Stores | 8 Valid Campaigns)",
                fontsize=9.5, color="#475569")

    cards = [
        ("Total Net Revenue", f"INR {KPIS['total_net_revenue']/1e6:.2f}M", f"Excl. Outliers: INR {KPIS['total_net_revenue_excl_outliers']/1e6:.2f}M", "#1565C0"),
        ("Total Quantity Sold", f"{KPIS['total_quantity_sold']:,}", "44.6K Units Across 4 Categories", "#0F766E"),
        ("Total Discount Given", f"INR {KPIS['total_discount_amount']/1e6:.2f}M", f"Realized Rate: {KPIS['realized_discount_rate_pct']:.2f}%", "#F57C00"),
        ("Eligible Avg Discount", f"{KPIS['avg_discount_pct_eligible']:.2f}%", "Overall Avg: 4.84%", "#6A1B9A"),
        ("Top Campaign Uplift", "+157.03%", "Gadget Bonanza (19.2% disc)", "#2E7D32"),
        ("Worst Campaign Uplift", "-10.13%", "Deep Summer Blowout (44.9% disc)", "#C62828"),
    ]
    for i, (lbl, val, sub, col) in enumerate(cards):
        cx = i * 0.168
        rect = patches.FancyBboxPatch((cx, 0.02), 0.155, 0.44, boxstyle="round,pad=0.01,rounding_size=0.03",
                                      fc="#FFFFFF", ec="#CBD5E1", lw=1.2)
        ax_hdr.add_patch(rect)
        ax_hdr.text(cx + 0.01, 0.36, lbl, fontsize=8, color="#475569", fontweight="bold")
        ax_hdr.text(cx + 0.01, 0.19, val, fontsize=12.5, color=col, fontweight="bold")
        ax_hdr.text(cx + 0.01, 0.07, sub, fontsize=7, color="#64748B")

    ax1 = fig.add_subplot(gs[1, :6])
    u_sorted = UPLIFT.sort_values("Revenue_Uplift_Pct")
    cols = ["#C62828" if v < 0 else "#2E7D32" for v in u_sorted["Revenue_Uplift_Pct"]]
    ax1.barh(u_sorted["Promotion_Name"], u_sorted["Revenue_Uplift_Pct"], color=cols, alpha=0.88)
    ax1.axvline(0, color="#0F172A", lw=1)
    for idx, (_, r) in enumerate(u_sorted.iterrows()):
        v = r["Revenue_Uplift_Pct"]
        ax1.text(v + (3 if v >= 0 else -3), idx, f"{v:+.1f}%", va="center",
                 ha="left" if v >= 0 else "right", fontsize=8, fontweight="bold")
    ax1.set_title("Promotion-Wise Revenue Uplift (%) vs Pre-Promo Baseline", fontweight="bold")
    ax1.set_xlim(-35, 185)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)

    ax2 = fig.add_subplot(gs[1, 8:])
    split = pd.DataFrame(M["promo_split"])
    wedges, texts, autotexts = ax2.pie(
        split["Net_Revenue"], labels=split["Segment"], autopct="%1.1f%%",
        colors=["#90A4AE", "#1565C0"], startangle=90, wedgeprops=dict(width=0.45)
    )
    ax2.set_title("Revenue Split: Promo vs Non-Promo", fontweight="bold")

    ax3 = fig.add_subplot(gs[2, :6])
    tiers = TIERS.copy()
    tiers["Margin_Pct"] = tiers["Total_Gross_Profit"] / tiers["Total_Net_Revenue"] * 100
    x = np.arange(len(tiers))
    ax3.bar(x - 0.18, tiers["Avg_Net_Rev_Per_Tx"], width=0.36, color="#1565C0", label="Avg Net Rev / Tx (INR)")
    ax3_r = ax3.twinx()
    ax3_r.plot(x + 0.18, tiers["Margin_Pct"], color="#C62828", marker="o", lw=2, label="Gross Margin (%)")
    ax3.set_xticks(x)
    ax3.set_xticklabels(tiers["Discount_Tier"], fontsize=8.5, rotation=10)
    ax3.set_ylabel("Avg Net Rev / Tx (INR)", color="#1565C0")
    ax3_r.set_ylabel("Gross Margin (%)", color="#C62828")
    ax3.set_title("Discount Tier Effectiveness: Basket Net Revenue vs Gross Margin (%)", fontweight="bold")

    ax4 = fig.add_subplot(gs[2, 9:])
    st = pd.DataFrame(M["store_performance"]).sort_values("Net_Revenue")
    ax4.barh(st["City"].str.replace("New Delhi", "Delhi"), st["Net_Revenue"] / 1e6, color="#0F766E", alpha=0.88)
    for i, (_, r) in enumerate(st.iterrows()):
        ax4.text(r["Net_Revenue"] / 1e6 + 0.3, i, f"{r['Promo_Share_Pct']:.1f}% promo", va="center", fontsize=7.5)
    ax4.set_xlim(0, 30)
    ax4.set_xlabel("Total Net Revenue (INR Millions)")
    ax4.set_title("Store Revenue & Promo Share", fontweight="bold")

    plt.savefig(DIAGRAMS_DIR / "dashboard_preview.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("Saved diagrams/dashboard_preview.png")

def new_pdf_page(title: str, subtitle: str, page_num: int, doc_name: str):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.patch.set_facecolor("#FFFFFF")

    ax_bg = fig.add_axes([0, 0, 1, 1])
    ax_bg.axis("off")
    ax_bg.add_patch(patches.Rectangle((0, 0.925), 1, 0.075, fc="#0F172A", ec="none"))
    ax_bg.text(0.05, 0.968, title, fontsize=14, fontweight="bold", color="#FFFFFF", va="center")
    ax_bg.text(0.05, 0.941, subtitle, fontsize=9, color="#CBD5E1", va="center")

    ax_bg.plot([0.05, 0.95], [0.045, 0.045], color="#CBD5E1", lw=0.8)
    ax_bg.text(0.05, 0.025, f"Discount & Promotion Impact Analysis  |  {doc_name}", fontsize=8, color="#64748B")
    ax_bg.text(0.95, 0.025, f"Page {page_num}", fontsize=8, color="#64748B", ha="right")
    return fig, ax_bg

def draw_section_heading(ax, x, y, text):
    ax.text(x, y, text, fontsize=11.5, fontweight="bold", color="#1E3A8A", va="top")
    ax.plot([x, 0.95], [y - 0.017, y - 0.017], color="#1E3A8A", lw=1.0)

def draw_wrapped_text(ax, x, y, text, width=92, fontsize=9.2, line_height=0.017, color="#1E293B"):
    curr_y = y
    for para in text.split("\n"):
        if not para.strip():
            curr_y -= line_height * 0.6
            continue
        lines = textwrap.wrap(para, width=width)
        for ln in lines:
            ax.text(x, curr_y, ln, fontsize=fontsize, color=color, va="top")
            curr_y -= line_height
    return curr_y

def draw_styled_table(fig, bbox, col_labels, rows, col_widths=None):
    ax_t = fig.add_axes(bbox)
    ax_t.axis("off")
    tbl = ax_t.table(
        cellText=rows,
        colLabels=col_labels,
        colWidths=col_widths,
        loc="upper center",
        cellLoc="left",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.0)
    tbl.scale(1, 1.35)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        cell.set_linewidth(0.6)
        if r == 0:
            cell.set_facecolor("#1E3A8A")
            cell.set_text_props(color="#FFFFFF", fontweight="bold")
        elif r % 2 == 1:
            cell.set_facecolor("#F8FAFC")
        else:
            cell.set_facecolor("#FFFFFF")
    return tbl

def generate_cleaning_report_pdf():
    out_path = REPORTS_DIR / "python_cleaning_report.pdf"
    with PdfPages(out_path) as pdf:

        fig, ax = new_pdf_page(
            "Python Data Cleaning & EDA Report",
            "Phase 2 Deliverable — Pandas, NumPy, Matplotlib & Seaborn Audit (FY 2025)",
            1, "Python Cleaning Report"
        )
        draw_section_heading(ax, 0.05, 0.895, "1. Cleaning Pipeline Overview")
        intro = (
            "This report documents the end-to-end Python data cleaning, validation, and exploratory analysis "
            "executed in python/sales_analysis.ipynb on the synthetic FY 2025 retail transaction dataset. "
            "Strict separation was maintained between dataset/raw_sales.csv (24,779 raw rows) and "
            "dataset/cleaned_sales.csv (24,644 validated rows)."
        )
        y = draw_wrapped_text(ax, 0.05, 0.868, intro)

        draw_section_heading(ax, 0.05, y - 0.015, "2. Step-by-Step Cleaning Decisions & Counts")
        clean_rows = [
            ["1. Duplicate Removal", f"{AUDIT['exact_duplicate_rows']} exact/ID duplicates", "Dropped duplicate Transaction_IDs (keep='first')"],
            ["2. Date Standardization", f"{AUDIT['mixed_date_format_rows']} non-ISO strings", "Parsed DD-MM-YYYY & YYYY/MM/DD to YYYY-MM-DD"],
            ["3. Category Standardization", f"{AUDIT['category_casing_fixed']} casing/space rows", "Trimmed whitespace and standardized Title Case"],
            ["4. Missing Attribute Impute", f"{AUDIT['imputed_product_name']} names, {AUDIT['imputed_unit_price']} prices", "Imputed deterministically from products.csv"],
            ["5. Invalid Numeric Quarantine", f"{AUDIT['quarantined_invalid_rows']} invalid records", f"Quarantined {AUDIT['invalid_negative_qty_rows']} negative qty & {AUDIT['invalid_over100_disc_rows']} >100% disc"],
            ["6. Missing Discount Impute", f"{AUDIT['imputed_discount_pct']} missing rates", "Imputed from active campaign target rate or 0%"],
            ["7. Discount_Flag Correction", f"{AUDIT['discount_flag_fixed_count']} mismatched/non-std", "Standardized to 'Yes' iff Discount_Pct > 0 else 'No'"],
            ["8. Overlap Attribution", f"{AUDIT['overlapping_promo_tx_count']} overlap rows", "Resolved PROMO-05|PROMO-06 -> PROMO-06"],
            ["9. Promotion Master Check", f"{len(AUDIT['invalid_promo_campaigns'])} invalid campaign", "Flagged PROMO-99 (Missing End Date) as inactive"],
            ["10. Outliers & Zero-Days", f"{AUDIT['outlier_tx_count']} outliers; {AUDIT['zero_sales_store_days']} zero-days", "Preserved in cleaned_sales.csv with audit flags"],
        ]
        draw_styled_table(
            fig, [0.05, 0.34, 0.90, 0.40],
            ["Cleaning Step", "Observed Count", "Decision & Audit Rule"],
            clean_rows,
            col_widths=[0.28, 0.25, 0.47]
        )

        draw_section_heading(ax, 0.05, 0.31, "3. Validated Executive Totals (Post-Cleaning)")
        kpi_rows = [
            ["Total Cleaned Transactions", f"{KPIS['total_transactions']:,}", "Excl. Outliers: 24,254"],
            ["Total Net Revenue", f"INR {KPIS['total_net_revenue']:,.2f}", f"Excl. Outliers: INR {KPIS['total_net_revenue_excl_outliers']:,.2f}"],
            ["Total Quantity Sold", f"{KPIS['total_quantity_sold']:,} units", f"Excl. Outliers: {KPIS['total_quantity_excl_outliers']:,} units"],
            ["Total Discount Given", f"INR {KPIS['total_discount_amount']:,.2f}", f"Realized Rate: {KPIS['realized_discount_rate_pct']:.2f}%"],
            ["Avg Daily Revenue (Chain / Store-Day)", f"INR {KPIS['avg_daily_revenue_chain']:,.2f} / day", f"INR {KPIS['avg_daily_revenue_storeday']:,.2f} / store-day (2,190 days)"],
        ]
        draw_styled_table(
            fig, [0.05, 0.08, 0.90, 0.20],
            ["KPI Metric", "All Valid Sales", "Sensitivity / Scope Note"],
            kpi_rows,
            col_widths=[0.34, 0.28, 0.38]
        )
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_pdf_page(
            "Python Exploratory Data Analysis (Visualizations)",
            "Phase 2 Deliverable — Promotion Uplift & Monthly Trend Diagnostics",
            2, "Python Cleaning Report"
        )
        img1 = plt.imread(DIAGRAMS_DIR / "eda_promo_uplift.png")
        img2 = plt.imread(DIAGRAMS_DIR / "eda_monthly_trend.png")
        ax1 = fig.add_axes([0.06, 0.49, 0.88, 0.38])
        ax1.imshow(img1)
        ax1.axis("off")
        ax2 = fig.add_axes([0.06, 0.08, 0.88, 0.38])
        ax2.imshow(img2)
        ax2.axis("off")
        pdf.savefig(fig)
        plt.close(fig)
    print(f"Saved {out_path}")

def generate_data_quality_pdf():
    out_path = REPORTS_DIR / "data_quality_report.pdf"
    with PdfPages(out_path) as pdf:

        fig, ax = new_pdf_page(
            "Data Quality Audit Report",
            "Phase 6 Deliverable — Before vs After Data Quality Comparison (FY 2025)",
            1, "Data Quality Report"
        )
        draw_section_heading(ax, 0.05, 0.895, "1. Before vs After Data Quality Scorecard")
        score_rows = [
            ["Total Transaction Records", f"{AUDIT['raw_row_count']:,}", f"{AUDIT['cleaned_row_count']:,}", "-135 (-115 dups, -20 invalid)"],
            ["Unique Transaction IDs", f"{AUDIT['raw_unique_txn_ids']:,}", f"{AUDIT['cleaned_row_count']:,}", "100% Primary Key uniqueness"],
            ["Missing Product_Name Values", f"{AUDIT['missing_before'].get('Product_Name', 0)}", "0", "Imputed via products.csv"],
            ["Missing Unit_Price Values", f"{AUDIT['missing_before'].get('Unit_Price', 0)}", "0", "Imputed via Base_Unit_Price"],
            ["Missing Discount_Percentage", f"{AUDIT['missing_before'].get('Discount_Percentage', 0)}", "0", "Imputed via campaign/0%"],
            ["Non-ISO Date Formats", f"{AUDIT['mixed_date_format_rows']}", "0", "Standardized YYYY-MM-DD"],
            ["Category Casing/Space Errors", f"{AUDIT['category_casing_fixed']}", "0", "Trimmed & Title-Cased"],
            ["Discount_Flag Inconsistencies", f"{AUDIT['discount_flag_fixed_count']}", "0", "Aligned to Discount_Pct > 0"],
            ["Invalid Qty (<1) / Disc (>100%)", f"{AUDIT['quarantined_invalid_rows']}", "0", "Quarantined from FACT_SALES"],
            ["Pipe-Delimited Promo Overlaps", f"{AUDIT['overlapping_promo_tx_count']}", "0 (Resolved)", "Primary FK + Is_Overlapping_Promo"],
            ["Invalid Campaign Master Rows", "1 (PROMO-99)", "1 Flagged (Inactive)", "Excluded from uplift views"],
        ]
        draw_styled_table(
            fig, [0.05, 0.40, 0.90, 0.45],
            ["Quality Dimension", "Before Cleaning", "After Cleaning", "Resolution Action"],
            score_rows,
            col_widths=[0.30, 0.18, 0.18, 0.34]
        )

        ax_c = fig.add_axes([0.08, 0.09, 0.84, 0.28])
        labels = ["Date Format\nIssues", "Category\nCasing", "Overlap\nRows", "Discount Flag\nFixes", "Missing\nUnit_Price", "Missing\nProd_Name", "Duplicate\nRows", "Missing\nDisc %", "Invalid\nNumeric"]
        counts = [
            AUDIT["mixed_date_format_rows"], AUDIT["category_casing_fixed"], AUDIT["overlapping_promo_tx_count"],
            AUDIT["discount_flag_fixed_count"], AUDIT["missing_before"]["Unit_Price"], AUDIT["missing_before"]["Product_Name"],
            AUDIT["rows_removed_duplicates"], AUDIT["missing_before"]["Discount_Percentage"], AUDIT["quarantined_invalid_rows"]
        ]
        bars = ax_c.bar(labels, counts, color="#1565C0", alpha=0.88)
        for b, v in zip(bars, counts):
            ax_c.text(b.get_x() + b.get_width() / 2, v + 8, str(v), ha="center", fontsize=8, fontweight="bold")
        ax_c.set_title("Data Quality Issues Detected & Remediated by Category", fontsize=10.5, fontweight="bold")
        ax_c.tick_params(axis="x", labelsize=7.5)
        ax_c.set_ylim(0, max(counts) * 1.18)
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_pdf_page(
            "Data Quality Audit — Edge Cases Preserved for Auditing",
            "Phase 6 Deliverable — Zero-Sales Days, Statistical Outliers & Campaign Overlaps",
            2, "Data Quality Report"
        )
        draw_section_heading(ax, 0.05, 0.895, "2. Zero-Sales Store-Days Analysis (Calendar x Store Coverage)")
        z_txt = (
            f"Across 365 calendar days and 6 stores (2,190 expected store-days), {AUDIT['zero_sales_store_days']} "
            "store-days recorded zero transactions (0 chain-wide zero-sales days). Rather than deleting or ignoring "
            "these days, calendar cross-joins in both Python and Oracle (VW_DAILY_STORE_PERFORMANCE) preserve them in "
            "daily average denominators so store downtime or low-traffic closures are accurately reflected."
        )
        y = draw_wrapped_text(ax, 0.05, 0.868, z_txt)

        z_rows = [
            ["S06 — Jaipur Heritage Outlet", "6", "2025-02-03, 04-21, 07-14, 09-15, 09-16, 11-24"],
            ["S04 — Pune Central Avenue", "3", "2025-04-07, 2025-04-08, 2025-04-09 (Renovation)"],
            ["S05 — Hyderabad Jubilee Store", "2", "2025-03-04, 2025-09-29"],
            ["S02 — Delhi Metro Plaza", "1 (plus 1 natural/other)", "2025-08-25 (and S01/S03 verified)"],
        ]

        clean_df = pd.read_csv(DATASET_DIR / "cleaned_sales.csv")
        cal_df = pd.read_csv(DATASET_DIR / "calendar.csv")
        st_df = pd.read_csv(DATASET_DIR / "stores.csv")
        grid = pd.MultiIndex.from_product([cal_df["Full_Date"], st_df["Store_ID"]], names=["Date", "Store_ID"]).to_frame(index=False)
        tx_cnt = clean_df.groupby(["Date", "Store_ID"], as_index=False)["Transaction_ID"].count()
        z_merged = grid.merge(tx_cnt, on=["Date", "Store_ID"], how="left").fillna({"Transaction_ID": 0})
        z_only = z_merged[z_merged["Transaction_ID"] == 0].merge(st_df[["Store_ID", "Store_Name"]], on="Store_ID")
        z_tbl_rows = []
        for (sid, sname), grp in z_only.groupby(["Store_ID", "Store_Name"]):
            dts = "\n".join(textwrap.wrap(", ".join(sorted(grp["Date"].tolist())), width=44))
            z_tbl_rows.append([f"{sid} — {sname}", str(len(grp)), dts])

        tbl_z = draw_styled_table(
            fig, [0.05, 0.56, 0.90, 0.19],
            ["Store", "Zero-Sales Days", "Exact Calendar Dates"],
            z_tbl_rows,
            col_widths=[0.30, 0.16, 0.54]
        )
        tbl_z.scale(1, 1.45)

        draw_section_heading(ax, 0.05, 0.53, "3. Statistical Outlier Identification & Sensitivity")
        o_txt = (
            f"Using category-level IQR upper fences (Q3 + 1.5*IQR) combined with Z-score > 3.0 on Net_Revenue, "
            f"{AUDIT['outlier_tx_count']} high-volume B2B/bulk transactions totaling INR {AUDIT['outlier_revenue']:,.2f} "
            "(8.35% of total net revenue) were flagged with Is_Outlier = 1 and preserved. Removing them changes "
            f"total net revenue from INR {KPIS['total_net_revenue']:,.2f} to INR {KPIS['total_net_revenue_excl_outliers']:,.2f}."
        )
        y = draw_wrapped_text(ax, 0.05, 0.503, o_txt)

        cat_o = clean_df.groupby("Category").agg(
            Total_Tx=("Transaction_ID", "count"),
            Outliers=("Is_Outlier", "sum"),
            Outlier_Rev=("Net_Revenue", lambda s: s[clean_df.loc[s.index, "Is_Outlier"] == 1].sum()),
            Total_Rev=("Net_Revenue", "sum"),
        ).reset_index()
        o_rows = [
            [r["Category"], f"{r['Total_Tx']:,}", f"{int(r['Outliers'])}", f"INR {r['Outlier_Rev']:,.2f}", f"INR {r['Total_Rev'] - r['Outlier_Rev']:,.2f}"]
            for _, r in cat_o.iterrows()
        ]
        draw_styled_table(
            fig, [0.05, 0.25, 0.90, 0.16],
            ["Category", "Valid Tx", "Outliers", "Outlier Revenue", "Revenue Excl. Outliers"],
            o_rows,
            col_widths=[0.20, 0.14, 0.12, 0.27, 0.27]
        )

        draw_section_heading(ax, 0.05, 0.24, "4. Overlapping Promotions & Invalid Campaign Audit")
        ovl_txt = (
            f"Date-range overlap check detected 1 active overlap: PROMO-05 (Jun 12-25) and PROMO-06 (Jun 18-30) "
            f"overlap for 8 days (Jun 18-25). All {AUDIT['overlapping_promo_tx_count']} Electronics transactions in this "
            "window were deterministically attributed to PROMO-06 (primary key) with Is_Overlapping_Promo = 1, preventing "
            "double-counting. Separately, PROMO-99 (Winter Draft Campaign) was flagged inactive due to missing End_Date."
        )
        draw_wrapped_text(ax, 0.05, 0.213, ovl_txt)
        pdf.savefig(fig)
        plt.close(fig)
    print(f"Saved {out_path}")

def generate_business_insights_pdf():
    out_path = REPORTS_DIR / "business_insights.pdf"
    with PdfPages(out_path) as pdf:

        fig, ax = new_pdf_page(
            "Business Insights & Strategic Recommendations",
            "Phase 7 Deliverable — Evidence-Based Findings from Validated FY 2025 Results",
            1, "Business Insights Report"
        )
        draw_section_heading(ax, 0.05, 0.895, "Executive Performance Snapshot")
        exec_txt = (
            f"Across FY 2025, the 6-store retail network generated INR {KPIS['total_net_revenue']:,.2f} in net revenue "
            f"across {KPIS['total_transactions']:,} transactions ({KPIS['total_quantity_sold']:,} units), offering "
            f"INR {KPIS['total_discount_amount']:,.2f} in discounts (realized rate {KPIS['realized_discount_rate_pct']:.2f}%). "
            "Promotional transactions accounted for 20.14% of net revenue (INR 22.08M) and 25.27% of unit volume (11,269 units)."
        )
        y = draw_wrapped_text(ax, 0.05, 0.868, exec_txt)

        draw_section_heading(ax, 0.05, y - 0.015, "Key Business Questions & Evidence-Based Answers")
        q1_4 = (
            "Q1. Which promotion generated the highest revenue uplift?\n"
            "Gadget Bonanza (PROMO-06, 19.21% avg discount, Electronics) achieved the highest uplift at +157.03% daily "
            "revenue uplift (INR 256,531/day vs INR 99,805/day baseline) and +183.65% quantity uplift (+141.98% excl. outliers). "
            "Tech Flash Week (PROMO-02, 14.96% discount) ranked second at +111.41% revenue uplift (+150.26% quantity uplift).\n\n"
            "Q2. Which promotion performed the worst?\n"
            "Deep Summer Blowout (PROMO-04, 44.90% avg discount, Apparel & Home) performed worst with -10.13% revenue "
            "uplift (INR 117,089/day vs INR 130,289/day baseline) despite +68.45% quantity uplift. Mid-Year Mega Event (PROMO-05) "
            "showed -0.77% attributed uplift because its Electronics revenue during Jun 18-25 shifted to overlapping PROMO-06.\n\n"
            "Q3. Do higher discounts always generate higher sales?\n"
            "No. Moderate discounts (11%-20%) maximized both transaction basket value (INR 4,503/tx, 2.13 units/tx) and "
            "gross profit (INR 4.11M, 27.9% margin). Deep discounts (>30%, PROMO-04 at ~45%) slashed net revenue per transaction "
            "to INR 2,797/tx and compressed gross margin to just 5.50% (INR 90,109 profit on INR 1.64M revenue).\n\n"
            "Q4. Which product category responds best to discounts?\n"
            "Electronics responded strongest (+82.99% targeted promo daily revenue lift; +128.21% quantity lift), followed by "
            "Apparel (+48.48% rev lift) and Groceries (+45.47% rev lift). Home & Kitchen showed the lowest lift (+34.58%)."
        )
        draw_wrapped_text(ax, 0.05, y - 0.045, q1_4, width=92, fontsize=9.0, line_height=0.0162)
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_pdf_page(
            "Business Insights — Store Impact, Overlaps & Strategy",
            "Phase 7 Deliverable — Questions 5-8 & Actionable Recommendations",
            2, "Business Insights Report"
        )
        q5_8 = (
            "Q5. Which store benefits most from promotional campaigns?\n"
            "Mumbai Flagship Mall (S01) benefited most across all measures: highest promotional share (21.51%), highest "
            "promo-day vs pure non-promo-day revenue lift (+41.74%, INR 81,759/day vs INR 57,682/day), and highest mean "
            "campaign uplift (+112.02%). Delhi Metro Plaza (S02) ranked second on promo-day lift (+38.67%).\n\n"
            "Q6. What is the impact of overlapping promotions?\n"
            f"PROMO-05 (Jun 12-25) and PROMO-06 (Jun 18-30) overlapped for 8 days (212 Electronics transactions, INR 1,983,120). "
            f"During its isolated days (Jun 12-17), PROMO-05 averaged INR {OVL['promo05_isolated_daily_rev']:,.2f}/day; during "
            f"overlap (Jun 18-25), PROMO-05 attributed revenue fell to INR {OVL['promo05_overlap_daily_rev']:,.2f}/day while "
            f"PROMO-06 captured INR {OVL['promo06_overlap_daily_rev']:,.2f}/day (combined INR {OVL['combined_overlap_window_daily_rev']:,.2f}/day). "
            "Without deterministic single-campaign attribution, naive reporting would double-count INR 1.98M.\n\n"
            "Q7. Do sales remain higher after a promotion ends?\n"
            "Post-promo trajectories diverge by category: Monsoon Grocery Saver (PROMO-07) saw a -10.60% post-promo dip "
            "(INR 21,140 vs 23,646/day) and Tech Flash Week (PROMO-02) dipped -11.40% due to demand pull-forward. Conversely, "
            "Festive Diwali (PROMO-08, +11.04%) and New Year Clearance (PROMO-01, +20.99%) retained positive post-promo momentum.\n\n"
            "Q8. Which promotional strategy should the business prefer?\n"
            "Prioritize targeted 15%-20% category flash campaigns on elastic Electronics & Apparel in Flagship/Highstreet "
            "stores (Mumbai S01, Delhi S02), enforce non-overlapping campaign calendars, cap markdowns at 25% unless liquidating "
            "dead stock, and replace blanket deep discounts with bundled offers."
        )
        y = draw_wrapped_text(ax, 0.05, 0.895, q5_8, width=92, fontsize=9.0, line_height=0.0162)

        draw_section_heading(ax, 0.05, y - 0.015, "Campaign Uplift & Before/During/After Summary Table")
        u_rows = [
            [
                r["Promotion_ID"], r["Promotion_Name"], f"{r['Avg_Discount_Pct']:.1f}%",
                f"INR {r['Promo_Daily_Rev']:,.0f}", f"INR {r['Base_Daily_Rev']:,.0f}",
                f"{r['Revenue_Uplift_Pct']:+.1f}%", f"{r['Quantity_Uplift_Pct']:+.1f}%",
                f"{b['Post_vs_Pre_Rev_Pct']:+.1f}%"
            ]
            for (_, r), (_, b) in zip(UPLIFT.iterrows(), BDA.iterrows())
        ]
        draw_styled_table(
            fig, [0.05, 0.14, 0.90, 0.25],
            ["ID", "Campaign", "Avg Disc", "Promo/Day", "Base/Day", "Rev Uplift", "Qty Uplift", "Post vs Pre"],
            u_rows,
            col_widths=[0.10, 0.24, 0.09, 0.12, 0.12, 0.11, 0.11, 0.11]
        )

        lim = (
            "Analytical Caveat: Observational pre/post baselines capture association rather than strict randomized causation; "
            "seasonal trends (e.g., October Diwali ramp-up) contribute alongside promotional pricing."
        )
        draw_wrapped_text(ax, 0.05, 0.10, lim, width=94, fontsize=8.3, color="#475569")
        pdf.savefig(fig)
        plt.close(fig)

        fig, ax = new_pdf_page(
            "Business Insights — Visual Evidence",
            "Phase 7 Deliverable — Before/During/After & Discount Tier Effectiveness",
            3, "Business Insights Report"
        )
        img1 = plt.imread(DIAGRAMS_DIR / "eda_before_during_after.png")
        img2 = plt.imread(DIAGRAMS_DIR / "eda_discount_effectiveness.png")
        ax1 = fig.add_axes([0.06, 0.49, 0.88, 0.38])
        ax1.imshow(img1)
        ax1.axis("off")
        ax2 = fig.add_axes([0.06, 0.08, 0.88, 0.38])
        ax2.imshow(img2)
        ax2.axis("off")
        pdf.savefig(fig)
        plt.close(fig)
    print(f"Saved {out_path}")

if __name__ == "__main__":
    generate_star_schema()
    generate_dashboard_preview()
    generate_cleaning_report_pdf()
    generate_data_quality_pdf()
    generate_business_insights_pdf()
