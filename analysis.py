import numpy as np
import streamlit as st
import pandas as pd
import plotly.express as px
import traceback

#with open("neon_style.css") as f:
  #  st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# ---------------------- STANDARD COLUMN MAPPING ----------------------
STANDARD_COLUMNS = {
    "sales": ["sales", "revenue", "sale amount", "total sales", "net sales", "amount", "turnover"],
    "date": ["date", "order date", "invoice date", "transaction date", "sale date"],
    "quantity": ["quantity", "qty", "units", "units sold", "quantity sold"],
    "profit": ["profit", "net profit", "margin", "earnings"],
    "product": ["product", "product name", "item", "item name"],
    "category": ["category", "segment", "type", "group"],
    "region": ["region", "state", "city", "location", "country"],
    "customer": ["customer", "customer name", "client", "buyer"],
    "salesperson": ["salesperson", "rep", "agent", "employee"],
    "discount": ["discount", "offer", "promo"],
    "cost": ["cost", "cogs", "purchase cost"],
    "payment_mode": ["payment mode", "payment type", "payment"],
    "order_id": ["order id", "invoice no", "order number", "transaction id"]
}

# ---------------------- HELPER FUNCTIONS ----------------------
def normalize(col: str) -> str:
    """Convert column names to lowercase and remove non-alphanumeric characters."""
    if not isinstance(col, str):
        return ""
    return ''.join(char.lower() for char in col if char.isalnum())

def detect_standard_column(col: str):
    """Return the standard name if column matches known variants."""
    col_norm = normalize(col)
    for std, variants in STANDARD_COLUMNS.items():
        for var in variants:
            if normalize(var) in col_norm or col_norm in normalize(var):
                return std
    return None

def safe_groupby_sum(df, group_col, agg_col):
    """Safe wrapper for groupby sum returning empty DataFrame on failure."""
    try:
        return df.groupby(group_col)[agg_col].sum().reset_index()
    except Exception:
        return pd.DataFrame(columns=[group_col, agg_col])

# ---------------------- SETUP ----------------------
st.set_page_config(page_title="Bizlytics Analysis Report", layout="wide")

import webbrowser
col1, col2 = st.columns([2, 1])
with col1:
    st.title("📊 Bizlytics Analysis Report")
    st.markdown("")

with col2:
    st.markdown("")
    if st.button("Home Page"):
        webbrowser.open("http://localhost/Bizlytics/templates/home.html")

st.markdown("This Report uses defensive error handling, So this won't crash on messy data.")

errors = []  # collect error messages to show at the end

# ---------------------- LOAD DATA ----------------------
# Adjust path if needed - this was your previous path. We try multiple fallbacks.
data_path_candidates = [
    "cleaned_analysis.xlsx",
    "uploads/analysis.xlsx",
    "uploads/analysis.csv",
    "analysis.xlsx",
    r"E:\xampp\htdocs\Bizlytics\uploads\processed_dashboard.xlsx"
]

df = None
loaded_path = None
for path in data_path_candidates:
    try:
        if path.endswith(".csv"):
            tmp = pd.read_csv(path)
        else:
            tmp = pd.read_excel(path)
        df = tmp.copy()
        loaded_path = path
        break
    except Exception:
        continue

if df is None:
    # If not found in candidates, allow user to upload
    st.warning("No default dataset found. Please upload a file (CSV or XLSX).")
    uploaded_file = st.file_uploader("Upload analysis file", type=["csv", "xlsx"])
    if uploaded_file is not None:
        try:
            if uploaded_file.name.lower().endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            loaded_path = f"uploaded:{uploaded_file.name}"
        except Exception as e:
            st.error(f"Failed to read uploaded file: {e}")
            st.stop()

if df is None:
    st.error("No data loaded. Exiting dashboard.")
    st.stop()
else:
    st.info(f"Loaded data from: {loaded_path} (rows: {len(df)}, columns: {len(df.columns)})")

# Work on a copy
df = df.copy()

