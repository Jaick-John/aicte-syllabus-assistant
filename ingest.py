"""Build the search index from the PDF. run.py does this on first run.

Needs PyMuPDF (requirements.txt) and Ollama running.
"""
import contextlib
import io
import json
import os
import re

import fitz  # PyMuPDF

from assistant import EMBED_MODEL, INDEX, PDF, ollama

WORDS, OVERLAP = 220, 40
fitz.TOOLS.mupdf_display_errors(False)      # harmless warnings about this PDF's tags
HEADER = re.compile(r"AICTE Model Curriculum for UG Degree Course in Computer Science and\s+Engineering"
                    r"\s+\(Artificial Intelligence and\s+Data Science \(AI&DS\)\)")
SEMESTER = re.compile(r"SEMESTER[\s-]+([IV]+)$")


def clean(text):
    return re.sub(r"\s+", " ", str(text or "").replace("\uf0b7", "-").replace("\uf0d8", "-")).strip()


def table_rows(table, last_head):
    """Turn each table row into 'Header: value' text so a number keeps its meaning. Returns the rows and the header."""
    rows = [[clean(c) for c in r] for r in table.extract()]
    first = rows[0]
    if first[0].lower().startswith("course code") and (first[1].startswith(":") or not any(first[2:])):   # course title box
        return [f"{r[0].rstrip(' :').replace('code', 'Code')}: {' '.join(filter(None, r[1:])).lstrip(' :')}"
                for r in rows if any(r)], last_head
    if len(rows) < 2 or len(first) < 2 or sum(not c for c in first) > len(first) / 3:
        return [], last_head                                       # a page layout, not a data table: keep it as plain text
    if first[0][:1].isdigit():                                     # no header row: this table continues the previous one
        head = last_head if len(last_head) == len(first) else [""] * len(first)
    elif len(rows) == 2 and len(first) == 2:
        head = ["", ""]
    else:
        names = {"C": "Credits", "Credit": "Credits", "L": "Lecture", "T": "Tutorial", "P": "Practical"}
        head = [re.sub(r"[\d $*]+$", "", h) for h in first]
        head = ["" if re.match(r"S\. ?No", h) else names.get(h, h) for h in head]
        rows = rows[1:]
    return ["; ".join(f"{h}: {c}" if h else c for h, c in zip(head, r) if c) for r in rows if any(r)], head


def find_tables(page):
    with contextlib.redirect_stdout(io.StringIO()):      # hides an advert the library prints
        return page.find_tables().tables


def page_lines(page, head=()):
    """Text lines in reading order, with tables replaced by labelled rows. Also returns the last table header."""
    tables = []
    for t in find_tables(page):
        rows, head = table_rows(t, head)
        tables.append((fitz.Rect(t.bbox), rows))
    tables = [(box, rows) for box, rows in tables if rows]
    items = [(box.y0, rows) for box, rows in tables]
    pieces = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            r = fitz.Rect(line["bbox"])
            centre = fitz.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            text = "".join(s["text"] for s in line["spans"])
            if text.strip() and not any(box.contains(centre) for box, _ in tables):
                pieces.append((centre.y, r.x0, text))
    # "Course Code" and ": BS101" are separate pieces at the same height: join them into one line.
    row = []
    for piece in sorted(pieces):
        if row and piece[0] - row[0][0] > 4:
            items.append((row[0][0], [" ".join(p[2] for p in sorted(row, key=lambda p: p[1]))]))
            row = []
        row.append(piece)
    if row:
        items.append((row[0][0], [" ".join(p[2] for p in sorted(row, key=lambda p: p[1]))]))
    items.sort(key=lambda i: i[0])
    return [clean(l) for _, ls in items for l in ls], head


def sections(lines, topic):
    """Split a page where a new course or semester starts, and name each part."""
    part, code = [], ""
    for line in lines:
        semester = SEMESTER.match(line)
        start = re.match(r"Course Code\s*:\s*([^;]+)$", line)
        if semester or start or re.match(r"(ANNEXURE|APPENDIX|CHAPTER)\b", line, re.I):
            if part:
                yield topic, part
            part, topic = [], f"SEMESTER {semester[1]}" if semester else ""
            code = start[1] if start else ""
        if title := re.match(r"Course Title\s*:\s*(.+)", line):
            topic = f"{code} {title[1]}".strip()
        part.append(line)
    if part:
        yield topic, part


def split(lines):
    """Pieces of about WORDS words that never cut a line or table row in half."""
    piece = []
    for line in lines:
        if piece and sum(len(l.split()) for l in piece) + len(line.split()) > WORDS:
            yield piece
            keep = []
            for l in reversed(piece):
                if sum(len(k.split()) for k in keep) + len(l.split()) > OVERLAP:
                    break
                keep.insert(0, l)
            piece = keep
        piece.append(line)
    if piece:
        yield piece


def read_chunks():
    chunks, topic, head = [], "", ()
    for number, page in enumerate(fitz.open(PDF), 1):
        lines, head = page_lines(page, head)
        lines = HEADER.sub("", "\n".join(lines)).splitlines()
        lines = [l for l in lines if l.strip() and l != str(number - 1) and not re.fullmatch(r"[*\s]+", l)]
        for topic, part in sections(lines, topic):
            for piece in split(part):
                text = "\n".join(piece)
                if len(text.split()) > 5:
                    chunks.append({"pdf_page": number, "page": number - 1, "course": topic, "text": text})
    return chunks


def main():
    chunks = read_chunks()
    for i in range(0, len(chunks), 32):
        batch = [f"search_document: {c['course']}\n{c['text']}" for c in chunks[i:i + 32]]
        for c, v in zip(chunks[i:i + 32], ollama("embed", model=EMBED_MODEL, input=batch)["embeddings"]):
            c["vector"] = [round(x, 5) for x in v]
    partial = INDEX.with_suffix(".tmp")       # so an interrupted build never leaves a broken index
    partial.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    os.replace(partial, INDEX)
    print(f"{len(chunks)} passages saved to {INDEX}")


if __name__ == "__main__":
    main()
