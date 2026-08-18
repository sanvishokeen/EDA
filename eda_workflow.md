# Tech Industry Downsizing Analytics — Full Workflow Explanation

> **Project Goal:** Transform 2,361 raw, messy layoff records into a clean, executive-facing Power BI dashboard that answers: *Who was firing people, when did it peak, and which industries got obliterated?*

---

## Full Pipeline Architecture

```mermaid
flowchart TD
    subgraph Input
        RAW(["DATA CLEANING/layoffs.csv\n2,361 raw records\n(messy types, strings, duplicates)"])
        SQL(["DATA CLEANING/Data Cleaning.sql\nSQL Prototype / Exploration Script"])
    end

    subgraph "Phase 1 — SQL Prototyping (MySQL Workbench)"
        SQL --> S1["Step 1: Copy to layoffs_staging\n(never touch the original)"]  
        S1 --> S2["Step 2: ROW_NUMBER() CTE\nto identify duplicates"]
        S2 --> S3["Step 3: Copy to layoffs_staging2\n(with row_num column baked in)"]
        S3 --> S4["Step 4: DELETE WHERE row_num > 1"]
        S4 --> S5["Step 5: TRIM whitespace\nMerge Crypto variants\nFix 'United States.'"] 
        S5 --> S6["Step 6: STR_TO_DATE()\nConvert text → real DATE column"]
        S6 --> S7["Step 7: Self-JOIN imputation\nFill missing industries\nfrom same company's other rows"]
        S7 --> S8["Step 8: DROP rows where\nboth layoff fields are NULL"]
    end

    SQL -.->|"Logic Mirrored"| P1
    RAW --> P1

    subgraph "Phase 2 — Python ETL (data_cleaning.py)"
        P1["Load layoffs.csv with pd.read_csv()"] 
        P1 --> P2["Drop duplicates across\nall 9 identifying columns"]
        P2 --> P3["str.strip() on company\nstr.rstrip('.') on country\nMerge Crypto variants"]
        P3 --> P4["pd.to_datetime()\nConvert text → datetime objects"]
        P4 --> P5["pd.to_numeric()\nCast laid_off, pct, funds → float"]
        P5 --> P6["groupby().first() industry_map\nMap missing industries by company"]
        P6 --> P7["dropna(subset=layoff cols, how='all')\nRemove uninformative rows"]
        P7 --> P8["Add year / month / year_month\nhelper columns for grouping"]
        P8 --> CLEAN
    end

    CLEAN(["powerbi_exports/cleaned_for_powerbi.csv\n~1,995 clean, typed, enriched records"])

    CLEAN --> EDA

    subgraph "Phase 3 — EDA & Aggregation (eda_analysis.py)"
        EDA["Load cleaned CSV"] 
        EDA --> E1["Group by year_month → sum\n→ cumsum() rolling total"]
        EDA --> E2["Group by industry → sum\nsort descending"]
        EDA --> E3["Group by country → sum\nhead(15)"]
        EDA --> E4["Group by stage → sum\nPie chart slices"]
        EDA --> E5["Group by company+industry → sum\nhead(10)"]
        EDA --> E6["Group by company+year → sum\nrank() within each year\nFilter Rank ≤ 5"]
        EDA --> E7["Group by year → multi-agg\nTotal, Events, Unique Companies,\nAvg % Laid Off"]
    end

    E1 -->|plt.fill_between + plt.plot| C1(["01_monthly_trend.png"])
    E2 -->|ax.barh + data labels| C2(["02_industry_layoffs.png"])
    E3 -->|ax.bar| C3(["03_country_layoffs.png"])
    E4 -->|ax.pie| C4(["04_stage_layoffs.png"])
    E5 -->|ax.barh + cycling palette| C5(["05_top_companies.png"])

    E1 --> PB1(["monthly_layoffs.csv"])
    E2 --> PB2(["industry_layoffs.csv"])
    E3 --> PB3(["country_layoffs.csv"])
    E4 --> PB4(["stage_layoffs.csv"])
    E5 --> PB5(["top_companies.csv"])
    E6 --> PB6(["top_companies_by_year.csv"])
    E7 --> PB7(["yearly_summary.csv"])

    subgraph "Phase 4 — Business Intelligence (Power BI)"
        PB1 & PB2 & PB3 & PB4 & PB5 & PB6 & PB7 --> DASH
        CLEAN --> DASH
        DASH["Power BI Data Model\n(Star-schema relationships)"] --> FINAL(["Interactive Dashboard\nKPI Cards, Filters,\nGeographic Map, Trend Lines"])
    end
```

---

## Phase-by-Phase Explanation

### Phase 1 — SQL Prototype (`DATA CLEANING/Data Cleaning.sql`)

> **Purpose:** This was the *exploration scratchpad*. It ran in MySQL Workbench and was used to *figure out* how to clean the data before writing the Python script.

