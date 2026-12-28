# Syllabus assistant

Ask questions about the AICTE model curriculum for B.Tech in AI and Data Science (157 pages). Every answer shows the page and passage it came from. It runs entirely on your laptop: no cloud model, no paid API.

## Run it

You need about 5 GB of free disk, 16 GB of RAM (the model uses 4 to 5 GB; 8 GB laptops are untested) and an internet connection for the first run only.

1. Install [Python 3.10 or newer](https://www.python.org/downloads/). On Windows, tick "Add python.exe to PATH".
2. Install [Ollama](https://ollama.com/download), which runs the model.
3. Get this project: **Code > Download ZIP** on GitHub, then unzip it. Or use `git clone`.
4. Start it:
   - Windows: double-click `run.bat`
   - Mac or Linux: run `python3 run.py` in the project folder

The first run downloads about 2.4 GB of models and the AICTE document, then opens your browser. With Python and Ollama installed, that fits in 10 minutes at roughly 40 Mbps or faster. A tested first run took under 4 minutes. Later runs work offline.

Answers average about 2 seconds on an RTX 3050 laptop, after a slower first one. With the graphics card switched off, the same laptop took 17 to 28 seconds for short answers and about a minute for a long list.

## If something goes wrong

- **"Ollama is not installed" after you installed it:** open the Ollama app once, then start again.
- **A download stops:** start again. It continues from where it stopped. If the message mentions a newer version, update Ollama.
- **Port 8000 is busy:** set `PORT` to another number, such as `set PORT=8010` on Windows, and run `python run.py` from the same window.
- **AICTE's website is down, or its file has changed:** setup stops and says so. It only accepts the exact version these results were measured on.
- **The model cannot load:** close other apps to free memory.

## How it works

1. `ingest.py` reads the PDF, keeps each table row with its column names, and labels every passage with its course or semester.
2. `assistant.py` finds six passages by combining keyword search with meaning-based search.
3. Granite 4.0 Micro (3.4 billion parameters, Apache 2.0) answers from those passages only, or says "Not in the document." The code then compares each citation with all six passages and moves it to the best match, or removes it if none fits. This catches most wrong citations, not all.
4. `run.py` sets everything up and serves the page in `index.html`, on your machine only. It starts its own copy of Ollama on port 11435, because the usual one stores every past question in memory (up to 8 GB).

## Test results

25 questions: 10 easy, 10 hard and 5 whose answer is not in the document. Both versions answered the same questions. Only the search method changed.

| 25 questions | Before: keyword search | After: keyword + meaning search |
|---|---|---|
| Correct | 19 (76%) | **22 (88%)** |
| Easy, of 10 | 8 | **9** |
| Hard, of 10 | 6 | **8** |
| Not in the document, of 5 | 5 | 5 |
| Made something up | 3 (12%) | **1 (4%)** |
| Average time per answer | 1.9 s | 1.8 s |
| Peak memory | 1.2 GB RAM + 2.4 GB graphics | 1.9 GB RAM + 2.7 GB graphics |

Every question, expected answer, page, reply and mark is in [`eval/evaluation.xlsx`](eval/evaluation.xlsx). The questions were fixed before the run, and the test was run once. Incomplete lists count as wrong. The questions and marks were prepared with AI help, so check them against the pages listed. With 25 questions, a gap of three could partly be chance.

### Three worst failures, and what to fix next

| Question | What went wrong | Next fix |
|---|---|---|
| Who wrote the 2015 MIT Press book *The Internet of Things*? | Named Peter Waher, the author of the next book on the list. It is Samuel Greengard. | Split book lists so each author stays with their own title |
| Which IoT protocols are named in the IoT lab practicals? | Said "Not in the document", though it had found the right page (104) | Look a second time before refusing when the search match is strong |
| Which asanas are listed for hypertension? | Gave five of the six and left out Sharasana | Check list answers against the passage for missing items |

### A harder test

An earlier test used 100 other questions, written and graded by a separate AI examiner that did not know which version it was grading. It is harder, and a better guide to everyday use:

| 100 questions | This version (Granite 4.0 Micro) | Alternative (Qwen3.5-2B) |
|---|---|---|
| Correct | **74** | 69 |
| Contains something made up | **14** | 22 |
| Correctly said "Not in the document", of 20 | **20** | 19 |

It got 36 of 40 easy questions right, but only 18 of 40 hard ones. Small bug fixes came after this test. [How it works, what failed and how the model was chosen](docs/how-it-works.md) covers every experiment.

### Run the test yourself

Rename or move `eval/evaluation.xlsx` first, because the test will not overwrite it. Then:

```
pip install -r requirements-dev.txt
python eval/evaluate.py
```

It takes about two minutes on an RTX 3050 laptop and writes a new sheet to mark. `python test_assistant.py` runs quick checks that need no model.

## University scoring

`universities/scores.xlsx` ranks 25 private universities by fit for an AI-enabled campus, with a source for each figure. 22 of the 25 have student numbers and spending. NIRF publishes no whole-university file we could find for the other three (Galgotias, Parul and Bennett), so they score 0 for both and may rank too low. Amity and KL have no NAAC score on the list used, and score 0 for that.

| Feature | Weight | Why it matters |
|---|---|---|
| AI computing on campus | 25 | Shows the campus can already run AI |
| AI commitment, 2025 or 2026 | 25 | Shows leadership is willing |
| Students | 20 | More people benefit from one deployment |
| NAAC quality score | 15 | An independent check on the institution |
| Spending on equipment and library | 15 | Shows ability to pay |

Why the top five lead:

1. **Manipal (88.5):** new NVIDIA H200 computing, its own AI platform, 25,179 students and Rs 142 crore of spending.
2. **SRM (75.0):** the largest here at 60,113 students, Rs 229 crore of spending and two recent AI agreements. Its computing is older, and its source page would not load for a full check.
3. **UPES (74.3):** full marks for computing and commitment, but smaller and with the lowest NAAC score of the five.
4. **VIT (69.9):** 46,603 students and strong spending, with older computing.
5. **Graphic Era (67.9):** an NVIDIA DGX B200 opened in 2025, but only 11,034 students.

With full data, Galgotias could enter the top five (at most 84.3) and Parul could just edge in (at most 68.2). The same five lead in 7 of 10 weight changes; the "Do weights matter" sheet shows the rest. Evidence for most lower-ranked universities comes from search summaries, as the "How checked" column shows. To rebuild: `python universities/read_nirf.py`, then `python universities/build.py`.

## Pitch and notes

- [How to pitch this to a Vice Chancellor](docs/pitch.md)
- [One-page note: tools, time and week one](docs/one-page-note.md)
- [Handoff: status and next steps](docs/handoff.md)

## Limits

- It struggles with questions that combine several courses, count items or compare semesters.
- It sometimes says "Not in the document" when the answer is there.
- It sometimes cites the wrong page. On 65 development answers it cited a right page 57 times.
- It misreads marks at the edge of a grade band, such as 50 or 51.
- A small model can still be wrong, so check the passage shown under each answer.
- The AICTE document is AICTE's copyright. It is downloaded from their website and is not included here.
