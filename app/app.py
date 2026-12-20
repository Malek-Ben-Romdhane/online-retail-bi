import os
import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px
import subprocess
import sys
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
import numpy as np


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Online Retail BI",
    page_icon="🛍️",
    layout="wide"
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FOLDER = PROJECT_ROOT / "data" / "raw"
RAW_FOLDER.mkdir(parents=True, exist_ok=True)

st.title("🛍️ Online Retail Business Intelligence")
st.caption("Decision Support System – Online Retail Sales Analysis")


# ==========================================
# 2. DATABASE CONFIGURATION
# ==========================================

st.sidebar.header("Database Configuration")

host = st.sidebar.text_input("Host", "localhost")
port = st.sidebar.text_input("Port", "5432")
database = st.sidebar.text_input(
    "Database",
    "OnlineRetailDW_Test"
)
user = st.sidebar.text_input("Username", "postgres")
password = st.sidebar.text_input("Password", type="password")


def get_connection():
    return psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )


def check_warehouse_status():

    tables = [
        "dim_date",
        "dim_produit",
        "dim_client",
        "dim_pays",
        "fact_ventes"
    ]

    conn = get_connection()
    cursor = conn.cursor()

    try:
        counts = {}

        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = cursor.fetchone()[0]

        return counts

    finally:
        cursor.close()
        conn.close()

if st.sidebar.button("Test Database Connection"):
    try:
        conn = get_connection()
        conn.close()
        st.sidebar.success("Database connected successfully!")
    except Exception as e:
        st.sidebar.error(f"Connection failed: {e}")


# ==========================================
# 3. DATA LOADING
# ==========================================

