import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import os
from datetime import timedelta
from scipy import stats




# Optional imports (guarded)
try:
    from statsmodels.tsa.seasonal import seasonal_decompose
except Exception:
    seasonal_decompose = None

try:
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
except Exception:
    KMeans = None
    PCA = None
    StandardScaler = None


# Page Config
st.set_page_config(
    page_title="Bizlytics Dashboard",
    page_icon="📊",
    layout="wide"
)

# Helpers
@st.cache_data
def load_data(path):
    return pd.read_excel(path, engine='openpyxl')

def safe_lower_cols(df):
    df = df.copy()
    df.columns = [c if not isinstance(c, str) else c.strip() for c in df.columns]
    return df

def find_column(df, keywords):
    cols = {c.lower(): c for c in df.columns if isinstance(c, str)}
    for kw in keywords:
        for c_low, c_orig in cols.items():
            if kw in c_low:
                return c_orig
    return None

def zscore_anomalies(series, thresh=3.0):
    z = np.abs(stats.zscore(series.dropna()))
    mask = np.zeros(len(series), dtype=bool)
    mask[~series.isna()] = z > thresh
    return mask

# Load Data
DATA_PATH = "dashboard_analysis.xlsx"
if not os.path.exists(DATA_PATH):
    st.error("Processed data not found. Please place 'cleaned_analysis.xlsx' in the app folder.")
    st.stop()

try:
    df = load_data(DATA_PATH)
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

df = safe_lower_cols(df)

# Auto-detect important columns (case-insensitive)
date_col = find_column(df, ["date", "order_date", "timestamp", "time"])
sales_col = find_column(df, ["sales", "amount", "revenue", "total"])
customer_col = find_column(df, ["customer", "customer_id", "client", "buyer", "user_id"])
order_id_col = find_column(df, ["order", "order_id", "invoice", "transaction_id"])

# Convert date column
if date_col:
    try:
        df[date_col] = pd.to_datetime(df[date_col])
    except Exception:
        st.warning(f"Could not parse {date_col} to datetime. Some time analyses may be disabled.")

# Numeric and categorical columns
numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
category_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()

# Ensure sales_col is in numeric_cols if detected
if sales_col and sales_col not in numeric_cols:
    try:
        df[sales_col] = pd.to_numeric(df[sales_col], errors='coerce')
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    except Exception:
        sales_col = None

# Sidebar: Analysis & Filters
st.sidebar.header("🔧 Analysis Options")
analysis_type = st.sidebar.radio(
    "Select Analysis Type",
    ["Overview", "Sales Trend", "Category Performance", "Correlation & PCA",
     "Cumulative Growth", "Forecast & Projection", "Customer Analysis", "Segmentation & Anomalies"]
)

# Filters
if date_col and date_col in df.columns:
    min_date = df[date_col].min()
    max_date = df[date_col].max()
    start_date = st.sidebar.date_input("Start Date", min_date.date() if pd.notna(min_date) else pd.to_datetime("2000-01-01").date())
    end_date = st.sidebar.date_input("End Date", max_date.date() if pd.notna(max_date) else pd.to_datetime("2100-01-01").date())
    if start_date > end_date:
        st.sidebar.error("Start date must be before end date.")
    else:
        df = df[(df[date_col] >= pd.to_datetime(start_date)) & (df[date_col] <= pd.to_datetime(end_date))]

if category_cols:
    default_cat = category_cols[0]
    selected_cats = st.sidebar.multiselect("Filter by Category (optional)", options=sorted(df[default_cat].dropna().unique()), default=None)
    if selected_cats:
        df = df[df[default_cat].isin(selected_cats)]


import webbrowser
col1, col2 = st.columns([2, 1])  

with col1:
    st.title("🚀 Bizlytics Dashboard")
    st.markdown("")
    

with col2:
    st.markdown("")
    if st.button("Open Analysis Report"):
        webbrowser.open("http://localhost:8501/")

st.markdown("Here you can access your analysis reports and insights.")        
st.markdown(f"### Analysis Mode: {analysis_type}")

NEON_COLORS = ['#00FFFF', '#FF00FF', '#39FF14', '#FF1493', '#0CF5F5', '#FF7F50']

# Top KPIs (adaptive)
st.subheader("🌟 Key Metrics")
kpi_cols = []
if sales_col:
    kpi_cols.append(sales_col)

