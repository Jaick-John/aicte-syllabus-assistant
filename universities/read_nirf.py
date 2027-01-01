"""Read the NIRF 2025 PDFs saved anywhere under data/ into nirf.csv. Run: python universities/read_nirf.py"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / ".packages"))
import pymupdf  # noqa: E402

RANKED_AS_UNIVERSITY_ONLY = {"U-0373", "U-0541", "U-0011", "U-0223"}     # NIRF keeps these under /University/


def read(path):
    with pymupdf.open(path) as pdf:
        text = "\n".join(page.get_text() for page in pdf)
    if "India Rankings '2025'" not in text:
        sys.exit(f"{path.name} is not a NIRF 2025 file.")
    code = re.search(r"\[IR-O-([UI]-\d+)\]", text)
    if not code:
        sys.exit(f"{path.name} does not cover the whole university. Save the Overall or University file.")
    strength = text[text.index("Total Actual Student Strength"):text.index("Placement & Higher Studies")]
    rows = [tuple(map(int, r)) for r in re.findall(r"\[\d+ Years?\s+Program\(s\)\]\s+(\d+)\s+(\d+)\s+(\d+)", strength)]
    # GITAM's own file prints one total that is 1 more than its male + female figures.
    if not rows or len(rows) != len(re.findall(r"(?:UG|PG)\s*\[", strength)) or any(abs(m + f - t) > 1 for m, f, t in rows):
        sys.exit(f"{path.name}: the student table could not be read safely.")
    start = text.index("Annual Capital Expenditure")
    capital = text[start:text.index("Operational expenditure", start)]
    # The first figure after each label is the latest year, 2023-24.
    spend = [int(re.search(label + r"[^\d]*?\n\s*(\d+)\s*\(", capital)[1]) for label in ("Library", "New Equipment")]
    # Graduates of 2023-24 from four-year undergraduate degrees: graduated, placed, median salary in figures and words, higher studies.
    placement = re.split(r"\n(?:UG|PG)[^\n]*\[|Ph\.D Student", text[text.index("UG [4 Years Program(s)]: Placement") + 5:])[0]
    grads = re.findall(r"2023-24\s+(\d+)\s+(\d+)\s+\d+\s*\([^)]*\)\s+(\d+)", placement)
    if len(grads) != 1:
        sys.exit(f"{path.name}: the placement table could not be read safely.")
    return code[1], sum(t for _, _, t in rows), round(sum(spend) / 1e7, 2), *grads[0]


def main():
    out = {}
    for path in sorted((HERE.parent / "data").rglob("IR-O-*.pdf")):
        code, *figures = read(path)
        folder = "University" if code in RANKED_AS_UNIVERSITY_ONLY else "Overall"
        out[code] = [code, *figures,
                     f"https://www.nirfindia.org/nirfpdfcdn/2025/pdf/{folder}/IR-O-{code}.pdf"]
    if not out:
        sys.exit("No NIRF PDFs found in data/. nirf.csv was left unchanged.")
    with open(HERE / "nirf.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([["code", "students", "spending_crore", "graduates", "placed", "higher_studies", "source"], *out.values()])
    print(len(out), "universities read")


if __name__ == "__main__":
    main()