# ---------------------- STEP 1: STANDARDIZE COLUMN NAMES  ----------------------
try:
    rename_map = {}
    for col in list(df.columns):
        try:
            std_col = detect_standard_column(col)
            if std_col:
                
                if std_col not in rename_map.values():
                    rename_map[col] = std_col
        except Exception as e:
            
            errors.append(f"Column detection error for '{col}': {e}") 
    if rename_map:
        df.rename(columns=rename_map, inplace=True)
    st.success("Column standardization completed.")
except Exception as e:
    tb = traceback.format_exc()
    errors.append(f"Column standardization failed: {e}\n{tb}")
    st.warning("Column standardization failed; continuing with original column names.")

# Remove duplicate columns safely (keep first)
try:
    df = df.loc[:, ~df.columns.duplicated()]
except Exception as e:
    errors.append(f"Removing duplicate columns failed: {e}")

# ---------------------- STEP 2: DATA CLEANING (SAFE) ----------------------
# A) Clean Date Column
if "date" in df.columns:
    try:
        df["date"] = pd.to_datetime(df["date"].astype(str), errors="coerce")
        before = len(df)
        df = df.dropna(subset=["date"])
        after = len(df)
        # keep reasonable date range
        df = df[(df["date"] >= pd.Timestamp("2000-01-01")) & (df["date"] <= pd.Timestamp.today())]
        st.info(f"Date parsing done. Dropped {before - after} rows with invalid dates.")
    except Exception as e:
        errors.append(f"Date cleaning failed: {e}")
        st.warning("Date cleaning encountered problems; date-based charts may be incomplete.")
else:
    st.info("No 'date' column found; skipping date cleaning.")

# B) Clean Numeric Columns
numeric_cols = ["sales", "cost", "profit", "discount", "quantity"]
for col in numeric_cols:
    if col in df.columns:
        try:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            
            try:
                if not df[col].isna().all():
                    df = df[df[col].isna() | (df[col] >= 0)]
            except Exception:
                pass

            
            try:
                med = df[col].median(skipna=True)
                if np.isfinite(med):
                    df[col].fillna(med, inplace=True)
            except Exception:
                pass
        except Exception as e:
            errors.append(f"Numeric cleaning failed for '{col}': {e}")
            st.warning(f"Could not fully clean numeric column '{col}'. Some KPIs may be affected.")

# C) Clean Text Columns
text_cols = ["product", "category", "region", "customer", "salesperson", "payment_mode"]
for col in text_cols:
    if col in df.columns:
        try:
            df[col] = df[col].astype(str).str.strip().str.title()
            df[col].replace(["", "Nan", "None", "0", "nan"], "Unknown", inplace=True)
        except Exception as e:
            errors.append(f"Text cleaning failed for '{col}': {e}")

# D) Clean Order ID
if "order_id" in df.columns:
    try:
        df = df.dropna(subset=["order_id"])
        df = df[df["order_id"].astype(str).str.strip() != ""]
    except Exception as e:
        errors.append(f"Order ID cleaning failed: {e}")

# E) Extract time-based features (safe)
if "date" in df.columns:
    try:
        df["year"] = df["date"].dt.year
        df["month"] = df["date"].dt.month
        df["quarter"] = df["date"].dt.quarter
        
        try:
            df["week"] = df["date"].dt.isocalendar().week
        except Exception:
            df["week"] = df["date"].dt.week  
        df["day_name"] = df["date"].dt.day_name()
    except Exception as e:
        errors.append(f"Time feature extraction failed: {e}")

# F) Derived Calculated Columns 
try:
    if "quantity" in df.columns and "cost" in df.columns:
        df["total_cost"] = df["quantity"] * df["cost"]
except Exception as e:
    errors.append(f"total_cost calculation failed: {e}")

try:
    if "sales" in df.columns and "cost" in df.columns:
        df["gross_margin"] = df["sales"] - df["cost"]
except Exception as e:
    errors.append(f"gross_margin calculation failed: {e}")

try:
    if "sales" in df.columns and "discount" in df.columns:
        df["discount_percent"] = (df["discount"] / df["sales"]) * 100
except Exception as e:
    errors.append(f"discount_percent calculation failed: {e}")