# pick up to two other numeric columns for KPIs
for c in numeric_cols:
    if c != sales_col and len(kpi_cols) < 3:
        kpi_cols.append(c)

cols = st.columns(len(kpi_cols) if kpi_cols else 1)
if not kpi_cols:
    cols[0].info("No numeric columns detected to show KPIs.")
else:
    for i, col_name in enumerate(kpi_cols):
        total = df[col_name].sum(skipna=True)
        avg = df[col_name].mean(skipna=True)
        latest = df.sort_values(by=date_col)[col_name].iloc[-1] if date_col and col_name in df.columns and not df.empty else np.nan
        cols[i].metric(label=f"Total {col_name}", value=f"{total:,.2f}", delta=f"{avg:,.2f} avg")

st.markdown("---")

# Overview
if analysis_type == "Overview":
    st.subheader("📋 Data Overview")
    st.write("**Rows:**", df.shape[0], "  |  **Columns:**", df.shape[1])
    with st.expander("Column types and sample values"):
        info = pd.DataFrame({
            "column": df.columns,
            "dtype": [str(df[c].dtype) for c in df.columns],
            "n_unique": [df[c].nunique(dropna=True) for c in df.columns]
        })
        st.dataframe(info, use_container_width=True)

    st.subheader("Basic Statistics")
    if numeric_cols:
        st.dataframe(df[numeric_cols].describe().T, use_container_width=True)
    else:
        st.info("No numeric columns to summarize.")

