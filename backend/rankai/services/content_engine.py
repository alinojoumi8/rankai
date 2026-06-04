"""
content_engine.py — Content-focused analysis and MiniMax-powered rewrite service.

For each of the top pages (by word count, max 5):
  - Readability score via Flesch Reading Ease
  - Word count + estimated reading time
  - Top 5 keywords (unigrams, stop-word filtered)
  - Current title + meta description
  - needs_rewrite flag

Calls MiniMax once for all pages that need rewrites, returning:
  - Rewritten title / meta / intro per page
  - Full FAQPage JSON-LD for the site
"""

import asyncio
import json
import re
import uuid
from typing import Any

from openai import AsyncOpenAI

from rankai.config import get_settings
from rankai.services.crawler import CrawlResult
from rankai.utils.html import get_soup, get_title, get_meta
from rankai.utils.readability import flesch_reading_ease
from rankai.schemas.scores import IssueItem

settings = get_settings()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_MINIMAX_BASE_URL = "https://api.minimaxi.chat/v1"
_REWRITE_TIMEOUT = 90        # seconds
_MAX_PAGES = 5
_STOP_WORDS = frozenset({
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "was", "are", "were", "be", "been",
    "this", "that", "it", "its", "we", "our", "you", "your", "they", "their",
    "as", "have", "has", "had", "not", "if", "he", "she", "so", "do", "did",
    "can", "will", "all", "more", "also", "about", "which", "when", "than",
    "into", "its", "up", "out", "no", "just", "over", "such", "each", "after",
})


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def _top_keywords(text: str, top_k: int = 5) -> list[str]:
    """Return the top_k most frequent unigrams after stop-word filtering."""
    words = re.findall(r"\b[a-z]{3,}\b", text.lower())
    filtered = [w for w in words if w not in _STOP_WORDS]
    from collections import Counter
    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(top_k)]


def _reading_time(word_count: int) -> float:
    """Estimate reading time in minutes at 200 wpm."""
    return round(word_count / 200, 1)


def _readability_label(score: float) -> str:
    if score >= 70:
        return "Easy"
    elif score >= 40:
        return "Medium"
    else:
        return "Hard"


def _needs_rewrite(title: str | None, meta: str | None, readability: float) -> bool:
    if not title or len(title.strip()) < 30:
        return True
    if not meta or len(meta.strip()) < 100:
        return True
    if readability < 40:
        return True
    return False


# ---------------------------------------------------------------------------
# MiniMax helpers
# ---------------------------------------------------------------------------

def _get_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.MINIMAX_API_KEY,
        base_url=_MINIMAX_BASE_URL,
    )


def _strip_think(text: str) -> str:
    """Strip <think>...</think> reasoning blocks."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _strip_code_fences(text: str) -> str:
    """Remove ```json / ``` markdown fences if present."""
    if text.startswith("```"):
        lines = text.split("\n")
        # Drop first line (``` or ```json) and last line if it's just ```
        end = len(lines)
        if lines[-1].strip() == "```":
            end = len(lines) - 1
        text = "\n".join(lines[1:end])
    return text.strip()


# ---------------------------------------------------------------------------
# MiniMax rewrite call
# ---------------------------------------------------------------------------

async def _call_minimax_rewrites(
    pages_needing_rewrite: list[dict],
    site_url: str,
) -> dict:
    """
    Single non-streaming MiniMax call for all pages that need rewrites.
    Returns parsed dict with 'pages' and 'faq_schema' keys, or empty on failure.
    """
    if not pages_needing_rewrite:
        return {"pages": [], "faq_schema": None}

    client = _get_client()

    pages_summary = []
    for p in pages_needing_rewrite:
        pages_summary.append(
            f"URL: {p['url']}\n"
            f"Current title: {p['title'] or '(missing)'}\n"
            f"Current meta description: {p['meta_description'] or '(missing)'}\n"
            f"Word count: {p['word_count']}\n"
            f"Readability score: {p['readability_score']:.1f}\n"
            f"Top keywords: {', '.join(p['top_keywords'])}\n"
            f"First 400 chars of text: {p.get('_text_snippet', '')[:400]}\n"
        )

    pages_block = "\n---\n".join(pages_summary)

    prompt = f"""You are an expert SEO content strategist. Analyze the following pages from {site_url} and produce rewrites.

PAGES TO REWRITE:
{pages_block}

