import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, date
from sklearn.linear_model import LinearRegression



st.set_page_config(page_title="📊 LTM Dashboard", layout="wide")

# -------------------------------
# Sidebar - Upload Files
# -------------------------------
st.sidebar.header("📂 Upload Your File")

sales_file = st.sidebar.file_uploader("Upload Sales File", type=["csv"])
production_file = st.sidebar.file_uploader("Upload Production File", type=["csv"])
inventory_file = st.sidebar.file_uploader("Upload Inventory File", type=["csv"])

# -------------------------------
# Sidebar - Download Templates
# -------------------------------
st.sidebar.subheader("📑 Download Templates")
st.sidebar.download_button(
    "Download Sales Template",
    "Date,Product,Revenue,Quantity,Cost,Profit,Region\n2025-01-01,Product A,1000,50,600,400,North",
    file_name="sales_template.csv",
    mime="text/csv",
)
st.sidebar.download_button(
    "Download Production Template",
    "Date,MachineID,Quantity,UnitsDefective,DowntimeMinutes\n2025-01-01,Machine1,500,10,60",
    file_name="production_template.csv",
    mime="text/csv",
)
st.sidebar.download_button(
    "Download Inventory Template",
    "Product,Stock,ReorderPoint,Supplier,LeadTimeDays\nProduct A,200,50,SupplierX,7",
    file_name="inventory_template.csv",
    mime="text/csv",
)

