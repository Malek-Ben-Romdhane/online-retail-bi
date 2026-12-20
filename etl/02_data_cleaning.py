
import pandas as pd
import os

print("=" * 50)
print("ONLINE RETAIL - DATA CLEANING")
print("=" * 50)

# 1. Load data
df = pd.read_csv("data/processed/online_retail.csv")

print("\nInitial rows:", len(df))

# 2. Remove exact duplicates
df = df.drop_duplicates()
print("After removing duplicates:", len(df))

# 3. Handle missing descriptions
df["Description"] = df["Description"].fillna("UNKNOWN PRODUCT")

# 4. Handle missing CustomerID
df["CustomerID"] = (
    df["CustomerID"]
    .astype("Int64")
    .astype("string")
    .fillna("UNKNOWN")
)

# 5. Convert data types
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df["CustomerID"] = df["CustomerID"].astype(str)

# 6. Create sales amount
df["SalesAmount"] = df["Quantity"] * df["UnitPrice"]

# 7. Identify cancelled invoices
df["IsCancelled"] = df["InvoiceNo"].astype(str).str.startswith("C")

# 8. Save cleaned data
output_path = "data/processed/online_retail_clean.csv"
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print("\nFinal rows:", len(df))
print("Missing values after cleaning:")
print(df.isnull().sum())

print("\nCancelled transactions:", df["IsCancelled"].sum())
print("Negative quantities:", (df["Quantity"] < 0).sum())
print("CSV saved:", output_path)

print("\nDATA CLEANING COMPLETED!")
print("\nCustomerID examples:")
print(df["CustomerID"].head(10))

print("\nCustomerID missing:", df["CustomerID"].isna().sum())
print("\nData types:")
print(df.dtypes)