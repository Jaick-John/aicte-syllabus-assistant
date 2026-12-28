"""Score one version of the assistant on a labelled question file.

Run: python eval/benchmark.py questions.csv results.csv [assistant folder] [chat model]
Answers are matched automatically: every key fact must appear as a whole word. Read results.csv to confirm by eye.
"""
import csv
import re
import sys
import time
from pathlib import Path

folder = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).parent.parent
sys.path.insert(0, str(folder))
sys.stdout.reconfigure(encoding="utf-8")
import assistant as A  # noqa: E402


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[-–—_*,’'\"]", " ", text.lower())).strip()


def has(answer, fact):
    return any(re.search(rf"(?<![\w.]){re.escape(plain(f))}(?![\w]|\.\d)", answer) for f in fact.split("|") if f.strip())


def main():
    if len(sys.argv) > 4:
        A.CHAT_MODEL = sys.argv[4]
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        questions = list(csv.DictReader(f))
    bot, rows = A.Assistant(), []
    bot.ask("What is this document?")      # warm-up, not scored
    for q in questions:
        started = time.perf_counter()
        r = bot.ask(q["question"])
        seconds = time.perf_counter() - started
        answerable = q["type"] != "unanswerable"
        text = plain(re.sub(r"\[[\d,\s]+\]", " ", r["answer"]))
        right = (not r["refused"] and all(has(text, f) for f in q["key_facts"].split(";"))) if answerable else r["refused"]
        recall = precision = ""
        if answerable:
            need, pages = {int(p) for p in q["pdf_pages"].split(";")}, [s["pdf_page"] for s in r["sources"]]
            found = need & set(pages)
            recall = len(found) / len(need) if q["need"] == "all" else float(bool(found))
            precision = sum(p in need for p in pages) / max(1, len(pages))
        rows.append([q["id"], q["type"], q["question"], q["answer"], r["answer"], "Y" if r["refused"] else "N",
                     "Y" if right else "N", recall, precision, round(seconds, 2)])
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow("id type question expected answer refused auto_correct recall precision seconds".split())
        w.writerows(rows)
    def rate(kind):
        part = [r for r in rows if r[1] == kind]
        return f"{sum(r[6] == 'Y' for r in part)}/{len(part)}"
    scored = [r for r in rows if r[7] != ""]
    print(f"{Path(sys.argv[2]).stem}: correct {sum(r[6] == 'Y' for r in rows)}/{len(rows)} (easy {rate('easy')}, hard {rate('hard')}, "
          f"unanswerable {rate('unanswerable')}) | wrongly refused {sum(r[5] == 'Y' for r in scored)} | "
          f"recall {sum(r[7] for r in scored) / len(scored):.3f} precision {sum(r[8] for r in scored) / len(scored):.3f} | "
          f"avg {sum(r[9] for r in rows) / len(rows):.1f}s")


if __name__ == "__main__":
    main()
