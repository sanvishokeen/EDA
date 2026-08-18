"""
COVID-19 Layoffs — EDA & Power BI Export
==========================================
Runs after data_cleaning.py.
Produces:
  charts/           → PNG charts for README
  powerbi_exports/  → Aggregated CSVs for Power BI dashboard
"""

import pandas as pd  # Pandas is used for all the data grouping, aggregation, and ranking operations
import numpy as np  # NumPy provides support for numerical operations
import matplotlib  # Matplotlib is the foundational plotting library in Python
matplotlib.use("Agg")  # Force matplotlib to not use any Xwindows backend (runs headless without opening windows)
import matplotlib.pyplot as plt  # Pyplot provides the MATLAB-like plotting interface
import matplotlib.ticker as mticker  # Ticker is used to format the numbers on chart axes (e.g., adding commas or 'K')
import seaborn as sns  # Seaborn sits on top of matplotlib to make charts look beautiful out-of-the-box
import os, sys  # OS and Sys are used for interacting with the operating system (paths, running other scripts)

# ── Paths ────────────────────────────────────────────────────────────────────
# Get the directory where this script is located
BASE       = os.path.dirname(__file__)
# Build the path to the cleaned CSV file produced by the data_cleaning script
CLEAN_PATH = os.path.join(BASE, "powerbi_exports", "cleaned_for_powerbi.csv")
# Define where the generated PNG charts will be saved
CHARTS_DIR = os.path.join(BASE, "charts")
# Define where the aggregated CSV exports for Power BI will be saved
PB_DIR     = os.path.join(BASE, "powerbi_exports")
# Create the charts directory if it doesn't already exist
os.makedirs(CHARTS_DIR, exist_ok=True)
# Create the Power BI exports directory if it doesn't already exist
os.makedirs(PB_DIR, exist_ok=True)

# Run cleaning if needed
# Check if the cleaned data file exists yet; if not, we must run the cleaning script first
if not os.path.exists(CLEAN_PATH):
    print("Running data_cleaning.py first...")
    import runpy  # The runpy module allows us to execute another Python script directly from this one
    # Execute data_cleaning.py as if we had typed `python data_cleaning.py` in the terminal
    runpy.run_path(os.path.join(BASE, "data_cleaning.py"))

# Load the cleaned dataset, making sure Pandas parses the 'date' column as datetime objects
df = pd.read_csv(CLEAN_PATH, parse_dates=["date"])
# Log how many rows were loaded
print(f"Loaded cleaned data: {len(df):,} rows\n")

# ── Palette ───────────────────────────────────────────────────────────────────
# Define a custom color palette (hex codes) for all our charts to maintain a consistent theme
PALETTE = ["#1a1a2e","#16213e","#0f3460","#533483","#e94560","#f5a623","#7bed9f","#70a1ff","#ff6b81","#2ed573"]
# Apply the Seaborn whitegrid style and set our custom colors as the default palette
sns.set_theme(style="whitegrid", palette=PALETTE)
# Update the global matplotlib parameters to use a sans-serif font and render at high resolution (150 DPI)
plt.rcParams.update({"font.family":"sans-serif","figure.dpi":150})

# ═══════════════════════════════════════════════════════════════════════════════
# 1. ROLLING MONTHLY LAYOFFS  (for line chart in Power BI)
# ═══════════════════════════════════════════════════════════════════════════════
# Create a summarized table of layoffs per month
monthly = (
    df.groupby("year_month")["total_laid_off"]  # Group by the year-month column and look at the total laid off
    .sum()  # Calculate the sum for each month
    .reset_index()  # Flatten the index back into normal columns
    .rename(columns={"year_month":"Month","total_laid_off":"Monthly_Layoffs"})  # Give the columns clean names for BI
    .sort_values("Month")  # Ensure the data is sorted chronologically
)
# Calculate a running total (cumulative sum) of layoffs over time
monthly["Rolling_Total"] = monthly["Monthly_Layoffs"].cumsum()
# Export this monthly aggregated table to a CSV for Power BI
monthly.to_csv(os.path.join(PB_DIR,"monthly_layoffs.csv"), index=False)

