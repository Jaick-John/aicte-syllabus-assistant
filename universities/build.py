"""Build universities/scores.xlsx from evidence.csv and nirf.csv. Run: python universities/build.py"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HERE = Path(__file__).parent
WEIGHTS = {"compute": 25, "commitment": 25, "students": 20, "quality": 15, "spending": 15}
CAPS = {"students": 20000, "spending": 50}      # full marks at or above this
REASONS = {
    "compute": "AI computing on campus. 4 = current NVIDIA system (H100 or newer) reported in place; 3 = older DGX system reported in place; "
               "2 = other or undated GPU hardware, or a current system only planned; 1 = AI centre, no hardware named; 0 = nothing found.",
    "commitment": "Campus-wide AI commitment, 2025 or 2026. 4 = AI tools reported as available across campus, vendor named; 3 = campus-wide plan announced, "
                  "or two or more AI partnerships; 2 = one AI partnership, institute or programme push; 1 = older or undated; 0 = nothing found.",
    "students": "Number of students, from NIRF 2025. More students means more use from one deployment. Full marks at 20,000.",
    "quality": "NAAC score. 3.0 or below gets 0 and 4.0 gets full marks. Not found gets 0.",
    "spending": "Yearly spend on equipment, software and library in Rs crore, from NIRF 2025. Shows ability to pay. Full marks at 50.",
}


def share(row, key):
    if key in ("compute", "commitment"):
        return int(row[key]) / 4
    if key == "quality":
        return min(1, max(0, float(row["naac"] or 0) - 3))
    return min(1, float(row[key] or 0) / CAPS[key])


def ranked(rows, weights):
    return sorted(rows, key=lambda r: (-sum(w * share(r, k) for k, w in weights.items()), r["name"]))


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    nirf = {r["code"]: r for r in read("nirf.csv")}
    rows = [{**r, "students": nirf.get(r["code"], {}).get("students", ""),
             "spending": nirf.get(r["code"], {}).get("spending_crore", ""),
             "nirf_url": nirf.get(r["code"], {}).get("source", "")} for r in read("evidence.csv")]
    top = ranked(rows, WEIGHTS)[:25]
    total = lambda r: sum(w * share(r, k) for k, w in WEIGHTS.items())
    best = lambda r: total(r) + sum(WEIGHTS[k] for k in ("students", "spending") if not r[k])
    pending = [r["name"] for r in top if not r["students"] or not r["spending"]]

    book = Workbook()
    sheet, method, check = book.active, book.create_sheet("Method"), book.create_sheet("Do weights matter")
    sheet.title = "Scores"
    sheet.append(["Rank", "University", "Type", "Total /100", "Computing", "Commitment", "Students", "Quality", "Spending",
                  "Computing level 0-4", "Commitment level 0-4", "Student count", "NAAC score", "Spend, Rs crore",
                  "Computing evidence", "Computing source", "Commitment evidence", "Commitment source", "How checked", "Student and spend source",
                  "Highest possible total if missing data were found"])
    for i, r in enumerate(top, 2):
        num = lambda v: float(v) if v else "Not found"
        sheet.append([i - 1, r["name"], r["type"], f"=SUM(E{i}:I{i})", f"=J{i}/4*Method!$B$2", f"=K{i}/4*Method!$B$3",
                      f"=IF(ISNUMBER(L{i}),MIN(1,L{i}/{CAPS['students']}),0)*Method!$B$4",
                      f"=IF(ISNUMBER(M{i}),MIN(1,MAX(0,M{i}-3)),0)*Method!$B$5",
                      f"=IF(ISNUMBER(N{i}),MIN(1,N{i}/{CAPS['spending']}),0)*Method!$B$6",
                      int(r["compute"]), int(r["commitment"]), num(r["students"]), num(r["naac"]), num(r["spending"]),
                      r["compute_note"], r["compute_url"], r["commitment_note"], r["commitment_url"], r["checked"],
                      r["nirf_url"] or "Not found", round(best(r), 1)])
        for c in sheet[i][3:9]:
            c.number_format = "0.0"
    method.append(["Feature", "Weight", "What it measures and how it is scored"])
    for k, w in WEIGHTS.items():
        method.append([k.capitalize(), w, REASONS[k]])
    for line in ["", "Private means state private universities plus privately run deemed universities; the Type column shows which.",
                 "NAAC scores come from NAAC's own list dated 14 August 2025.",
                 "'Nothing found' means a public search did not show it. It does not prove the university lacks it.",
                 "AI degrees are not scored: most candidates appear to offer one, so they would not separate the list.",
                 "Ranks are fixed when this file is built. If you change a weight, sort by Total again."]:
        method.append([line])
    if pending:
        method.append([f"PROVISIONAL: student count or spend is missing for {len(pending)} of 25: {', '.join(pending)}. "
                       "Missing data scores 0, so these may rank too low. The last column of Scores shows the most each could reach."])
    base = [r["name"] for r in ranked(rows, WEIGHTS)[:5]]
    check.append(["If this weight changes", "Top five", "Same five?"])
    check.append(["No change", ", ".join(base), "Yes"])
    for k in WEIGHTS:
        for label, factor in (("halved", 0.5), ("doubled", 2)):
            five = [r["name"] for r in ranked(rows, {**WEIGHTS, k: WEIGHTS[k] * factor})[:5]]
            check.append([f"{k.capitalize()} {label}", ", ".join(five), "Yes" if set(five) == set(base) else "No"])
    for s, widths in ((sheet, (6, 34, 15, 11, 11, 12, 10, 9, 10, 11, 12, 10, 9, 10, 45, 40, 45, 40, 16, 40, 18)),
                      (method, (22, 9, 110)), (check, (26, 95, 12))):
        for n, w in enumerate(widths):
            s.column_dimensions[chr(65 + n)].width = w
        for cells in s.iter_rows():
            for c in cells:
                c.alignment = Alignment(vertical="top", wrap_text=not (s is method and c.column == 1))
        for c in s[1]:
            c.font = Font(bold=True)
        s.freeze_panes = "C2" if s is sheet else "A2"
    book.save(HERE / "scores.xlsx")
    for i, r in enumerate(top, 1):
        print(i, r["name"], round(total(r), 1), "| could reach", round(best(r), 1))
    print(len(pending), "of 25 still need NIRF data")
    for row in check.iter_rows(min_row=2, values_only=True):
        print(row[0], "|", row[2])


if __name__ == "__main__":
    main()
