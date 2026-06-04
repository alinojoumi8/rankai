"""
backlinks.py — Free backlinks & domain authority analysis service.

Uses only keyless public APIs:
  - Common Crawl CDX index
  - Wayback Machine CDX API
  - crt.sh SSL certificate history
  - Wikipedia search API

And builds an internal PageRank graph from the CrawlResult.
"""

import asyncio
import math
import re
import uuid
from collections import defaultdict
from typing import Any
from urllib.parse import urlparse

import httpx

from rankai.services.crawler import CrawlResult
from rankai.utils.url import extract_domain
from rankai.schemas.scores import IssueItem

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_TIMEOUT = 8.0          # seconds for every external HTTP call
_PR_ITERATIONS = 20     # PageRank iterations
_PR_DAMPING = 0.85      # standard damping factor

_CC_CDX_URL = "https://index.commoncrawl.org/CC-MAIN-2024-42-index"
_WB_CDX_URL = "https://web.archive.org/cdx/search/cdx"
_CRTSH_URL  = "https://crt.sh/"
_WIKI_URL   = "https://en.wikipedia.org/w/api.php"

_HEADERS = {
    "User-Agent": "RankAI-Bot/1.0 (SEO Analyzer; https://rankai.io/bot)",
    "Accept": "application/json, text/plain, */*",
}


# ---------------------------------------------------------------------------
# Internal PageRank helpers
# ---------------------------------------------------------------------------

def _build_internal_graph(crawl: CrawlResult) -> dict[str, set[str]]:
    """Return adjacency map: page_url -> set of internal pages it links to."""
    page_urls = {p.url for p in crawl.pages}
    graph: dict[str, set[str]] = {url: set() for url in page_urls}
    for page in crawl.pages:
        for link in page.links:
            if link.get("internal") and link["href"] in page_urls:
                graph[page.url].add(link["href"])
    return graph


def _pagerank(graph: dict[str, set[str]]) -> dict[str, float]:
    """Simplified PageRank, N iterations with damping factor."""
    nodes = list(graph.keys())
    n = len(nodes)
    if n == 0:
        return {}

    # Initialise scores uniformly
    scores: dict[str, float] = {u: 1.0 / n for u in nodes}

    # Build reverse index: who links TO me?
    in_links: dict[str, list[str]] = defaultdict(list)
    for src, dsts in graph.items():
        for dst in dsts:
            in_links[dst].append(src)

    for _ in range(_PR_ITERATIONS):
        new_scores: dict[str, float] = {}
        for node in nodes:
            rank = (1.0 - _PR_DAMPING) / n
            for src in in_links.get(node, []):
                out_degree = len(graph[src]) or 1
                rank += _PR_DAMPING * (scores[src] / out_degree)
            new_scores[node] = rank
        scores = new_scores

    return scores


# ---------------------------------------------------------------------------
# Outbound link extraction
# ---------------------------------------------------------------------------

def _extract_outbound(crawl: CrawlResult, root_domain: str) -> list[dict]:
    """Collect all external links from crawled pages; group by domain."""
    # domain -> {"count": int, "nofollow": bool}
    domain_map: dict[str, dict] = defaultdict(lambda: {"count": 0, "nofollow": False})
    for page in crawl.pages:
        for link in page.links:
            if link.get("internal"):
                continue
            href = link.get("href", "")
            if not href:
                continue
            try:
                link_domain = extract_domain(href)
            except Exception:
                continue
            if not link_domain or link_domain == root_domain:
                continue
            domain_map[link_domain]["count"] += 1
            # Mark as nofollow if at least one link is nofollow
            if link.get("nofollow"):
                domain_map[link_domain]["nofollow"] = True

    result = [
        {"domain": d, "count": info["count"], "nofollow": info["nofollow"]}
        for d, info in domain_map.items()
    ]
    result.sort(key=lambda x: x["count"], reverse=True)
    return result


# ---------------------------------------------------------------------------
# Free external signal fetchers
# ---------------------------------------------------------------------------