# -------------------------------
# Main Logic
# -------------------------------
if sales_file and production_file and inventory_file:
    sales = pd.read_csv(sales_file)
    production = pd.read_csv(production_file)
    inventory = pd.read_csv(inventory_file)
    st.success("✅ Files uploaded successfully!")

    # -------------------------------
    # Date Filter
    # -------------------------------
    if "Date" in sales.columns:
        sales["Date"] = pd.to_datetime(sales["Date"], errors="coerce")
        min_date = sales["Date"].min().date()
        max_date = sales["Date"].max().date()
        start_date, end_date = st.sidebar.date_input(
            "📅 Select Date Range",
            [min_date, max_date]
        )
        start_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)
    else:
        st.warning("⚠️ 'Date' column missing in Sales data. Using today's date.")
        start_date, end_date = datetime.today(), datetime.today()

    # -------------------------------
    # Machine Filter
    # -------------------------------
    if "MachineID" in production.columns:
        machines = production["MachineID"].unique()
        selected_machines = st.sidebar.multiselect(
            "⚙️ Select Machine(s)", options=machines, default=list(machines)
        )
        if "Date" in production.columns:
            production["Date"] = pd.to_datetime(production["Date"], errors="coerce")
            production_filtered = production[
                (production["MachineID"].isin(selected_machines)) &
                (production["Date"].between(start_date, end_date))
            ]
        else:
            st.warning("⚠️ 'Date' column missing in Production data.")
            production_filtered = production[production["MachineID"].isin(selected_machines)]
    else:
        st.warning("⚠️ 'MachineID' column not found in Production data.")
        production_filtered = production.copy()

    # -------------------------------
    # Product Filter
    # -------------------------------
    if "Product" in sales.columns:
        products = sales["Product"].unique()
        selected_product = st.sidebar.multiselect(
            "📦 Select Product(s)", options=products, default=list(products)
        )
        sales_filtered = sales[
            (sales["Product"].isin(selected_product)) &
            (sales["Date"].between(start_date, end_date))
        ]
    else:
        st.warning("⚠️ 'Product' column not found in Sales data.")
        sales_filtered = sales.copy()

    # -------------------------------
    # KPIs
    # -------------------------------
    st.subheader("LTM DashBoard")
    st.subheader("📊 Key Performance Indicators (KPIs)")
    if {"Revenue", "Quantity"}.issubset(sales_filtered.columns):
        total_revenue = sales_filtered["Revenue"].sum()
        total_quantity = sales_filtered["Quantity"].sum()
        avg_revenue = sales_filtered["Revenue"].mean()

        col1, col2, col3 = st.columns(3)
        col1.metric("💰 Total Revenue", f"RM {total_revenue:,.0f}")
        col2.metric("📦 Total Quantity Sold", f"{total_quantity:,}")
        col3.metric("📊 Avg. Revenue per Order", f"RM {avg_revenue:,.0f}")

        # 🔹 NEW FEATURE: Profit Margin
        if "Profit" in sales_filtered.columns:
            profit_margin = (sales_filtered["Profit"].sum() / total_revenue) * 100 if total_revenue > 0 else 0
            st.metric("💹 Profit Margin", f"{profit_margin:.2f}%")
    else:
        st.info("ℹ️ Revenue/Quantity columns missing — KPIs not available.")

    # -------------------------------
    # Charts
    # -------------------------------
    st.subheader("📈 Visualizations")

    # Sales Chart
    if {"Product", "Revenue"}.issubset(sales_filtered.columns):
        fig_sales = px.bar(
            sales_filtered, x="Product", y="Revenue", color="Product", title="Revenue by Product"
        )
        st.plotly_chart(fig_sales, use_container_width=True)
    else:
        st.info("ℹ️ Sales chart skipped – missing Product/Revenue columns.")

    # Production Chart
    if {"Date", "Quantity", "MachineID"}.issubset(production_filtered.columns):
        fig_prod = px.line(
            production_filtered, x="Date", y="Quantity", color="MachineID", title="Production Over Time"
        )
        st.plotly_chart(fig_prod, use_container_width=True)

        # 🔹 NEW FEATURE: Downtime Analysis
        if "DowntimeMinutes" in production_filtered.columns:
            fig_downtime = px.bar(
                production_filtered, x="Date", y="DowntimeMinutes", color="MachineID",
                title="Downtime by Machine"
            )
            st.plotly_chart(fig_downtime, use_container_width=True)
    else:
        st.info("ℹ️ Production chart skipped – missing Date/Quantity/MachineID columns.")

    # Inventory Chart
    if {"Product", "Stock"}.issubset(inventory.columns):
        fig_inv = px.bar(
            inventory, x="Product", y="Stock", color="Product", title="Inventory Levels"
        )
        st.plotly_chart(fig_inv, use_container_width=True)

        # 🔹 NEW FEATURE: Low Stock Alerts
        if "ReorderPoint" in inventory.columns:
            low_stock = inventory[inventory["Stock"] < inventory["ReorderPoint"]]
            if not low_stock.empty:
                st.warning("⚠️ Low Stock Alert! Some products are below the reorder point:")
                st.dataframe(low_stock)
    else:
        st.info("ℹ️ Inventory chart skipped – missing Product/Stock columns.")

    # -------------------------------
    # Export Data
    # -------------------------------
    st.sidebar.subheader("⬇️ Export Data")
    with pd.ExcelWriter("exported_dashboard_data.xlsx", engine="openpyxl") as writer:
        sales_filtered.to_excel(writer, sheet_name="Sales", index=False)
        production_filtered.to_excel(writer, sheet_name="Production", index=False)
        inventory.to_excel(writer, sheet_name="Inventory", index=False)
    st.sidebar.download_button(
        label="Download Processed Data (Excel)",
        data=open("exported_dashboard_data.xlsx", "rb").read(),
        file_name="dashboard_data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # AI Feature 1: Sales Forecasting
    # -------------------------------
    st.subheader("🤖 AI Sales Forecasting")



    if {"Date", "Revenue"}.issubset(sales_filtered.columns):


        # Prepare data
        sales_forecast = sales_filtered.dropna(subset=["Date", "Revenue"]).copy()
        sales_forecast = sales_forecast.sort_values("Date")
        sales_forecast["Days"] = (sales_forecast["Date"] - sales_forecast["Date"].min()).dt.days

        # Train model
        X = sales_forecast[["Days"]]
        y = sales_forecast["Revenue"]
        model = LinearRegression()
        model.fit(X, y)

        # Predict next 30 days
        future_days = pd.DataFrame({
            "Days": np.arange(sales_forecast["Days"].max() + 1,
                              sales_forecast["Days"].max() + 31)
        })
        future_dates = pd.date_range(
            sales_forecast["Date"].max() + pd.Timedelta(days=1),
            periods=30
        )
        future_preds = model.predict(future_days)

        # Combine actual + forecast
        forecast_df = pd.DataFrame({
            "Date": future_dates,
            "PredictedRevenue": future_preds
        })

        # Plot actual vs forecast
        fig_forecast = px.line(
            sales_forecast, x="Date", y="Revenue", title="Sales Forecast (Next 30 Days)"
        )
        fig_forecast.add_scatter(
            x=forecast_df["Date"], y=forecast_df["PredictedRevenue"],
            mode="lines", name="Forecast"
        )
        st.plotly_chart(fig_forecast, use_container_width=True)

        # Show forecast table (cleaned: only Date + Prediction)
        st.dataframe(forecast_df.head(10))
    else:
        st.info("ℹ️ Sales data missing 'Date' or 'Revenue' columns.")

        # -------------------------------
        # AI Feature 2: Anomaly Detection
        # -------------------------------
        st.subheader("🤖 AI Anomaly Detection (Downtime Alerts)")

        if {"Date", "MachineID", "DowntimeMinutes"}.issubset(production_filtered.columns):
            from sklearn.ensemble import IsolationForest

            anomaly_df = production_filtered.dropna(subset=["DowntimeMinutes"]).copy()

            # Train Isolation Forest
            model_if = IsolationForest(contamination=0.1, random_state=42)
            anomaly_df["Anomaly"] = model_if.fit_predict(anomaly_df[["DowntimeMinutes"]])

            # Separate anomalies
            anomalies = anomaly_df[anomaly_df["Anomaly"] == -1]

            # Plot downtime with anomalies highlighted
            fig_anomaly = px.scatter(anomaly_df, x="Date", y="DowntimeMinutes", color="MachineID",
                                     title="Downtime with Anomalies Highlighted")
            if not anomalies.empty:
                fig_anomaly.add_scatter(x=anomalies["Date"], y=anomalies["DowntimeMinutes"],
                                        mode="markers", marker=dict(color="red", size=12, symbol="x"),
                                        name="Anomaly")
            st.plotly_chart(fig_anomaly, use_container_width=True)

            # Alert
            if not anomalies.empty:
                st.warning("⚠️ AI detected unusual downtime events!")
                st.dataframe(anomalies[["Date", "MachineID", "DowntimeMinutes"]])
            else:
                st.success("✅ No unusual downtime detected.")
        else:
            st.info("ℹ️ Production data missing Date/MachineID/DowntimeMinutes columns.")


else:
    st.subheader("LTM DashBoard")
    st.warning("⚠️ Please upload all files to continue.")


# -------------------------------