# Chart
# Create a new figure and axis for the plot, defining its dimensions (width 12, height 4)
fig, ax = plt.subplots(figsize=(12,4))
# Fill the area under the line chart with a semi-transparent red color
ax.fill_between(range(len(monthly)), monthly["Monthly_Layoffs"], alpha=0.3, color="#e94560")
# Draw the actual line for monthly layoffs in solid red
ax.plot(range(len(monthly)), monthly["Monthly_Layoffs"], color="#e94560", linewidth=2)
# Set the x-axis tick marks to appear only every 3 months to prevent overcrowding
ax.set_xticks(range(0, len(monthly), 3))
# Apply the month labels to the ticks, rotate them 45 degrees, align right, and make the font small
ax.set_xticklabels(monthly["Month"].iloc[::3], rotation=45, ha="right", fontsize=8)
# Format the y-axis numbers to include commas (e.g., 100,000 instead of 100000)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{int(x):,}"))
# Add a bold title to the chart
ax.set_title("Monthly Layoffs (Mar 2020 – Mar 2023)", fontsize=13, fontweight="bold")
# Label the y-axis
ax.set_ylabel("Employees Laid Off")
# Automatically adjust the padding so labels don't get cut off
plt.tight_layout()
# Save the chart as a PNG file in the charts directory
plt.savefig(os.path.join(CHARTS_DIR,"01_monthly_trend.png"))
# Close the figure to free up memory
plt.close()
# Log success
print("✅ Chart 1: Monthly trend")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. LAYOFFS BY INDUSTRY
# ═══════════════════════════════════════════════════════════════════════════════
# Create a summarized table of total layoffs broken down by industry sector
industry = (
    df.groupby("industry")["total_laid_off"]  # Group by industry and look at the layoff numbers
    .sum()  # Total the layoffs for each industry
    .reset_index()  # Flatten the index back to columns
    .rename(columns={"industry":"Industry","total_laid_off":"Total_Laid_Off"})  # Clean up column names
    .sort_values("Total_Laid_Off", ascending=False)  # Sort so the hardest-hit industries are at the top
    .dropna()  # Remove any rows where the layoff data is missing
)
# Export this industry table to CSV for Power BI
industry.to_csv(os.path.join(PB_DIR,"industry_layoffs.csv"), index=False)

# Create a figure for a horizontal bar chart
fig, ax = plt.subplots(figsize=(10,6))
# Draw the horizontal bars, applying our custom color palette (cycling through colors)
bars = ax.barh(industry["Industry"], industry["Total_Laid_Off"], color=PALETTE[:len(industry)])
# Invert the y-axis so the industry with the most layoffs appears at the very top
ax.invert_yaxis()
# Format the x-axis numbers to show as 'K' (thousands) to keep the axis clean
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{int(x/1000)}K"))
# Add a bold title
ax.set_title("Total Layoffs by Industry", fontsize=13, fontweight="bold")
# Label the x-axis
ax.set_xlabel("Employees Laid Off")
# Loop through every single bar that was drawn on the chart
for bar, val in zip(bars, industry["Total_Laid_Off"]):
    # Add a text label directly to the right of each bar showing the exact number (with commas)
    ax.text(bar.get_width()+500, bar.get_y()+bar.get_height()/2,
            f"{int(val):,}", va="center", fontsize=8)
# Adjust padding
plt.tight_layout()
# Save the chart as a PNG
plt.savefig(os.path.join(CHARTS_DIR,"02_industry_layoffs.png"))
# Close the figure
plt.close()
# Log success
print("✅ Chart 2: Industry breakdown")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. TOP 15 COUNTRIES
# ═══════════════════════════════════════════════════════════════════════════════
# Summarize the total layoffs by country
country = (
    df.groupby("country")["total_laid_off"]  # Group by country
    .sum()  # Calculate the sum of layoffs
    .reset_index()  # Flatten the index
    .rename(columns={"country":"Country","total_laid_off":"Total_Laid_Off"})  # Clean column names
    .sort_values("Total_Laid_Off", ascending=False)  # Sort descending (worst hit at the top)
    .head(15)  # Keep only the top 15 countries to avoid cluttering the chart
)
# Export to CSV for Power BI mapping visuals
country.to_csv(os.path.join(PB_DIR,"country_layoffs.csv"), index=False)

