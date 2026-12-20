

import pandas as pd
import psycopg2
import os
from pygrametl.tables import Dimension
from pygrametl import ConnectionWrapper

# ============================================
# 1. CONFIGURATION
# ============================================

DB_CONFIG = {
    "host": os.getenv("ONLINE_RETAIL_DB_HOST", "localhost"),
    "port": int(os.getenv("ONLINE_RETAIL_DB_PORT", "5432")),
    "database": os.getenv("ONLINE_RETAIL_DB", "OnlineRetailDW"),
    "user": os.getenv("ONLINE_RETAIL_DB_USER", "postgres"),
    "password": os.getenv("ONLINE_RETAIL_DB_PASSWORD", "")
}

CSV_PATH = "data/processed/online_retail_clean.csv"


# ============================================
# 2. CONNECTION
# ============================================

raw_conn = psycopg2.connect(**DB_CONFIG)
raw_conn.autocommit = False

conn = ConnectionWrapper(raw_conn)
cursor = raw_conn.cursor()

print("PostgreSQL connected!")

try:
    # Load CSV
    df = pd.read_csv(CSV_PATH, dtype={"CustomerID": str})
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    print("CSV loaded:", len(df), "rows")

    # ========================================
    # 3. DIMENSIONS
    # ========================================

    date_dim = Dimension(
        name="dim_date",
        key="date_key",
        attributes=[
            "full_date", "day_number", "month_number",
            "month_name", "quarter_number", "year_number",
            "day_name", "is_weekend"
        ],
        lookupatts=["full_date"],
        targetconnection=conn
    )

    product_dim = Dimension(
        name="dim_produit",
        key="product_key",
        attributes=["stock_code", "description"],
        lookupatts=["stock_code"],
        targetconnection=conn
    )

    client_dim = Dimension(
        name="dim_client",
        key="customer_key",
        attributes=["customer_id"],
        lookupatts=["customer_id"],
        targetconnection=conn
    )

    country_dim = Dimension(
        name="dim_pays",
        key="country_key",
        attributes=["country_name"],
        lookupatts=["country_name"],
        targetconnection=conn
    )

    # ========================================
    # 4. LOAD DIM_DATE
    # ========================================

    print("\nLoading DIM_DATE...")

    unique_dates = df["InvoiceDate"].dt.normalize().drop_duplicates()

    for date in unique_dates:
        row = {
            "full_date": date.date(),
            "day_number": date.day,
            "month_number": date.month,
            "month_name": date.strftime("%B"),
            "quarter_number": date.quarter,
            "year_number": date.year,
            "day_name": date.strftime("%A"),
            "is_weekend": date.weekday() >= 5
        }
        row["date_key"] = int(date.strftime("%Y%m%d"))
        date_dim.insert(row)

    print("DIM_DATE loaded!")

    # ========================================
    # 5. LOAD DIM_PRODUIT
    # ========================================

    print("\nLoading DIM_PRODUIT...")

    products = df[["StockCode", "Description"]].drop_duplicates(
        subset=["StockCode"]
    )

    for _, r in products.iterrows():
        product_dim.insert({
            "stock_code": str(r["StockCode"]),
            "description": r["Description"]
        })

    print("DIM_PRODUIT loaded!")

    # ========================================
    # 6. LOAD DIM_CLIENT
    # ========================================

    print("\nLoading DIM_CLIENT...")

    clients = df[["CustomerID"]].drop_duplicates()

    for customer in clients["CustomerID"]:
        client_dim.insert({
            "customer_id": str(customer)
        })

    print("DIM_CLIENT loaded!")

    # ========================================
    # 7. LOAD DIM_PAYS
    # ========================================

    print("\nLoading DIM_PAYS...")

    countries = df[["Country"]].drop_duplicates()

    for country in countries["Country"]:
        country_dim.insert({
            "country_name": country
        })

    print("DIM_PAYS loaded!")

    conn.commit()

    print("\nALL DIMENSIONS LOADED SUCCESSFULLY!")

    # ========================================
    # 8. VERIFICATION
    # ========================================

    for table in [
        "dim_date", "dim_produit",
        "dim_client", "dim_pays"
    ]:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        print(table, ":", cursor.fetchone()[0])

except Exception as e:
    conn.rollback()
    print("\nETL ERROR:", e)
    raise

finally:
    cursor.close()
    conn.close()
