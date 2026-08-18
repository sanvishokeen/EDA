"""
COVID-19 Layoffs — Data Cleaning (Python / Pandas)
====================================================
Mirrors the SQL cleaning steps from DATA CLEANING/Data Cleaning.sql
Input : DATA CLEANING/layoffs.csv  (raw, 2361 rows)
Output: powerbi_exports/cleaned_for_powerbi.csv  (cleaned)
"""

import pandas as pd  # Pandas is the core library used for reading, cleaning, and manipulating data tables
import numpy as np  # NumPy provides support for mathematical operations and handling missing values (NaN)
import os  # The OS module allows us to interact with the file system (creating paths, checking directories)

# Build the absolute path to the raw data file using the current script's directory
RAW_PATH   = os.path.join(os.path.dirname(__file__), "DATA CLEANING", "layoffs.csv")
# Build the absolute path to the folder where cleaned data will be exported for Power BI
OUT_DIR    = os.path.join(os.path.dirname(__file__), "powerbi_exports")
# Build the absolute path for the final cleaned CSV file
CLEAN_PATH = os.path.join(OUT_DIR, "cleaned_for_powerbi.csv")

# Create the output directory if it doesn't already exist (exist_ok=True prevents errors if it does)
os.makedirs(OUT_DIR, exist_ok=True)

# ── 0. Load raw data ────────────────────────────────────────────────────────
# Read the raw CSV file into a Pandas DataFrame
df = pd.read_csv(RAW_PATH)
# Print a visual separator for the terminal output
print("=" * 60)
print("BEFORE CLEANING")
print("=" * 60)
# Print the total number of rows in the raw dataset
print(f"  Rows            : {len(df):,}")
# Print the names of all the columns available in the raw dataset
print(f"  Columns         : {list(df.columns)}")
print(f"\n  Null counts:")
# Count missing values per column and print them without the default pandas header
print(df.isnull().sum().to_string(header=False))
# Check for and print the number of exactly duplicated rows in the dataset
print(f"\n  Duplicate rows  : {df.duplicated().sum():,}")
# Print the data type of the date column to show that it starts as plain text (object)
print(f"  Date dtype      : {df['date'].dtype}")

# ── 1. Remove duplicates ────────────────────────────────────────────────────
# Store the row count before dropping duplicates so we can calculate how many were removed
before = len(df)
# Drop rows where the combination of these specific columns is exactly the same
df = df.drop_duplicates(
    subset=["company","location","industry","total_laid_off",
            "percentage_laid_off","date","stage","country","funds_raised_millions"]
)
# Print the number of removed duplicates and the new total row count
print(f"\n[Step 1] Removed {before - len(df)} duplicate rows → {len(df):,} remaining")

# ── 2. Standardise text fields ───────────────────────────────────────────────
# Remove any accidental leading or trailing spaces from the company names
df["company"] = df["company"].str.strip()
# Remove whitespace from countries, and also strip any trailing periods (e.g., fixing "United States.")
df["country"]  = df["country"].str.strip().str.rstrip(".")   # "United States." → "United States"
# Create a boolean mask identifying rows where the industry starts with "Crypto" (handling missing values)
crypto_mask = df["industry"].str.startswith("Crypto", na=False)
# Overwrite all variations of Crypto (e.g. "CryptoCurrency", "Crypto Exchange") with just "Crypto"
df.loc[crypto_mask, "industry"] = "Crypto"
# Log how many Crypto records were standardized
print(f"[Step 2] Standardised whitespace + merged {crypto_mask.sum()} Crypto variants")

# ── 3. Convert date string to datetime ──────────────────────────────────────
# Convert the plain text dates into actual datetime objects using the mm/dd/yyyy format (errors="coerce" turns bad dates to NaT)
df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y", errors="coerce")
# Log the new date data type and how many dates failed to parse (NaT)
print(f"[Step 3] Parsed date → {df['date'].dtype}  |  NaT: {df['date'].isna().sum()}")

