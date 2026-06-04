import re
import uuid
from typing import Any
from urllib.parse import urlparse

from rankai.services.crawler import CrawlResult
from rankai.utils.html import get_soup, get_json_ld_blocks, get_links
from rankai.schemas.scores import IssueItem

FIRST_PERSON_RE = re.compile(r"\b(I|we|our|my|us)\b", re.IGNORECASE)
AUTHOR_RE = re.compile(r"\b(by|author|written by)\b", re.IGNORECASE)
CREDENTIALS_RE = re.compile(
    r"\b(PhD|MD|MBA|CPA|JD|MSc|BSc|BA|MA|certified|licensed|expert|specialist|professor|dr\.?)\b",
    re.IGNORECASE,
)

TRUST_SLUGS = {"privacy", "privacy-policy", "terms", "terms-of-service", "terms-and-conditions", "cookie-policy"}
ABOUT_SLUGS = {"about", "about-us", "our-team", "who-we-are", "team"}
CONTACT_SLUGS = {"contact", "contact-us", "get-in-touch", "reach-us"}


def _slug_in_url(url: str, slugs: set[str]) -> bool:
    path = urlparse(url).path.lower().strip("/")
    parts = set(path.split("/"))
    return bool(parts & slugs)


def analyze_eeat(crawl: CrawlResult) -> dict[str, Any]:
    issues: list[IssueItem] = []
    highlights: list[str] = []

    all_urls = {p.url for p in crawl.pages}
    base_domain = urlparse(crawl.root_url).netloc

    has_about = any(_slug_in_url(u, ABOUT_SLUGS) for u in all_urls)
    has_contact = any(_slug_in_url(u, CONTACT_SLUGS) for u in all_urls)
    has_trust = any(_slug_in_url(u, TRUST_SLUGS) for u in all_urls)
    has_https = crawl.root_url.startswith("https://")

    pages_with_author: list[str] = []
    pages_with_credentials: list[str] = []
    pages_with_first_person: list[str] = []
    author_schema_pages: list[str] = []
    editorial_link_count = 0

    AUTHORITATIVE = {".gov", ".edu", ".org", "wikipedia.org", "nature.com", "pubmed"}

    for page in crawl.pages:
        if not page.html:
            continue
        soup = get_soup(page.html)
        text = page.text

        # Author signals
        if AUTHOR_RE.search(text[:5000]):
            pages_with_author.append(page.url)

        # Credentials signals
        if CREDENTIALS_RE.search(text[:5000]):
            pages_with_credentials.append(page.url)

        # First-person experience signals
        if len(FIRST_PERSON_RE.findall(text[:3000])) >= 5:
            pages_with_first_person.append(page.url)

        # Author schema
        ld_blocks = get_json_ld_blocks(soup)
        for block in ld_blocks:
            if block.get("author") or block.get("@type") in ("Person", "ProfilePage"):
                author_schema_pages.append(page.url)
                break

        # Editorial outbound links
        links = page.links
        for lnk in links:
            if not lnk["internal"] and not lnk["nofollow"]:
                if any(d in lnk["href"].lower() for d in AUTHORITATIVE):
                    editorial_link_count += 1

    # ── Build issues / highlights ──────────────────────────────
    if not has_about:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="eeat",
            title="No About Us page detected",
            description="AI search engines look for transparency about who is behind the site. An About page is a strong EEAT signal.",
            recommended_fix="Create an About Us page that explains your team's expertise, background, and mission.",
        ))
    else:
        highlights.append("About Us page present — positive EEAT signal")

    if not has_contact:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="eeat",
            title="No Contact page detected",
            description="A contact page signals accountability and trustworthiness.",
            recommended_fix="Add a Contact page with a form, email, or physical address.",
        ))
    else:
        highlights.append("Contact page present")

    if not has_trust:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="eeat",
            title="No Privacy Policy or Terms page detected",
            description="Legal/trust pages are required for user trust and are evaluated by Google's Quality Raters.",
            recommended_fix="Add Privacy Policy and Terms of Service pages.",
        ))
    else:
        highlights.append("Privacy Policy / Terms page present")

    if not pages_with_author:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="high", category="eeat",
            title="No author bylines detected on any page",
            description="Attributing content to named authors is one of the strongest EEAT and AI search signals.",
            recommended_fix='Add author bylines to all content pages. Use itemprop="author" or include in JSON-LD.',
            code_example='<span itemprop="author" itemtype="https://schema.org/Person">Jane Smith, PhD</span>',
        ))
    else:
        highlights.append(f"Author attribution detected on {len(pages_with_author)} page(s)")

    if not pages_with_credentials:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="medium", category="eeat",
            title="No expertise/credentials signals found in content",
            description="Mentioning qualifications, certifications, or years of experience strengthens E-E-A-T.",
            recommended_fix="Include author bio sections with credentials, certifications, or professional titles.",
        ))
    else:
        highlights.append(f"Credentials/expertise signals found on {len(pages_with_credentials)} page(s)")

    if not has_https:
        issues.append(IssueItem(
            id=str(uuid.uuid4()), severity="critical", category="trust",
            title="Site not using HTTPS",
            description="HTTPS is a fundamental trust signal.",
            recommended_fix="Install an SSL certificate.",
        ))
    else:
        highlights.append("HTTPS enforced — baseline trust signal present")

    if pages_with_first_person:
        highlights.append(f"First-person experience language found on {len(pages_with_first_person)} page(s) — positive E-E-A-T signal")

    if editorial_link_count > 0:
        highlights.append(f"{editorial_link_count} editorial link(s) to authoritative sources")

    return {
        "issues": [i.model_dump() for i in issues],
        "highlights": highlights,
        "raw": {
            "has_about_page": has_about,
            "has_contact_page": has_contact,
            "has_trust_pages": has_trust,
            "has_https": has_https,
            "pages_with_author": len(pages_with_author),
            "pages_with_credentials": len(pages_with_credentials),
            "pages_with_first_person": len(pages_with_first_person),
            "author_schema_pages": len(author_schema_pages),
            "editorial_links": editorial_link_count,
        },
    }
