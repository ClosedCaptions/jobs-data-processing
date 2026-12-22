# Job Market Skills Analysis

Which skills do employers actually ask for? This project takes **169 job postings** for student and early-career roles, sorts them into **65 job titles**, extracts **203 distinct skills**, and presents the results in a Power BI dashboard.

## Key findings

- **Python** (70 postings) and **SQL** (53) are the most requested skills by a wide margin, followed by Microsoft Excel (34), Java (31) and cloud services (30).
- **Software Engineer** (32), **Student Program / Fellowship** (26) and **Data Analyst** (15) are the most common roles.
- Requirements differ by role:
  - Software Engineer: Python, Java, C++.
  - Data Analyst: SQL, Power BI, Tableau, Excel.
  - Business Analyst: Excel, data analysis, PowerPoint.
- 97% of skill mentions are technical skills. The most common non-technical requirements are industry knowledge such as finance, HR systems and supply chain.

The full results are in [output/report_summary.xls](output/report_summary.xls).

## How it works

```
job tracker (.xlsx) ──► scripts/import_tracker.py ──► data/jobs.xlsx
                                                          │
                       skill extraction (rules in .github/agents/instructions.md)
                                                          ▼
                       output/report.xls ──► scripts/make_summary.py ──► output/report_summary.xls
                                                          │
                       scripts/make_powerbi_data.py ──► powerbi/data/*.csv
                                                          │
                       scripts/make_powerbi_project.py ──► powerbi/Jobs Dashboard.pbip
```

1. **Collect.** `import_tracker.py` turns a personal job-application tracker into one clean dataset, and removes postings that appear more than once.
2. **Extract and normalize.** Each posting's requirements are reduced to individual skills, following the rules in [instructions.md](.github/agents/instructions.md):
   - synonyms are merged (for example "Python Programming" counts as "Python");
   - generic soft skills such as "teamwork" are dropped;
   - similar job titles are grouped under one title (for example "Software Developer (Co-op)" counts as "Software Engineer").
3. **Summarize.** The report counts postings per title and mentions per skill, and lists the top 5 skills for each title.
4. **Visualize.** The summary is exported as CSV files and loaded into a Power BI project. The project has measures written in DAX and one dashboard page:
   - summary cards;
   - top 15 job titles and top 15 skills;
   - a table of the top skills for each job title;
   - a chart of the non-technical skills requested;
   - a job-title filter.

## Run it

Requires Python 3 and [Power BI Desktop](https://powerbi.microsoft.com/desktop), which is free and runs on Windows.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts\make_summary.py
.venv\Scripts\python scripts\make_powerbi_data.py
.venv\Scripts\python scripts\make_powerbi_project.py
```

Then in Power BI Desktop, open `powerbi/Jobs Dashboard.pbip` with **File → Open** and click **Refresh**. See [powerbi/README.md](powerbi/README.md) for details.

The raw postings (`data/`) are not included in this repository; only the summary report is.

## Tech

Python (openpyxl, xlrd, xlwt) · Power BI (Power Query, DAX, TMDL / PBIP) · Excel