try:
    if "sales" in df.columns and "profit" in df.columns:
        df["profit_margin_percent"] = (df["profit"] / df["sales"]) * 100
except Exception as e:
    errors.append(f"profit_margin_percent calculation failed: {e}")

# G) Further clean region column
if "region" in df.columns:
    try:
        df["region"] = df["region"].str.replace(r"[^a-zA-Z\s]", "", regex=True).str.strip().str.title()
    except Exception as e:
        errors.append(f"Region normalization failed: {e}")

# H) Remove duplicate rows
try:
    before = len(df)
    df.drop_duplicates(inplace=True)
    after = len(df)
    if before != after:
        st.info(f"Removed {before-after} duplicate rows.")
except Exception as e:
    errors.append(f"Duplicate removal failed: {e}")

# Save cleaned file 
try:
    df.to_excel("dashboard_analysis.xlsx", index=False)
except Exception as e:
    errors.append(f"Saving cleaned file failed: {e}")

# ---------------------- STREAMLIT DASHBOARD ----------------------
# Sales Analysis
st.markdown("## Sales Analysis")
with st.container():
    st.subheader("Key Sales Metrics")
    col1, col2, col3 = st.columns(3)
# Total Sales
    try:
        total_sales = float(df["sales"].sum()) if "sales" in df.columns else 0.0
        col1.metric("💰 Total Sales", f"{total_sales:,.2f}")
    except Exception as e:
        errors.append(f"Total Sales KPI failed: {e}")
        st.warning(f"Total Sales KPI failed: {e}")

# Average Sales per Order
    try:
        if {"sales", "order_id"}.issubset(df.columns):
            avg_order_value = df.groupby("order_id")["sales"].sum().mean()
            avg_order_value = float(avg_order_value) if np.isfinite(avg_order_value) else 0.0
        else:
            avg_order_value = 0.0
        col2.metric("📦 Avg Sales per Order", f"{avg_order_value:,.2f}")
    except Exception as e:
        errors.append(f"Avg Sales per Order failed: {e}")
        st.warning(f"Avg Sales per Order failed: {e}")

# Total Orders
    try:
        total_orders = int(df["order_id"].nunique()) if "order_id" in df.columns else 0
        col3.metric("🧾 Total Orders", total_orders)
    except Exception as e:
        errors.append(f"Total Orders KPI failed: {e}")
        st.warning(f"Total Orders KPI failed: {e}")

# Top Products by Sales
with st.expander("Top 5 Products by Sales"):
    try:
        if {"product", "sales"}.issubset(df.columns):
            top_products = df.groupby("product")["sales"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_products, x="product", y="sales", text="sales", title="Top 5 Products by Sales", color="sales")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: product or sales.")
    except Exception as e:
        errors.append(f"Top Products chart failed: {e}")
        st.warning("Top Products chart could not be generated.")

# Sales Trend Over Time
with st.expander("Sales Trend Over Time"):
    try:
        if {"date", "sales"}.issubset(df.columns):
            sales_trend = df.groupby("date")["sales"].sum().reset_index()
            fig = px.line(sales_trend, x="date", y="sales", title="Sales Trend Over Time", markers=True)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or sales.")
    except Exception as e:
        errors.append(f"Sales trend chart failed: {e}")
        st.warning("Sales trend chart could not be generated.")

# Sales by Region
with st.expander("Sales by Region"):
    try:
        if {"region", "sales"}.issubset(df.columns):
            sales_by_region = df.groupby("region")["sales"].sum().sort_values(ascending=False).reset_index()
            fig = px.bar(sales_by_region, x="region", y="sales", text="sales", title="Sales by Region", color="sales")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: region or sales.")
    except Exception as e:
        errors.append(f"Sales by region chart failed: {e}")
        st.warning("Sales by region chart could not be generated.")

with st.expander("Summary & Explanation", expanded=False):
    st.markdown("""
    **Total Sales:** Sum of all order sales. Shows total revenue.  
    **Average Sales per Order (AOV):** Total sales ÷ Number of orders. Average revenue per order.  
    **Top Products:** Products contributing most to sales.  
    **Sales Trend:** How sales change over time (peaks & dips).  
    **Sales by Region:** Compare revenue across regions.
    """)