# Create a figure for a vertical bar chart
fig, ax = plt.subplots(figsize=(10,5))
# Draw the vertical bars, using a single dark blue color for all countries
ax.bar(country["Country"], country["Total_Laid_Off"], color="#0f3460")
# Set the country labels on the x-axis, rotate them 40 degrees for readability, align right
ax.set_xticklabels(country["Country"], rotation=40, ha="right", fontsize=9)
# Format the y-axis to show values in thousands (K)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{int(x/1000)}K"))
# Add the chart title
ax.set_title("Top 15 Countries by Total Layoffs", fontsize=13, fontweight="bold")
# Label the y-axis
ax.set_ylabel("Employees Laid Off")
# Adjust layout
plt.tight_layout()
# Save the chart
plt.savefig(os.path.join(CHARTS_DIR,"03_country_layoffs.png"))
# Close figure
plt.close()
# Log success
print("✅ Chart 3: Country breakdown")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. LAYOFFS BY COMPANY STAGE
# ═══════════════════════════════════════════════════════════════════════════════
# Group layoffs by the funding stage of the company (e.g., Post-IPO, Series B, Seed)
stage = (
    df.groupby("stage")["total_laid_off"]  # Group by stage
    .sum()  # Calculate total layoffs per stage
    .reset_index()  # Flatten index
    .rename(columns={"stage":"Stage","total_laid_off":"Total_Laid_Off"})  # Rename columns
    .sort_values("Total_Laid_Off", ascending=False)  # Sort from most to least
    .dropna()  # Drop rows where the stage was unknown
)
# Export to CSV for Power BI
stage.to_csv(os.path.join(PB_DIR,"stage_layoffs.csv"), index=False)

# Create a figure for a pie chart
fig, ax = plt.subplots(figsize=(9,5))
# Draw the pie chart, auto-calculating percentages, using the custom palette, and starting from angle 140
wedges, texts, autotexts = ax.pie(
    stage["Total_Laid_Off"], labels=stage["Stage"],
    autopct="%1.1f%%", colors=PALETTE[:len(stage)],
    pctdistance=0.8, startangle=140
)
# Reduce the font size of the percentage labels inside the pie slices
for t in autotexts: t.set_fontsize(8)
# Set the title
ax.set_title("Layoffs by Company Stage", fontsize=13, fontweight="bold")
# Adjust layout
plt.tight_layout()
# Save the pie chart
plt.savefig(os.path.join(CHARTS_DIR,"04_stage_layoffs.png"))
# Close figure
plt.close()
# Log success
print("✅ Chart 4: Company stage")

# ═══════════════════════════════════════════════════════════════════════════════
# 5. TOP 10 COMPANIES ALL-TIME
# ═══════════════════════════════════════════════════════════════════════════════
# Find the specific companies that fired the most people across the whole dataset
top_companies = (
    df.groupby(["company","industry"])["total_laid_off"]  # Group by company and keep industry for context
    .sum()  # Calculate total layoffs for that company
    .reset_index()  # Flatten index
    .rename(columns={"company":"Company","industry":"Industry","total_laid_off":"Total_Laid_Off"})  # Rename columns
    .sort_values("Total_Laid_Off", ascending=False)  # Rank them descending
    .head(10)  # Keep only the absolute worst top 10 offenders
)
# Export to CSV for Power BI
top_companies.to_csv(os.path.join(PB_DIR,"top_companies.csv"), index=False)

# Create a figure for a horizontal bar chart
fig, ax = plt.subplots(figsize=(10,5))
# Generate a list of colors by cycling through our palette so each bar has a distinct color
colors = [PALETTE[i % len(PALETTE)] for i in range(len(top_companies))]
# Draw the horizontal bars
ax.barh(top_companies["Company"], top_companies["Total_Laid_Off"], color=colors)
# Invert y-axis so the #1 company is at the top of the chart
ax.invert_yaxis()
# Format x-axis in thousands (K)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{int(x/1000)}K"))
# Set title
ax.set_title("Top 10 Companies by Total Layoffs", fontsize=13, fontweight="bold")
# Set x-axis label
ax.set_xlabel("Employees Laid Off")
# Adjust layout
plt.tight_layout()
# Save the chart
plt.savefig(os.path.join(CHARTS_DIR,"05_top_companies.png"))
# Close figure
plt.close()
# Log success
print("✅ Chart 5: Top companies")

