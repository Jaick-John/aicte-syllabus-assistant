"""Answer questions from one document, on this machine only. Standard library only."""
import hashlib
import json
import math
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
PDF = ROOT / "data" / "aicte_ai_ds_curriculum.pdf"
# Named after the code that builds it, so a changed ingest.py always gets a fresh index.
INDEX = ROOT / "data" / f"index-{hashlib.sha256((ROOT / 'ingest.py').read_bytes()).hexdigest()[:10]}.json"
OLLAMA = "http://127.0.0.1:11435/api/"      # our own copy, started by run.py; the usual one is on 11434
CHAT_MODEL = "granite4:micro"        # 3.4B parameters, Apache 2.0
EMBED_MODEL = "nomic-embed-text"     # used for search only
TOP_K = 6
# Every call must use the same options, or Ollama reloads the model.
OPTIONS = {"temperature": 0, "seed": 1, "num_ctx": 6144, "num_predict": 400}
REFUSAL = "Not in the document."

PROMPT = f"""You answer questions about the AICTE model curriculum for B.Tech AI and Data Science.
Use only the numbered passages. They are the only thing you know.
- Write one to four full sentences, or a list if the question asks for several items.
- Copy numbers, course codes and names exactly as written.
- After each fact, put the number of the passage it came from. Example: "Physics-I carries 5.5 credits [2]."
- Check that the passage is about the exact course, semester or item asked for. A similar one is not good enough.
- If the passages do not state the answer, reply with exactly: {REFUSAL}
- Never use outside knowledge and never guess."""
CUT_SHORT = "This answer was cut short because it was too long. Check the page for the rest, or ask for a smaller part."
REMINDER = f"Answer in full sentences with passage numbers. If the passages do not state it, reply exactly: {REFUSAL}"
NO_ANSWER = re.compile(r"\b(not|n't|no|none|cannot)\b", re.I)
ABOUT_SOURCE = re.compile(r"\b(documents?|passages?|texts?|information|details?)\b", re.I)
CITATION = re.compile(r"\s*\[(\d+(?:\s*[,;]\s*\d+)*)\]")
# "This is stated in passage [1]." says nothing once the number is shown as a link.
FILLER = re.compile(r"(?:(?:This|It|These)(?: \w+){1,4} (?:in|from) )?passages?(?: numbers?)?[\s\d:;,.]*", re.I)


