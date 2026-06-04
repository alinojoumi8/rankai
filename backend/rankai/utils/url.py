import hashlib
import re
from urllib.parse import urlparse, urlunparse, urlencode, parse_qs, urljoin
from urllib.robotparser import RobotFileParser
import httpx


_UTM_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"}


def normalize_url(url: str) -> str:
    parsed = urlparse(url.lower().strip())
    # Strip UTM params
    qs = parse_qs(parsed.query, keep_blank_values=False)
    qs = {k: v for k, v in qs.items() if k not in _UTM_PARAMS}
    clean_query = urlencode(qs, doseq=True)
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path.rstrip("/") or "/",
        parsed.params,
        clean_query,
        "",  # strip fragment
    ))
    return normalized


def url_hash(url: str) -> str:
    return hashlib.sha256(normalize_url(url).encode()).hexdigest()


def extract_domain(url: str) -> str:
    return urlparse(url).netloc.lower().lstrip("www.")


def is_same_domain(base: str, link: str) -> bool:
    base_domain = extract_domain(base)
    link_domain = extract_domain(link)
    return link_domain == base_domain or link_domain.endswith("." + base_domain)


def resolve_url(base: str, href: str) -> str | None:
    try:
        resolved = urljoin(base, href)
        parsed = urlparse(resolved)
        if parsed.scheme not in ("http", "https"):
            return None
        return resolved
    except Exception:
        return None


def is_html_url(url: str) -> bool:
    path = urlparse(url).path.lower()
    skip_exts = {".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
                 ".pdf", ".zip", ".mp4", ".mp3", ".css", ".js", ".woff",
                 ".woff2", ".ttf", ".eot", ".xml", ".json"}
    return not any(path.endswith(ext) for ext in skip_exts)


async def fetch_robots_txt(base_url: str, client: httpx.AsyncClient) -> RobotFileParser:
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        resp = await client.get(robots_url, timeout=10.0)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
    except Exception:
        pass
    return rp


def is_allowed_by_robots(rp: RobotFileParser, url: str) -> bool:
    try:
        return rp.can_fetch("RankAI-Bot", url)
    except Exception:
        return True