@st.cache_data(ttl=60)
def load_data(host, port, database, user, password):

    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )

    query = """
    SELECT
        d.full_date,
        d.year_number AS year,
        d.month_number AS month,
        d.month_name,
        py.country_name AS country,
        p.description AS product,
        c.customer_id,
        f.invoice_no,
        f.quantity,
        f.unit_price,
        f.sales_amount,
        f.is_cancelled,
        f.is_return
    FROM fact_ventes f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_produit p ON f.product_key = p.product_key
    JOIN dim_client c ON f.customer_key = c.customer_key
    JOIN dim_pays py ON f.country_key = py.country_key;
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


# ==========================================
# 4. ETL SCRIPT MANAGEMENT
# ==========================================

def find_script(filename):

    possible_paths = [
        PROJECT_ROOT / filename,
        PROJECT_ROOT / "etl" / filename
    ]

    for path in possible_paths:
        if path.exists():
            return path

    return None



def run_etl_script(
    script_path,
    progress,
    log_area,
    current_logs,
    stage_number,
    total_stages
):

    current_logs.append(f"\n--- Running {script_path.name} ---")
    log_area.code("\n".join(current_logs))

    # Pass database configuration to ETL scripts
    script_env = os.environ.copy()
    script_env.update({
        "ONLINE_RETAIL_DB_HOST": host,
        "ONLINE_RETAIL_DB_PORT": str(port),
        "ONLINE_RETAIL_DB": database,
        "ONLINE_RETAIL_DB_USER": user,
        "ONLINE_RETAIL_DB_PASSWORD": password
    })

    process = subprocess.Popen(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=script_env
    )

    for line in process.stdout:
        current_logs.append(line.rstrip())
        log_area.code("\n".join(current_logs[-100:]))

    return_code = process.wait()

    if return_code != 0:
        current_logs.append(
            f"ERROR: {script_path.name} failed with code {return_code}"
        )
        log_area.code("\n".join(current_logs[-100:]))
        return False

    progress.progress(stage_number / total_stages)
    current_logs.append(f"SUCCESS: {script_path.name}")
    log_area.code("\n".join(current_logs[-100:]))

    return True



# ==========================================
# 5. APPLICATION TABS
# ==========================================

tab_etl, tab_dashboard, tab_olap, tab_prediction = st.tabs([
    "⚙️ ETL Automation",
    "📊 Sales Dashboard",
    "🔎 OLAP Analysis",
    "🤖 ML Prediction"
])


# ==========================================
# TAB 1: ETL AUTOMATION
# ==========================================

with tab_etl:

    st.header("ETL Automation")

    st.write(
        "Upload the Online Retail Excel dataset, "
        "preview its content, and execute the ETL pipeline."
    )

    uploaded_file = st.file_uploader(
        "Choose your Excel dataset",
        type=["xlsx"],
        help="Upload the file Projet7.xlsx"
    )

    if uploaded_file is not None:

        st.success(f"File selected: {uploaded_file.name}")

        try:
            preview_df = pd.read_excel(uploaded_file)

            col1, col2, col3 = st.columns(3)

            col1.metric("Total Rows", f"{len(preview_df):,}")
            col2.metric("Total Columns", len(preview_df.columns))
            col3.metric(
                "Missing Values",
                f"{preview_df.isnull().sum().sum():,}"
            )

            st.subheader("Dataset Preview")
            st.dataframe(
                preview_df.head(10),
                use_container_width=True
            )

            with st.expander("Dataset Information"):
                st.write("Columns:")
                st.write(preview_df.columns.tolist())

                st.write("Data Types:")
                st.write(
                    preview_df.dtypes.astype(str).to_frame("Data Type")
                )

                st.write("Missing Values:")
                st.write(
                    preview_df.isnull().sum().to_frame("Missing Values")
                )

            
            if st.button(
                "Save Dataset and Run ETL",
                type="primary"
            ):
                # Safety: ETL test is restricted to the test database
                if database != "OnlineRetailDW_Test":
                    st.error(
                        "ETL blocked: Please select OnlineRetailDW_Test."
                    )
                    st.stop()
                
                if not password:
                    st.error("Please enter your PostgreSQL password.")
                    st.stop()

                # STEP 1: CHECK DATABASE
                st.subheader("Database Pre-check")

                try:
                    counts = check_warehouse_status()

                    status_df = pd.DataFrame(
                        list(counts.items()),
                        columns=["Table", "Existing Rows"]
                    )

                    st.dataframe(
                        status_df,
                        use_container_width=True,
                        hide_index=True
                    )

                    warehouse_empty = all(
                        count == 0 for count in counts.values()
                    )

                    if not warehouse_empty:

                        st.warning(
                            "ETL execution blocked: "
                            "The Data Warehouse already contains data. "
                            "Existing data has been preserved."
                        )

                        st.stop()

                    st.success(
                        "All warehouse tables are empty. "
                        "ETL execution is allowed."
                    )

                except Exception as e:

                    st.error(f"Database pre-check failed: {e}")
                    st.stop()

                # STEP 2: SAVE DATASET
                saved_file = RAW_FOLDER / "Projet7.xlsx"

                saved_file.write_bytes(
                    uploaded_file.getvalue()
                )

                st.success("Dataset saved successfully!")

                # STEP 3: EXECUTE ETL PIPELINE
                stages = [
                    "01_data_exploration.py",
                    "02_data_cleaning.py",
                    "03_etl.py",
                    "04_fact_loading.py"
                ]

                st.subheader("ETL Execution Progress")

                progress = st.progress(0)
                status = st.empty()
                log_area = st.empty()

                logs = []
                pipeline_success = True

                for index, stage in enumerate(
                    stages, start=1
                ):

                    status.info(
                        f"Stage {index}/{len(stages)}: {stage}"
                    )

                    script_path = find_script(stage)

                    if script_path is None:

                        logs.append(
                            f"ERROR: Script not found: {stage}"
                        )

                        log_area.code("\n".join(logs))
                        pipeline_success = False
                        break

                    success = run_etl_script(
                        script_path,
                        progress,
                        log_area,
                        logs,
                        index,
                        len(stages)
                    )

                    if not success:
                        pipeline_success = False
                        break

                if pipeline_success:

                    progress.progress(1.0)

                    status.success(
                        "ETL Pipeline completed successfully!"
                    )

                    st.cache_data.clear()
                    st.balloons()

                else:

                    status.error(
                        "ETL Pipeline failed. "
                        "Check the execution logs."
                    )


        except Exception as e:
            st.error(f"Unable to preview the dataset: {e}")

    else:

        st.info(
            "Upload an Excel file to preview the dataset "
            "and start the ETL pipeline."
        )


# ==========================================
# TAB 2: SALES DASHBOARD
# ==========================================

with tab_dashboard:

    st.header("Sales Dashboard")

    try:

        df = load_data(
            host,
            port,
            database,
            user,
            password
        )

        st.success("Database connected and data loaded!")

        if st.button("Refresh Dashboard Data"):
            st.cache_data.clear()
            st.rerun()

        # ----------------------------------
        # FILTERS
        # ----------------------------------

        st.sidebar.markdown("---")
        st.sidebar.header("Dashboard Filters")

        years = sorted(df["year"].dropna().unique().tolist())

        selected_years = st.sidebar.multiselect(
            "Select Year",
            years,
            default=years
        )

        countries = sorted(
            df["country"].dropna().unique().tolist()
        )

        selected_countries = st.sidebar.multiselect(
            "Select Countries",
            countries,
            default=countries
        )

        include_cancelled = st.sidebar.checkbox(
            "Include Cancelled Invoices",
            value=True
        )

        include_returns = st.sidebar.checkbox(
            "Include Returns",
            value=True
        )

        filtered_df = df[
            df["year"].isin(selected_years)
            & df["country"].isin(selected_countries)
        ].copy()

        if not include_cancelled:
            filtered_df = filtered_df[
                ~filtered_df["is_cancelled"]
            ]

        if not include_returns:
            filtered_df = filtered_df[
                ~filtered_df["is_return"]
            ]

        if filtered_df.empty:

            st.warning("No data for the selected filters.")

        else:

            # ----------------------------------
            # KPIs
            # ----------------------------------

            st.subheader("Key Performance Indicators")

            total_sales = filtered_df["sales_amount"].sum()
            total_quantity = filtered_df["quantity"].sum()
            transactions = filtered_df["invoice_no"].nunique()
            customers = filtered_df["customer_id"].nunique()

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Sales", f"{total_sales:,.2f}")
            col2.metric("Total Quantity", f"{total_quantity:,.0f}")
            col3.metric("Transactions", f"{transactions:,}")
            col4.metric("Customers", f"{customers:,}")

            # ----------------------------------
            # MONTHLY SALES
            # ----------------------------------

            st.markdown("---")
            st.subheader("Monthly Sales Evolution")

            monthly = (
                filtered_df.groupby(
                    ["year", "month"],
                    as_index=False
                )["sales_amount"].sum()
            )

            monthly["Period"] = (
                monthly["year"].astype(str)
                + "-"
                + monthly["month"].astype(str).str.zfill(2)
            )

            monthly = monthly.sort_values(["year", "month"])

            fig_monthly = px.line(
                monthly,
                x="Period",
                y="sales_amount",
                markers=True,
                title="Monthly Sales Evolution"
            )

            st.plotly_chart(
                fig_monthly,
                use_container_width=True
            )

            # ----------------------------------
            # COUNTRY AND PRODUCT ANALYSIS
            # ----------------------------------

            col1, col2 = st.columns(2)

            with col1:

                top_countries = (
                    filtered_df.groupby(
                        "country",
                        as_index=False
                    )["sales_amount"].sum()
                    .nlargest(10, "sales_amount")
                )

                fig_country = px.bar(
                    top_countries,
                    x="country",
                    y="sales_amount",
                    title="Top 10 Countries by Sales"
                )

                st.plotly_chart(
                    fig_country,
                    use_container_width=True
                )

            with col2:

                top_products = (
                    filtered_df.groupby(
                        "product",
                        as_index=False
                    )["sales_amount"].sum()
                    .nlargest(10, "sales_amount")
                )

                fig_products = px.bar(
                    top_products,
                    x="sales_amount",
                    y="product",
                    orientation="h",
                    title="Top 10 Products by Sales"
                )

                st.plotly_chart(
                    fig_products,
                    use_container_width=True
                )

            # ----------------------------------
            # QUANTITY BY COUNTRY
            # ----------------------------------

            st.markdown("---")
            st.subheader("Quantity Sold by Country")

            quantity_country = (
                filtered_df.groupby(
                    "country",
                    as_index=False
                )["quantity"].sum()
                .nlargest(10, "quantity")
            )

            fig_quantity = px.bar(
                quantity_country,
                x="country",
                y="quantity",
                title="Top 10 Countries by Quantity"
            )

            st.plotly_chart(
                fig_quantity,
                use_container_width=True
            )

            # ----------------------------------
            # DATA PREVIEW
            # ----------------------------------

            st.markdown("---")
            st.subheader("Data Preview")

            col1, col2, col3 = st.columns(3)

            col1.metric("Rows", f"{len(filtered_df):,}")
            col2.metric("Columns", len(filtered_df.columns))
            col3.metric(
                "Countries",
                filtered_df["country"].nunique()
            )

            with st.expander("View First 10 Rows"):
                st.dataframe(
                    filtered_df.head(10),
                    use_container_width=True
                )

            # ----------------------------------
            # EXPORT
            # ----------------------------------

            csv = filtered_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download Filtered Data (CSV)",
                data=csv,
                file_name="online_retail_analysis.csv",
                mime="text/csv"
            )

    except Exception as e:

        st.error(f"Unable to load dashboard: {e}")

        st.info(
            "Check your PostgreSQL configuration "
            "and ensure the database is running."
        )
        
# ==========================================
# TAB 3: OLAP ANALYSIS
# ==========================================

with tab_olap:

    st.header("OLAP Analysis")
    st.write(
        "Explore sales data using multidimensional "
        "analysis operations."
    )

    try:
        olap_df = load_data(
            host, port, database, user, password
        )

        st.success("OLAP data loaded successfully!")

        # ----------------------------------
        # MEASURE SELECTION
        # ----------------------------------

        st.subheader("1. Select Measure")

        measures = {
            "Total Sales": ("sales_amount", "sum"),
            "Total Quantity": ("quantity", "sum"),
            "Average Unit Price": ("unit_price", "mean"),
            "Number of Lines": ("invoice_no", "count")
        }

        selected_measure = st.selectbox(
            "Choose a measure",
            list(measures.keys())
        )

        measure_column, aggregation = measures[
            selected_measure
        ]

        # ----------------------------------
        # OLAP OPERATION
        # ----------------------------------

        st.markdown("---")
        st.subheader("2. Select OLAP Operation")

        operation = st.selectbox(
            "Choose an OLAP operation",
            [
                "Roll-up",
                "Drill-down",
                "Slice",
                "Dice"
            ]
        )

        # ----------------------------------
        # ROLL-UP
        # ----------------------------------

        if operation == "Roll-up":

            st.info(
                "Roll-up: Aggregate detailed data "
                "at a higher level."
            )

            dimension = st.selectbox(
                "Select aggregation level",
                ["Year", "Country", "Product"]
            )

            group_columns = {
                "Year": ["year"],
                "Country": ["country"],
                "Product": ["product"]
            }

            selected_dimensions = group_columns[
                dimension
            ]

            result = (
                olap_df.groupby(selected_dimensions)
                [measure_column]
                .agg(aggregation)
                .reset_index(name=selected_measure)
            )

        # ----------------------------------
        # DRILL-DOWN
        # ----------------------------------

        elif operation == "Drill-down":

            st.info(
                "Drill-down: Explore data at a "
                "more detailed level."
            )

            hierarchy = st.selectbox(
                "Select hierarchy",
                ["Calendar", "Geography"]
            )

            if hierarchy == "Calendar":

                group_columns = ["year", "month"]

            else:

                group_columns = ["country", "product"]

            result = (
                olap_df.groupby(group_columns)
                [measure_column]
                .agg(aggregation)
                .reset_index(name=selected_measure)
            )

        # ----------------------------------
        # SLICE
        # ----------------------------------

        elif operation == "Slice":

            st.info(
                "Slice: Filter the data using "
                "one dimension."
            )

            slice_dimension = st.selectbox(
                "Select dimension",
                ["Year", "Country"]
            )

            if slice_dimension == "Year":

                available_values = sorted(
                    olap_df["year"].dropna().unique().tolist()
                )

                selected_value = st.selectbox(
                    "Select year",
                    available_values
                )

                sliced_df = olap_df[
                    olap_df["year"] == selected_value
                ]

            else:

                available_values = sorted(
                    olap_df["country"].dropna().unique().tolist()
                )

                selected_value = st.selectbox(
                    "Select country",
                    available_values
                )

                sliced_df = olap_df[
                    olap_df["country"] == selected_value
                ]

            result = (
                sliced_df.groupby("year")
                [measure_column]
                .agg(aggregation)
                .reset_index(name=selected_measure)
            )

        # ----------------------------------
        # DICE
        # ----------------------------------

        else:

            st.info(
                "Dice: Filter the data using "
                "multiple dimensions."
            )

            col1, col2 = st.columns(2)

            available_years = sorted(
                olap_df["year"].dropna().unique().tolist()
            )

            available_countries = sorted(
                olap_df["country"].dropna().unique().tolist()
            )

            with col1:

                dice_years = st.multiselect(
                    "Select years",
                    available_years,
                    default=available_years
                )

            with col2:

                dice_countries = st.multiselect(
                    "Select countries",
                    available_countries,
                    default=available_countries
                )

            diced_df = olap_df[
                olap_df["year"].isin(dice_years)
                & olap_df["country"].isin(dice_countries)
            ]

            result = (
                diced_df.groupby(
                    ["year", "country"]
                )[measure_column]
                .agg(aggregation)
                .reset_index(name=selected_measure)
            )

        # ----------------------------------
        # RESULTS
        # ----------------------------------

        st.markdown("---")
        st.subheader("3. Analysis Results")

        st.metric("Number of Results", f"{len(result):,}")

        st.dataframe(
            result,
            use_container_width=True,
            hide_index=True
        )

        # ----------------------------------
        # VISUALIZATION
        # ----------------------------------

        if not result.empty:

            st.subheader("4. OLAP Visualization")

            dimension_columns = [
                column for column in result.columns
                if column != selected_measure
            ]

            if len(dimension_columns) == 1:

                fig = px.bar(
                    result,
                    x=dimension_columns[0],
                    y=selected_measure,
                    title=f"{selected_measure} by "
                          f"{dimension_columns[0]}"
                )

            else:

                fig = px.bar(
                    result,
                    x=dimension_columns[-1],
                    y=selected_measure,
                    color=dimension_columns[0],
                    title=f"{selected_measure} Analysis"
                )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            csv_result = result.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download OLAP Results (CSV)",
                data=csv_result,
                file_name="olap_analysis.csv",
                mime="text/csv"
            )

        else:

            st.warning("No results for the selected operation.")

    except Exception as e:

        st.error(f"OLAP analysis failed: {e}")
        
# ==========================================
# TAB 4: ML SALES PREDICTION
# ==========================================

with tab_prediction:

    st.header("Sales Forecasting")
    st.write(
        "Predict future daily sales using a "
        "Random Forest Machine Learning model."
    )

    try:

        prediction_df = load_data(
            host, port, database, user, password
        )

        # ----------------------------------
        # 1. DATA PREPARATION
        # ----------------------------------

        st.subheader("1. Historical Sales Data")

        prediction_df["full_date"] = pd.to_datetime(
            prediction_df["full_date"]
        )

        # Exclude cancelled invoices and returns
        valid_sales = prediction_df[
            (~prediction_df["is_cancelled"])
            & (~prediction_df["is_return"])
        ].copy()

        daily_sales = (
            valid_sales.groupby("full_date")["sales_amount"]
            .sum()
            .sort_index()
        )

        # Include missing calendar days with zero sales
        daily_sales = daily_sales.asfreq("D", fill_value=0)

        st.metric(
            "Historical Days",
            f"{len(daily_sales):,}"
        )

        st.metric(
            "Total Valid Sales",
            f"{daily_sales.sum():,.2f} GBP"
        )

        if len(daily_sales) < 60:

            st.warning(
                "Not enough historical data "
                "to train the prediction model."
            )

        else:

            # ----------------------------------
            # 2. FEATURE ENGINEERING
            # ----------------------------------

            def create_features(series):

                data = pd.DataFrame({
                    "sales": series
                })

                data["day_of_week"] = data.index.dayofweek
                data["month"] = data.index.month
                data["day_of_year"] = data.index.dayofyear

                data["lag_1"] = data["sales"].shift(1)
                data["lag_7"] = data["sales"].shift(7)
                data["lag_14"] = data["sales"].shift(14)

                data["rolling_mean_7"] = (
                    data["sales"]
                    .shift(1)
                    .rolling(window=7)
                    .mean()
                )

                return data.dropna()

            model_data = create_features(daily_sales)

            features = [
                "day_of_week",
                "month",
                "day_of_year",
                "lag_1",
                "lag_7",
                "lag_14",
                "rolling_mean_7"
            ]

            X = model_data[features]
            y = model_data["sales"]

            # ----------------------------------
            # 3. TRAIN / TEST SPLIT
            # ----------------------------------

            st.markdown("---")
            st.subheader("2. Model Training")

            # Chronological 80% / 20% split (no shuffle)
            split_index = int(len(X) * 0.80)

            X_train = X.iloc[:split_index]
            X_test = X.iloc[split_index:]

            y_train = y.iloc[:split_index]
            y_test = y.iloc[split_index:]

            model = RandomForestRegressor(
                n_estimators=200,
                random_state=42,
                min_samples_leaf=2
            )

            model.fit(X_train, y_train)

            y_pred = model.predict(X_test)

            mae = mean_absolute_error(y_test, y_pred)

            rmse = np.sqrt(
                mean_squared_error(y_test, y_pred)
            )

            col1, col2 = st.columns(2)

            col1.metric(
                "MAE",
                f"{mae:,.2f}"
            )

            col2.metric(
                "RMSE",
                f"{rmse:,.2f}"
            )

            st.caption(
                f"Chronological split: 80% of observations "
                f"({len(X_train):,} days) for training and "
                f"20% ({len(X_test):,} days) for testing. "
                f"The newest observations are kept for testing."
            )

            # ----------------------------------
            # 4. ACTUAL VS PREDICTED
            # ----------------------------------

            st.markdown("---")
            st.subheader("3. Actual vs Predicted Sales")

            comparison = pd.DataFrame({
                "Date": y_test.index,
                "Actual Sales": y_test.values,
                "Predicted Sales": y_pred
            })

            fig_comparison = px.line(
                comparison,
                x="Date",
                y=["Actual Sales", "Predicted Sales"],
                markers=True,
                title="Actual vs Predicted Daily Sales"
            )

            st.plotly_chart(
                fig_comparison,
                use_container_width=True
            )

            # ----------------------------------
            # 5. FUTURE FORECAST
            # ----------------------------------

            st.markdown("---")
            st.subheader("4. Future Sales Forecast")

            forecast_days = st.slider(
                "Number of days to predict",
                min_value=7,
                max_value=30,
                value=30
            )

            # Train final model on all historical data
            final_model = RandomForestRegressor(
                n_estimators=200,
                random_state=42,
                min_samples_leaf=2
            )

            final_model.fit(X, y)

            forecast_history = daily_sales.copy()
            forecast_results = []

            for _ in range(forecast_days):

                next_date = (
                    forecast_history.index[-1]
                    + pd.Timedelta(days=1)
                )

                next_features = pd.DataFrame([{
                    "day_of_week": next_date.dayofweek,
                    "month": next_date.month,
                    "day_of_year": next_date.dayofyear,
                    "lag_1": forecast_history.iloc[-1],
                    "lag_7": forecast_history.iloc[-7],
                    "lag_14": forecast_history.iloc[-14],
                    "rolling_mean_7": (
                        forecast_history.iloc[-7:].mean()
                    )
                }])

                prediction = final_model.predict(
                    next_features[features]
                )[0]

                prediction = max(0, prediction)

                forecast_results.append({
                    "Date": next_date,
                    "Predicted Sales": prediction
                })

                forecast_history.loc[next_date] = prediction

            forecast_df = pd.DataFrame(forecast_results)

            total_forecast = forecast_df[
                "Predicted Sales"
            ].sum()

            col1, col2 = st.columns(2)

            col1.metric(
                "Forecast Period",
                f"{forecast_days} days"
            )

            col2.metric(
                "Forecasted Sales",
                f"{total_forecast:,.2f}"
            )

            fig_forecast = px.line(
                forecast_df,
                x="Date",
                y="Predicted Sales",
                markers=True,
                title="Future Daily Sales Forecast"
            )

            st.plotly_chart(
                fig_forecast,
                use_container_width=True
            )

            st.dataframe(
                forecast_df,
                use_container_width=True,
                hide_index=True
            )

            forecast_csv = forecast_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download Sales Forecast (CSV)",
                data=forecast_csv,
                file_name="sales_forecast.csv",
                mime="text/csv"
            )

    except Exception as e:

        st.error(
            f"Prediction module failed: {e}"
        )