# ---------------------- Profitability Analysis ----------------------
st.markdown("---")
st.subheader("💹 Profitability Analysis")
with st.container():
    col1, col2, col3, col4 = st.columns(4)
    try:
        total_profit = float(df["profit"].sum()) if "profit" in df.columns else 0.0
        col1.metric("💰 Total Profit", f"{total_profit:,.2f}")
    except Exception as e:
        errors.append(f"Total Profit KPI failed: {e}")
        st.warning(f"Total Profit KPI failed: {e}")

    try:
        if {"profit", "order_id"}.issubset(df.columns):
            avg_profit_order = df.groupby("order_id")["profit"].sum().mean()
            avg_profit_order = float(avg_profit_order) if np.isfinite(avg_profit_order) else 0.0
        else:
            avg_profit_order = 0.0
        col2.metric("📦 Avg Profit per Order", f"{avg_profit_order:,.2f}")
    except Exception as e:
        errors.append(f"Avg Profit per Order KPI failed: {e}")
        st.warning(f"Avg Profit per Order KPI failed: {e}")

    try:
        total_sales_kpi = float(df["sales"].sum()) if "sales" in df.columns else 0.0
        col3.metric("💵 Total Sales", f"{total_sales_kpi:,.2f}")
    except Exception as e:
        errors.append(f"Total Sales KPI in Profitability failed: {e}")
        st.warning(f"Total Sales KPI in Profitability failed: {e}")

    try:
        profit_margin = (total_profit / total_sales_kpi) * 100 if total_sales_kpi else 0.0
        col4.metric("📊 Profit Margin %", f"{profit_margin:.2f}%")
    except Exception as e:
        errors.append(f"Profit margin KPI failed: {e}")
        st.warning(f"Profit margin KPI failed: {e}")

# Profit by Top Products
with st.expander("Profit by Top 5 Products"):
    try:
        if {"product", "profit"}.issubset(df.columns):
            top_profit_products = df.groupby("product")["profit"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_profit_products, x="product", y="profit", text="profit", title="Top 5 Products by Profit", color="profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: product or profit.")
    except Exception as e:
        errors.append(f"Profit by product chart failed: {e}")
        st.warning("Profit by product chart could not be generated.")

# Profit vs Sales scatter
with st.expander("Profit vs Sales per Product"):
    try:
        if {"product", "sales", "profit"}.issubset(df.columns):
            product_summary = df.groupby("product")[["sales", "profit"]].sum().reset_index()
            fig = px.scatter(product_summary, x="sales", y="profit", size="profit", color="profit",
                             hover_data=["product"], title="Profit vs Sales per Product")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing for Profit vs Sales.")
    except Exception as e:
        errors.append(f"Profit vs Sales scatter failed: {e}")
        st.warning("Profit vs Sales scatter could not be generated.")

# Profit trend
with st.expander("Profit Trend Over Time"):
    try:
        if {"date", "profit"}.issubset(df.columns):
            profit_trend = df.groupby("date")["profit"].sum().reset_index()
            fig = px.line(profit_trend, x="date", y="profit", markers=True, title="Profit Trend Over Time")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or profit.")
    except Exception as e:
        errors.append(f"Profit trend chart failed: {e}")
        st.warning("Profit trend chart could not be generated.")

# Profit by region
with st.expander("Profit by Region"):
    try:
        if {"region", "profit"}.issubset(df.columns):
            profit_region = df.groupby("region")["profit"].sum().sort_values(ascending=False).reset_index()
            fig = px.bar(profit_region, x="region", y="profit", text="profit", title="Profit by Region", color="profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: region or profit.")
    except Exception as e:
        errors.append(f"Profit by region chart failed: {e}")
        st.warning("Profit by region chart could not be generated.")

