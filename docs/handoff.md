# Handoff

Last updated: 2 January 2027. Read this first when picking the project up.

## Decisions that are settled

- **Model: Granite 4.0 Micro** (`granite4:micro` in Ollama, 3.4 billion parameters). Confirmed by the project owner. Do not switch it. Why: [how it works](how-it-works.md).
- Accuracy is reported as measured. No tuning on exam questions, and no picking the better run.
- Public data only. NIRF blocks automated downloads, so a person saves those files.
- The AICTE PDF is never committed, because AICTE does not allow republishing.

## Status

The code, tests, scores and documents are finished and on GitHub. A fresh copy from GitHub was tested on 2 January 2027: it started in 68 seconds (models already downloaded) and answered both demo questions correctly.

| Part | Status |
|---|---|
| Local assistant with page and passage shown | Done |
| 25-question test | Done: 12 of 25 correct, 14 of 25 with keyword search only (`eval/evaluation.xlsx`). The owner supplied the topics and five questions. AI reworded the rest and drafted answers and marks. The owner reviewed the marks |
| 60-question blind test | Done: 42 correct, 10 with something made up (`eval/results/exam3_blind_grades.csv`) |
| 100-question test | Done: 74 correct, 14 with something made up (`eval/results/`) |
| 25 universities scored | Done: 22 of 25 have NIRF data. No whole-university file found for Galgotias, Dayananda Sagar and Parul. Criteria were rewritten on 2 January 2027: see the Method sheet |
| Windows 11, 16 GB RAM | Works from a fresh copy |
| Second laptop, Mac, Linux, 8 GB RAM | **Not tested** |

The pitch deck, script, one-page note and videos are kept outside this repo. If a test number or the top five changes, update them too.

## Where things are

| To do this | Use |
|---|---|
| Start the assistant | `run.bat` on Windows, or `python run.py`. Opens http://127.0.0.1:8000 |
| Change how the PDF is split | `ingest.py` |
| Change search, the prompt or citations | `assistant.py` |
| Change the page people see | `index.html` |
| Run the quick checks (no model needed) | `python test_assistant.py` |
| Run the 25-question test | Move `eval/evaluation.xlsx` first, then `python eval/evaluate.py` |
| Rebuild the university ranking | `python universities/build.py`. Run `python universities/read_nirf.py` first only if you add NIRF PDFs to `data/`. Open the sheet in Excel and save it, or previews show no totals |

After any change to search, the prompt or the model, write new questions to test it. All the existing question files have been seen, so a better score on them proves little.

## If you pick it up again

A rebuilt version already tried credit totals in code, whole book-list entries and a second look before refusing. It tied on new questions (42 of 60 each), so it was not used. Its code is only on the owner's laptop, on the local branch `worktree-agent-a630e9e8553c62a24`. Do not rebuild the same thing and expect a gain. Details: [how it works](how-it-works.md#january-2027-a-rebuilt-version-that-only-tied).

1. Wrong refusals with the right page in hand are the most common failure (four of five on the 25 questions). A second try was tested and did not help overall.
2. Check that the cited passage supports a yes or no before giving one.
3. Send "most" and "fewest" questions to code that reads all the tables.
4. Improve search for everyday wording. "Miss too many classes" does not find "shortage of attendance".
5. Test on a second laptop.

## Independent review

Three reviews, all by AI agents. The latest, on 2 January 2027, used three separate reviewers and said "ready with fixes". The important faults are fixed. The university reviewer rechecked its part and said "ready". The code fixes were tested but not reviewed again. Details: [how it works](how-it-works.md#third-independent-review-january-2027).

## Things that are easy to get wrong

- The app runs its own Ollama on port 11435. The usual one (11434) stores every past question in memory.
- Leave `OLLAMA_NO_CLOUD` set in `run.py`. Without it, Ollama contacts ollama.com at every start.
- Saving a sheet in Excel can store your name and folder path inside the file. Use File > Info > Inspect Document before committing it.
- For a demo, start the app and ask one question first, because the first answer is slower. Then Wi-Fi can be off.
- Do not ask about Project II credits or total core credits. The document contradicts itself.
- Page numbers are the ones printed on the page. The PDF viewer shows one more, so the app shows both.
- "VIT" news is sometimes about VIT Pune, a different institution. One source had this mistake and was replaced.
- University ranks 4 to 9 are within 2 points, so do not present that order as firm. Levels follow the written rules on the Method sheet: if a source gives a number of people, the number decides. SRM's computing page would not load, so that claim is unconfirmed. The "How checked" column says how each row was checked.