# Sales Trend
if analysis_type == "Sales Trend":
    if not (date_col and sales_col):
        st.error("Sales Trend requires a date column and a sales/amount column.")
    else:
        st.subheader("📈 Sales Trend Over Time")
        ts = df[[date_col, sales_col]].dropna().sort_values(by=date_col)

        # daily aggregation if many records
        freq = st.selectbox("Aggregation", ["D", "W", "M"], index=2)
        ts_agg = ts.set_index(date_col).resample(freq).sum().reset_index()
        fig = px.line(ts_agg, x=date_col, y=sales_col, title="Sales Trend", markers=True, color_discrete_sequence=[NEON_COLORS[0]])
        fig.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

        # Moving averages
        st.subheader("Moving Averages")
        window = st.slider("MA window (periods)", min_value=2, max_value=60, value=7)
        ts_agg["MA"] = ts_agg[sales_col].rolling(window=window, min_periods=1).mean()
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=ts_agg[date_col], y=ts_agg[sales_col], mode='lines', name='Actual', line=dict(color=NEON_COLORS[0])))
        fig2.add_trace(go.Scatter(x=ts_agg[date_col], y=ts_agg["MA"], mode='lines', name=f'{window}-period MA', line=dict(color=NEON_COLORS[1], dash='dash')))
        fig2.update_layout(title="Sales with Moving Average", paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig2, use_container_width=True)

        # Seasonality / decomposition (if available)
        if seasonal_decompose is not None and len(ts_agg) >= max(14, window*2):
            st.subheader("Seasonality Decomposition (additive)")
            try:
                period = {"D":7, "W":52, "M":12}.get(freq, 7)
                decomp = seasonal_decompose(ts_agg[sales_col].fillna(method='ffill'), model='additive', period=period, extrapolate_trend='freq')
                fig3 = make_subplots = None
                fig3 = go.Figure()
                fig3.add_trace(go.Scatter(x=ts_agg[date_col], y=decomp.trend, name='Trend', line=dict(color=NEON_COLORS[0])))
                fig3.add_trace(go.Scatter(x=ts_agg[date_col], y=decomp.seasonal, name='Seasonal', line=dict(color=NEON_COLORS[1])))
                fig3.add_trace(go.Scatter(x=ts_agg[date_col], y=decomp.resid, name='Residual', line=dict(color=NEON_COLORS[2])))
                fig3.update_layout(title="Decomposition: Trend / Seasonal / Residual", paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
                st.plotly_chart(fig3, use_container_width=True)
            except Exception as e:
                st.warning(f"Decomposition failed: {e}")
        else:
            st.info("Seasonality decomposition not available (statsmodels missing or insufficient data).")

# Category Performance
if analysis_type == "Category Performance":
    if not category_cols or not numeric_cols:
        st.error("Category Performance requires at least one categorical column and one numeric column.")
    else:
        st.subheader("📊 Category Performance")
        cat_col = category_cols[0]
        metric_col = st.selectbox("Metric", options=numeric_cols, index=0)
        agg = df.groupby(cat_col)[metric_col].agg(['sum', 'mean', 'count']).reset_index().sort_values('sum', ascending=False)
        fig = px.bar(agg, x=cat_col, y='sum', color=cat_col, title=f"{metric_col} by {cat_col}", color_discrete_sequence=NEON_COLORS)
        fig.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

        # Donut
        fig2 = px.pie(agg, names=cat_col, values='sum', hole=0.45, title=f"{metric_col} Distribution by {cat_col}", color_discrete_sequence=NEON_COLORS)
        fig2.update_layout(paper_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig2, use_container_width=True)

        # Top N
        top_n = st.slider("Top N categories to show", min_value=1, max_value=min(20, agg.shape[0]), value=5)
        st.subheader(f"🏆 Top {top_n} Categories")
        st.table(agg.head(top_n).rename(columns={'sum': f'{metric_col}_sum', 'mean': f'{metric_col}_mean', 'count': 'count'}))

# Correlation & PCA
if analysis_type == "Correlation & PCA":
    if not numeric_cols:
        st.error("No numeric columns available for correlation analysis.")
    else:
        st.subheader("🔗 Correlation Heatmap")
        corr = df[numeric_cols].corr()
        fig = px.imshow(corr, text_auto=True, color_continuous_scale="Viridis", title="Correlation Matrix")
        fig.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

        if PCA is not None and len(numeric_cols) >= 2:
            st.subheader("Dimensionality Reduction (PCA)")
            n_comp = st.slider("PCA components", min_value=2, max_value=min(5, len(numeric_cols)), value=2)
            scaler = StandardScaler()
            X = df[numeric_cols].dropna()
            Xs = scaler.fit_transform(X)
            pca = PCA(n_components=n_comp)
            pcs = pca.fit_transform(Xs)
            pc_df = pd.DataFrame(pcs, columns=[f"PC{i+1}" for i in range(n_comp)])
            if category_cols:
                color_col = category_cols[0]
                pc_df[color_col] = df.loc[X.index, color_col].values
            fig2 = px.scatter(pc_df, x='PC1', y='PC2', color=color_col if category_cols else None, title="PCA (PC1 vs PC2)", color_discrete_sequence=NEON_COLORS)
            fig2.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("PCA not available (scikit-learn missing or insufficient numeric columns).")

# Cumulative Growth
if analysis_type == "Cumulative Growth":
    if not (date_col and sales_col):
        st.error("Cumulative Growth requires a date column and a sales/amount column.")
    else:
        st.subheader("🚀 Cumulative Growth")
        df_sorted = df[[date_col, sales_col]].dropna().sort_values(by=date_col)
        df_sorted["Cumulative"] = df_sorted[sales_col].cumsum()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_sorted[date_col], y=df_sorted[sales_col], mode='lines+markers', name='Sales', line=dict(color=NEON_COLORS[0])))
        fig.add_trace(go.Scatter(x=df_sorted[date_col], y=df_sorted["Cumulative"], mode='lines', name='Cumulative', line=dict(color=NEON_COLORS[1], dash='dash')))
        fig.update_layout(title="Cumulative Growth & Daily Sales", paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

        # Gauge progress toward a target
        st.subheader("📊 Progress")
        target = st.number_input("Set target cumulative sales (optional)", value=float(df_sorted["Cumulative"].max()), step=1.0)
        latest = df_sorted["Cumulative"].iloc[-1]
        fig_gauge = go.Figure(go.Indicator(mode="gauge+number+delta", value=latest, delta={'reference': target},
                                           gauge={'axis': {'range': [0, max(target, latest)]}, 'bar': {'color': NEON_COLORS[1]}}))
        fig_gauge.update_layout(paper_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig_gauge, use_container_width=True)

# Forecast & Projection (demo)
if analysis_type == "Forecast & Projection":
    st.subheader("🔮 Forecast & Projection (Demo)")
    if not (date_col and sales_col):
        st.error("Forecasting demo requires a date column and a sales/amount column.")
    else:
        df_ts = df[[date_col, sales_col]].dropna().sort_values(by=date_col)
        periods = st.slider("Forecast horizon (periods)", min_value=3, max_value=90, value=14)
        method = st.selectbox("Method", ["Simple linear growth", "Naive last value"], index=0)
        last_val = df_ts[sales_col].iloc[-1]
        if method == "Simple linear growth":
            growth_rate = st.number_input("Daily growth rate (fraction)", value=0.03, step=0.01)
            future_dates = pd.date_range(df_ts[date_col].max() + timedelta(days=1), periods=periods, freq='D')
            projections = [last_val * (1 + growth_rate * (i+1)) for i in range(periods)]
        else:
            future_dates = pd.date_range(df_ts[date_col].max() + timedelta(days=1), periods=periods, freq='D')
            projections = [last_val for _ in range(periods)]

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_ts[date_col], y=df_ts[sales_col], mode='lines+markers', name='Actual', line=dict(color=NEON_COLORS[0])))
        fig.add_trace(go.Scatter(x=future_dates, y=projections, mode='lines+markers', name='Projected', line=dict(color=NEON_COLORS[1], dash='dash')))
        fig.update_layout(title="Sales Projection (Demo)", paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

# Customer Analysis (RFM)
if analysis_type == "Customer Analysis":
    if not (customer_col and date_col and sales_col):
        st.error("Customer Analysis requires customer id, date, and sales columns for RFM.")
    else:
        st.subheader("👥 RFM Analysis")
        rfm_period = st.date_input("Reference date for recency (defaults to max date)", value=(df[date_col].max().date() if pd.notna(df[date_col].max()) else pd.to_datetime("today").date()))
        rfm = df.groupby(customer_col).agg({
            date_col: lambda x: (pd.to_datetime(rfm_period) - pd.to_datetime(x.max())).days,
            sales_col: ['sum', 'count']
        })
        rfm.columns = ['recency', 'monetary', 'frequency']
        rfm = rfm.reset_index()
        # RFM scoring (quartiles)
        rfm['r_score'] = pd.qcut(rfm['recency'].rank(method='first'), 4, labels=[4,3,2,1]).astype(int)
        rfm['f_score'] = pd.qcut(rfm['frequency'].rank(method='first'), 4, labels=[1,2,3,4]).astype(int)
        rfm['m_score'] = pd.qcut(rfm['monetary'].rank(method='first'), 4, labels=[1,2,3,4]).astype(int)
        rfm['RFM_Score'] = rfm['r_score'].astype(str) + rfm['f_score'].astype(str) + rfm['m_score'].astype(str)
        st.dataframe(rfm.sort_values(['monetary'], ascending=False).head(20), use_container_width=True)
        st.markdown("**Top segments by RFM**")
        seg_counts = rfm['RFM_Score'].value_counts().head(10)
        st.bar_chart(seg_counts)

# Segmentation & Anomalies
if analysis_type == "Segmentation & Anomalies":
    st.subheader("🔎 Segmentation & Anomaly Detection")
    if numeric_cols:
        use_cols = st.multiselect("Select numeric columns for segmentation/anomaly detection", options=numeric_cols, default=numeric_cols[:4])
        if use_cols:
            X = df[use_cols].dropna()
            st.write("Records used:", X.shape[0])
            # Anomaly detection via z-score on a chosen metric
            metric_for_anom = st.selectbox("Metric for anomaly detection (z-score)", options=use_cols, index=0)
            thresh = st.slider("Z-score threshold", min_value=1.0, max_value=5.0, value=3.0)
            anom_mask = zscore_anomalies(X[metric_for_anom], thresh=thresh)
            anoms = X[anom_mask]
            st.subheader("Anomalies (z-score)")
            st.write(f"Found {anoms.shape[0]} anomalies using threshold {thresh}")
            if not anoms.empty:
                st.dataframe(anoms.head(50), use_container_width=True)
            else:
                st.info("No anomalies detected with current threshold.")

            # KMeans segmentation if available
            if KMeans is not None and X.shape[0] >= 5 and X.shape[1] >= 2:
                n_clusters = st.slider("KMeans clusters", min_value=2, max_value=10, value=3)
                scaler = StandardScaler()
                Xs = scaler.fit_transform(X)
                kmeans = KMeans(n_clusters=n_clusters, random_state=42)
                labels = kmeans.fit_predict(Xs)
                Xp = pd.DataFrame(Xs, columns=use_cols)
                Xp['cluster'] = labels.astype(str)
                if 'PC1' not in Xp.columns and PCA is not None:
                    pca = PCA(n_components=2)
                    pcs = pca.fit_transform(Xs)
                    pc_df = pd.DataFrame(pcs, columns=['PC1', 'PC2'])
                    pc_df['cluster'] = labels.astype(str)
                    fig = px.scatter(pc_df, x='PC1', y='PC2', color='cluster', title="KMeans clusters (PCA projection)", color_discrete_sequence=NEON_COLORS)
                    fig.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
                    st.plotly_chart(fig, use_container_width=True)
                st.write("Cluster sizes:")
                st.table(pd.Series(labels).value_counts().rename_axis('cluster').reset_index(name='count'))
            else:
                st.info("KMeans not available (scikit-learn missing or insufficient data).")
        else:
            st.info("Select numeric columns to run segmentation/anomaly detection.")
    else:
        st.error("No numeric columns available for segmentation or anomaly detection.")

# Download Processed Data
st.markdown("---")
st.subheader("📥 Download Filtered / Processed Data")
output = BytesIO()
try:
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)
    st.download_button(
        label="Download Excel",
        data=output,
        file_name="cleaned_analysis_filtered.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
except Exception as e:
    st.error(f"Failed to prepare download: {e}")




# --- Excel export: embed charts + data into workbook ---
import io
import plotly.io as pio
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils.dataframe import dataframe_to_rows
from PIL import Image
import base64

def fig_to_png_bytes(fig, width=1200, height=600, scale=1):
    """Render a Plotly figure to PNG bytes."""
    try:
        img_bytes = pio.to_image(fig, format='png', width=width, height=height, scale=scale)
        return io.BytesIO(img_bytes)
    except Exception as e:
        
        return None

def insert_image(ws, img_bytes_io, cell='A1', img_name='chart'):
    """Insert PNG bytes into openpyxl worksheet at given cell."""
    if img_bytes_io is None:
        return
    img_bytes_io.seek(0)
    pil_img = Image.open(img_bytes_io)
    
    max_w = 1200
    if pil_img.width > max_w:
        ratio = max_w / pil_img.width
        new_size = (int(pil_img.width * ratio), int(pil_img.height * ratio))
        pil_img = pil_img.resize(new_size, Image.LANCZOS)
    temp = io.BytesIO()
    pil_img.save(temp, format='PNG')
    temp.seek(0)
    xl_img = XLImage(temp)
    xl_img.anchor = cell
    ws.add_image(xl_img)

def add_df_sheet(wb, sheet_name, df_table, start_row=1):
    ws = wb.create_sheet(title=sheet_name)
    for r in dataframe_to_rows(df_table, index=False, header=True):
        ws.append(r)
    return ws

# Build the figures again from the filtered df (adapt to your variable names)
# 1) Sales Trend (resampled)
if date_col and sales_col and date_col in df.columns and sales_col in df.columns:
    ts = df[[date_col, sales_col]].dropna().sort_values(by=date_col)
    ts_daily = ts.set_index(date_col).resample('D').sum().reset_index()
    fig_sales = px.line(ts_daily, x=date_col, y=sales_col, title="Sales Trend", markers=True, color_discrete_sequence=[NEON_COLORS[0]])
    fig_sales.update_layout(paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')
    # cumulative
    ts_daily['Cumulative'] = ts_daily[sales_col].cumsum()
    fig_cum = px.area(ts_daily, x=date_col, y='Cumulative', title="Cumulative Sales", color_discrete_sequence=[NEON_COLORS[1]])
else:
    fig_sales = None
    fig_cum = None

# 2) Category performance (if available)
if category_cols and numeric_cols:
    cat_col = category_cols[0]
    metric_col = numeric_cols[0]
    cat_sum = df.groupby(cat_col)[metric_col].sum().reset_index().sort_values(metric_col, ascending=False)
    fig_cat_bar = px.bar(cat_sum, x=cat_col, y=metric_col, title=f"{metric_col} by {cat_col}", color_discrete_sequence=NEON_COLORS)
    fig_cat_pie = px.pie(cat_sum, names=cat_col, values=metric_col, hole=0.45, title=f"{metric_col} distribution")
else:
    fig_cat_bar = None
    fig_cat_pie = None

# 3) Forecast snapshot (if forecasting section available)
fig_forecast = None
if date_col and sales_col and date_col in df.columns and sales_col in df.columns:
    # simple linear projection snapshot for Excel (safe fallback)
    df_ts = df[[date_col, sales_col]].dropna().sort_values(by=date_col).rename(columns={date_col: 'ds', sales_col: 'y'})
    last_val = df_ts['y'].iloc[-1]
    future_days = 14
    future_dates = pd.date_range(df_ts['ds'].max() + pd.Timedelta(days=1), periods=future_days, freq='D')
    projections = [last_val * (1 + 0.01 * (i+1)) for i in range(future_days)]
    proj_df = pd.DataFrame({'ds': future_dates, 'projected_y': projections})
    fig_forecast = go.Figure()
    fig_forecast.add_trace(go.Scatter(x=df_ts['ds'], y=df_ts['y'], mode='lines+markers', name='Actual', line=dict(color=NEON_COLORS[0])))
    fig_forecast.add_trace(go.Scatter(x=proj_df['ds'], y=proj_df['projected_y'], mode='lines+markers', name='Projection', line=dict(color=NEON_COLORS[1], dash='dash')))
    fig_forecast.update_layout(title="Forecast snapshot (demo)", paper_bgcolor='#0b0b0b', plot_bgcolor='#0b0b0b', font_color='#e0e0e0')

# 4) RFM table (if customer present)
rfm_df = None
if customer_col and date_col and sales_col and customer_col in df.columns:
    ref_date = df[date_col].max()
    rfm = df.groupby(customer_col).agg({
        date_col: lambda x: (ref_date - pd.to_datetime(x.max())).days,
        sales_col: ['sum', 'count']
    })
    rfm.columns = ['recency', 'monetary', 'frequency']
    rfm = rfm.reset_index()
    rfm_df = rfm.sort_values('monetary', ascending=False).head(200)

# 5) PCA / clusters snapshot (if available)
pca_df = None
if 'PCA' in globals() and PCA is not None and len(numeric_cols) >= 2:
    try:
        use_cols = numeric_cols[:4]
        X = df[use_cols].dropna()
        scaler = StandardScaler()
        Xs = scaler.fit_transform(X)
        pca = PCA(n_components=2)
        pcs = pca.fit_transform(Xs)
        pca_df = pd.DataFrame(pcs, columns=['PC1', 'PC2'])
        pca_df['index'] = X.index
    except Exception:
        pca_df = None

# Create workbook and add sheets
wb = Workbook()
# remove default sheet
default = wb.active
wb.remove(default)

# Add raw filtered data sheet
add_df_sheet(wb, "filtered_data", df.reset_index(drop=True))

# Add sales timeseries sheet
if date_col and sales_col and date_col in df.columns:
    add_df_sheet(wb, "timeseries_daily", ts_daily)

# Add category summary sheet
if category_cols and numeric_cols:
    add_df_sheet(wb, f"{cat_col}_summary", cat_sum)

# Add projection sheet
if fig_forecast is not None:
    add_df_sheet(wb, "projection", proj_df)

# Add RFM sheet
if rfm_df is not None:
    add_df_sheet(wb, "RFM_top", rfm_df)

# Add PCA sheet
if pca_df is not None:
    add_df_sheet(wb, "PCA_snapshot", pca_df)

# Sales chart
if fig_sales is not None:
    ws = wb.create_sheet(title="chart_sales")
    png = fig_to_png_bytes(fig_sales)
    insert_image(ws, png, cell='A1')

if fig_cum is not None:
    ws = wb.create_sheet(title="chart_cumulative")
    png = fig_to_png_bytes(fig_cum)
    insert_image(ws, png, cell='A1')

if fig_cat_bar is not None:
    ws = wb.create_sheet(title="chart_category_bar")
    png = fig_to_png_bytes(fig_cat_bar)
    insert_image(ws, png, cell='A1')

if fig_cat_pie is not None:
    ws = wb.create_sheet(title="chart_category_pie")
    png = fig_to_png_bytes(fig_cat_pie)
    insert_image(ws, png, cell='A1')

if fig_forecast is not None:
    ws = wb.create_sheet(title="chart_forecast")
    png = fig_to_png_bytes(fig_forecast)
    insert_image(ws, png, cell='A1')



