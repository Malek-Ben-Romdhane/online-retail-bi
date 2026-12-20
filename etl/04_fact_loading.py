

import pandas as pd
import psycopg2
import os
from psycopg2.extras import execute_values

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

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

try:
    # Prevent duplicate loading
    cursor.execute("SELECT COUNT(*) FROM fact_ventes")
    existing_rows = cursor.fetchone()[0]

    if existing_rows > 0:
        raise ValueError(
            "FACT_VENTES is not empty. Loading stopped."
        )

    # ========================================
    # 3. LOAD DIMENSION KEYS
    # ========================================

    cursor.execute(
        "SELECT stock_code, product_key FROM dim_produit"
    )
    product_map = dict(cursor.fetchall())

    cursor.execute(
        "SELECT customer_id, customer_key FROM dim_client"
    )
    client_map = dict(cursor.fetchall())

    cursor.execute(
        "SELECT country_name, country_key FROM dim_pays"
    )
    country_map = dict(cursor.fetchall())

    print("Dimension keys loaded!")

    # ========================================
    # 4. LOAD FACT TABLE IN BATCHES
    # ========================================

    insert_query = """
        INSERT INTO fact_ventes (
            invoice_no,
            date_key,
            product_key,
            customer_key,
            country_key,
            quantity,
            unit_price,
            sales_amount,
            is_cancelled,
            is_return
        )
        VALUES %s
    """

    total_loaded = 0

    for chunk in pd.read_csv(
        CSV_PATH,
        chunksize=10000,
        dtype={
            "InvoiceNo": str,
            "StockCode": str,
            "CustomerID": str
        },
        parse_dates=["InvoiceDate"]
    ):

        records = []

        for row in chunk.itertuples(index=False):

            date_key = int(
                row.InvoiceDate.strftime("%Y%m%d")
            )

            product_key = product_map[row.StockCode]
            customer_key = client_map[row.CustomerID]
            country_key = country_map[row.Country]

            records.append((
                row.InvoiceNo,
                date_key,
                product_key,
                customer_key,
                country_key,
                int(row.Quantity),
                float(row.UnitPrice),
                float(row.SalesAmount),
                bool(row.IsCancelled),
                int(row.Quantity) < 0
            ))

        execute_values(
            cursor,
            insert_query,
            records,
            page_size=1000
        )

        total_loaded += len(records)

        print("Rows loaded:", total_loaded)

    conn.commit()

    print("\nFACT_VENTES LOADED SUCCESSFULLY!")
    print("Total transactions:", total_loaded)

except Exception as e:
    conn.rollback()
    print("\nERROR:", e)
    raise

finally:
    cursor.close()
    conn.close()
