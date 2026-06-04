import uuid
from collections import Counter
from typing import Any

from rankai.services.crawler import CrawledPage, CrawlResult
from rankai.utils.html import (
    get_soup, get_title, get_meta, get_headings, get_images,
    get_links, get_canonical, get_open_graph,
)
from rankai.schemas.scores import IssueItem


def analyze_technical_seo(crawl: CrawlResult) -> dict[str, Any]:
    issues: list[IssueItem] = []
    highlights: list[str] = []
    raw: dict[str, Any] = {}

    pages = [p for p in crawl.pages if p.html]
    if not pages:
        return {"issues": [], "highlights": [], "raw": {}, "pages_data": []}

    titles_seen: dict[str, str] = {}
    descs_seen: dict[str, str] = {}
    pages_data = []

    for page in pages:
        soup = get_soup(page.html)
        title = get_title(soup)
        desc = get_meta(soup, "description")
        canonical = get_canonical(soup)
        headings = get_headings(soup)
        images = get_images(soup)
        og = get_open_graph(soup)
        robots_meta = get_meta(soup, "robots") or ""
        links = page.links

        page_issues: list[str] = []

        # ── Title checks ──────────────────────────────────────
        if not title:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="critical", category="meta_tags",
                title="Missing title tag",
                description=f"Page {page.url} has no <title> tag.",
                affected_url=page.url,
                recommended_fix="Add a descriptive <title> tag between 50-60 characters.",
                code_example=f'<title>Your Page Title | Brand Name</title>',
            ))
            page_issues.append("no_title")
        else:
            if len(title) < 10:
                issues.append(IssueItem(
                    id=str(uuid.uuid4()), severity="high", category="meta_tags",
                    title="Title tag too short",
                    description=f"Title '{title}' on {page.url} is only {len(title)} chars (min 50 recommended).",
                    affected_url=page.url,
                    recommended_fix="Expand the title to 50-60 characters including the primary keyword.",
                ))
            elif len(title) > 70:
                issues.append(IssueItem(
                    id=str(uuid.uuid4()), severity="medium", category="meta_tags",
                    title="Title tag too long",
                    description=f"Title '{title[:40]}...' on {page.url} is {len(title)} chars (max 60 recommended).",
                    affected_url=page.url,
                    recommended_fix="Shorten the title to 50-60 characters to avoid truncation in SERPs.",
                ))
            # Duplicate title check
            norm = title.lower().strip()
            if norm in titles_seen:
                issues.append(IssueItem(
                    id=str(uuid.uuid4()), severity="high", category="meta_tags",
                    title="Duplicate title tag",
                    description=f"'{title}' is used on both {titles_seen[norm]} and {page.url}.",
                    affected_url=page.url,
                    recommended_fix="Each page must have a unique, descriptive title tag.",
                ))
            else:
                titles_seen[norm] = page.url

        # ── Meta description checks ───────────────────────────
        if not desc:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="high", category="meta_tags",
                title="Missing meta description",
                description=f"Page {page.url} has no meta description.",
                affected_url=page.url,
                recommended_fix="Add a compelling meta description of 150-160 characters.",
                code_example='<meta name="description" content="Your concise page summary here.">',
            ))
        else:
            if len(desc) > 165:
                issues.append(IssueItem(
                    id=str(uuid.uuid4()), severity="low", category="meta_tags",
                    title="Meta description too long",
                    description=f"Meta description on {page.url} is {len(desc)} chars (max 160).",
                    affected_url=page.url,
                    recommended_fix="Trim to 150-160 characters.",
                ))
            norm_desc = desc.lower().strip()
            if norm_desc in descs_seen:
                issues.append(IssueItem(
                    id=str(uuid.uuid4()), severity="medium", category="meta_tags",
                    title="Duplicate meta description",
                    description=f"Same meta description on {descs_seen[norm_desc]} and {page.url}.",
                    affected_url=page.url,
                    recommended_fix="Write unique meta descriptions for each page.",
                ))
            else:
                descs_seen[norm_desc] = page.url

        # ── H1 checks ─────────────────────────────────────────
        h1s = headings.get("h1", [])
        if not h1s:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="high", category="headings",
                title="Missing H1 tag",
                description=f"Page {page.url} has no H1 heading.",
                affected_url=page.url,
                recommended_fix="Add a single H1 tag containing the primary keyword for the page.",
                code_example="<h1>Your Primary Keyword Heading</h1>",
            ))
        elif len(h1s) > 1:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="medium", category="headings",
                title="Multiple H1 tags",
                description=f"Page {page.url} has {len(h1s)} H1 tags. Only one H1 per page is recommended.",
                affected_url=page.url,
                recommended_fix="Keep exactly one H1 per page. Convert extras to H2.",
            ))

        # ── Image alt text checks ─────────────────────────────
        imgs_missing_alt = [img for img in images if not img["has_alt"] or img["alt_empty"]]
        if imgs_missing_alt:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="medium", category="images",
                title=f"Images missing alt text ({len(imgs_missing_alt)} images)",
                description=f"{len(imgs_missing_alt)} image(s) on {page.url} are missing alt attributes.",
                affected_url=page.url,
                recommended_fix="Add descriptive alt text to all images for accessibility and SEO.",
                code_example='<img src="product.jpg" alt="Descriptive text about the image">',
            ))

        # ── noindex check ──────────────────────────────────────
        if "noindex" in robots_meta.lower():
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="critical", category="indexability",
                title="Page blocked from indexing",
                description=f"{page.url} has 'noindex' in its robots meta tag.",
                affected_url=page.url,
                recommended_fix="Remove 'noindex' unless this page should be intentionally excluded.",
                code_example='<meta name="robots" content="index, follow">',
            ))

        # ── OG tags ───────────────────────────────────────────
        missing_og = [k for k in ["og:title", "og:description", "og:image"] if k not in og]
        if missing_og:
            issues.append(IssueItem(
                id=str(uuid.uuid4()), severity="low", category="social",
                title=f"Missing Open Graph tags: {', '.join(missing_og)}",
                description=f"{page.url} is missing required OG tags for social sharing.",
                affected_url=page.url,
                recommended_fix="Add og:title, og:description, and og:image for proper social sharing.",
                code_example='<meta property="og:title" content="Page Title">\n<meta property="og:image" content="https://example.com/image.jpg">',
            ))

        pages_data.append({
            "url": page.url,
            "title": title,
            "description": desc,
            "h1_count": len(h1s),
            "h1s": h1s[:3],
            "canonical": canonical,
            "images_total": len(images),
            "images_missing_alt": len(imgs_missing_alt),
            "og_tags": list(og.keys()),
            "word_count": page.word_count,
            "status_code": page.status_code,
            "load_time_ms": page.load_time_ms,
            "issues_found": page_issues,
        })

    # ── Site-wide checks ──────────────────────────────────────
    if crawl.sitemap_xml_present:
        highlights.append("sitemap.xml is present and accessible")
    else:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="crawlability",
            title="sitemap.xml not found",
            description="No sitemap.xml was detected. Search engines use sitemaps to discover your pages.",
            recommended_fix="Create and submit a sitemap.xml to Google Search Console.",
            code_example="<?xml version='1.0'?>\n<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>\n  <url><loc>https://example.com/</loc></url>\n</urlset>",
        ))

    # Check HTTPS
    if crawl.root_url.startswith("https://"):
        highlights.append("HTTPS is enforced site-wide")
    else:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="critical", category="security",
            title="Site not using HTTPS",
            description="The site is served over HTTP. HTTPS is required for SEO and user trust.",
            recommended_fix="Install an SSL certificate and redirect all HTTP traffic to HTTPS.",
        ))

    # Broken links
    broken = [p for p in crawl.pages if p.status_code and p.status_code >= 400]
    if broken:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="links",
            title=f"{len(broken)} broken page(s) detected",
            description=f"Pages returning 4xx/5xx: {', '.join(p.url for p in broken[:5])}",
            recommended_fix="Fix or remove broken links. Set up 301 redirects for moved content.",
        ))
    else:
        highlights.append("No broken internal links detected")

    if len(pages) > 1:
        highlights.append(f"Successfully crawled {len(pages)} pages")

    raw["pages_crawled"] = len(pages)
    raw["total_issues"] = len(issues)
    raw["sitemap_url"] = crawl.sitemap_url
    raw["has_https"] = crawl.root_url.startswith("https://")
    raw["broken_pages"] = len(broken)

    return {
        "issues": [i.model_dump() for i in issues],
        "highlights": highlights,
        "raw": raw,
        "pages_data": pages_data,
    }
