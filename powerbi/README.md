# Power BI dashboard: Job posting findings

Source: `output/report_summary.xls`. Refresh the data with:

```
python scripts/make_summary.py        # report.xls -> report_summary.xls
python scripts/make_powerbi_data.py   # report_summary.xls -> powerbi/data/*.csv
```

Then click **Refresh** in Power BI.

## 1. Load the data

In Power BI Desktop, choose **Get data → Text/CSV** and load each file in `powerbi/data/`:

| Table | Columns |
|---|---|
| `job_titles` | Job Title, Count |
| `skills` | Skill, Count, Technological Skill (Yes/No) |
| `title_top_skills` | Job Title, Skill, Skill Count, Rank (the top 5 skills for each job title) |

Under **Model view**, create these relationships, both **one-to-many** with a **single** filter direction:
- `job_titles[Job Title]` → `title_top_skills[Job Title]`
- `skills[Skill]` → `title_top_skills[Skill]`

## 2. Measures (Modeling → New measure, on `job_titles`)

```DAX
Total Postings = SUM ( job_titles[Count] )

Distinct Job Titles = DISTINCTCOUNT ( job_titles[Job Title] )

Distinct Skills = DISTINCTCOUNT ( skills[Skill] )

Top Skill =
MAXX ( TOPN ( 1, skills, skills[Count] ), skills[Skill] )

Top 3 Titles Share =
DIVIDE (
    CALCULATE ( [Total Postings], TOPN ( 3, ALL ( job_titles ), job_titles[Count] ) ),
    CALCULATE ( [Total Postings], ALL ( job_titles ) )
)

Tech Skill Share =
DIVIDE (
    CALCULATE ( SUM ( skills[Count] ), skills[Technological Skill] = "Yes" ),
    SUM ( skills[Count] )
)
```

Set the format of `Top 3 Titles Share` and `Tech Skill Share` to **Percentage**.

## 3. Page layout (16:9, one page)

| Area | Visual | Fields |
|---|---|---|
| Top row | 4 × **Card** | Total Postings · Distinct Job Titles · Distinct Skills · Top Skill |
| Left, middle | **Clustered bar chart**: "Postings by job title" | Y: `job_titles[Job Title]`, X: `job_titles[Count]`; Filters pane → Top N = 15 by Count; sort descending |
| Right, middle | **Clustered bar chart**: "Most requested skills" | Y: `skills[Skill]`, X: `skills[Count]`; Top N = 15 by Count; sort descending |
| Bottom left | **Matrix**: "Top skills per job title" | Rows: `title_top_skills[Job Title]`, Columns: `title_top_skills[Rank]`, Values: First `Skill`; add conditional formatting (background color) based on `Skill Count` |
| Bottom right | **Donut**: "Technical vs. non-technical demand" | Legend: `skills[Technological Skill]`, Values: `skills[Count]` |
| Side | **Slicers** | `job_titles[Job Title]` (dropdown with search), `skills[Technological Skill]` |

Selecting a job title in the bar chart cross-filters the matrix. Selecting a skill shows which job titles list it in their top 5.

Suggested color: a single accent color (e.g. `#2563EB`) for all bars, with the Yes/No donut in accent and gray.

## Key findings to put in a text box

- **Software Engineer** (32) and **Student Program / Fellowship** (26) postings make up the largest share, followed by **Data Analyst** (15).
- **Python** (70) and **SQL** (53) are the most requested skills by a wide margin, followed by Excel (34), Java (31) and cloud services (30).
- Data Analyst postings lean on SQL, Power BI, Tableau and Excel, while Software Engineer postings lean on Python, Java and C++.

Save the report as `powerbi/Jobs Dashboard.pbix`.
