# Syllabus assistant

Ask questions about the AICTE model curriculum for B.Tech in AI and Data Science (157 pages). Answers show the page and passage they came from. It runs entirely on your laptop: no cloud model, no paid API.

**In short**

- **What it is good at:** facts asked in the document's own words, and saying "Not in the document" instead of guessing (36 of 37 such test questions).
- **What it is bad at:** everyday wording, and questions that need several facts. It got 12 of 25 on the main test below.
- **Where it fits:** a university or company can question its own documents without sending them to anyone.

## Where this fits

- **Coding Pro's AI enabled campus:** students and staff could ask about the syllabus, rules and credits, and see the page each answer came from. This curriculum is a public stand-in for a university's own files.
- **Planto OS:** it follows the same idea as Planto's on-device tools. Private documents stay on the machine, and the answer shows its source so a person can check it.

## Run it

You need about 5 GB of free disk, 16 GB of RAM (the model uses 4 to 5 GB; 8 GB laptops are untested) and an internet connection for the first run only.

1. Install [Python 3.10 or newer](https://www.python.org/downloads/). On Windows, tick "Add python.exe to PATH".
2. Install [Ollama](https://ollama.com/download), which runs the model.
3. Get this project: **Code > Download ZIP** on GitHub, then unzip it. Or use `git clone`.
4. Start it:
   - Windows: double-click `run.bat`
   - Mac or Linux: run `python3 run.py` in the project folder

The first run downloads about 2.4 GB of models and the AICTE document, then opens your browser. With Python and Ollama installed, that fits in 10 minutes at roughly 40 Mbps or faster. A tested first run took under 4 minutes. Later runs work offline.

To stop it, press Ctrl+C or close the window.

Answers average 2 to 2.5 seconds on an RTX 3050 laptop, after a slower first one. With the graphics card switched off, the same laptop took 17 to 28 seconds for short answers and about a minute for a long list.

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
| Correct | **14 (56%)** | 12 (48%) |
| Easy, of 10 | **7** | 4 |
| Hard, of 10 | 2 | **3** |
| Not in the document, of 5 | 5 | 5 |
| Made something up | **3 (12%)** | 6 (24%) |
| Average time per answer | 2.0 s | 2.5 s |
| Peak memory | 1.2 GB RAM + 2.4 GB graphics | 1.8 GB RAM + 2.7 GB graphics |

**The change did not help on these questions.** On an earlier set of 25, prepared and marked with AI help, it did: 19 before, 22 after ([that sheet](eval/results/evaluation_first_25.xlsx)). Over both sets it is 33 against 34 of 50, so the two methods are about equal.

The app still uses the combined search. It was chosen before this test, and switching because of 25 questions would be tuning on the test. It also finds the right page more often: for 18 of the 20 answerable questions here, against 14. The weak step is the small model reading the page, not the search.

**How it was marked.** Every question, expected answer, page, reply and mark is in [`eval/evaluation.xlsx`](eval/evaluation.xlsx). The questions were fixed before the run. An incomplete list counts as wrong, and so does a right answer with a false claim added. The project owner supplied the topics and five of the questions. AI reworded the rest, and drafted the expected answers and marks. A second AI reviewer checked all 50 marks against the document and changed none.

### Three worst failures, and what to fix next

| Question | What went wrong | Next fix |
|---|---|---|
| Is any NPTEL course mandatory in the four years? | Said yes. They are only offered as alternatives (page 4). It had that page and misread it. | Check that the cited passage supports a yes or no before giving one |
| In which semesters do we do Project I and Project II? | Put Project I in semester III. It is semester VII, on the page it cited (18). Independent Project is the one in semester III. | Compare each item named in an answer with its own table row |
| Leaving out projects, which courses carry the most credits? | Said 3 credits. Physics-I and Chemistry-I carry 5.5. It sees six passages, not every table. | Send "most" and "fewest" questions to code that reads all the tables |

The most common failure is less harmful: it said "Not in the document" to five questions the document does answer. In four of the five it had found the right page.

### Harder tests

160 other questions were written and graded by a separate AI examiner that did not know which version it was grading:

| Blind test | This version, correct | Made something up | Alternative, correct | Made something up |
|---|---|---|---|---|
| 100 questions, December 2026 | **74** | **14** | 69 (Qwen3.5-2B model) | 22 |
| 60 questions, January 2027 | 42 | 10 | 42 (new code for tables, book lists and refusals) | 9 |

The December test came before some small bug fixes. It also counted a right answer with a false claim added as correct. By the January rule it would be 70 against 64.

The January alternative scored 162 of 200 on practice questions, against 141 for this version. On new questions it only tied, so the simpler version stayed. [How it works, what failed and how the model was chosen](docs/how-it-works.md) covers every experiment.

### Run the test yourself

Rename or move `eval/evaluation.xlsx` first, because the test will not overwrite it. Start the app once before the test. Then:

```
pip install -r requirements-dev.txt
python eval/evaluate.py
```

It takes two to three minutes on an RTX 3050 laptop and writes a new sheet to mark. `python test_assistant.py` runs quick checks that need no model.

## University scoring

`universities/scores.xlsx` ranks 25 private universities by fit for an AI-enabled campus, chosen from 30 well-known candidates, with a source for each figure. Commitment weighs most because nobody buys without it. Students and placement need come next because they decide the value of a sale.

| Feature | Weight | Question it answers |
|---|---|---|
| AI commitment | 25 | Is leadership already moving on AI for the whole university? |
| Students | 20 | How many people would use it? |
| Placement need | 20 | How many graduates still need help to get a job? |
| Spending on equipment, software and library | 15 | Can it pay? |
| AI computing on campus | 10 | Can it already run AI? Helpful, not required, because Coding Pro says its product can run in the cloud |
| NAAC quality score | 10 | Is it a credible showcase? |

Placement need is the share of 2023-24 graduates of four-year degrees (mainly B.Tech) not reported as placed or in higher studies. A high figure means more need for job preparation, not a better university.

Why the top five lead:

1. **Manipal (78.6):** whole-university AI plans, NVIDIA H200 computing, 25,179 students and Rs 142 crore of spending.
2. **Symbiosis (76.0):** 21,816 students, Rs 136 crore of spending, and 40% of four-year graduates without a reported job or higher studies.
3. **Amrita (70.7):** bringing AI career-skills platforms to its campuses, with 25,314 students. No AI computing was found.
4. **GITAM (65.8):** 27,238 students, a 24% placement gap and strong spending. The AI work found is at one campus.
5. **VIT (65.3):** 46,603 students, Rs 78 crore of spending and a NAAC score of 3.66. Its placement gap is small (11%), and the AI work found covers part of the university.

**Two clear leaders, then a close group.** Manipal and Symbiosis stay in the top five in all 13 weight tests, but the same five lead in only 5, and ranks 4 to 9 are within 2 points. Treat places 4 to 9 as nearly equal.

**The weakest feature is placement need.** Universities report these figures to NIRF themselves, and they swing: Symbiosis, with only 815 four-year graduates, went from 0% to 49% to 40% in three years. A university that reports every graduate as placed gets no points for it. With a three-year average, the same five still lead in a different order, but only just: Amrita stays 0.03 points ahead of BITS Pilani. Counting every degree length, UPES replaces GITAM. Leaving the feature out changes the list: BITS Pilani and SRM come in, and Symbiosis and GITAM drop out.

A figure we could not find is shown as "Not found" and earns no points. Galgotias, Dayananda Sagar and Parul have no whole-university NIRF file, so they rank low on confirmed points but could each reach about 80. Bennett, just outside the 25, could reach 79. Amity and KL have no NAAC score on the list used. To rebuild after changing a weight or a level: run `python universities/build.py`, then open the sheet in Excel and save it so the totals are stored. `read_nirf.py` is only needed after adding NIRF PDFs to `data/`.

## More

- [How it works, what failed and how the model was chosen](docs/how-it-works.md)
- [Handoff: status and next steps](docs/handoff.md)

## Limits

- It struggles with questions that combine several courses, count items or compare semesters.
- It sometimes says "Not in the document" when the answer is there.
- It sometimes cites the wrong page. On 65 development answers it cited a right page 57 times.
- It misreads marks at the edge of a grade band, such as 50 or 51.
- A small model can still be wrong, so check the passage shown under each answer.
- The AICTE document is AICTE's copyright. It is downloaded from their website and is not included here.
