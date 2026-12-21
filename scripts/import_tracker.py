"""Convert an .xlsx export of the job tracker into the dataset layout.

Usage:
    python scripts/import_tracker.py tracker.xlsx data/new_jobs.xlsx --exclude FTTP --exclude Launchpad

Jobs with the same link, company and title in several tabs are written once.
"""
import argparse
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

DEFAULT_TABS = ["Spring 2027", "Fall 2027", "2nd year", "3rd year", "4th year"]
SOURCE_COLUMNS = ["Deadline to Apply", "Company", "Job Title", "Link", "Job Description",
                  "Skills and Requirements", "Work Model", "Location", "Notes"]
HEADERS = ["job_post_text", "job_title", "company", "job_summary", "job_responsibilities",
           "required_skills", "url", "source_tabs", "deadline", "work_model", "location", "notes"]


def text(value):
    if value is None:
        return ""
    return value.strftime("%Y-%m-%d") if hasattr(value, "strftime") else str(value).strip()


def read_jobs(path, tabs, exclude):
    book = openpyxl.load_workbook(path, data_only=True)
    jobs = {}
    for tab in tabs:
        rows = book[tab].iter_rows(values_only=True)
        header = [text(h) for h in next(rows)]
        index = {name: header.index(name) for name in SOURCE_COLUMNS}
        for row in rows:
            job = {name: text(row[i]) for name, i in index.items()}
            if not any(job.values()):
                continue
            if any(word.lower() in job["Job Title"].lower() for word in exclude):
                continue
            key = (job["Link"], job["Company"], job["Job Title"])
            jobs.setdefault(key, []).append((tab, job))
    return jobs


def write_jobs(jobs, path):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Jobs"
    sheet.append(HEADERS)
    for entries in jobs.values():
        # Keep the most detailed copy of a repeated job.
        job = max((j for _, j in entries),
                  key=lambda j: len(j["Job Description"]) + len(j["Skills and Requirements"]))
        post = "\n\n".join(f"{name}: {job[name]}" for name in
                           ["Job Title", "Company", "Link", "Location", "Work Model",
                            "Job Description", "Skills and Requirements"] if job[name])
        sheet.append([post, job["Job Title"], job["Company"], job["Job Description"], "",
                      job["Skills and Requirements"], job["Link"],
                      ", ".join(tab for tab, _ in entries), job["Deadline to Apply"],
                      job["Work Model"], job["Location"], job["Notes"]])
    for row in sheet.iter_rows():
        for cell in row:
            if cell.data_type == "f":  # keep text starting with "=" as text
                cell.data_type = "s"
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = "A2"
    book.save(path)


def main():
    parser = argparse.ArgumentParser(description="Convert a tracker export into the dataset layout.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tabs", nargs="+", default=DEFAULT_TABS)
    parser.add_argument("--exclude", action="append", default=[],
                        help="skip jobs whose title contains this text (repeatable)")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"{args.output} already exists; choose a new file name")
    jobs = read_jobs(args.source, args.tabs, args.exclude)
    write_jobs(jobs, args.output)
    print(f"Wrote {len(jobs)} jobs to {args.output}")


if __name__ == "__main__":
    main()
