# One-page note

## Tools used

| Tool | Where I used it |
|---|---|
| Granite 4.0 Micro (3.4 billion parameters, Apache 2.0) | Writes the answers, on the laptop |
| nomic-embed-text | Finds passages with a similar meaning |
| Ollama | Runs both models locally |
| Python and PyMuPDF | Reads the PDF, searches, and serves the page |
| openpyxl | Builds the evaluation and university sheets |
| Claude Code (AI tool) | Code, documents, research, testing, the pitch deck and script, and drafting the 25 test questions and their marks |

The finished assistant uses no paid API and no cloud model.

## Time spent

- Build, audit, tuning and exams: about four hours of working time with the AI assistant, on 28 December 2026
- The 25 test questions and their marks: 1 hour
- University research checks: 1 hour
- Demo and pitch video: 1 hour

## What I would build in week one with you

This assistant fits two things you already sell: **Coding Pro's AI enabled campus**, bought by Vice Chancellors, and **Planto OS**, where Vani runs on the device and works with the network off.

1. **A campus rulebook assistant for Coding Pro.** Load one partner university's handbook and test it on 50 questions written by its own staff.
2. **Page sources for on-device answers.** Try the same "show the page, or say it is not there" check on a document answered on the device, and measure how often it makes things up.
3. **Fix the two biggest faults.** Work out credit totals in code, and look a second time before saying "Not in the document".

The university list doubles as a first call list for the AI enabled campus: Manipal, SRM, UPES, VIT and Graphic Era.

## What I learned

Tuning made the score look better on familiar questions, but not on new ones. The simpler first version made fewer things up, so I went back to it.
