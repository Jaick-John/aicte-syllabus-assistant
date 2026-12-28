# One-page note

## Tools used

| Tool                                                   | What for                                                                                                                                        |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Granite 4.0 Micro (3.4 billion parameters, Apache 2.0) | Writes the answers, on the laptop                                                                                                               |
| nomic-embed-text                                       | Finds passages with a similar meaning                                                                                                           |
| Ollama                                                 | Runs both models locally                                                                                                                        |
| Python and PyMuPDF                                     | Reads the PDF, searches, and serves the page                                                                                                    |
| openpyxl                                               | Builds the evaluation and university scoring sheets                                                                                             |
| Claude Code | AI coding tool used to build and test the assistant |

The finished assistant uses no paid API and no cloud model. Claude Code was used only to build and test it.

## Time spent

- Build, audit, tuning and exams: about four hours of working time with the AI assistant, on 28 December 2026
- The 25 test questions and their marks: 1 hour
- University research checks: 1 hour
- Demo and pitch video: 1 hour

## What I would build in week one with you

1. **Credit totals worked out in code.** Every version tested failed at adding up semesters, so the tables should do the arithmetic.
2. **A second try before refusing.** A common simple failure is "Not in the document" when the right page was found.
3. **Your documents.** Load one real university handbook and test it on 50 questions written by its own staff.

## What I learned

Tuning made the score look better on familiar questions, but not on new ones. The simpler first version made fewer things up, so I went back to it.
