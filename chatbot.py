# chatbot.py
import streamlit as st
import pandas as pd
import numpy as np

# ---------------------- PAGE CONFIG ----------------------
st.set_page_config(
    page_title="Bizlytics Chatbot",
    page_icon="🤖",
    layout="wide"
)

# ---------------------- LOAD THEME ----------------------
with open("neon_style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ---------------------- CENTER ALIGN CSS ----------------------
st.markdown("""
<style>
/* Center chat container */
.centered-container {
    display: flex;
    flex-direction: column;
    align-items: center;
}

/* Chat messages */
.user-msg, .bot-msg {
    max-width: 60%;
    padding: 12px;
    margin: 5px;
    border-radius: 12px;
    color: #e5e7eb;
}

/* User message */
.user-msg {
    background-color: #0f172a;
    align-self: flex-end;
}

/* Bot message */
.bot-msg {
    background-color: #1e293b;
    align-self: flex-start;
}

/* Center input box and button */
.center-input {
    display: flex;
    justify-content: center;
    margin-top: 20px;
    gap: 10px;
}
</style>
""", unsafe_allow_html=True)

# ---------------------- LOAD CLEANED DATA ----------------------
try:
    df = pd.read_excel("dashboard_analysis.xlsx")
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

# ---------------------- CALCULATE KPIs ----------------------
total_sales = float(df["sales"].sum()) if "sales" in df.columns else 0
total_profit = float(df["profit"].sum()) if "profit" in df.columns else 0
avg_sales_order = float(df.groupby("order_id")["sales"].sum().mean()) if {"sales","order_id"}.issubset(df.columns) else 0

top_products = df.groupby("product")["sales"].sum().sort_values(ascending=False).head(5).reset_index() if {"product","sales"}.issubset(df.columns) else pd.DataFrame()
top_customers = df.groupby("customer")["profit"].sum().sort_values(ascending=False).head(5).reset_index() if {"customer","profit"}.issubset(df.columns) else pd.DataFrame()

# ---------------------- CHATBOT STATE ----------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = []

# ----------------------  BOT RESPONSE ----------------------
def get_bot_response(user_input):
    user_input = user_input.lower()

    try:
        # Total Sales
        if "total sales" in user_input or "revenue" in user_input:
            return (f"💰 **Total Sales Insight**\n\n"
                    f"Our business has generated a total revenue of ₹{total_sales:,.2f}. "
                    "This indicates how well our products are performing overall. "
                    "If we want to boost this further, focusing on top-selling products and loyal customers is key!")

        # Total Profit
        elif "total profit" in user_input or "earnings" in user_input or "profit" in user_input:
            return (f"📈 **Profit Snapshot**\n\n"
                    f"The total profit stands at ₹{total_profit:,.2f}. "
                    "This is a measure of how efficiently we are converting sales into earnings. "
                    "Keep an eye on products with high revenue but low margins—they might be eating into profits.")

        # Average Sales per Order
        elif "average sales" in user_input or "avg" in user_input:
            return (f"📦 **Average Sales per Order**\n\n"
                    f"On average, each order brings in ₹{avg_sales_order:,.2f}. "
                    "This helps us understand customer purchasing behavior. "
                    "Promotions or bundles might be a great way to increase this metric!")

        # Total Orders
        elif "total orders" in user_input or "orders" in user_input:
            total_orders = int(df["order_id"].nunique()) if "order_id" in df.columns else 0
            return (f"🧾 **Total Orders Processed**\n\n"
                    f"We have processed {total_orders} orders so far. "
                    "This gives a sense of the business volume. "
                    "Monitoring order trends over time can help us identify peak periods.")

        # Top Products
        elif "top products" in user_input or "best sellers" in user_input:
            if not top_products.empty:
                product_list = "\n".join(f"{i+1}. {row['product']} - ₹{row['sales']:,.2f}" 
                                         for i,row in top_products.iterrows())
                return (f"🏆 **Top 5 Products by Sales**\n\n"
                        f"Here are the crowd favorites generating the most revenue:\n{product_list}\n"
                        "We might consider creating more offers or bundles around these products to maximize profits!")

        # Top Customers
        elif "top customers" in user_input or "best customers" in user_input:
            if not top_customers.empty:
                customer_list = "\n".join(f"{i+1}. {row['customer']} - ₹{row['profit']:,.2f}" 
                                          for i,row in top_customers.iterrows())
                return (f"💎 **Top 5 Customers by Profit**\n\n"
                        f"These customers are our VIPs contributing the most to profits:\n{customer_list}\n"
                        "Building loyalty programs for them could boost repeat purchases!")

        # Sales by Region
        elif "sales by region" in user_input or "top regions" in user_input:
            if "region" in df.columns and "sales" in df.columns:
                sales_region = df.groupby("region")["sales"].sum().sort_values(ascending=False).head(5).reset_index()
                region_list = "\n".join(f"{i+1}. {row['region']} - ₹{row['sales']:,.2f}" 
                                        for i,row in sales_region.iterrows())
                return (f"🌍 **Top Regions by Sales**\n\n"
                        f"Our best performing regions are:\n{region_list}\n"
                        "Consider targeted campaigns in these areas to further drive sales!")

        # Sales by Category
        elif "sales by category" in user_input or "top categories" in user_input:
            if "category" in df.columns and "sales" in df.columns:
                cat_sales = df.groupby("category")["sales"].sum().sort_values(ascending=False).head(5).reset_index()
                cat_list = "\n".join(f"{i+1}. {row['category']} - ₹{row['sales']:,.2f}" 
                                     for i,row in cat_sales.iterrows())
                return (f"📦 **Top Categories by Sales**\n\n"
                        f"The categories driving the most revenue are:\n{cat_list}\n"
                        "Focusing on these segments can help optimize inventory and promotions.")

        # Customer Segmentation
        elif "customer segment" in user_input or "segments" in user_input:
            if "customer" in df.columns and "sales" in df.columns:
                return ("👥 **Customer Segmentation**\n\n"
                        "We classify customers into Low-Value, Medium-Value, and High-Value based on total sales. "
                        "High-Value customers are critical for revenue growth and deserve special attention, "
                        "while Medium-Value customers can be nurtured to increase their spending.")

        # Discount Insights
        elif "discount" in user_input or "offers" in user_input:
            if "product" in df.columns and "discount" in df.columns:
                top_discounted = df.groupby("product")["discount"].mean().sort_values(ascending=False).head(5).reset_index()
                discount_list = "\n".join(f"{i+1}. {row['product']} - ₹{row['discount']:,.2f}" 
                                          for i,row in top_discounted.iterrows())
                return (f"💸 **Top Discounted Products**\n\n"
                        f"Here are products with the highest discounts:\n{discount_list}\n"
                        "Monitor these closely—too much discounting can affect profit margins!")

        # Trend Insights
        elif "trend" in user_input or "growth" in user_input:
            return ("📈 **Trend Analysis**\n\n"
                    "Sales and profits have seasonal patterns and peak at certain periods. "
                    "Tracking monthly growth rates helps in forecasting and planning promotions effectively.")


        elif "help" in user_input or "how can you help" in user_input or "what can you do" in user_input:
            return (
                      "🆘 **Bizlytics Chatbot – Help**\n\n"
                      "This chatbot answers questions based on your uploaded business data. "
                      "To get accurate results, ask short and clear questions using keywords.\n\n"

                      "### 💰 Sales & Profit\n"
                      "- Total sales\n"
                      "- Total profit\n"
                      "- Average sales per order\n"
                      "- Total orders\n\n"

                      "### 🏆 Products & Customers\n"
                      "- Top products\n"
                      "- Low performing products\n"
                      "- Top customers\n\n"

                      "### 🌍 Region & Category Insights\n"
                      "- Sales by region\n"
                      "- Sales by category\n\n"

                      "### 📊 Business Insights\n"
                      "- Discount insights\n"
                      "- Business summary\n"
                      "- Sales trends\n\n"

                      "💡 **Tip:** Use exact keywords like *Top products* or *Sales by region* "
                      "for best results."
                      )


        elif "low performing products" in user_input or "low sales products" in user_input or "worst products" in user_input:
          if {"product", "sales"}.issubset(df.columns):
            low_products = (
            df.groupby("product")["sales"]
            .sum()
            .sort_values(ascending=True)
            .head(5)
            .reset_index()
             )
            product_list = "\n".join(
             f"{i+1}. {row['product']} - ₹{row['sales']:,.2f}"
             for i, row in low_products.iterrows()
             )
            return (
            "📉 **Low Performing Products**\n\n"
            "These products are generating the least sales:\n"
            f"{product_list}\n\n"
            "💡 Consider improving visibility, pricing, or discontinuing weak performers."
             )
        
        elif "business summary" in user_input or "overall performance" in user_input or "business health" in user_input:
         best_product = (
         df.groupby("product")["sales"].sum().idxmax()
         if {"product", "sales"}.issubset(df.columns)
         else "N/A"
          )
         

        elif "monthly sales" in user_input or "sales over time" in user_input or "monthly trend" in user_input:
         if "order_date" in df.columns and "sales" in df.columns:
            df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
            monthly_sales = (
            df.groupby(df["order_date"].dt.to_period("M"))["sales"]
            .sum()
            .reset_index()
            )
            return (
            "📆 **Monthly Sales Trend**\n\n"
            "Sales show variation across months, reflecting seasonal demand patterns. "
            "Tracking these trends helps plan inventory, staffing, and promotions better."
            )
        

        elif "profit margin" in user_input or "low margin products" in user_input:
         if {"sales", "profit", "product"}.issubset(df.columns):
            margin_df = df.groupby("product").sum()
            margin_df["margin"] = (margin_df["profit"] / margin_df["sales"]) * 100
            low_margin = margin_df.sort_values("margin").head(5)

            margin_list = "\n".join(
            f"{i+1}. {prod} - {row['margin']:.2f}%"
            for i, (prod, row) in enumerate(low_margin.iterrows())
            )
            return (
            "⚠️ **Low Profit Margin Products**\n\n"
            "These products generate sales but offer lower profitability:\n"
            f"{margin_list}\n\n"
            "💡 Review costs, pricing, or supplier terms to improve margins."
         )
        

        elif "what should i ask" in user_input or "suggest questions" in user_input:
         return (
           "💬 **Suggested Questions You Can Ask**\n\n"
           "- Total sales\n"
           "- Total profit\n"
           "- Average sales per order\n"
           "- Top products\n"
           "- Low performing products\n"
           "- Top customers\n"
           "- Sales by region\n"
           "- Sales by category\n"
           "- Discount insights\n"
           "- Business summary\n"
           "- Sales trends\n\n"
           "💡 Tip: Use simple keywords for best results."
         )

        else:
         return get_bot_response("help")

    except Exception as e:
        return f"⚠️ Error processing your query: {e}"

# ---------------------- TITLE ----------------------
st.markdown("<h1 style='text-align:center'>🤖 Bizlytics Chatbot</h1>", unsafe_allow_html=True)

import webbrowser
col1, col2, col3 = st.columns([1.69,1,1])
with col2 :
   st.markdown("")
   if st.button("Home Page"):
    webbrowser.open("http://localhost/Bizlytics/templates/home.html")

# ---------------------- CHAT DISPLAY ----------------------
with st.container():
    st.markdown('<div class="centered-container">', unsafe_allow_html=True)
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f'<div class="user-msg">{msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="bot-msg">{msg["content"]}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ---------------------- INPUT  ----------------------
user_input = st.chat_input("Ask me about your business data...")

if user_input:
   
    st.session_state.messages.append({"role": "user", "content": user_input})
    response = get_bot_response(user_input)
    st.session_state.messages.append({"role": "bot", "content": response})
    st.rerun()