"""Compare search settings by recall and precision on a labelled question file.

Run: python eval/tune_retrieval.py questions.csv [words overlap]
Recall: share of the needed evidence pages that were retrieved. Precision: share of retrieved passages on an evidence page.
MRR: 1 / position of the first correct passage. Unanswerable questions have no evidence, so they are left out.
"""
import csv
import hashlib
import itertools
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / ".packages")]
import assistant as A  # noqa: E402
import ingest  # noqa: E402

SIZE = "_".join(sys.argv[2:]) or "default"
CACHE = ROOT / "data" / f"tuning_cache_{SIZE}.json"      # one per size, so runs can go side by side
cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def embed(texts):
    keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
    todo = [(k, t) for k, t in zip(keys, texts) if k not in cache]
    for i in range(0, len(todo), 32):
        part = todo[i:i + 32]
        cache.update(zip((k for k, _ in part), A.ollama("embed", model=A.EMBED_MODEL, input=[t for _, t in part])["embeddings"]))
    return [cache[k] for k in keys]


def bm25(chunks, k1, b, title):
    counts = [Counter(A.tokens((c["course"] + " ") * title + c["text"])) for c in chunks]
    sizes = [sum(c.values()) for c in counts]
    mean, seen = sum(sizes) / len(sizes), Counter(t for c in counts for t in c)
    idf = {t: math.log(1 + (len(chunks) - n + 0.5) / (n + 0.5)) for t, n in seen.items()}

    def score(q):
        words = set(A.tokens(q)) - A.STOP
        return [sum(idf[w] * c[w] * (k1 + 1) / (c[w] + k1 * (1 - b + b * n / mean)) for w in words if w in c)
                for c, n in zip(counts, sizes)]
    return score


def order(scores):
    return sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: -scores[i])


def rrf(lists, weights, c=60):
    merged = Counter()
    for ranks, w in zip(lists, weights):
        for place, i in enumerate(ranks[:50]):
            merged[i] += w / (c + place)
    return [i for i, _ in merged.most_common()]


def blend(sparse, dense, w):
    def norm(s):
        lo, hi = min(s), max(s)
        return [(x - lo) / (hi - lo or 1) for x in s]
    return order([1e-9 + (1 - w) * a + w * b for a, b in zip(norm(sparse), norm(dense))])


def measure(questions, chunks, rankings, k):
    recall = precision = mrr = 0
    for q, ranking in zip(questions, rankings):
        pages = [chunks[i]["pdf_page"] for i in ranking[:k]]
        need = {int(p) for p in q["pdf_pages"].split(";")}
        found = need & set(pages)
        recall += len(found) / len(need) if q["need"] == "all" else bool(found)
        precision += sum(p in need for p in pages) / max(1, len(pages))
        mrr += next((1 / n for n, p in enumerate(pages, 1) if p in need), 0)
    return [x / len(questions) for x in (recall, precision, mrr)]


def main():
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        questions = [q for q in csv.DictReader(f) if q["type"] != "unanswerable"]
    if len(sys.argv) > 3:
        ingest.WORDS, ingest.OVERLAP = int(sys.argv[2]), int(sys.argv[3])
    chunks = ingest.read_chunks()
    vectors = embed([f"search_document: {c['course']}\n{c['text']}" for c in chunks])
    asked = embed([f"search_query: {q['question']}" for q in questions])
    CACHE.write_text(json.dumps(cache), encoding="utf-8")
    dense = [[sum(x * y for x, y in zip(q, v)) for v in vectors] for q in asked]
    methods = {}
    for k1, b, title in itertools.product((0.9, 1.5), (0.4, 0.75), (1, 3)):
        score = bm25(chunks, k1, b, title)
        sparse = [score(q["question"]) for q in questions]
        name = f"k1={k1} b={b} title x{title}"
        methods[f"keyword {name}"] = [order(s) for s in sparse]
        for w in (0.5, 1, 2):
            methods[f"rrf meaning x{w} {name}"] = [rrf([order(s), order(d)], [1, w]) for s, d in zip(sparse, dense)]
        for w in (0.3, 0.5, 0.7):
            methods[f"blend meaning {w} {name}"] = [blend(s, d, w) for s, d in zip(sparse, dense)]
    methods["meaning only"] = [order(d) for d in dense]
    print(f"{len(questions)} questions, {len(chunks)} passages of up to {ingest.WORDS} words")
    print(f"{'method':<52} R@3   P@3   R@6   P@6   R@8   MRR")
    table = [(name, *measure(questions, chunks, r, 3)[:2], *measure(questions, chunks, r, 6)[:2],
              measure(questions, chunks, r, 8)[0], measure(questions, chunks, r, 8)[2]) for name, r in methods.items()]
    now = "rrf meaning x1 k1=1.5 b=0.75 title x1"
    for row in sorted(table, key=lambda r: -(r[3] + r[6]))[:8] + [r for r in table if r[0] in (now, "meaning only", "keyword k1=1.5 b=0.75 title x1")]:
        print(f"{row[0]:<52}" + " ".join(f"{x:.3f}" for x in row[1:]) + ("  <- current" if row[0] == now else ""))


if __name__ == "__main__":
    main()
