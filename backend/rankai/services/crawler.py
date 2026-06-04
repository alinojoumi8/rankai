import asyncio
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Awaitable
from urllib.parse import urlparse

import httpx

from rankai.utils.url import (
    normalize_url, is_same_domain, resolve_url, is_html_url,
    fetch_robots_txt, is_allowed_by_robots,
)
from rankai.utils.html import get_soup, get_links, count_words, extract_text
from rankai.config import get_settings

settings = get_settings()

HEADERS = {
    "User-Agent": "RankAI-Bot/1.0 (SEO Analyzer; https://rankai.io/bot)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


@dataclass
class CrawledPage:
    id: str
    url: str
    status_code: int | None
    html: str
    text: str
    word_count: int
    depth: int
    load_time_ms: int
    content_type: str
    links: list[dict] = field(default_factory=list)
    error: str | None = None


@dataclass
class CrawlResult:
    root_url: str
    pages: list[CrawledPage]
    robots_txt_present: bool
    sitemap_xml_present: bool
    sitemap_url: str | None
    duration_ms: int
    errors: list[str]


async def crawl(
    url: str,
    max_pages: int = 10,
    depth: int = 2,
    on_page_crawled: Callable[[CrawledPage], Awaitable[None]] | None = None,
) -> CrawlResult:
    start = time.time()
    parsed_root = urlparse(url)
    base_url = f"{parsed_root.scheme}://{parsed_root.netloc}"

    semaphore = asyncio.Semaphore(settings.CRAWLER_MAX_CONCURRENT)
    timeout = httpx.Timeout(settings.CRAWLER_TIMEOUT_SECONDS)

    async with httpx.AsyncClient(
        headers=HEADERS,
        timeout=timeout,
        follow_redirects=True,
        max_redirects=5,
        verify=False,
    ) as client:
        robots = await fetch_robots_txt(url, client)

        # Check sitemap
        sitemap_url = None
        sitemap_present = False
        for candidate in [f"{base_url}/sitemap.xml", f"{base_url}/sitemap_index.xml"]:
            try:
                r = await client.head(candidate, timeout=5.0)
                if r.status_code == 200:
                    sitemap_present = True
                    sitemap_url = candidate
                    break
            except Exception:
                pass

        visited: set[str] = set()
        pages: list[CrawledPage] = []
        errors: list[str] = []

        # BFS queue: (url, depth)
        queue: deque[tuple[str, int]] = deque([(url, 0)])
        visited.add(normalize_url(url))

        async def fetch_page(page_url: str, page_depth: int) -> CrawledPage | None:
            async with semaphore:
                t0 = time.time()
                try:
                    resp = await client.get(page_url)
                    load_ms = int((time.time() - t0) * 1000)
                    content_type = resp.headers.get("content-type", "")

                    if "text/html" not in content_type:
                        return None

                    html = resp.text
                    soup = get_soup(html)
                    text = extract_text(soup)
                    wc = count_words(text)
                    links = get_links(soup, page_url)

                    page = CrawledPage(
                        id=str(uuid.uuid4()),
                        url=page_url,
                        status_code=resp.status_code,
                        html=html,
                        text=text,
                        word_count=wc,
                        depth=page_depth,
                        load_time_ms=load_ms,
                        content_type=content_type,
                        links=links,
                    )
                    return page
                except httpx.TimeoutException:
                    errors.append(f"Timeout: {page_url}")
                    return CrawledPage(
                        id=str(uuid.uuid4()),
                        url=page_url,
                        status_code=None,
                        html="",
                        text="",
                        word_count=0,
                        depth=page_depth,
                        load_time_ms=int((time.time() - t0) * 1000),
                        content_type="",
                        error="timeout",
                    )
                except Exception as e:
                    errors.append(f"Error {page_url}: {str(e)[:80]}")
                    return None

        while queue and len(pages) < max_pages:
            current_url, current_depth = queue.popleft()

            if not is_allowed_by_robots(robots, current_url):
                continue

            page = await fetch_page(current_url, current_depth)
            if page is None:
                continue

            pages.append(page)

            if on_page_crawled:
                await on_page_crawled(page)

            # Enqueue child links if within depth limit
            if current_depth < depth:
                for link in page.links:
                    href = link["href"]
                    if (
                        link["internal"]
                        and is_html_url(href)
                        and normalize_url(href) not in visited
                        and len(pages) + len(queue) < max_pages * 2
                    ):
                        visited.add(normalize_url(href))
                        queue.append((href, current_depth + 1))

    duration_ms = int((time.time() - start) * 1000)

    return CrawlResult(
        root_url=url,
        pages=pages,
        robots_txt_present=True,  # robots fetcher doesn't distinguish missing vs empty
        sitemap_xml_present=sitemap_present,
        sitemap_url=sitemap_url,
        duration_ms=duration_ms,
        errors=errors,
    )
