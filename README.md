# Life Expectancy and GDHI Data Warehouse

An OLAP-style data warehouse in **MongoDB** (Atlas) linking ONS life expectancy to Gross Disposable Household Income (GDHI) per head for UK local authorities, plus machine learning models that predict life expectancy from income and other features.

## Data sources (Office for National Statistics, Open Government Licence)
- Life expectancy for local areas of the UK, 2001-03 to 2022-24: `data/raw/lifeexpectancylocalareas.xlsx`
- Regional gross disposable household income, local authorities by ITL1 region, 1997 to 2022 (12 regional files): `data/raw/gdhi/`

## Folder structure
- `data/raw/`: original ONS Excel files, untouched
- `data/clean/`: cleaned CSVs, JSON Lines for MongoDB, cleaning log
- `notebooks/`: 01 clean and merge, 02 MongoDB and queries, 03 machine learning
- `docs/`: result tables and figures used in the presentation
- `slides/`: presentation

## How to run
1. Install packages: `python3 -m pip install -r requirements.txt`
2. Run `notebooks/01_clean_and_merge.ipynb` from top to bottom. It cleans both sources, creates income quintiles, merges them and writes `data/clean/*.jsonl` and `data/clean/cleaning_log.csv`.
3. Create a free MongoDB Atlas cluster, a database user, and allow network access. Run `notebooks/02_mongodb_queries.ipynb`. It asks for the Atlas connection string and password when it runs, so no credentials are stored in the repository. It loads the two collections, runs the five required queries and draws the charts.
4. Run `notebooks/03_machine_learning.ipynb` to train and compare the two models.

## Warehouse design
- **Fact collection `life_expectancy_facts`**: one document per area x period x sex x age (0 or 60), 31,592 documents. Measures: life expectancy, confidence interval, GDHI per head. Dimensions are embedded in each document: area (code, name, country), time (period, middle year), sex, age and income quintile.
- **Collection `gdhi_per_head`**: one document per area and year (9,386 documents), used for expected income so GDHI values are not repeated.

### Design decisions
- **Embedded dimensions.** MongoDB is document-oriented. The dimensions are small and rarely change, so embedding them avoids joins at query time.
- **Income bands** do not exist in the raw data. Areas are ranked by GDHI per head within each year and split into quintiles, so bands stay comparable as incomes rise.
- **Periods to years.** Life expectancy uses three-year periods and GDHI uses single years, so they are matched on the middle year of each period.
- **Left merge** with `validate="many_to_one"` and `indicator=True`. Every life expectancy row is kept. GDHI ends in 2022, so the period 2022 to 2024 has no income band, but area queries still work for it.
- **Separate GDHI collection** for expected income, because in the merged facts each GDHI value repeats on many rows and averaging there would be wrong.
- **Local authorities only.** English counties (E10), regions, countries and health boards are removed to avoid double counting.
- **Ages 0 and 60 only**, as the brief requires.
- **Code fixes.** Barnsley and Sheffield have different area codes in the two datasets and were recoded. City of London and Isles of Scilly have no life expectancy in the source (small numbers, ONS note), so they appear only in the GDHI collection.

## The five queries (notebook 02)
1. Life expectancy at birth for a given area
2. Life expectancy at age 60 for a given area
3. Life expectancy at birth for an income band
4. Life expectancy at age 60 for an income band
5. Expected income (GDHI per head) for a given area

## Results
- Mean life expectancy at birth rises from 81.0 (women) and 76.9 (men) in the poorest income band to 84.7 and 80.9 in the richest band (2021 to 2023), a gap of about 4 years.
- Machine learning (notebook 03, predicting life expectancy at birth, split by area): tuned Random Forest RMSE 0.94 years, R squared 0.87; Linear Regression RMSE 1.26, R squared 0.77; baseline RMSE 2.62. GDHI alone explains about 19% of the variation. In the linear model, areas with 10,000 pounds more GDHI per head had about 1.5 years higher life expectancy, holding sex, country and year fixed.

## Challenges
- **Data integration:** boundary changes (different codes for the same council), different time resolutions, areas missing from one source.
- **Privacy and security:** the data are published area-level aggregates with no personal information. The database password is typed at run time and never committed. Atlas network access is open for coursework and would be restricted to known addresses in a real system.
- **Scaling and storage:** about 40,000 small documents fit easily on one cluster. At larger scale the facts could be sharded by area code, with replica sets for fault tolerance.
- **Limits of the analysis:** area averages cannot describe individuals, and the relationship between income and life expectancy is an association, not proof of cause.