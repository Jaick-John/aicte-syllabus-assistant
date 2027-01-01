"""Build universities/scores.xlsx from evidence.csv and nirf.csv. Run: python universities/build.py"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HERE = Path(__file__).parent
WEIGHTS = {"commitment": 25, "students": 20, "need": 20, "spending": 15, "compute": 10, "quality": 10}
LABELS = {"need": "Placement need", "compute": "Computing"}
CAPS = {"students": 20000, "need": 50, "spending": 50}      # full marks at or above this
LEVELS = {"commitment": 4, "compute": 3}                    # highest level
REASONS = {
    "commitment": "Is leadership already moving on AI for the whole university? Nobody buys without this. Only the single best item counts, never the number of agreements. "
                  "4 = a named AI tool or platform reported as available now to the whole university; 3 = a whole-university AI rollout, platform or programme that is announced, in stages, or whose reach today is unclear; "
                  "2 = AI teaching, training or a skills centre for part of the university; 1 = AI research only, or an item that is older than 2025 or undated; 0 = nothing found. "
                  "Whole university means the source says so, or names all schools or AI across disciplines. If the source gives a number of people, it must be at least half the students. A general statement that names no programme, course, platform or vendor does not count for 3.",
    "students": "How many people would use it? Number of students, from NIRF 2025. Full marks at 20,000.",
    "need": "How many graduates still need help to get a job? This is what AI interviews and job preparation are for. Percentage of 2023-24 graduates of four-year degrees (mainly B.Tech) "
            "not reported as placed or in higher studies, from NIRF 2025. Full marks at 50%. A high figure means more need, not a better university.",
    "spending": "Can it pay? Yearly spend on equipment, software and library in Rs crore, 2023-24, from NIRF 2025. Full marks at 50.",
    "compute": "Can it already run AI on campus? Helpful but not required, because Coding Pro runs in the cloud, so the weight is low and the newest hardware earns nothing extra. "
               "3 = named data centre GPU launched in 2020 or later (NVIDIA A100 or newer), in place and for AI; 2 = in place, but older, workstation class, model not named or AI use not stated; "
               "1 = only planned, or an AI centre with no GPU named; 0 = nothing found, or hardware that is not for AI.",
    "quality": "Is it a credible showcase? NAAC score. 3.0 or below gets 0 and 4.0 gets full marks.",
}


def label(key):
    return LABELS.get(key, key.capitalize())


def share(row, key):
    if key in LEVELS:
        return int(row[key]) / LEVELS[key]
    if key == "quality":
        return min(1, max(0, float(row["naac"] or 0) - 3))
    return min(1, float(row[key] or 0) / CAPS[key])


def gap(n):
    """Percentage of graduates not reported as placed or in higher studies; blank if there is no NIRF file."""
    if not n:
        return ""
    graduates, placed, studying = (int(n[k]) for k in ("graduates", "placed", "higher_studies"))
    return max(0, graduates - placed - studying) / graduates * 100


def ranked(rows, weights):
    return sorted(rows, key=lambda r: (-sum(w * share(r, k) for k, w in weights.items()), r["name"]))


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    nirf = {r["code"]: r for r in read("nirf.csv")}
    rows = [{**r, "students": nirf.get(r["code"], {}).get("students", ""),
             "spending": nirf.get(r["code"], {}).get("spending_crore", ""),
             "need": gap(nirf.get(r["code"])),
             "nirf_url": nirf.get(r["code"], {}).get("source", "")} for r in read("evidence.csv")]
    order = ranked(rows, WEIGHTS)
    top, rest = order[:25], order[25:]
    total = lambda r: sum(w * share(r, k) for k, w in WEIGHTS.items())
    best = lambda r: total(r) + sum(WEIGHTS[k] for k, f in (("students", "students"), ("need", "need"), ("spending", "spending"), ("quality", "naac")) if r[f] == "")
    pending = [r["name"] for r in top if best(r) > total(r)]

    outside = "; ".join(f"{r['name']} {total(r):.1f} ({best(r):.1f})" for r in rest)

    book = Workbook()
    sheet, method, check = book.active, book.create_sheet("Method"), book.create_sheet("Do weights matter")
    sheet.title = "Scores"
    sheet.append(["Rank", "University", "Type", "Total /100", *map(label, WEIGHTS),
                  "Commitment level 0-4", "Student count", "Graduates without a reported job or higher studies, %", "Spend, Rs crore",
                  "Computing level 0-3", "NAAC score",
                  "Commitment evidence", "Commitment source", "Computing evidence", "Computing source", "How checked", "Student, graduate and spend source",
                  "Highest possible total if missing data were found"])
    for i, r in enumerate(top, 2):
        num = lambda v: float(v) if v != "" else "Not found"
        sheet.append([i - 1, r["name"], r["type"], f"=SUM(E{i}:J{i})", f"=K{i}/{LEVELS['commitment']}*Method!$B$2",
                      f"=IF(ISNUMBER(L{i}),MIN(1,L{i}/{CAPS['students']})*Method!$B$3,\"Not found\")",
                      f"=IF(ISNUMBER(M{i}),MIN(1,M{i}/{CAPS['need']})*Method!$B$4,\"Not found\")",
                      f"=IF(ISNUMBER(N{i}),MIN(1,N{i}/{CAPS['spending']})*Method!$B$5,\"Not found\")",
                      f"=O{i}/{LEVELS['compute']}*Method!$B$6",
                      f"=IF(ISNUMBER(P{i}),MIN(1,MAX(0,P{i}-3))*Method!$B$7,\"Not found\")",
                      int(r["commitment"]), num(r["students"]), num(r["need"]), num(r["spending"]), int(r["compute"]), num(r["naac"]),
                      r["commitment_note"], r["commitment_url"], r["compute_note"], r["compute_url"], r["checked"],
                      r["nirf_url"] or "Not found", round(best(r), 1)])
        for c in (*sheet[i][3:10], sheet[i][12]):
            c.number_format = "0.0"
    method.append(["Feature", "Weight", "What it measures and how it is scored"])
    for k, w in WEIGHTS.items():
        method.append([label(k), w, REASONS[k]])
    for line in ["", "Private means state private universities plus privately run deemed universities; the Type column shows which.",
                 "NAAC scores come from NAAC's own list dated 14 August 2025.",
                 "'Nothing found' means a public search did not show it. It does not prove the university lacks it.",
                 "'Page read' under How checked means both the computing page and the commitment page were opened and say what the row says.",
                 "Missing data: a figure we could not find is shown as 'Not found', never as 0. It earns no points, so the rank uses confirmed points only. The last column of Scores shows the most each could reach.",
                 "Placement figures are what each university reported to NIRF. A graduate counted as without a job may not have been looking for one. "
                 "Four-year degrees are a small part of some universities: Symbiosis had 815 such graduates and Christ 524. "
                 "The gap can also swing from year to year, and a university that reports every graduate as placed or studying gets no points for it.",
                 "Scored but outside the 25, with total and highest possible total: " + outside + ".",
                 "AI degrees are not scored: most candidates appear to offer one, so they would not separate the list.",
                 "Ranks are fixed when this file is built. If you change a weight, sort by Total again."]:
        method.append([line])
    if pending:
        method.append([f"PROVISIONAL: student, graduate, spend or NAAC data is missing for {len(pending)} of 25: {', '.join(pending)}. "
                       "These may rank too low."])
    base = [r["name"] for r in ranked(rows, WEIGHTS)[:5]]
    check.append(["If this weight changes", "Top five", "Same five?"])
    check.append(["No change", ", ".join(base), "Yes"])
    tests = [(f"{label(k)} {word}", {**WEIGHTS, k: WEIGHTS[k] * factor}) for k in WEIGHTS for word, factor in (("halved", 0.5), ("doubled", 2))]
    for name, weights in [*tests, ("All six equal", dict.fromkeys(WEIGHTS, 1))]:
        five = [r["name"] for r in ranked(rows, weights)[:5]]
        check.append([name, ", ".join(five), "Yes" if set(five) == set(base) else "No"])
    for s, widths in ((sheet, (6, 34, 15, 11, 12, 10, 11, 10, 11, 10, 12, 10, 18, 10, 11, 9, 45, 40, 45, 40, 16, 40, 18)),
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
    print(len(pending), "of 25 have a missing figure")
    for row in check.iter_rows(min_row=2, values_only=True):
        print(row[0], "|", row[2])


if __name__ == "__main__":
    main()