# ═══════════════════════════════════════════════════════════════════════════════
# 6. TOP 5 COMPANIES PER YEAR (for Power BI ranking visual)
# ═══════════════════════════════════════════════════════════════════════════════
# Aggregate layoffs by both company and the year it happened
company_year = (
    df.groupby(["company","year"])["total_laid_off"]  # Group by company and year
    .sum()  # Calculate total layoffs
    .reset_index()  # Flatten
    .rename(columns={"company":"Company","year":"Year","total_laid_off":"Total_Laid_Off"})  # Rename
    .dropna()  # Remove nulls
)
# Create a dense rank for each company WITHIN each year, based on how many people they fired
company_year["Rank"] = company_year.groupby("Year")["Total_Laid_Off"].rank(ascending=False, method="dense").astype(int)
# Filter down to only keep the companies that ranked 1st through 5th in any given year, then sort
top5_year = company_year[company_year["Rank"] <= 5].sort_values(["Year","Rank"])
# Export this ranking table to CSV for Power BI matrix/table visuals
top5_year.to_csv(os.path.join(PB_DIR,"top_companies_by_year.csv"), index=False)
# Log success
print("✅ Export: Top 5 companies per year")

# ═══════════════════════════════════════════════════════════════════════════════
# 7. YEARLY SUMMARY (KPI cards in Power BI)
# ═══════════════════════════════════════════════════════════════════════════════
# Calculate high-level Key Performance Indicators (KPIs) aggregated by year
yearly = (
    df.groupby("year").agg(
        Total_Laid_Off=("total_laid_off","sum"),        # Total humans fired that year
        Total_Events=("company","count"),               # Total number of layoff announcements made
        Unique_Companies=("company","nunique"),         # Total number of unique companies doing the firing
        Avg_Pct_Laid_Off=("percentage_laid_off","mean") # On average, what % of the workforce was cut?
    ).reset_index()
    .rename(columns={"year":"Year"})  # Clean column name
    .dropna(subset=["Year"])  # Ensure the year is valid
)
# Round the average percentage to 3 decimal places for neatness
yearly["Avg_Pct_Laid_Off"] = yearly["Avg_Pct_Laid_Off"].round(3)
# Export the KPI summary to CSV for use in Power BI top-level metric cards
yearly.to_csv(os.path.join(PB_DIR,"yearly_summary.csv"), index=False)
# Log success
print("✅ Export: Yearly summary (KPI)")

# ═══════════════════════════════════════════════════════════════════════════════
# Summary print
# ═══════════════════════════════════════════════════════════════════════════════
# Print a visual separator for the final terminal output
print("\n" + "=" * 60)
print("EDA COMPLETE — KEY INSIGHTS")
print("=" * 60)
# Extract key headline metrics from the dataframes we just built
total = int(df["total_laid_off"].sum())  # Total layoffs ever
peak_month = monthly.loc[monthly["Monthly_Layoffs"].idxmax(), "Month"]  # The single worst month in history
top_industry = industry.iloc[0]["Industry"]  # The #1 hardest hit industry
top_country  = country.iloc[0]["Country"]  # The #1 hardest hit country
top_company  = top_companies.iloc[0]["Company"]  # The single company that fired the most people
# Print the headline metrics to the terminal for the user to see instantly
print(f"  Total employees laid off : {total:,}")
print(f"  Peak month               : {peak_month}")
print(f"  Hardest hit industry     : {top_industry}")
print(f"  Hardest hit country      : {top_country}")
print(f"  Company with most layoffs: {top_company}")
# Print instructions on where to find the generated files
print(f"\n  Power BI CSVs → powerbi_exports/")
print(f"  Charts        → charts/")
print(f"\n✅ All done. Import CSVs into Power BI to build the dashboard.")
