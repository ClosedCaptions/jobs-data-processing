"""Generate a Power BI Project (powerbi/Jobs Dashboard.pbip) with the CSV tables,
relationships and measures already set up. Open the .pbip in Power BI Desktop.

Usage:
    python scripts/make_powerbi_data.py      # first, to create the CSVs
    python scripts/make_powerbi_project.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PBI = ROOT / "powerbi"
DATA = PBI / "data"
NAME = "Jobs Dashboard"

# table -> [(column, tmdl type, M type)]
TABLES = {
    "job_titles": [("Job Title", "string", "type text"), ("Count", "int64", "Int64.Type")],
    "skills": [("Skill", "string", "type text"), ("Count", "int64", "Int64.Type"),
               ("Technological Skill", "string", "type text")],
    "title_top_skills": [("Job Title", "string", "type text"), ("Skill", "string", "type text"),
                         ("Skill Count", "int64", "Int64.Type"), ("Rank", "int64", "Int64.Type")],
}

# (name, DAX, format string) - all stored on job_titles
MEASURES = [
    ("Total Postings", "SUM ( job_titles[Count] )", "0"),
    ("Distinct Job Titles", "DISTINCTCOUNT ( job_titles[Job Title] )", "0"),
    ("Distinct Skills", "DISTINCTCOUNT ( skills[Skill] )", "0"),
    ("Top Skill", "MAXX ( TOPN ( 1, skills, skills[Count] ), skills[Skill] )", None),
    ("Top 3 Titles Share",
     "DIVIDE ( CALCULATE ( [Total Postings], TOPN ( 3, ALL ( job_titles ), job_titles[Count] ) ),"
     " CALCULATE ( [Total Postings], ALL ( job_titles ) ) )", "0.0%"),
    ("Tech Skill Share",
     "DIVIDE ( CALCULATE ( SUM ( skills[Count] ), skills[Technological Skill] = \"Yes\" ),"
     " SUM ( skills[Count] ) )", "0.0%"),
    # Chart helpers: blank outside the top 15, so the bar charts show only the top 15.
    ("Top 15 Title Postings",
     "IF ( RANKX ( ALL ( job_titles ), CALCULATE ( SUM ( job_titles[Count] ) ), , DESC, Skip ) <= 15,"
     " SUM ( job_titles[Count] ) )", "0"),
    ("Top 15 Skill Mentions",
     "IF ( RANKX ( ALL ( skills ), CALCULATE ( SUM ( skills[Count] ) ), , DESC, Skip ) <= 15,"
     " SUM ( skills[Count] ) )", "0"),
    ("Non-technical Skill Mentions",
     "CALCULATE ( SUM ( skills[Count] ), KEEPFILTERS ( skills[Technological Skill] = \"No\" ) )", "0"),
]

RELATIONSHIPS = [("title_top_skills", "Job Title", "job_titles", "Job Title"),
                 ("title_top_skills", "Skill", "skills", "Skill")]


THEME = "CY26SU12"


def find_theme():
    """Copy Power BI Desktop's own base theme so the report renders."""
    import subprocess
    pkg = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop).InstallLocation"],
                         capture_output=True, text=True).stdout.strip()
    candidates = [Path(pkg) / "bin/WebView2Resources/minerva/sharedresources/BaseThemes",
                  Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\WebView2Resources"
                       r"\minerva\sharedresources\BaseThemes")]
    for folder in candidates:
        if (folder / f"{THEME}.json").exists():
            return folder / f"{THEME}.json"
    raise FileNotFoundError(f"Power BI base theme {THEME}.json not found")


