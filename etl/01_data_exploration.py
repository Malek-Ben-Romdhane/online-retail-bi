
# =====================================================
# PROJET LE&BI - ONLINE RETAIL
# Etape 1 : Data Exploration
# =====================================================

import pandas as pd
import numpy as np
import os

print("=" * 50)
print("ONLINE RETAIL - DATA EXPLORATION")
print("=" * 50)

# 1. Chargement du dataset
file_path = "data/raw/Projet7.xlsx"

if os.path.exists(file_path):
    df = pd.read_excel(file_path)
    print("\nDataset loaded successfully!")
else:
    print("\nERROR: Dataset not found!")
    raise FileNotFoundError(file_path)

# 2. Dimensions
print("\nDataset dimensions:")
print("Rows:", df.shape[0])
print("Columns:", df.shape[1])

# 3. Colonnes
print("\nColumn names:")
print(df.columns.tolist())

# 4. Aperçu
print("\nFirst 10 rows:")
print(df.head(10))

# 5. Informations générales
print("\nDataset information:")
df.info()

# 6. Valeurs manquantes
print("\nMissing values:")
print(df.isnull().sum())

# 7. Doublons
print("\nDuplicate rows:", df.duplicated().sum())

# 8. Statistiques descriptives
print("\nDescriptive statistics:")
print(df.describe(include="all").T)

print("\nEXPLORATION COMPLETED!")
