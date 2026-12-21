"""Copy the three shareable sheets of output/report.xls to output/report_summary.xls.

Usage:
    python scripts/make_summary.py
"""
from pathlib import Path

import xlrd
import xlwt

OUTPUT = Path(__file__).resolve().parent.parent / "output"
# Sheet name -> column widths in characters
SHEETS = {"summary": [45, 16, 90], "job_titles_count": [45, 10], "skills_count": [34, 10, 20]}


def main():
    report = xlrd.open_workbook(str(OUTPUT / "report.xls"))
    book = xlwt.Workbook(encoding="utf-8")
    bold, plain = xlwt.easyxf("font: bold on"), xlwt.easyxf()
    for name, widths in SHEETS.items():
        source, sheet = report.sheet_by_name(name), book.add_sheet(name)
        sheet.set_panes_frozen(True)
        sheet.set_horz_split_pos(1)
        for col, width in enumerate(widths):
            sheet.col(col).width = width * 256
        for r in range(source.nrows):
            for c, value in enumerate(source.row_values(r)):
                sheet.write(r, c, value, plain if r else bold)
    book.save(str(OUTPUT / "report_summary.xls"))
    print(f"Wrote {', '.join(SHEETS)} to {OUTPUT / 'report_summary.xls'}")


if __name__ == "__main__":
    main()
