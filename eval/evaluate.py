"""Run the 25 scored questions with both search methods and write eval/evaluation.xlsx for grading.

Needs: pip install -r requirements-dev.txt. Run: python eval/evaluate.py
"""
import csv
import io
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

import psutil
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from run import start_ollama  # noqa: E402
from assistant import CHAT_MODEL, INDEX, OLLAMA, OPTIONS, TOP_K, Assistant, ollama  # noqa: E402

OUT = HERE / "evaluation.xlsx"
RUNS = [("Before", "keyword"), ("After", "hybrid")]
COLUMNS = ["ID", "Type", "Question", "Expected answer", "Expected page", "Assistant's answer", "Refused",
           "Pages cited", "Pages retrieved", "Seconds", "Correct (Y/N)", "Made something up (Y/N)", "Notes"]


def loaded():
    with urllib.request.urlopen(OLLAMA + "ps", timeout=10) as r:
        return json.load(r)["models"]


def unload_all():
    """Start each run from the same empty state, and check that it really is empty."""
    for m in loaded():
        ollama("embed" if "embed" in m["name"] else "generate", model=m["name"], keep_alive=0,
               **({"input": ""} if "embed" in m["name"] else {}))
    for _ in range(30):
        if not loaded():
            return
        time.sleep(1)
    sys.exit("Another program is using Ollama. Close it, then run this again so the timings are fair.")


class Memory(threading.Thread):
    """Peak RAM of Ollama plus this app, and peak GPU memory, sampled while questions run."""

    def __init__(self):
        super().__init__(daemon=True)
        self.peak, self.gpu, self.stop = 0, 0, threading.Event()

    def run(self):
        while not self.stop.wait(0.5):
            total = psutil.Process().memory_info().rss
            for p in psutil.process_iter(["name", "memory_info"]):
                if "llama" in (p.info["name"] or "").lower() and p.info["memory_info"]:
                    total += p.info["memory_info"].rss
            self.peak = max(self.peak, total)
            self.gpu = max(self.gpu, sum(m["size_vram"] for m in loaded()))


def load_questions():
    raw = (HERE / "questions.csv").read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:      # Excel's plain "CSV" option
        text = raw.decode("cp1252")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    kinds = [r["type"] for r in rows]
    counts = {k: kinds.count(k) for k in ("easy", "hard", "unanswerable")}
    if counts != {"easy": 10, "hard": 10, "unanswerable": 5} or not all(r["question"].strip() for r in rows):
        sys.exit(f"questions.csv needs 10 easy, 10 hard and 5 unanswerable questions, all filled in. Found {counts}.")
    return rows


def run(assistant, questions, mode):
    unload_all()
    started = time.perf_counter()
    ollama("chat", model=CHAT_MODEL, messages=[], keep_alive="30m", options=OPTIONS)
    load = time.perf_counter() - started
    assistant.ask("What is this document?", mode)        # warm-up, not scored
    memory, rows = Memory(), []
    memory.start()
    for q in questions:
        started = time.perf_counter()
        r = assistant.ask(q["question"], mode)
        seconds = round(time.perf_counter() - started, 2)
        rows.append([q["id"], q["type"], q["question"], q["expected_answer"], q["expected_page"], r["answer"],
                     "Y" if r["refused"] else "N", ", ".join(str(s["page"]) for s in r["sources"] if s["used"]),
                     ", ".join(str(s["page"]) for s in r["sources"]), seconds, None, None, None])
        print(f"  {q['id']:>2} {seconds:5.1f}s  {r['answer'][:80]!r}")
    memory.stop.set()
    memory.join()
    return rows, round(load, 1), round(memory.peak / 1e9, 2), round(memory.gpu / 1e9, 2)


def main():
    if OUT.exists():
        sys.exit(f"{OUT} already exists and may hold your grades. Rename it first.")
    if not INDEX.exists():
        sys.exit("Start the app once first (run.bat or python run.py), so the document and models are in place.")
    questions = load_questions()
    start_ollama()
    assistant, book = Assistant(), Workbook()
    summary = book.active
    summary.title = "Summary"
    measured = {}
    for name, mode in RUNS:
        print(name, mode)
        rows, *measured[name] = run(assistant, questions, mode)
        sheet = book.create_sheet(name)
        sheet.append(COLUMNS)
        for row in rows:
            sheet.append(row)
        yes_no = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
        sheet.add_data_validation(yes_no)
        yes_no.add("K2:L26")
        for letter, width in zip("ABCDEFGHIJKLM", (5, 13, 45, 40, 10, 60, 9, 12, 20, 9, 10, 12, 40)):
            sheet.column_dimensions[letter].width = width
        for cells in sheet.iter_rows():
            for c in cells:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        sheet.freeze_panes = "D2"
    def both(make):
        return [make(n) for n, _ in RUNS]
    table = [["Measure", "Before: keyword search", "After: keyword + meaning search"],
             ["Questions graded", *both(lambda n: f'=COUNTA({n}!K2:K26)')],
             ["Correct, out of 25", *both(lambda n: f'=COUNTIF({n}!K2:K26,"Y")')],
             ["Accuracy", *both(lambda n: f'=IF(COUNTA({n}!K2:K26)=25,COUNTIF({n}!K2:K26,"Y")/25,"Not graded yet")')],
             *[[f"Correct, {k} (of {t})", *both(lambda n: f'=COUNTIFS({n}!B2:B26,"{k}",{n}!K2:K26,"Y")')]
               for k, t in (("easy", 10), ("hard", 10), ("unanswerable", 5))],
             ["Made something up, share of 25", *both(lambda n: f'=IF(COUNTA({n}!L2:L26)=25,COUNTIF({n}!L2:L26,"Y")/25,"Not graded yet")')],
             ["Average seconds per answer", *both(lambda n: f'=AVERAGE({n}!J2:J26)')],
             ["Slowest answer, seconds", *both(lambda n: f'=MAX({n}!J2:J26)')],
             ["First model load, seconds", *both(lambda n: measured[n][0])],
             ["Peak RAM, GB", *both(lambda n: measured[n][1])],
             ["GPU memory, GB", *both(lambda n: measured[n][2])],
             [], [f"Only the search method changed. Model {CHAT_MODEL}, prompt, passages and top {TOP_K} stayed the same."],
             ["One question is worth 4 points, so a small gap can be chance."],
             ["Correct and Made something up are marked against the expected answer on the Before and After sheets. An incomplete list counts as wrong."]]
    for row in table:
        summary.append(row)
    for row in (4, 8):
        for c in summary[row][1:]:
            c.number_format = "0%"
    for row in (9, 10):
        for c in summary[row][1:]:
            c.number_format = "0.0"
    for letter, width in zip("ABC", (34, 26, 34)):
        summary.column_dimensions[letter].width = width
    for sheet in book:
        for c in sheet[1]:
            c.font = Font(bold=True)
    book.save(OUT)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
