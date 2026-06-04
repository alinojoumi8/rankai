import re
import uuid
from datetime import datetime, timezone
from typing import Any

from rankai.services.crawler import CrawledPage, CrawlResult
from rankai.utils.html import get_soup, get_json_ld_blocks, get_links
from rankai.schemas.scores import IssueItem

QUESTION_PATTERNS = re.compile(
    r"^(what|how|why|when|where|who|which|can|does|is|are|should|will)\b",
    re.IGNORECASE,
)

AUTHORITATIVE_DOMAINS = {
    ".gov", ".edu", ".ac.uk", ".org",
    "wikipedia.org", "nature.com", "pubmed.ncbi.nlm.nih.gov",
    "nytimes.com", "bbc.com", "reuters.com", "apnews.com",
}

KNOWN_SCHEMA_TYPES = {
    "Article", "NewsArticle", "BlogPosting", "FAQPage", "HowTo",
    "Product", "Organization", "Person", "BreadcrumbList",
    "WebPage", "WebSite", "LocalBusiness", "Review", "Event",
}


def _is_authoritative(url: str) -> bool:
    url_lower = url.lower()
    return any(d in url_lower for d in AUTHORITATIVE_DOMAINS)


def _extract_date(blocks: list[dict]) -> datetime | None:
    for block in blocks:
        for key in ("dateModified", "datePublished"):
            val = block.get(key)
            if val and isinstance(val, str):
                try:
                    return datetime.fromisoformat(val.replace("Z", "+00:00"))
                except Exception:
                    pass
    return None


def analyze_ai_readiness(crawl: CrawlResult) -> dict[str, Any]:
    issues: list[IssueItem] = []
    highlights: list[str] = []

    schema_types_found: set[str] = set()
    pages_with_schema: int = 0
    pages_with_faq: int = 0
    pages_with_answers: int = 0
    total_citation_links: int = 0
    freshness_signals: list[datetime] = []
    pages_without_schema: list[str] = []
    faq_schema_pages: list[str] = []

    for page in crawl.pages:
        if not page.html:
            continue

        soup = get_soup(page.html)
        ld_blocks = get_json_ld_blocks(soup)
        links = page.links

        # ── JSON-LD schema detection ──────────────────────────
        page_schema_types: set[str] = set()
        for block in ld_blocks:
            schema_type = block.get("@type", "")
            if isinstance(schema_type, list):
                for t in schema_type:
                    if t in KNOWN_SCHEMA_TYPES:
                        page_schema_types.add(t)
                        schema_types_found.add(t)
            elif isinstance(schema_type, str) and schema_type in KNOWN_SCHEMA_TYPES:
                page_schema_types.add(schema_type)
                schema_types_found.add(schema_type)

        if page_schema_types:
            pages_with_schema += 1
            if "FAQPage" in page_schema_types:
                pages_with_faq += 1
                faq_schema_pages.append(page.url)
        else:
            pages_without_schema.append(page.url)

        # ── Date / freshness ──────────────────────────────────
        date = _extract_date(ld_blocks)
        if date:
            freshness_signals.append(date)

        # ── FAQ / Q&A pattern detection (heuristic) ───────────
        headings_text = []
        for level in ("h2", "h3", "h4"):
            for h in soup.find_all(level):
                headings_text.append(h.get_text(strip=True))

        question_headings = [h for h in headings_text if QUESTION_PATTERNS.match(h)]
        if len(question_headings) >= 2:
            pages_with_answers += 1

        # ── Citation links ────────────────────────────────────
        editorial_links = [
            lnk for lnk in links
            if not lnk["internal"] and not lnk["nofollow"] and _is_authoritative(lnk["href"])
        ]
        total_citation_links += len(editorial_links)

    # ── Issues and highlights ─────────────────────────────────
    if pages_with_schema == 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="critical", category="structured_data",
            title="No structured data (JSON-LD) found on any page",
            description="AI search engines rely heavily on Schema.org markup to understand and cite your content.",
            recommended_fix="Add JSON-LD structured data to your key pages.",
            code_example='<script type="application/ld+json">\n{\n  "@context": "https://schema.org",\n  "@type": "Article",\n  "headline": "Your Article Title",\n  "author": {"@type": "Person", "name": "Author Name"},\n  "datePublished": "2024-01-01"\n}\n</script>',
        ))
    else:
        highlights.append(f"Structured data found on {pages_with_schema} page(s): {', '.join(list(schema_types_found)[:5])}")

    if "FAQPage" not in schema_types_found and pages_with_answers > 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="structured_data",
            title="FAQ content detected but FAQPage schema missing",
            description=f"{pages_with_answers} page(s) have Q&A-style content but no FAQPage schema markup. This is a top signal for AI search featured answers.",
            recommended_fix="Add FAQPage JSON-LD to pages with question-answer content.",
            code_example='{\n  "@context": "https://schema.org",\n  "@type": "FAQPage",\n  "mainEntity": [{\n    "@type": "Question",\n    "name": "What is your product?",\n    "acceptedAnswer": {"@type": "Answer", "text": "Our product is..."}\n  }]\n}',
        ))
    elif "FAQPage" in schema_types_found:
        highlights.append("FAQPage schema detected — strong AI search answer-box signal")

    if pages_without_schema and len(pages_without_schema) > len(crawl.pages) // 2:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="structured_data",
            title=f"{len(pages_without_schema)} pages missing structured data",
            description=f"Pages without any JSON-LD: {', '.join(pages_without_schema[:5])}",
            recommended_fix="Extend JSON-LD coverage to all important pages.",
        ))

    if total_citation_links == 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="authority",
            title="No editorial citation links to authoritative sources",
            description="AI search engines favor content that cites authoritative references (.gov, .edu, major publications).",
            recommended_fix="Add outbound links to credible, authoritative sources to strengthen your content's trustworthiness.",
        ))
    else:
        highlights.append(f"{total_citation_links} authoritative citation link(s) found")

    # Freshness
    days_old = None
    if freshness_signals:
        most_recent = max(freshness_signals)
        now = datetime.now(tz=timezone.utc)
        if most_recent.tzinfo is None:
            most_recent = most_recent.replace(tzinfo=timezone.utc)
        days_old = (now - most_recent).days
        if days_old > 180:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="medium", category="freshness",
                title=f"Content may be stale ({days_old} days since last update)",
                description="AI search engines prefer fresh, recently updated content.",
                recommended_fix="Update content regularly and reflect changes with dateModified in your schema.",
            ))
        else:
            highlights.append(f"Content freshness signal present (last updated ~{days_old} days ago)")
    else:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="low", category="freshness",
            title="No content freshness signals detected",
            description="No datePublished or dateModified found in JSON-LD or meta tags.",
            recommended_fix="Add datePublished and dateModified to your Article schema.",
            code_example='"datePublished": "2024-01-15",\n"dateModified": "2024-06-01"',
        ))

    return {
        "issues": [i.model_dump() for i in issues],
        "highlights": highlights,
        "raw": {
            "schema_types_found": list(schema_types_found),
            "pages_with_schema": pages_with_schema,
            "pages_with_faq_schema": pages_with_faq,
            "pages_with_answer_patterns": pages_with_answers,
            "citation_links": total_citation_links,
            "days_since_update": days_old,
            "faq_schema_pages": faq_schema_pages,
        },
    }