with st.expander("Summary & Explanation", expanded=False):
    st.markdown("""
    **Total Profit:** Sum of all profits. Shows overall earnings.  
    **Average Profit per Order:** Total profit ÷ Number of orders. Indicates profit per order.  
    **Profit Margin %:** (Total profit ÷ Total sales) × 100. Efficiency of revenue conversion into profit.  
    **Profit by Product:** Products that contribute most to profit.  
    **Profit vs Sales:** Highlights products with high sales but low profit.  
    **Profit Trend:** Profit changes over time, peaks & dips.  
    **Profit by Region:** Identify most profitable regions.
    """)

# ---------------------- Customer Analysis ----------------------
st.markdown("---")
st.subheader("👥 Customer Analysis")

col1, col2, col3, col4 = st.columns(4)
try:
    total_customers = df["customer"].nunique() if "customer" in df.columns else 0
    col1.metric("Total Customers", total_customers)
except Exception as e:
    errors.append(f"Total Customers KPI failed: {e}")
    st.warning(f"Total Customers KPI failed: {e}")

try:
    avg_sales_cust = df.groupby("customer")["sales"].sum().mean() if {"customer","sales"}.issubset(df.columns) else 0
    avg_sales_cust = float(avg_sales_cust) if np.isfinite(avg_sales_cust) else 0.0
    col2.metric("Avg Sales per Customer", f"{avg_sales_cust:,.2f}")
except Exception as e:
    errors.append(f"Avg Sales per Customer KPI failed: {e}")
    st.warning(f"Avg Sales per Customer KPI failed: {e}")

try:
    avg_profit_cust = df.groupby("customer")["profit"].sum().mean() if {"customer","profit"}.issubset(df.columns) else 0
    avg_profit_cust = float(avg_profit_cust) if np.isfinite(avg_profit_cust) else 0.0
    col3.metric("Avg Profit per Customer", f"{avg_profit_cust:,.2f}")
except Exception as e:
    errors.append(f"Avg Profit per Customer KPI failed: {e}")
    st.warning(f"Avg Profit per Customer KPI failed: {e}")

try:
    total_orders_cust = df.groupby("customer")["order_id"].nunique().sum() if {"customer","order_id"}.issubset(df.columns) else 0
    col4.metric("Total Orders", total_orders_cust)
except Exception as e:
    errors.append(f"Total Orders per Customer KPI failed: {e}")
    st.warning(f"Total Orders per Customer KPI failed: {e}")

# Top customers by sales
with st.expander("Top 5 Customers by Sales"):
    try:
        if {"customer","sales"}.issubset(df.columns):
            top_sales_cust = df.groupby("customer")["sales"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_sales_cust, x="customer", y="sales", text="sales", title="Top 5 Customers by Sales", color="sales")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: customer or sales.")
    except Exception as e:
        errors.append(f"Top customers by sales chart failed: {e}")
        st.warning("Top customers by sales chart could not be generated.")

# Top customers by profit
with st.expander("Top 5 Customers by Profit"):
    try:
        if {"customer","profit"}.issubset(df.columns):
            top_profit_cust = df.groupby("customer")["profit"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_profit_cust, x="customer", y="profit", text="profit", title="Top 5 Customers by Profit", color="profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: customer or profit.")
    except Exception as e:
        errors.append(f"Top customers by profit chart failed: {e}")
        st.warning("Top customers by profit chart could not be generated.")