# ── 4. Convert numeric columns ───────────────────────────────────────────────
# Loop through the columns that should contain numbers
for col in ["total_laid_off","percentage_laid_off","funds_raised_millions"]:
    # Replace the text string "NULL" with actual mathematical NaN values
    df[col] = df[col].replace("NULL", np.nan)
    # Force the column to be a numeric type; any remaining text becomes NaN
    df[col] = pd.to_numeric(df[col], errors="coerce")
# Log the completion of the numeric conversions
print(f"[Step 4] Converted numeric columns to float")

# ── 5. Populate missing industry via same-company forward-fill ───────────────
# If an industry is literally a blank string, replace it with NaN so we can fill it
df["industry"] = df["industry"].replace("", np.nan)
# Create a mapping dictionary: for each company, find the first valid (non-null) industry they belong to
industry_map = df.dropna(subset=["industry"]).groupby("company")["industry"].first()
# Find all the rows where the industry is currently missing
mask = df["industry"].isna()
# Fill those missing industries by looking up the company name in our mapping dictionary
df.loc[mask, "industry"] = df.loc[mask, "company"].map(industry_map)
# Calculate how many empty industry cells were successfully filled
filled = mask.sum() - df["industry"].isna().sum()
# Log the number of successfully imputed industries
print(f"[Step 5] Forward-filled {filled} missing industry values")

# ── 6. Drop rows with no layoff numbers ─────────────────────────────────────
# Save the row count before filtering
before = len(df)
# Drop rows where BOTH total_laid_off AND percentage_laid_off are missing, as they offer no value to the analysis
df = df.dropna(subset=["total_laid_off","percentage_laid_off"], how="all")
# Log how many useless rows were dropped
print(f"[Step 6] Dropped {before - len(df)} rows with no layoff data → {len(df):,} remaining")

# ── 7. Add time helper columns ───────────────────────────────────────────────
# Extract just the year from the datetime object (Int64 allows integers to have NaN values)
df["year"]       = df["date"].dt.year.astype("Int64")
# Extract just the month number (1-12) from the datetime object
df["month"]      = df["date"].dt.month.astype("Int64")
# Create a Year-Month string (e.g., "2023-01") which is extremely useful for line charts and grouping
df["year_month"] = df["date"].dt.to_period("M").astype(str)

# ── Final quality report ─────────────────────────────────────────────────────
# Print a visual separator for the final report
print("\n" + "=" * 60)
print("AFTER CLEANING")
print("=" * 60)
# Print the final total number of usable rows
print(f"  Rows            : {len(df):,}")
# Print the start and end dates of the dataset
print(f"  Date range      : {df['date'].min().date()} → {df['date'].max().date()}")
# Count and print the number of unique industries
print(f"  Industries      : {df['industry'].nunique()}")
# Count and print the number of unique countries
print(f"  Countries       : {df['country'].nunique()}")
# Count and print the number of unique companies
print(f"  Companies       : {df['company'].nunique()}")
# Calculate total missing values for every column
nulls = df.isnull().sum()
# Filter to only show columns that actually have missing data
nulls = nulls[nulls > 0]
# If there are any missing values left, print them out
if len(nulls):
    print(f"\n  Remaining nulls:\n{nulls.to_string(header=False)}")
# Otherwise, confirm the data is fully populated
else:
    print("\n  Remaining nulls: None in key columns")

# Save the final cleaned DataFrame to a CSV file (index=False prevents saving the row numbers)
df.to_csv(CLEAN_PATH, index=False)
# Log the path where the final file was saved
print(f"\n✅ Saved → {CLEAN_PATH}")

# Return df for use by eda_analysis.py
# If this script is executed directly from the terminal, suggest the next step
if __name__ == "__main__":
    print("\nRun eda_analysis.py to generate insights and Power BI exports.")
