"""Lightweight SEO insight extraction from a video transcript.

No LLM call is required for this: it's a small, fast, fully deterministic
analysis (word-frequency keyword extraction + a few heuristics), which is
exactly the kind of "surfacing SEO insights" step that should run on every
ingested video without waiting on an external API.
"""
from __future__ import annotations

import re
from collections import Counter

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "are", "was", "were", "be",
    "been", "being", "to", "of", "in", "on", "for", "with", "this", "that",
    "it", "its", "we", "you", "your", "our", "let's", "lets", "by", "so",
    "at", "as", "into", "about", "how", "what", "which", "works", "let",
    "take", "close", "look", "end", "exactly", "see", "wins", "wrong",
    "getting", "lot", "creators", "video", "channel", "few", "approaches",
    "compare", "break", "down", "use", "step", "understand",
}


def extract_keywords(text: str, top_n: int = 5) -> list[str]:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    words = [w for w in words if w not in _STOPWORDS and len(w) > 2]
    counts = Counter(words)
    return [word for word, _ in counts.most_common(top_n)]


def suggest_tags(title: str, transcript: str) -> list[str]:
    keywords = extract_keywords(f"{title} {transcript}", top_n=8)
    return [f"#{kw}" for kw in keywords]


def seo_score(title: str, description: str, transcript: str) -> int:
    """A simple heuristic SEO score from 0-100.

    Rewards: a reasonably descriptive title, a non-empty description, and a
    transcript that's long enough to carry real keyword density.
    """
    score = 0
    title_len = len(title.split())
    if 4 <= title_len <= 12:
        score += 30
    elif title_len > 0:
        score += 15

    if len(description) > 40:
        score += 20
    elif description:
        score += 10

    transcript_words = len(transcript.split())
    score += min(50, transcript_words // 4)

    return min(100, score)


def analyze(title: str, description: str, transcript: str) -> dict:
    keywords = extract_keywords(f"{title} {transcript}")
    return {
        "word_count": len(transcript.split()),
        "top_keywords": keywords,
        "suggested_tags": suggest_tags(title, transcript),
        "seo_score": seo_score(title, description, transcript),
        "summary": " ".join(transcript.split()[:40]) + ("..." if len(transcript.split()) > 40 else ""),
    }