# Customer segmentation
with st.expander("Customer Segmentation (Sales-based)"):
    try:
        if {"customer", "sales"}.issubset(df.columns):
            cust_sales = df.groupby("customer", as_index=False)["sales"].sum()
            cust_sales["sales"] = pd.to_numeric(cust_sales["sales"], errors="coerce")
            cust_sales = cust_sales.dropna(subset=["sales"])
            if cust_sales.empty:
                st.warning("No valid sales data to segment.")
            else:
                s_min = cust_sales["sales"].min()
                s_max = cust_sales["sales"].max()
                title = "Customer Segments"
                if s_min == s_max:
                    cust_sales["Segment"] = pd.Categorical(["Uniform"] * len(cust_sales), categories=["Uniform"])
                    title = "Customer Segments (Uniform sales)"
                else:
                    try:
                        seg = pd.qcut(cust_sales["sales"], q=3, labels=["Low-Value","Medium-Value","High-Value"], duplicates="drop")
                        if getattr(seg, "cat", None) and seg.cat.categories.size < 3:
                            edges = np.linspace(s_min, s_max, num=4)
                            cust_sales["Segment"] = pd.cut(cust_sales["sales"], bins=edges, labels=["Low-Value","Medium-Value","High-Value"][:len(edges)-1], include_lowest=True)
                            title = "Customer Segments (Equal-width fallback)"
                        else:
                            cust_sales["Segment"] = seg
                            title = "Customer Segments (Quantile-based)"
                    except Exception:
                        edges = np.linspace(s_min, s_max, num=4)
                        cust_sales["Segment"] = pd.cut(cust_sales["sales"], bins=edges, labels=["Low-Value","Medium-Value","High-Value"], include_lowest=True)
                        title = "Customer Segments (Fallback)"
                segment_count = cust_sales["Segment"].value_counts(dropna=False).reset_index()
                segment_count.columns = ["Segment", "Count"]
                fig = px.pie(segment_count, names="Segment", values="Count", title=title)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Required columns missing: 'customer' and 'sales'.")
    except Exception as e:
        errors.append(f"Customer segmentation failed: {e}")
        st.warning("Customer segmentation could not be generated.")

# Orders per customer
with st.expander("Orders per Customer"):
    try:
        if {"customer","order_id"}.issubset(df.columns):
            orders_per_cust = df.groupby("customer")["order_id"].nunique().sort_values(ascending=False).head(10).reset_index()
            orders_per_cust.columns = ["Customer", "Orders"]
            fig = px.bar(orders_per_cust, x="Customer", y="Orders", text="Orders", title="Top 10 Customers by Orders", color="Orders")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: customer or order_id")
    except Exception as e:
        errors.append(f"Orders per customer chart failed: {e}")
        st.warning("Orders per customer chart could not be generated.")

with st.expander("Summary & Explanation", expanded=False):
    st.markdown("""
    - **Top Customers by Sales:** Identifies which customers generate the most revenue.  
    - **Top Customers by Profit:** Shows customers who contribute most to profits.  
    - **Customer Segmentation:** Classifies customers into Low, Medium, and High-value based on total sales.  
    - **Average Sales/Profit per Customer:** Helps understand customer value per transaction.  
    - **Number of Orders per Customer:** Shows how engaged each customer is with your business.
    """)

# ---------------------- Product & Category Analysis ----------------------
st.markdown("---")
st.subheader("📦 Product & Category Analysis")
col1, col2, col3, col4 = st.columns(4)
try:
    total_products = df["product"].nunique() if "product" in df.columns else 0
    col1.metric("Total Products", total_products)
except Exception as e:
    errors.append(f"Total products KPI failed: {e}")
    st.warning(f"Total products KPI failed: {e}")

try:
    total_categories = df["category"].nunique() if "category" in df.columns else 0
    col2.metric("Total Categories", total_categories)
except Exception as e:
    errors.append(f"Total categories KPI failed: {e}")
    st.warning(f"Total categories KPI failed: {e}")

try:
    top_product_sales = df.groupby("product")["sales"].sum().max() if {"product","sales"}.issubset(df.columns) else 0
    col3.metric("Top Product Sales", f"{top_product_sales:,.2f}")
except Exception as e:
    errors.append(f"Top product sales KPI failed: {e}")
    st.warning(f"Top product sales KPI failed: {e}")

try:
    top_category_sales = df.groupby("category")["sales"].sum().max() if {"category","sales"}.issubset(df.columns) else 0
    col4.metric("Top Category Sales", f"{top_category_sales:,.2f}")
except Exception as e:
    errors.append(f"Top category sales KPI failed: {e}")
    st.warning(f"Top category sales KPI failed: {e}")