def col(alias, prop):
    return {"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop}}


def lit(value):
    return {"expr": {"Literal": {"Value": value}}}


def visual(name, vtype, x, y, w, h, entity, fields, title, objects=None):
    """fields: [(role, kind, property)] with kind 'col', 'sum' or 'measure' (measures live on job_titles).
    Charts are sorted by their last field, descending."""
    alias, selects, projections = entity[0], [], {}
    sources = [{"Name": alias, "Entity": entity, "Type": 0}]
    if entity != "job_titles" and any(k == "measure" for _, k, _ in fields):
        sources.append({"Name": "m", "Entity": "job_titles", "Type": 0})
    for role, kind, prop in fields:
        if kind == "col":
            expr, ref = col(alias, prop), f"{entity}.{prop}"
        elif kind == "sum":
            expr, ref = {"Aggregation": {"Expression": col(alias, prop), "Function": 0}}, f"Sum({entity}.{prop})"
        else:
            m_alias = alias if entity == "job_titles" else "m"
            expr, ref = {"Measure": {"Expression": {"SourceRef": {"Source": m_alias}}, "Property": prop}}, f"job_titles.{prop}"
        selects.append({**expr, "Name": ref})
        projections.setdefault(role, []).append({"queryRef": ref, **({"active": True} if kind == "col" else {})})
    query = {"Version": 2, "From": sources, "Select": selects}
    if vtype == "clusteredBarChart":
        sort = {k: v for k, v in selects[-1].items() if k != "Name"}
        query["OrderBy"] = [{"Direction": 2, "Expression": sort}]
    config = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
              "singleVisual": {"visualType": vtype, "projections": projections, "prototypeQuery": query,
                               **({"objects": objects} if objects else {}),
                               "vcObjects": {"title": [{"properties": {
                                   "show": {"expr": {"Literal": {"Value": "true"}}},
                                   "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]}}}
    return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(config),
            "filters": "[]"}


def visuals():
    cards = ["Total Postings", "Distinct Job Titles", "Distinct Skills", "Top Skill", "Tech Skill Share"]
    out = [visual(f"card{i}", "card", 20 + i * 205, 15, 195, 110, "job_titles",
                  [("Values", "measure", m)], m) for i, m in enumerate(cards)]
    wide_labels = {"categoryAxis": [{"properties": {"maxMarginFactor": lit("45L")}}]}
    out += [
        visual("slicer", "slicer", 1050, 15, 210, 110, "job_titles", [("Values", "col", "Job Title")],
               "Pick a job title", {"data": [{"properties": {"mode": lit("'Dropdown'")}}]}),
        visual("titles", "clusteredBarChart", 20, 140, 400, 565, "job_titles",
               [("Category", "col", "Job Title"), ("Y", "measure", "Top 15 Title Postings")],
               "Top 15 job titles by postings", wide_labels),
        visual("skills", "clusteredBarChart", 435, 140, 400, 565, "skills",
               [("Category", "col", "Skill"), ("Y", "measure", "Top 15 Skill Mentions")],
               "Top 15 most requested skills", wide_labels),
        visual("matrix", "pivotTable", 850, 140, 410, 330, "title_top_skills",
               [("Rows", "col", "Job Title"), ("Rows", "col", "Skill"), ("Values", "sum", "Skill Count")],
               "Top skills per job title"),
        visual("softskills", "clusteredBarChart", 850, 485, 410, 220, "skills",
               [("Category", "col", "Skill"), ("Y", "measure", "Non-technical Skill Mentions")],
               "Non-technical skills requested", wide_labels),
    ]
    return out


def q(name):
    """Quote a TMDL object name when needed."""
    return f"'{name}'" if not name.isidentifier() else name


def table_tmdl(table, columns):
    lines = [f"table {table}", ""]
    if table == "job_titles":
        for name, dax, fmt in MEASURES:
            lines.append(f"\tmeasure {q(name)} = {dax}")
            if fmt:
                lines.append(f"\t\tformatString: {fmt}")
            lines.append("")
    for col, dtype, _ in columns:
        lines += [f"\tcolumn {q(col)}", f"\t\tdataType: {dtype}",
                  f"\t\tsummarizeBy: {'sum' if dtype == 'int64' and col != 'Rank' else 'none'}",
                  f"\t\tsourceColumn: {col}", ""]
    path = str(DATA / f"{table}.csv").replace('"', '""')
    types = ", ".join(f'{{"{c}", {m}}}' for c, _, m in columns)
    m_lines = [
        "let",
        f'    Source = Csv.Document(File.Contents("{path}"), [Delimiter=",", Columns={len(columns)}, '
        'Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        f"    Typed = Table.TransformColumnTypes(Promoted, {{{types}}})",
        "in",
        "    Typed",
    ]
    lines += [f"\tpartition {table} = m", "\t\tmode: import", "\t\tsource ="]
    lines += [f"\t\t\t\t{l}" for l in m_lines]
    return "\n".join(lines) + "\n"


def write(rel, text):
    path = PBI / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    sm, rp = f"{NAME}.SemanticModel", f"{NAME}.Report"
    write(f"{NAME}.pbip", json.dumps({"version": "1.0", "artifacts": [{"report": {"path": rp}}],
                                      "settings": {"enableAutoRecovery": True}}, indent=2))

    write(f"{sm}/definition.pbism", json.dumps({"version": "4.0", "settings": {}}, indent=2))
    write(f"{sm}/definition/database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    write(f"{sm}/definition/model.tmdl",
          "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\n" + "".join(f"ref table {t}\n" for t in TABLES))
    for table, cols in TABLES.items():
        write(f"{sm}/definition/tables/{table}.tmdl", table_tmdl(table, cols))
    write(f"{sm}/definition/relationships.tmdl", "\n".join(
        f"relationship rel_{i}\n\tfromColumn: {ft}.{q(fc)}\n\ttoColumn: {tt}.{q(tc)}\n"
        for i, (ft, fc, tt, tc) in enumerate(RELATIONSHIPS, 1)))

    write(f"{rp}/definition.pbir", json.dumps(
        {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{sm}"}}}, indent=2))
    # Saving in Power BI converts report.json into a definition/ folder; drop it so report.json is used.
    import shutil
    shutil.rmtree(PBI / rp / "definition", ignore_errors=True)
    theme_dest = PBI / rp / "StaticResources" / "SharedResources" / "BaseThemes" / f"{THEME}.json"
    theme_dest.parent.mkdir(parents=True, exist_ok=True)
    theme_dest.write_bytes(find_theme().read_bytes())
    write(f"{rp}/report.json", json.dumps({
        "config": json.dumps({"version": "5.59", "themeCollection": {
            "baseTheme": {"name": THEME, "version": "5.59", "type": 2}}, "activeSectionIndex": 0}),
        "layoutOptimization": 0,
        "resourcePackages": [{"resourcePackage": {
            "name": "SharedResources", "type": 2, "disabled": False,
            "items": [{"name": THEME, "path": f"BaseThemes/{THEME}.json", "type": 202}]}}],
        "sections": [{"name": "ReportSection", "displayName": "Dashboard", "displayOption": 1,
                      "ordinal": 0, "width": 1280, "height": 720, "config": "{}",
                      "filters": "[]", "visualContainers": visuals()}],
    }, indent=2))
    print(f"Wrote {PBI / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()