Return ONLY a single valid JSON object (no markdown, no explanation) with this exact structure:
{{
  "pages": [
    {{
      "url": "exact URL from above",
      "rewritten_title": "SEO-optimized title 50-60 chars",
      "rewritten_meta": "Compelling meta description 150-160 chars with primary keyword",
      "rewritten_intro": "An improved opening paragraph (2-3 sentences, readable, keyword-rich)"
    }}
  ],
  "faq_schema": {{
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": [
      {{
        "@type": "Question",
        "name": "Question text here?",
        "acceptedAnswer": {{
          "@type": "Answer",
          "text": "Answer text here."
        }}
      }}
    ]
  }}
}}

Rules:
- Include exactly one entry per URL listed above (same order).
- The faq_schema must have 4-6 questions relevant to the site's topic based on the page content.
- Titles must be 50-60 characters. Meta descriptions must be 150-160 characters.
- Return ONLY the raw JSON object. No markdown fences, no preamble."""

    try:
        response = await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.MINIMAX_MODEL,
                max_tokens=settings.MINIMAX_MAX_TOKENS,
                stream=False,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an SEO content rewrite engine. "
                            "Output ONLY valid JSON. No markdown, no prose."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            ),
            timeout=_REWRITE_TIMEOUT,
        )

        raw_text = response.choices[0].message.content or ""
        raw_text = _strip_think(raw_text)
        raw_text = _strip_code_fences(raw_text)

        parsed = json.loads(raw_text)
        return parsed

    except asyncio.TimeoutError:
        return {"pages": [], "faq_schema": None, "_error": "timeout"}
    except json.JSONDecodeError:
        return {"pages": [], "faq_schema": None, "_error": "json_parse_failed"}
    except Exception as e:
        return {"pages": [], "faq_schema": None, "_error": str(e)[:120]}


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------

def _content_score(pages_data: list[dict]) -> int:
    """Compute a 0-100 content score averaged across pages."""
    if not pages_data:
        return 0
    scores = []
    for p in pages_data:
        page_score = 0
        # Readability (0-35 pts)
        r = p.get("readability_score", 0)
        page_score += min(35, max(0, int(r * 0.35)))
        # Title quality (0-20 pts)
        title = p.get("title") or ""
        if len(title) >= 30:
            page_score += 20
        elif len(title) > 0:
            page_score += 10
        # Meta quality (0-20 pts)
        meta = p.get("meta_description") or ""
        if len(meta) >= 100:
            page_score += 20
        elif len(meta) > 0:
            page_score += 10
        # Word count (0-25 pts)
        wc = p.get("word_count", 0)
        if wc >= 800:
            page_score += 25
        elif wc >= 400:
            page_score += 15
        elif wc >= 200:
            page_score += 8
        scores.append(min(100, page_score))
    return int(sum(scores) / len(scores))


def _generate_issues_and_highlights(
    pages_data: list[dict],
    content_score: int,
) -> tuple[list[dict], list[str]]:
    issues: list[IssueItem] = []
    highlights: list[str] = []

    titles_missing = [p for p in pages_data if not p.get("title")]
    metas_missing = [p for p in pages_data if not p.get("meta_description")]
    hard_pages = [p for p in pages_data if p.get("readability_score", 100) < 40]
    thin_pages = [p for p in pages_data if p.get("word_count", 0) < 300]

    if titles_missing:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="critical",
            category="meta_tags",
            title=f"Missing title on {len(titles_missing)} page(s)",
            description=f"Pages without title tags: {', '.join(p['url'] for p in titles_missing[:3])}",
            affected_url=titles_missing[0]["url"],
            recommended_fix="Add a descriptive <title> tag (50-60 chars) to every page.",
            code_example="<title>Primary Keyword — Brand Name</title>",
        ))

    if metas_missing:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="high",
            category="meta_tags",
            title=f"Missing meta description on {len(metas_missing)} page(s)",
            description=f"Pages without meta description: {', '.join(p['url'] for p in metas_missing[:3])}",
            affected_url=metas_missing[0]["url"],
            recommended_fix="Add a compelling meta description of 150-160 characters to every page.",
            code_example='<meta name="description" content="Your concise, keyword-rich summary.">',
        ))

    if hard_pages:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="medium",
            category="readability",
            title=f"{len(hard_pages)} page(s) with low readability (Flesch < 40)",
            description=(
                f"Hard-to-read pages: {', '.join(p['url'] for p in hard_pages[:3])}. "
                "AI search engines prefer content readable at a 7th-9th grade level."
            ),
            recommended_fix="Shorten sentences, use simpler vocabulary, and break up dense paragraphs.",
        ))

    if thin_pages:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="high",
            category="content",
            title=f"{len(thin_pages)} page(s) with thin content (<300 words)",
            description=f"Thin content pages: {', '.join(p['url'] for p in thin_pages[:3])}",
            recommended_fix="Expand to at least 600-800 words with helpful, topic-relevant content.",
        ))

    if content_score >= 70:
        highlights.append(f"Strong overall content quality score: {content_score}/100")
    if not titles_missing:
        highlights.append("All crawled pages have title tags")
    if not metas_missing:
        highlights.append("All crawled pages have meta descriptions")
    if not hard_pages:
        highlights.append("All pages meet the minimum readability threshold (Flesch ≥ 40)")

    return [i.model_dump() for i in issues], highlights


# ---------------------------------------------------------------------------
# Main public entry point
# ---------------------------------------------------------------------------

async def analyze_content_engine(crawl: CrawlResult) -> dict[str, Any]:
    """
    Content engine analysis: per-page readability + MiniMax rewrites.
    Returns a dict matching the documented output schema.
    """
    # ── 1. Select top pages by word count (max _MAX_PAGES) ────────────────
    candidate_pages = [p for p in crawl.pages if p.html and p.word_count > 0]
    top_pages = sorted(candidate_pages, key=lambda p: p.word_count, reverse=True)[:_MAX_PAGES]

    if not top_pages:
        return {
            "pages": [],
            "faq_schema": None,
            "content_score": 0,
            "issues": [],
            "highlights": [],
        }

    # ── 2. Per-page analysis ───────────────────────────────────────────────
    pages_data: list[dict] = []
    pages_needing_rewrite: list[dict] = []

    for page in top_pages:
        soup = get_soup(page.html)
        title = get_title(soup) or ""
        meta_description = get_meta(soup, "description") or ""
        readability = flesch_reading_ease(page.text)
        keywords = _top_keywords(page.text, top_k=5)
        reading_time = _reading_time(page.word_count)
        label = _readability_label(readability)
        rewrite_flag = _needs_rewrite(title or None, meta_description or None, readability)

        entry: dict = {
            "url": page.url,
            "title": title,
            "meta_description": meta_description,
            "word_count": page.word_count,
            "reading_time_minutes": reading_time,
            "readability_score": round(readability, 1),
            "readability_label": label,
            "top_keywords": keywords,
            "needs_rewrite": rewrite_flag,
            "rewritten_title": None,
            "rewritten_meta": None,
            "rewritten_intro": None,
        }
        pages_data.append(entry)

        if rewrite_flag:
            pages_needing_rewrite.append({
                **entry,
                "_text_snippet": page.text[:600],
            })

    # ── 3. MiniMax rewrites (single call) ─────────────────────────────────
    faq_schema_str: str | None = None

    if pages_needing_rewrite and settings.MINIMAX_API_KEY:
        minimax_result = await _call_minimax_rewrites(pages_needing_rewrite, crawl.root_url)

        # Map rewrite results back onto pages_data by URL
        rewrite_map: dict[str, dict] = {}
        for item in minimax_result.get("pages", []):
            if isinstance(item, dict) and item.get("url"):
                rewrite_map[item["url"]] = item

        for entry in pages_data:
            rw = rewrite_map.get(entry["url"])
            if rw:
                entry["rewritten_title"] = rw.get("rewritten_title") or None
                entry["rewritten_meta"] = rw.get("rewritten_meta") or None
                entry["rewritten_intro"] = rw.get("rewritten_intro") or None

        # Extract FAQPage JSON-LD
        faq_raw = minimax_result.get("faq_schema")
        if faq_raw:
            try:
                if isinstance(faq_raw, dict):
                    faq_schema_str = json.dumps(faq_raw, indent=2, ensure_ascii=False)
                elif isinstance(faq_raw, str):
                    # Validate it's parseable JSON then re-serialise cleanly
                    parsed = json.loads(faq_raw)
                    faq_schema_str = json.dumps(parsed, indent=2, ensure_ascii=False)
            except Exception:
                faq_schema_str = None

    # ── 4. Content score & issues ──────────────────────────────────────────
    content_score = _content_score(pages_data)
    issues, highlights = _generate_issues_and_highlights(pages_data, content_score)

    # Strip internal _text_snippet keys before returning
    clean_pages = [
        {k: v for k, v in p.items() if not k.startswith("_")}
        for p in pages_data
    ]

    return {
        "pages": clean_pages,
        "faq_schema": faq_schema_str,
        "content_score": content_score,
        "issues": issues,
        "highlights": highlights,
    }
