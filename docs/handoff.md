# Handoff

Last updated: 28 December 2026. Read this first when picking the project up.

## Decisions that are settled

- **Model: Granite 4.0 Micro** (`granite4:micro` in Ollama, 3.4 billion parameters). Confirmed by the project owner. Do not switch it. Why: [how it works](how-it-works.md).
- Accuracy is reported as measured. No tuning on exam questions, and no picking the better run.
- Public data only. NIRF blocks automated downloads, so a person saves those files.
- The AICTE PDF is never committed, because AICTE does not allow republishing.

## Status against the brief

| Part | Status |
|---|---|
| A. Local assistant with page and passage shown | Done |
| B. 25 test questions | Done (`eval/questions.csv`), prepared with AI help. Locked: do not edit them to raise the score |
| B. Accuracy, time, memory, made-up rate, before and after | Done: 19 of 25 before, 22 of 25 after (`eval/evaluation.xlsx`) |
| B. Three worst failures and next fixes | Done, in the README |
| C. 25 universities scored | Done: 22 of 25 have NIRF data. No whole-university file found for Galgotias, Parul and Bennett |
| README, technical account, one-page note, pitch text | Done; blanks for the owner to fill |
| Pitch deck | Done, outside this repo, private to the owner |
| Demo and pitch video | **Not recorded** |
| Second laptop test | **Not done** |
| Repo visible to reviewers | Done: public |

## Next steps

1. Owner checks the marks in `eval/evaluation.xlsx` against the pages listed.
2. Test on a second laptop.
3. Record the video.

## Independent review

Two reviews, both by AI agents. The second, on the final version, says "clean with minor issues". The medium faults it found are fixed, except grade-band edges. Details: [how it works](how-it-works.md#second-independent-review).

## Things that are easy to get wrong

- The app runs its own Ollama on port 11435. The usual one (11434) stores every past question in memory.
- Do not ask about Project II credits or total core credits. The document contradicts itself.
- Page numbers are the ones printed on the page. The PDF viewer shows one more.
- "VIT" news is sometimes about VIT Pune, a different institution. One source had this mistake and was replaced.
- Most lower-ranked universities' AI evidence comes from search summaries. The "How checked" column says which.