async def _fetch_common_crawl(client: httpx.AsyncClient, domain: str) -> int:
    """Return approximate page count from the Common Crawl CDX index."""
    try:
        resp = await client.get(
            _CC_CDX_URL,
            params={"url": domain, "matchType": "domain", "output": "json", "limit": "100"},
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            return 0
        # Response is JSON-lines (one JSON object per line)
        count = 0
        for line in resp.text.strip().splitlines():
            line = line.strip()
            if line:
                count += 1
        return count
    except Exception:
        return 0


async def _fetch_wayback_snapshots(client: httpx.AsyncClient, domain: str) -> int:
    """Return the total Wayback Machine snapshot count for the domain."""
    try:
        resp = await client.get(
            _WB_CDX_URL,
            params={
                "url": f"{domain}/*",
                "output": "json",
                "limit": "0",
                "showNumPages": "true",
            },
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            return 0
        text = resp.text.strip()
        # Response is a plain integer string
        if text.isdigit():
            return int(text)
        # Sometimes it returns a JSON array like [["10"]]
        try:
            import json as _json
            val = _json.loads(text)
            if isinstance(val, list) and val:
                inner = val[0]
                if isinstance(inner, list) and inner:
                    return int(inner[0])
                return int(inner)
            return 0
        except Exception:
            return 0
    except Exception:
        return 0


async def _fetch_first_seen_date(client: httpx.AsyncClient, domain: str) -> str | None:
    """Return the earliest SSL certificate not_before date from crt.sh."""
    try:
        resp = await client.get(
            _CRTSH_URL,
            params={"q": domain, "output": "json"},
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            return None
        certs = resp.json()
        if not isinstance(certs, list) or not certs:
            return None
        # Sort by not_before ascending, take earliest
        dates = []
        for cert in certs:
            nb = cert.get("not_before", "")
            if nb:
                dates.append(nb)
        if not dates:
            return None
        dates.sort()
        raw = dates[0]
        # Normalise to ISO date (YYYY-MM-DD); crt.sh format: "2020-01-15T12:00:00"
        return raw[:10]
    except Exception:
        return None


async def _fetch_wikipedia_mentions(client: httpx.AsyncClient, domain: str) -> int:
    """Return how many Wikipedia search results mention the domain."""
    try:
        # Strip TLD for a cleaner search term
        search_term = re.sub(r"\.[a-z]{2,}$", "", domain.split(".")[0])
        resp = await client.get(
            _WIKI_URL,
            params={
                "action": "query",
                "list": "search",
                "srsearch": search_term,
                "format": "json",
                "srlimit": "3",
            },
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            return 0
        data = resp.json()
        results = data.get("query", {}).get("search", [])
        # Count results that contain the domain name in the snippet
        mentions = 0
        domain_base = domain.split(".")[0].lower()
        for r in results:
            snippet = (r.get("snippet", "") + r.get("title", "")).lower()
            if domain_base in snippet or domain in snippet:
                mentions += 1
        # Return total matches found even without domain in snippet if first result matches title
        return max(mentions, 1) if results else 0
    except Exception:
        return 0


# ---------------------------------------------------------------------------
# Domain authority scorer
# ---------------------------------------------------------------------------

def _compute_domain_authority(
    internal_link_count: int,
    cc_pages: int,
    wb_snapshots: int,
    wiki_mentions: int,
) -> tuple[int, str]:
    """
    Score 0-100 based on:
      - Internal link volume (max 20 pts)
      - Common Crawl coverage (max 30 pts)
      - Wayback Machine snapshots (max 30 pts)
      - Wikipedia mentions (max 20 pts)
    """
    # Internal links: 0-20 pts (log scale, saturates at ~1000 links)
    if internal_link_count > 0:
        internal_score = min(20, int(math.log10(internal_link_count + 1) * 7))
    else:
        internal_score = 0

    # Common Crawl: 0-30 pts
    if cc_pages >= 100:
        cc_score = 30
    elif cc_pages > 0:
        cc_score = int((cc_pages / 100) * 30)
    else:
        cc_score = 0

    # Wayback snapshots: 0-30 pts (log scale, saturates at 1000 pages)
    if wb_snapshots > 0:
        wb_score = min(30, int(math.log10(wb_snapshots + 1) * 10))
    else:
        wb_score = 0

    # Wikipedia mentions: 0-20 pts
    wiki_score = min(20, wiki_mentions * 7)

    total = internal_score + cc_score + wb_score + wiki_score

    if total >= 70:
        grade = "A"
    elif total >= 50:
        grade = "B"
    elif total >= 30:
        grade = "C"
    else:
        grade = "D"

    return total, grade


# ---------------------------------------------------------------------------
# Issue & highlight generators
# ---------------------------------------------------------------------------

def _generate_issues_and_highlights(
    outbound_domains: list[dict],
    cc_pages: int,
    wb_snapshots: int,
    first_seen: str | None,
    wiki_mentions: int,
    da_score: int,
    root_url: str,
) -> tuple[list[dict], list[str]]:
    issues: list[IssueItem] = []
    highlights: list[str] = []

    # Outbound link diversity
    nofollow_count = sum(1 for d in outbound_domains if d["nofollow"])
    dofollow_count = len(outbound_domains) - nofollow_count

    if len(outbound_domains) == 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="medium",
            category="backlinks",
            title="No outbound external links detected",
            description="The crawled pages have no outbound links to external domains. Linking to authoritative sources improves E-E-A-T signals.",
            recommended_fix="Add relevant outbound links to high-quality external resources.",
        ))
    elif nofollow_count > dofollow_count:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="low",
            category="backlinks",
            title="Majority of outbound links are nofollow",
            description=f"{nofollow_count} of {len(outbound_domains)} outbound domains are linked with rel='nofollow'.",
            recommended_fix="Consider making relevant editorial outbound links dofollow to signal trust.",
        ))
    else:
        highlights.append(f"Healthy outbound link profile with {dofollow_count} dofollow external domains")

    # Common Crawl coverage
    if cc_pages == 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="high",
            category="authority",
            title="Domain not found in Common Crawl index",
            description="The domain did not appear in the Common Crawl CC-MAIN-2024-42 index. This may indicate very low crawl frequency by web crawlers.",
            recommended_fix="Submit the sitemap to search engines and build inbound links to improve crawl coverage.",
        ))
    elif cc_pages >= 50:
        highlights.append(f"Good Common Crawl coverage — {cc_pages} pages indexed")

    # Wayback Machine history
    if wb_snapshots == 0:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="medium",
            category="authority",
            title="No Wayback Machine snapshots found",
            description="The domain has no archived snapshots in the Wayback Machine, suggesting it is very new or has low traffic.",
            recommended_fix="Build domain age by maintaining consistent online presence.",
        ))
    elif wb_snapshots >= 100:
        highlights.append(f"Strong Wayback Machine history — {wb_snapshots} archived snapshots")

    # SSL / domain age
    if first_seen:
        highlights.append(f"SSL certificate history found — domain first seen {first_seen}")

    # Wikipedia
    if wiki_mentions >= 2:
        highlights.append(f"Domain referenced in Wikipedia search results ({wiki_mentions} mentions) — strong authority signal")

    # Overall DA grade
    if da_score >= 70:
        highlights.append(f"Domain authority score: {da_score}/100 (Grade A)")
    elif da_score < 30:
        issues.append(IssueItem(
            id=str(uuid.uuid4()),
            severity="medium",
            category="authority",
            title=f"Low domain authority score ({da_score}/100)",
            description="The domain has limited authority signals across Common Crawl, Wayback Machine, and Wikipedia. This may affect AI search visibility.",
            recommended_fix="Build quality inbound links, increase publishing frequency, and acquire citations from authoritative sources.",
        ))

    return [i.model_dump() for i in issues], highlights