# Charts 
with st.expander("Top 5 Products by Sales"):
    try:
        if {"product","sales"}.issubset(df.columns):
            top_sales_prod = df.groupby("product")["sales"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_sales_prod, x="product", y="sales", text="sales", title="Top 5 Products by Sales", color="sales")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: product or sales.")
    except Exception as e:
        errors.append(f"Top products by sales chart failed: {e}")
        st.warning("Top products by sales chart could not be generated.")

with st.expander("Top 5 Products by Profit"):
    try:
        if {"product","profit"}.issubset(df.columns):
            top_profit_prod = df.groupby("product")["profit"].sum().sort_values(ascending=False).head(5).reset_index()
            fig = px.bar(top_profit_prod, x="product", y="profit", text="profit", title="Top 5 Products by Profit", color="profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: product or profit.")
    except Exception as e:
        errors.append(f"Top products by profit chart failed: {e}")
        st.warning("Top products by profit chart could not be generated.")

with st.expander("Category-wise Sales"):
    try:
        if {"category","sales"}.issubset(df.columns):
            category_sales = df.groupby("category")["sales"].sum().reset_index()
            fig = px.bar(category_sales, x="category", y="sales", text="sales", title="Sales by Category", color="sales")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: category or sales.")
    except Exception as e:
        errors.append(f"Category-wise sales chart failed: {e}")
        st.warning("Category-wise sales chart could not be generated.")

with st.expander("Category-wise Profit"):
    try:
        if {"category","profit"}.issubset(df.columns):
            category_profit = df.groupby("category")["profit"].sum().reset_index()
            fig = px.bar(category_profit, x="category", y="profit", text="profit", title="Profit by Category", color="profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: category or profit.")
    except Exception as e:
        errors.append(f"Category-wise profit chart failed: {e}")
        st.warning("Category-wise profit chart could not be generated.")

with st.expander("Products with High Discounts"):
    try:
        if {"product","discount"}.issubset(df.columns):
            high_discount = df.groupby("product")["discount"].mean().sort_values(ascending=False).head(10).reset_index()
            fig = px.bar(high_discount, x="product", y="discount", text="discount", title="Top 10 Products by Average Discount", color="discount")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: product or discount.")
    except Exception as e:
        errors.append(f"Products with high discounts chart failed: {e}")
        st.warning("Products with high discounts chart could not be generated.")

with st.expander("Summary & Explanation", expanded=False):
    st.markdown(""" 
    - **Top Products by Sales/Profit:** Identify products generating most revenue/profit.  
    - **Category-wise Sales/Profit:** Understand which product categories perform best.  
    - **Products with High Discounts:** Highlights heavily discounted products, may affect profit margins.
    """)

# ---------------------- Trend / Time-based Analysis ----------------------
st.markdown("---")
st.subheader("📈 Trend & Time-based Analysis")

col1, col2, col3, col4 = st.columns(4)
try:
    total_sales = float(df["sales"].sum()) if "sales" in df.columns else 0.0
    col1.metric("Total Sales", f"{total_sales:,.2f}")
except Exception as e:
    errors.append(f"Trend KPI total sales failed: {e}")
    st.warning(f"Trend KPI total sales failed: {e}")

try:
    total_profit = float(df["profit"].sum()) if "profit" in df.columns else 0.0
    col2.metric("Total Profit", f"{total_profit:,.2f}")
except Exception as e:
    errors.append(f"Trend KPI total profit failed: {e}")
    st.warning(f"Trend KPI total profit failed: {e}")

try:
    total_orders = int(df["order_id"].nunique()) if "order_id" in df.columns else 0
    col3.metric("Total Orders", total_orders)
except Exception as e:
    errors.append(f"Trend KPI total orders failed: {e}")
    st.warning(f"Trend KPI total orders failed: {e}")

try:
    if {"date","sales"}.issubset(df.columns):
        df['month'] = df['date'].dt.to_period('M')
        avg_sales_month = df.groupby('month')["sales"].sum().mean()
    else:
        avg_sales_month = 0
    avg_sales_month = float(avg_sales_month) if np.isfinite(avg_sales_month) else 0.0
    col4.metric("Avg Sales per Month", f"{avg_sales_month:,.2f}")
