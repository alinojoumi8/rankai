import re
import uuid
from collections import Counter
from typing import Any

from rankai.services.crawler import CrawledPage, CrawlResult
from rankai.utils.readability import flesch_reading_ease, gunning_fog, reading_level
from rankai.schemas.scores import IssueItem


def _ngrams(words: list[str], n: int) -> list[str]:
    return [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]


def _top_ngrams(text: str, n: int, top_k: int = 15) -> list[tuple[str, int]]:
    STOP = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "by", "from", "is", "was", "are", "were", "be", "been",
            "this", "that", "it", "its", "we", "our", "you", "your", "they", "their"}
    words = re.findall(r"\b[a-z]{3,}\b", text.lower())
    if n == 1:
        words = [w for w in words if w not in STOP]
    grams = _ngrams(words, n)
    return Counter(grams).most_common(top_k)


def _content_similarity(text_a: str, text_b: str) -> float:
    words_a = set(text_a.lower().split())
    words_b = set(text_b.lower().split())
    if not words_a or not words_b:
        return 0.0
    intersection = words_a & words_b
    union = words_a | words_b
    return len(intersection) / len(union)


def analyze_content_quality(crawl: CrawlResult) -> dict[str, Any]:
    issues: list[IssueItem] = []
    highlights: list[str] = []

    pages = [p for p in crawl.pages if p.text and p.word_count > 0]
    if not pages:
        return {"issues": [], "highlights": [], "raw": {}, "pages_data": []}

    pages_data = []
    thin_pages: list[str] = []
    duplicate_pairs: list[tuple[str, str]] = []
    all_flesch: list[float] = []
    all_word_counts: list[int] = []

    for page in pages:
        flesch = flesch_reading_ease(page.text)
        fog = gunning_fog(page.text)
        all_flesch.append(flesch)
        all_word_counts.append(page.word_count)

        top_kw = _top_ngrams(page.text, 1, 10)
        top_phrases = _top_ngrams(page.text, 2, 5)

        # Keyword density check
        density_issues = []
        total_words = max(1, page.word_count)
        for kw, count in top_kw[:5]:
            density = (count / total_words) * 100
            if density > 4.0:
                density_issues.append(f"'{kw}' ({density:.1f}%)")

        if density_issues:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="medium", category="content",
                title=f"Possible keyword stuffing on {page.url[:60]}",
                description=f"Keywords with high density: {', '.join(density_issues)}.",
                affected_url=page.url,
                recommended_fix="Keep keyword density under 2-3%. Focus on natural language and semantic variations.",
            ))

        if page.word_count < 300:
            thin_pages.append(page.url)

        pages_data.append({
            "url": page.url,
            "word_count": page.word_count,
            "flesch_score": round(flesch, 1),
            "fog_score": round(fog, 1),
            "reading_level": reading_level(flesch),
            "top_keywords": [{"term": k, "count": c} for k, c in top_kw[:8]],
            "top_phrases": [{"term": k, "count": c} for k, c in top_phrases],
        })

    # Thin content
    if thin_pages:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="content",
            title=f"{len(thin_pages)} page(s) with thin content (<300 words)",
            description=f"Thin content pages: {', '.join(thin_pages[:5])}",
            recommended_fix="Expand content to at least 600-800 words with meaningful, helpful information.",
        ))
    else:
        highlights.append("No thin content detected — all pages have adequate word counts")

    # Duplicate content detection (simple Jaccard)
    for i, pa in enumerate(pages):
        for pb in pages[i + 1:]:
            sim = _content_similarity(pa.text[:2000], pb.text[:2000])
            if sim > 0.75:
                duplicate_pairs.append((pa.url, pb.url))

    if duplicate_pairs:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="content",
            title=f"{len(duplicate_pairs)} near-duplicate page pair(s) detected",
            description=f"Similar content found between: {', '.join(f'{a} ↔ {b}' for a, b in duplicate_pairs[:3])}",
            recommended_fix="Consolidate duplicate content using canonical tags or merge pages.",
            code_example='<link rel="canonical" href="https://example.com/original-page/">',
        ))

    # Readability
    avg_flesch = sum(all_flesch) / len(all_flesch) if all_flesch else 0
    avg_words = sum(all_word_counts) / len(all_word_counts) if all_word_counts else 0

    if avg_flesch < 30:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="readability",
            title=f"Content is very difficult to read (Flesch score: {avg_flesch:.0f})",
            description="AI search engines prefer content readable at a 7th-9th grade level.",
            recommended_fix="Shorten sentences, use simpler vocabulary, and break up dense paragraphs.",
        ))
    elif avg_flesch >= 60:
        highlights.append(f"Good readability across site (Flesch score: {avg_flesch:.0f} — {reading_level(avg_flesch)})")

    # Site-wide keywords
    all_text = " ".join(p.text[:3000] for p in pages)
    site_keywords = _top_ngrams(all_text, 1, 10)
    site_phrases = _top_ngrams(all_text, 2, 8)

    return {
        "issues": [i.model_dump() for i in issues],
        "highlights": highlights,
        "raw": {
            "avg_flesch": round(avg_flesch, 1),
            "avg_word_count": round(avg_words),
            "thin_pages_count": len(thin_pages),
            "duplicate_pairs": len(duplicate_pairs),
            "site_top_keywords": [{"term": k, "count": c} for k, c in site_keywords],
            "site_top_phrases": [{"term": k, "count": c} for k, c in site_phrases],
        },
        "pages_data": pages_data,
    }
