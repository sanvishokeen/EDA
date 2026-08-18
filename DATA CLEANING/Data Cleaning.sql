-- =================================================================================
-- COVID-19 Layoffs — Data Cleaning Prototype (SQL)
-- =================================================================================
-- This script serves as the prototype for cleaning the raw layoffs dataset.
-- The logic here was eventually translated into data_cleaning.py for automation.

-- First, view the raw, untouched data to understand what we are working with
Select *
from layoffs;

-- 1. Remove Duplicates
-- 2. Standardize the Data
-- 3. Null Values or blank values
-- 4. Remove Any Columns not relevant

-- Create an empty structural copy of the raw table so we don't mess up the original data
CREATE TABLE layoffs_staging
LIKE layoffs;

-- Verify the new staging table was created (it will be empty at this point)
SELECT *
FROM layoffs_staging;

-- Copy all the raw data into our new staging table
INSERT layoffs_staging
SELECT *
FROM layoffs;

-- =================================================================================
-- (1) REMOVING DUPLICATES
-- =================================================================================

-- Use a Common Table Expression (CTE) to assign a row number to every record.
-- PARTITION BY checks every single column. If two rows have identical values across 
-- all columns, the first one gets row_num=1, and the duplicate gets row_num=2.
WITH duplicate_cte AS
(
SELECT *,
ROW_NUMBER() OVER(
PARTITION BY company, location, industry, total_laid_off, percentage_laid_off,`date`, stage, country, funds_raised_millions) as row_num
from layoffs_staging
)
-- Select only the rows where row_num is greater than 1 (meaning they are duplicates)
SELECT *
FROM duplicate_cte
WHERE row_num>1 ;

-- Manually check a specific company to visually confirm if the CTE found real duplicates
SELECT * 
FROM layoffs_staging
WHERE company = 'Casper'; -- DUPLICATES EXIST