except Exception as e:
    errors.append(f"Trend KPI avg sales per month failed: {e}")
    st.warning(f"Trend KPI avg sales per month failed: {e}")

# Sales Trend Over Time
with st.expander("Sales Trend Over Time"):
    try:
        if {"date","sales"}.issubset(df.columns):
            sales_trend = df.groupby("date")["sales"].sum().reset_index()
            fig = px.line(sales_trend, x="date", y="sales", title="Sales Trend Over Time")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or sales.")
    except Exception as e:
        errors.append(f"Trend chart sales failed: {e}")
        st.warning("Sales trend chart could not be generated.")

# Profit Trend Over Time
with st.expander("Profit Trend Over Time"):
    try:
        if {"date","profit"}.issubset(df.columns):
            profit_trend = df.groupby("date")["profit"].sum().reset_index()
            fig = px.line(profit_trend, x="date", y="profit", title="Profit Trend Over Time", line_shape='linear')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or profit.")
    except Exception as e:
        errors.append(f"Trend chart profit failed: {e}")
        st.warning("Profit trend chart could not be generated.")

# Monthly Sales & Profit
with st.expander("Monthly Sales & Profit"):
    try:
        if {"date","sales","profit"}.issubset(df.columns):
            df['month'] = df['date'].dt.to_period('M')
            monthly_data = df.groupby('month')[["sales","profit"]].sum().reset_index()
            monthly_data['month'] = monthly_data['month'].astype(str)
            fig = px.bar(monthly_data, x="month", y=["sales","profit"], barmode='group', title="Monthly Sales & Profit")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date, sales or profit.")
    except Exception as e:
        errors.append(f"Monthly sales & profit chart failed: {e}")
        st.warning("Monthly sales & profit chart could not be generated.")

# Orders Over Time
with st.expander("Orders Over Time"):
    try:
        if {"date","order_id"}.issubset(df.columns):
            orders_trend = df.groupby("date")["order_id"].nunique().reset_index()
            orders_trend.rename(columns={"order_id":"Orders"}, inplace=True)
            fig = px.line(orders_trend, x="date", y="Orders", title="Number of Orders Over Time")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or order_id.")
    except Exception as e:
        errors.append(f"Orders over time chart failed: {e}")
        st.warning("Orders over time chart could not be generated.")

# Monthly Growth Rate
with st.expander("Monthly Sales Growth Rate"):
    try:
        if {"date","sales"}.issubset(df.columns):
            df['month'] = df['date'].dt.to_period('M')
            monthly_sales = df.groupby('month')["sales"].sum().reset_index()
            monthly_sales['month'] = monthly_sales['month'].astype(str)
            monthly_sales['Growth%'] = monthly_sales['sales'].pct_change()*100
            fig = px.line(monthly_sales, x="month", y="Growth%", title="Monthly Sales Growth Rate (%)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Required columns missing: date or sales.")
    except Exception as e:
        errors.append(f"Monthly growth rate chart failed: {e}")
        st.warning("Monthly growth rate chart could not be generated.")

with st.expander("Summary & Explanation", expanded=False):
    st.markdown("""
    - **Sales & Profit Trend:** Understand revenue and profit changes over time.  
    - **Monthly Sales & Profit:** Compare performance month to month.  
    - **Orders Over Time:** Identify peak periods and slow seasons.  
    - **Monthly Growth Rate:** Shows business growth trajectory month over month.
    """)

# ---------------------- ERROR REPORT ----------------------
if errors:
    st.markdown("---")
    st.subheader("⚠️ Warnings & Issues (non-fatal)")
    st.info("The dashboard continued to run despite these issues. Please review below:")
    for i, err in enumerate(errors, 1):
        # keep messages short in UI
        try:
            st.write(f"{i}. {str(err)[:400]}")
        except Exception:
            st.write(f"{i}. Error message could not be displayed.")
else:
    st.success("No non-fatal issues detected during processing.")

st.markdown("---")
st.markdown("")
st.markdown("")
import webbrowser
if st.button("Open Dashboard"):
    webbrowser.open("http://localhost:8502/")
