"""Export output/report_summary.xls as tidy CSVs for the Power BI dashboard.

Power BI cannot always read legacy .xls files (it needs the ACE OLEDB driver),
so this writes UTF-8 CSVs to powerbi/data/:
    job_titles.csv        Job Title, Count
    skills.csv            Skill, Count, Technological Skill (Yes/No)
    title_top_skills.csv  Job Title, Skill, Skill Count, Rank  (parsed from the summary sheet)

Usage:
    python scripts/make_powerbi_data.py
"""
import csv
import re
from pathlib import Path

import xlrd

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "output" / "report_summary.xls"
DEST = ROOT / "powerbi" / "data"
SKILL_RE = re.compile(r"^(.*)\s\((\d+)\)$")


def rows(book, name):
    sheet = book.sheet_by_name(name)
    return [sheet.row_values(r) for r in range(1, sheet.nrows)]


def write(name, header, data):
    with open(DEST / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(data)
    print(f"Wrote {len(data)} rows to {DEST / name}")


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    book = xlrd.open_workbook(str(SOURCE))

    write("job_titles.csv", ["Job Title", "Count"],
          [[t, int(c)] for t, c in rows(book, "job_titles_count")])

    write("skills.csv", ["Skill", "Count", "Technological Skill"],
          [[s, int(c), "Yes" if str(tech).strip() == "Yes" else "No"]
           for s, c, tech in rows(book, "skills_count")])

    pairs = []
    for title, _, skills in rows(book, "summary"):
        # Split on ", " only where the next item looks like "Name (n)"; skill names may contain commas.
        for rank, item in enumerate(re.findall(r"[^,]+?(?:,[^,(]+?)*\(\d+\)", str(skills)), 1):
            match = SKILL_RE.match(item.strip())
            if match:
                pairs.append([title, match.group(1), int(match.group(2)), rank])
    write("title_top_skills.csv", ["Job Title", "Skill", "Skill Count", "Rank"], pairs)


if __name__ == "__main__":
    main()