| Step | SQL Technique Used | What it Found / Fixed |
|---|---|---|
| Staging copy | `CREATE TABLE ... LIKE` + `INSERT SELECT *` | Never modifies the original `layoffs` table |
| Duplicate detection | `ROW_NUMBER() OVER (PARTITION BY ...)` CTE | Assigned row numbers — duplicates have `row_num > 1` |
| Cannot DELETE from CTE | `CREATE TABLE layoffs_staging2` with `row_num` as real column | Workaround for MySQL's CTE limitation |
| Safe update disabled | `SET SQL_SAFE_UPDATES = 0` | MySQL blocks `DELETE` without PK — this lifts that restriction |
| Whitespace cleanup | `TRIM(company)` | Removed invisible leading/trailing spaces |
| Country dot bug | `TRIM(TRAILING '.' FROM country)` | Fixed `"United States."` → `"United States"` |
| Crypto consolidation | `UPDATE ... WHERE industry LIKE 'Crypto%'` | Merged `"Crypto"`, `"CryptoCurrency"`, etc. → `"Crypto"` |
| Date parsing | `STR_TO_DATE(date, '%m/%d/%Y')` + `ALTER COLUMN ... DATE` | Converted text strings to actual SQL `DATE` type |
| Numeric parsing | `NULLIF` + `ALTER COLUMN ... INT/DECIMAL` | Replaced text `'NULL'` with real `NULL` and enforced numeric types |
| Missing industry imputation | Self-JOIN on `company + location` | Borrowed industry from another row of the same company (e.g., Airbnb → Travel) |
| Drop useless rows | `DELETE WHERE total_laid_off IS NULL AND percentage_laid_off IS NULL` | Removed records with zero useful information |
| Cleanup | `ALTER TABLE ... DROP COLUMN row_num` | Removed the helper column from the final table |

---

### Phase 2 — Python ETL (`data_cleaning.py`)

> **Purpose:** A direct Python translation of the SQL logic. This runs fully automatically — no manual SQL editor needed.

| Step | Pandas Tool Used | What it Does |
|---|---|---|
| Load | `pd.read_csv()` | Reads all 2,361 raw rows into a DataFrame |
| Deduplicate | `.drop_duplicates(subset=[...9 cols...])` | Mirrors the SQL `ROW_NUMBER()` logic |
| Trim company | `.str.strip()` | Removes invisible spaces from company names |
| Fix country | `.str.rstrip('.')` | Removes trailing periods |
| Merge Crypto | `str.startswith('Crypto')` + `.loc[mask]` | Unifies all Crypto industry variants |
| Parse dates | `pd.to_datetime(errors='coerce')` | Turns text `'mm/dd/yyyy'` strings into real `datetime` — invalid ones become `NaT` |
| Cast numerics | `pd.to_numeric(errors='coerce')` | Turns `'NULL'` strings and text numbers into proper floats |
| Impute industry | `groupby('company').first()` + `.map()` | Builds a company→industry dictionary and fills blanks |
| Drop empty rows | `.dropna(subset=[...], how='all')` | Removes rows with no layoff data at all |
| Add time helpers | `.dt.year`, `.dt.month`, `.dt.to_period('M')` | Creates `year`, `month`, `year_month` columns for grouping in Power BI |
| Export | `.to_csv(index=False)` | Saves the final `cleaned_for_powerbi.csv` (≈1,995 rows) |

---

### Phase 3 — EDA & Aggregation (`eda_analysis.py`)

> **Purpose:** Extracts business insights through aggregation and generates static charts (for the README) plus pre-aggregated CSVs (for Power BI).

#### Charts Generated

| Chart File | Type | What it Shows | Key Techniques |
|---|---|---|---|
| `01_monthly_trend.png` | Filled Line Chart | Month-by-month layoff volume (Mar 2020 → Mar 2023) | `ax.fill_between()`, `cumsum()`, `mticker.FuncFormatter` |
| `02_industry_layoffs.png` | Horizontal Bar | Which industry sector was hit hardest | `ax.barh()`, `ax.invert_yaxis()`, data label annotations |
| `03_country_layoffs.png` | Vertical Bar | Top 15 countries by total layoffs | `ax.bar()`, `head(15)`, K-format y-axis |
| `04_stage_layoffs.png` | Pie Chart | Which company funding stage (Post-IPO, Series B, etc.) fired most people | `ax.pie()`, `autopct`, `pctdistance` |
| `05_top_companies.png` | Horizontal Bar | The 10 specific companies with the most total layoffs | `ax.barh()`, cycling palette, `ax.invert_yaxis()` |

#### Power BI CSVs Exported

| File | Grain | Used For |
|---|---|---|
| `monthly_layoffs.csv` | 1 row per month | Line chart with running total in Power BI |
| `industry_layoffs.csv` | 1 row per industry | Bar/treemap visual |
| `country_layoffs.csv` | 1 row per country (top 15) | Filled map / geographic visual |
| `stage_layoffs.csv` | 1 row per funding stage | Donut/pie chart |
| `top_companies.csv` | 1 row per company (top 10) | Bar chart visual |
| `top_companies_by_year.csv` | 1 row per company per year (top 5 each year) | Animated bar chart / year-sliced ranking table |
| `yearly_summary.csv` | 1 row per year | KPI cards (Total Fired, Events, Unique Companies, Avg %) |

---

### Phase 4 — Dashboarding (Power BI)

> **Purpose:** Delivers the final interactive, executive-facing business intelligence dashboard.

- **Data Model:** Power BI loads the `cleaned_for_powerbi.csv` as the master fact table, and the pre-aggregated CSVs as summary tables. Cross-filtering allows users to click on any country or industry and see every other visual update instantly.
- **Key Insights the Dashboard Surfaces:**
  - **383,659 total employees laid off** globally across 3 years
  - **January 2023** was the single worst month in history
  - **Consumer** and **Retail** sectors were hit hardest
  - **United States** accounted for the vast majority of global layoffs
  - **Post-IPO companies** were responsible for >50% of total layoffs — late-stage restructuring, not startup failure, was the primary driver

