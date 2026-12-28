# How the syllabus assistant works, what failed, and how the model was chosen

## In short

- The assistant answers questions about a 157-page AICTE curriculum on a laptop, and shows the page it used.
- On 100 unseen questions, graded blind, the chosen version got **74 right**. **14 answers contained something wrong or unsupported.** It correctly said "Not in the document" **20 times out of 20**.
- We tried more than 20 other setups. Some scored better on questions we had tuned on. None of the finalists beat the first version on new questions, so we went back to it and kept the bug fixes.
- These grades come from a separate AI examiner, not a person. The separate 25-question test is in the [README](../README.md#test-results).

## How it works

1. **Set-up (`run.py`).** Downloads the AICTE PDF from AICTE's website, checks it is the exact expected file, downloads two models, and starts a private copy of Ollama, the program that runs them.
2. **Reading (`ingest.py`).** Splits the PDF into 258 passages of up to about 220 words. Each stays on one page. Each table row is written with its column names, such as "Course Code: PC208; Credits: 3", so a number keeps its meaning. Each passage is labelled with its course or semester where there is one.
3. **Searching (`assistant.py`).** Ranks passages twice: by shared rare words, and by meaning. The two rankings are merged and the best six are kept.
4. **Answering.** Granite 4.0 Micro reads only those six passages. It is told to answer from them or reply "Not in the document."
5. **Checking.** Code compares each citation with all six passages. If another passage matches clearly better, the citation moves there. If none fits, it is removed.
6. **Showing (`index.html`).** The answer appears with the passages and a link to the original page. Nothing leaves the laptop.

## The document

- Three separate PDF readers all count 157 pages. About 120 have real content, so it clears the 40-page minimum.
- The document contradicts itself. For example, core credits are 54 on one page and 55 on another, and Project II is 7 credits on page 26 but 7.5 on page 124. The examiner was told to avoid these.
- AICTE does not allow republishing, so the PDF is downloaded on first run and is not in this repository.

## How the model was chosen

The brief sets a limit of fewer than 4 billion parameters.

| Model | Parameters | Result |
|---|---|---|
| Spark X2.6 4B | 4.11 billion | Over the limit |
| Gemma 3 4B | 4.30 billion | Over the limit |
| Qwen3.5-4B | 4.66 billion | Over the limit |
| Gemma 4 E2B | 5.12 billion | Over the limit |
| Granite 4.0 Micro | 3.40 billion | **Chosen** |
| Qwen3.5-2B | 2.27 billion | Fastest, but made things up more often on new questions |
| Phi-4-mini | 3.84 billion | Tied with Granite on 50 tuning questions, and slower |
| Granite 4.1 3B | 3.40 billion | Wrongly refused 53 of 80 answerable questions; 72 of 100 with a softer prompt |
| Ministral 3 3B | 3.85 billion | Wrongly refused 27 of 80; 70 of 100 with a softer prompt, and the slowest |

### What we tried

Each block uses the same questions, scored automatically. Scores in different blocks cannot be compared.

**50 tuning questions**

| Setup | Correct |
|---|---|
| First version (Granite) | 32 |
| Bug fixes and new search, 220-word passages | 33 |
| Bug fixes and new search, 120-word passages, eight shown | 35 |
| The same, writing out evidence before the answer | 30 |
| The same, with Phi-4-mini | 35 |
| The same, with Qwen3.5-2B | 36 |
| Qwen with better detection of refusals | 38 |
| Qwen, with a second call to check each answer | 33 |

**100 questions already seen (tuning and held-out)**

| Setup | Correct |
|---|---|
| Qwen as above | 75 |
| Higher-precision Qwen (8-bit) | 74 |
| Best passage placed last | 73 |
| Searching each half of a two-part question | 73 |
| Adding neighbouring passages (eight / five hits) | 72 / 65 |
| Granite 4.1, softer prompt | 72 |
| Qwen, softer prompt | 71 |
| Ministral 3, softer prompt | 70 |
| Evidence before the answer | 66 |
| Six passages / twelve passages | 66 / 65 |
| A longer, more detailed prompt | 65 |
| Thinking mode | No usable result: it hit its length limit after 22 seconds on every question |

### Why the first version won

Two sealed exams were written by a separate AI examiner. Settings were fixed before each was opened, each was run once, and answers were shuffled so the examiner did not know which version wrote them.

| Blind graded | First version (Granite) | Tuned (Qwen) | Tuned, shorter answers |
|---|---|---|---|
| Exam 1, correct of 60 | 43 | 42 | not run |
| Exam 1, answers with something made up | 9 | 16 | not run |
| Exam 2, correct of 40 | 31 | 27 | 26 |
| Exam 2, answers with something made up | 5 | 6 | 4 |
| **Both, correct of 100** | **74** | **69** | |
| **Both, made up of 100** | **14** | **22** | |

Before opening exam 2 we fixed a rule: the fewest made-up answers wins, among versions within two correct answers of the best. Only the first version was within two.

The gap is small and could partly be chance. The safe conclusion is that tuning gave no proven gain, and the simpler version made fewer things up.

## What failed, and what we did

| Problem | Fix |
|---|---|
| **We tuned for the wrong thing.** We scored right answers but did not count made-up ones, so a chattier model looked better. | Counted both, and re-ran the decision on new questions. |
| **An early gain did not repeat.** The tuned version led 37 to 30 on the first 50 unseen questions, then tied 45 to 45 on the next 60 (automatic scoring). | Treated one small test as weak evidence and ran two more. |
| A table that continued onto the next page used its first row as headings, so 13 courses were mislabelled. | Reuse the previous page's headings. |
| Some citations pointed to the wrong passage, or to numbers that did not exist. | Every citation is now compared with all six passages. A second review found this still let some through, so the rule was tightened: the right page is now cited in 57 of 65 development answers, up from 54. |
| Some answers had no source. | The closest matching passage is shown. If none matches well, the page says so. |
| "The document does not mention…" was not recognised as a refusal. | Wider detection, with tests. |
| Ollama kept about 150 MB in memory for every past question, up to 8 GB. This used up the test laptop's memory. | The app runs its own copy of Ollama with that store switched off. |
| An interrupted set-up left a broken index that stopped every later start. | The index is written in full, then swapped in. |
| A cut download was accepted as complete. | It must report success, or set-up stops with a clear message. |
| Two copies could run on one port. Other websites could pose as the page. | Both are now refused. |
| The scoring tool charged one method for memory used by the other. | Each run now starts from an empty state. |

## Second independent review

A new reviewer checked the final version from scratch. Verdict: **clean with minor issues**. All earlier fixes held, except that some citations still pointed to the wrong page. It asked 12 new questions: 10 right, 2 wrong, and one of the right answers cited the wrong page.

Fixed since: the citation rule, a crash when `questions.csv` was saved as Excel's plain CSV, stray "passage numbers" text, two bad-input cases, and pitch wording that understated the errors.

Not fixed: if the app is force-closed, its private Ollama can stay running until the computer restarts. Marks at the edge of a grade band can be misread.

## Remaining weaknesses

1. **Adding up credits across semesters.** Every version tested gave invented totals on both exam questions of this kind. Next fix: calculate totals from the tables in code, not with the model.
2. **Wrong refusals.** It sometimes says "Not in the document" when the right page was found. The 40% minimum internal mark on page 20 is one example. Next fix: a second try with a simpler prompt before refusing.
3. **Incomplete or mixed-up lists.** It can miss an item, or take one from a similar course. Next fix: show the full table beside the answer.

## Speed and memory

Measured on one laptop: Intel i5-11260H, 16 GB of memory, RTX 3050 graphics card with 4 GB.

- With the graphics card: 1.9 seconds on average over 200 questions. The first answer after starting is slower, up to about 15 seconds.
- Without it: 17 to 28 seconds for short answers, and about a minute for a long list.
- Memory: 4 to 5 GB for the models, and it stays steady as questions are asked.
- First set-up from GitHub, with nothing downloaded: 3 minutes 24 seconds on this connection.

## How far to trust these numbers

- By difficulty, the first version got 36 of 40 easy, 18 of 40 hard and 20 of 20 unanswerable questions right.
- The questions and grades come from an AI examiner. A person has not checked them.
- The two exams tested the first version before the bug fixes were added. With the fixes, the same version scored 141 of 200 on all the questions seen so far, against 138 without them (automatic scoring), and gave 33 confident wrong answers instead of 39. That shows the fixes did no harm. It is not a score on new questions.
- Not tested: a second physical laptop, a Mac, Linux, or a laptop with 8 GB of memory.

## Repeat the tests

Questions and every graded answer are in `eval/`. To score a question file, start the app first, then run:

```
python eval/benchmark.py eval/exam1_questions.csv results.csv
```