# ---------------------------------------------------------------------------
# Main public entry point
# ---------------------------------------------------------------------------

async def analyze_backlinks(crawl: CrawlResult) -> dict[str, Any]:
    """
    Full backlinks & domain authority analysis from a CrawlResult.
    Returns a dict matching the documented output schema.
    """
    root_domain = extract_domain(crawl.root_url)

    # ── 1. Internal link graph & PageRank ──────────────────────────────────
    graph = _build_internal_graph(crawl)
    pr_scores = _pagerank(graph)

    # Inbound / outbound counts per page
    in_links_count: dict[str, int] = defaultdict(int)
    out_links_count: dict[str, int] = defaultdict(int)
    for src, dsts in graph.items():
        out_links_count[src] = len(dsts)
        for dst in dsts:
            in_links_count[dst] += 1

    total_internal_links = sum(out_links_count.values())

    internal_pages = [
        {
            "url": url,
            "pagerank": round(score, 6),
            "inbound_count": in_links_count.get(url, 0),
            "outbound_count": out_links_count.get(url, 0),
        }
        for url, score in sorted(pr_scores.items(), key=lambda x: x[1], reverse=True)
    ]

    # ── 2. Outbound profile ────────────────────────────────────────────────
    outbound_domains = _extract_outbound(crawl, root_domain)
    outbound_total = sum(d["count"] for d in outbound_domains)
    unique_outbound_domains = len(outbound_domains)

    # ── 3. External signals (run concurrently) ─────────────────────────────
    async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, verify=False) as client:
        cc_task = asyncio.create_task(_fetch_common_crawl(client, root_domain))
        wb_task = asyncio.create_task(_fetch_wayback_snapshots(client, root_domain))
        crt_task = asyncio.create_task(_fetch_first_seen_date(client, root_domain))
        wiki_task = asyncio.create_task(_fetch_wikipedia_mentions(client, root_domain))

        cc_pages, wb_snapshots, first_seen_date, wikipedia_mentions = await asyncio.gather(
            cc_task, wb_task, crt_task, wiki_task, return_exceptions=False
        )

    # ── 4. Domain authority score ──────────────────────────────────────────
    da_score, da_grade = _compute_domain_authority(
        total_internal_links, cc_pages, wb_snapshots, wikipedia_mentions
    )

    # ── 5. Issues & highlights ─────────────────────────────────────────────
    issues, highlights = _generate_issues_and_highlights(
        outbound_domains, cc_pages, wb_snapshots,
        first_seen_date, wikipedia_mentions, da_score, crawl.root_url,
    )

    return {
        "domain": root_domain,
        "internal_pages": internal_pages,
        "outbound_domains": outbound_domains,
        "outbound_total": outbound_total,
        "unique_outbound_domains": unique_outbound_domains,
        "common_crawl_pages": cc_pages,
        "wayback_snapshots": wb_snapshots,
        "first_seen_date": first_seen_date,
        "wikipedia_mentions": wikipedia_mentions,
        "domain_authority_score": da_score,
        "domain_authority_grade": da_grade,
        "highlights": highlights,
        "issues": issues,
    }
