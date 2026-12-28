# Handoff

Last updated: 28 December 2026. Read this first when picking the project up.

## Decisions that are settled

- **Model: Granite 4.0 Micro** (`granite4:micro` in Ollama, 3.4 billion parameters). Confirmed by the project owner. Do not switch it. Why: [how it works](how-it-works.md).
- Accuracy is reported as measured. No tuning on exam questions, and no picking the better run.
- Public data only. NIRF blocks automated downloads, so a person saves those files.
- The AICTE PDF is never committed, because AICTE does not allow republishing.

## Status

The project is complete and works as it stands. No work is in progress.

| Part | Status |
|---|---|
| Local assistant with page and passage shown | Done |
| 25-question test | Done: 22 of 25 correct, 19 of 25 with keyword search only (`eval/evaluation.xlsx`). Questions and marks were prepared with AI help. Do not edit the questions to raise the score |
| 100-question test | Done: 74 correct, 14 with something made up (`eval/results/`) |
| 25 universities scored | Done: 22 of 25 have NIRF data. No whole-university file found for Galgotias, Parul and Bennett |
| Windows 11, 16 GB RAM | Works from a fresh copy |
| Second laptop, Mac, Linux, 8 GB RAM | **Not tested** |

Pitch material was removed from this repo on 28 December 2026.

## Where things are

| To do this | Use |
|---|---|
| Start the assistant | `run.bat` on Windows, or `python run.py`. Opens http://127.0.0.1:8000 |
| Change how the PDF is split | `ingest.py` |
| Change search, the prompt or citations | `assistant.py` |
| Change the page people see | `index.html` |
| Run the quick checks (no model needed) | `python test_assistant.py` |
| Run the 25-question test | Move `eval/evaluation.xlsx` first, then `python eval/evaluate.py` |
| Rebuild the university ranking | Needs the NIRF PDFs in `data/`. `python universities/read_nirf.py`, then `python universities/build.py` |

After any change to search, the prompt or the model, write new questions to test it. All the existing question files have been seen, so a better score on them proves little.

## If you pick it up again

1. Work out credit totals in code. Adding up semesters is the main weakness.
2. Search a second time before answering "Not in the document" when the match is strong.
3. Split book lists so each author stays with their own title.
4. Test on a second laptop.

## Independent review

Two reviews, both by AI agents. The second, on the final version, says "clean with minor issues". The medium faults it found are fixed, except grade-band edges. Details: [how it works](how-it-works.md#second-independent-review).

## Things that are easy to get wrong

- The app runs its own Ollama on port 11435. The usual one (11434) stores every past question in memory.
- Do not ask about Project II credits or total core credits. The document contradicts itself.
- Page numbers are the ones printed on the page. The PDF viewer shows one more.
- "VIT" news is sometimes about VIT Pune, a different institution. One source had this mistake and was replaced.
- Most lower-ranked universities' AI evidence comes from search summaries. The "How checked" column says which.
