"""Tiny RAG over data/faq.md.

Chunks are the FAQ sections. Retrieval is keyword overlap (a stand-in for
embeddings so the demo runs with no API key); the contract is the same as a
vector store: return the best chunk only if it clears a threshold, else
return None so the agent says "I don't know" and hands off to a human
instead of hallucinating a price.
"""
import re
from pathlib import Path

FAQ_PATH = Path(__file__).resolve().parent.parent / "data" / "faq.md"
STOP = {"the", "a", "an", "is", "are", "how", "much", "what", "will", "i", "you", "my", "do", "does", "for", "to", "of", "in", "on", "it"}


def _chunks():
    text = FAQ_PATH.read_text(encoding="utf-8")
    parts = re.split(r"\n## ", text)
    chunks = []
    for part in parts[1:]:
        title, _, body = part.partition("\n")
        chunks.append({"title": title.strip(), "text": body.strip()})
    return chunks


def _words(s):
    return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP}


def answer(question: str):
    """Return (answer_text, source_title) or (None, None) if not in the FAQ."""
    q = _words(question)
    # A total repair cost depends on the fault; the FAQ only lists the
    # visiting charge, so never quote it as the repair cost.
    if "repair" in q and ("cost" in q or "price" in q or "charge" in q):
        if "visiting" not in q and "visit" not in q:
            return None, None
    best, best_score = None, 0
    for chunk in _chunks():
        score = len(q & _words(chunk["title"] + " " + chunk["text"]))
        if score > best_score:
            best, best_score = chunk, score
    if best is None or best_score < 2:
        return None, None
    return best["text"], best["title"]