-- Because MySQL doesn't easily allow deleting directly from a CTE, we create a second 
-- staging table that actually includes the 'row_num' as a hardcoded column.
CREATE TABLE `layoffs_staging2` (
  `company` text,
  `location` text,
  `industry` text,
  `total_laid_off` text,
  `percentage_laid_off` text,
  `date` text,
  `stage` text,
  `country` text,
  `funds_raised_millions` text,
  `row_num` int
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Verify the new table was created
SELECT *
from layoffs_staging2;

-- Insert all the data into the new table, calculating the row_num on the fly
insert into layoffs_staging2
SELECT *,
ROW_NUMBER() OVER(
PARTITION BY company, location, industry, total_laid_off, percentage_laid_off,`date`, stage, country, funds_raised_millions) as row_num
from layoffs_staging;

-- Turn off MySQL's safe update mode so we can run a DELETE query without a primary key
SET SQL_SAFE_UPDATES = 0;

-- Delete all rows that are exact duplicates of an earlier row
DELETE
FROM layoffs_staging2
WHERE row_num>1 ;

-- Verify that the duplicates for Casper are gone
SELECT * 
FROM layoffs_staging2
WHERE company = 'Casper'; -- NO DUPLICATES exist NOW

-- Take a look at the newly de-duplicated dataset
SELECT * 
FROM layoffs_staging2;


-- =================================================================================
-- (2) STANDARDIZING DATA
-- =================================================================================

-- Use TRIM to remove any accidental spaces at the beginning or end of company names
UPDATE layoffs_staging2
SET company= TRIM(company); -- removed spaces from company values

-- Check all unique industries to spot spelling errors or inconsistencies
SELECT DISTINCT industry
FROM layoffs_staging2
ORDER BY 1; -- crypto, crypto currency, cryptocurrency is same SO EDIT

-- View all the rows that have some variation of 'Crypto'
SELECT *
FROM layoffs_staging2
WHERE industry like 'Crypto%';

-- Standardize all variations to just say 'Crypto'
update layoffs_staging2
SET INDUSTRY='Crypto'
where industry like 'Crypto%'; -- fixed

-- Check location names for inconsistencies
SELECT DISTINCT location
FROM layoffs_staging2
ORDER BY 1; -- correct

-- Check country names for inconsistencies
SELECT DISTINCT country
FROM layoffs_staging2
ORDER BY 1; -- problem in united states

-- View the fix before applying it: TRIM(TRAILING '.') removes dots from the end of the string
SELECT DISTINCT country, TRIM(TRAILING '.' from country)
FROM layoffs_staging2
ORDER BY 1; 

-- Apply the fix to remove the trailing period from "United States."
update layoffs_staging2
set country=TRIM(TRAILING '.' from country)
WHERE COUNTRY LIKE 'United States%'; -- fixed

-- Check the overall data again to inspect the date column
SELECT * 
FROM layoffs_staging2; -- date is in text format not 'date'

-- Isolate just the date column to look at its current string format
select `date` from layoffs_staging2;

-- Test the str_to_date function to ensure it parses the text 'mm/dd/yyyy' correctly
select `date`,
str_to_date(`date`,'%m/%d/%Y')
from layoffs_staging2;

-- Update the column in place, converting the text string into a proper SQL Date object
update layoffs_staging2
set `date`= str_to_date(`date`,'%m/%d/%Y')
where `date`!='NULL';

-- Now that the data inside is formatted correctly, change the actual column data type to DATE
ALTER TABLE layoffs_staging2
MODIFY COLUMN `date` DATE; -- TEXT TO DATE FORMAT

-- Verify the changes
select *
from layoffs_staging2;

-- funds, total laid off, percentage laid off in text

-- Convert the literal string word 'NULL' into an actual SQL NULL value for funds raised
UPDATE layoffs_staging2
SET funds_raised_millions = NULL
WHERE TRIM(funds_raised_millions) = 'NULL';
-- Change the column type from Text to a Decimal number (up to 10 digits, 2 decimal places)
ALTER TABLE layoffs_staging2
MODIFY COLUMN funds_raised_millions DECIMAL(10,2);


-- Convert the literal string word 'NULL' into an actual SQL NULL value for total laid off
UPDATE layoffs_staging2
SET total_laid_off = NULL
WHERE TRIM(total_laid_off) = 'NULL';
-- Change the column type from Text to a standard Integer
ALTER TABLE layoffs_staging2
MODIFY COLUMN total_laid_off INT;

-- Convert the literal string word 'NULL' into an actual SQL NULL value for percentage
UPDATE layoffs_staging2
SET percentage_laid_off = NULL
WHERE TRIM(percentage_laid_off) = 'NULL';
-- Change the column type from Text to a Decimal number
ALTER TABLE layoffs_staging2
MODIFY COLUMN percentage_laid_off DECIMAL(5,2);



-- =================================================================================
-- (3) Deal with NULL/BLANK Values
-- =================================================================================

-- Double-check and force any remaining 'NULL' strings across these three columns into real NULLs
UPDATE layoffs_staging2
SET
	funds_raised_millions=NULLIF(TRIM(UPPER(funds_raised_millions)), 'NULL'),
    total_laid_off = NULLIF(TRIM(UPPER(total_laid_off)), 'NULL'),
    percentage_laid_off = NULLIF(TRIM(UPPER(percentage_laid_off)), 'NULL')
WHERE
   TRIM(UPPER(funds_raised_millions)) = 'NULL' OR
   TRIM(UPPER(total_laid_off)) = 'NULL'
    OR TRIM(UPPER(percentage_laid_off)) = 'NULL'; -- converts string 'NULL' values to actual NULL values
    
-- Convert empty strings in the industry column into proper NULLs so we can work with them
UPDATE layoffs_staging2
SET industry=NULL
WHERE industry='';

-- Find rows that are completely missing layoff numbers (both total and percentage)
select *
from layoffs_staging2
where total_laid_off is NULL AND percentage_laid_off is NULL;

-- Find rows missing their industry classification
select *
from layoffs_staging2
where industry is NULL OR industry=''; 

-- Check if we have other records for 'Airbnb' that DO have an industry listed
select *
from layoffs_staging2
where company='Airbnb'; -- yes it has two values, one null other Travel


-- Create a self-join query to look for instances where a company is missing its industry 
-- in one row (t1), but has it populated in another row (t2)
select t1.industry, t2.industry
from layoffs_staging2 t1
JOIN layoffs_staging2 t2
	ON t1.company=t2.company
    AND t1.location=t2.location
WHERE (t1.industry is NULL)
AND t2.industry is NOT NULL;

-- Execute the self-join update: copy the industry from the good row (t2) to the missing row (t1)
UPDATE layoffs_staging2 t1
JOIN layoffs_staging2 t2
	ON t1.company=t2.company
SET t1.industry=t2.industry
WHERE (t1.industry is NULL)
AND t2.industry is NOT NULL;

-- Verify the data to see if the missing industries were filled
select *
from layoffs_staging2;

-- =================================================================================
-- (4) Remove Any Columns not relevant
-- =================================================================================

-- Isolate the rows that don't have any layoff metrics at all
select *
from layoffs_staging2
where total_laid_off is NULL AND percentage_laid_off is NULL;
-- this data is not needed

-- Delete those useless rows because they offer no value to our analysis
DELETE
from layoffs_staging2
where total_laid_off is NULL AND percentage_laid_off is NULL;

-- Drop the temporary 'row_num' column we created earlier for deduplication since we are done with it
alter table layoffs_staging2
drop COLUMN row_num;

-- Final look at the pristine, cleaned dataset
select *
from layoffs_staging2;