def ollama(path, **body):
    req = urllib.request.Request(OLLAMA + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 500 or attempt == 2:      # 500 can mean the model was mid-reload: wait and retry once
                raise
            time.sleep(3)


def tokens(text):
    # Trim a plural "s" so "electives" matches "elective".
    return [t[:-1] if len(t) > 3 and t.endswith("s") else t for t in re.findall(r"[a-z0-9]+", text.lower())]


STOP = set(tokens("a an and are as at be by do does for from how in is it many much of on or that the there "
                  "this to was what when where which who with"))


def is_refusal(answer):
    """True if the reply only says the document lacks the answer. A reply that goes on to answer in part is kept."""
    words = CITATION.sub("", answer)
    opening = re.split(r"(?<=[.!?])\s", words.strip())[0]
    if not re.search(r"\w", words) or REFUSAL.lower().rstrip(".") in opening.lower() \
            or words.strip().endswith(REFUSAL):
        return True
    return bool(NO_ANSWER.search(opening) and ABOUT_SOURCE.search(opening)
                and not re.search(r"\bbut\b|\bhowever\b", words, re.I) and not re.search(r"\d", opening))


def support(sentence, passage):
    """Share of the sentence's meaningful words that appear in the passage."""
    words = set(tokens(CITATION.sub("", sentence))) - STOP
    return len(words & set(tokens(passage["course"] + " " + passage["text"]))) / len(words) if words else 0


def check_citations(answer, found):
    """Keep a citation only if that passage matches the sentence about as well as any other; otherwise cite the best match."""
    used, parts = set(), re.split(r"(\n+|(?<=[.!?\]])\s+(?=[A-Z]))", answer)
    for i, part in enumerate(parts):
        cited = {int(n) for group in CITATION.findall(part) for n in re.findall(r"\d+", group)}
        if not cited:
            continue
        scores = [support(part, passage) for passage in found]
        best = max(scores)
        # 0.1 cited the right page most often on 65 stored answers: 57, against 54 with no margin.
        good = {n for n in cited if 1 <= n <= len(found) and scores[n - 1] >= max(0.5, best - 0.1)}
        if not good and best >= 0.5:
            good = {scores.index(best) + 1}
        used |= good
        body = CITATION.sub("", part).rstrip()
        if FILLER.fullmatch(body):
            body = ""
        end = body[-1:] if body[-1:] in ".!?" else ""
        parts[i] = body[:len(body) - len(end)] + (f" [{', '.join(map(str, sorted(good)))}]" if good else "") + end
    if not used:
        best = max(range(len(found)), key=lambda n: support(answer, found[n]))
        if support(answer, found[best]) >= 0.5:
            used = {best + 1}
            parts.append(f" [{best + 1}]")
    return "".join(parts), used


class Assistant:
    def __init__(self):
        self.chunks = json.loads(INDEX.read_text(encoding="utf-8"))
        self.counts = [Counter(tokens(c["course"] + " " + c["text"])) for c in self.chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths)
        seen = Counter(t for c in self.counts for t in c)
        self.idf = {t: math.log(1 + (len(self.chunks) - n + 0.5) / (n + 0.5)) for t, n in seen.items()}

    def keyword_rank(self, question):
        """BM25: passages sharing rare words with the question come first."""
        words = set(tokens(question)) - STOP
        scores = [sum(self.idf[w] * c[w] * 2.5 / (c[w] + 1.5 * (0.25 + 0.75 * n / self.average))
                      for w in words if w in c) for c, n in zip(self.counts, self.lengths)]
        return sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: -scores[i])

    def meaning_rank(self, question):
        """Embeddings: passages with a similar meaning come first. Vectors are unit length."""
        q = ollama("embed", model=EMBED_MODEL, input="search_query: " + question, keep_alive="30m")["embeddings"][0]
        scores = [sum(a * b for a, b in zip(q, c["vector"])) for c in self.chunks]
        return sorted(range(len(scores)), key=lambda i: -scores[i])

    def search(self, question, mode="hybrid", k=TOP_K):
        ranks = [self.keyword_rank(question)]
        if mode == "hybrid":
            ranks.append(self.meaning_rank(question))
        merged = Counter()
        for rank in ranks:                       # reciprocal rank fusion
            for place, i in enumerate(rank[:50]):
                merged[i] += 1 / (60 + place)
        return [self.chunks[i] for i, _ in merged.most_common(k)]

    def ask(self, question, mode="hybrid"):
        found = self.search(question, mode)
        passages = "\n\n".join(f"[{n}] (page {c['page']}{'; course ' + c['course'] if c['course'] else ''})\n{c['text']}"
                               for n, c in enumerate(found, 1))
        answer, cut = REFUSAL, False
        if found:
            reply = ollama("chat", model=CHAT_MODEL, stream=False, keep_alive="30m", options=OPTIONS,
                            messages=[{"role": "system", "content": PROMPT},
                                      {"role": "user", "content": f"Passages:\n{passages}\n\nQuestion: {question}\n{REMINDER}"}],
                            )
            answer, cut = reply["message"]["content"].strip(), reply.get("done_reason") == "length"
        if is_refusal(answer):
            return {"answer": REFUSAL, "refused": True, "sources": self.sources(found, set())}
        answer, used = check_citations(answer, found)
        if cut:
            answer += "\n\n" + CUT_SHORT
        return {"answer": answer, "refused": False, "sources": self.sources(found, used)}

    @staticmethod
    def sources(found, used):
        return [{"n": n, "used": n in used, "page": c["page"], "pdf_page": c["pdf_page"], "course": c["course"],
                 "text": c["text"]} for n, c in enumerate(found, 1)]
