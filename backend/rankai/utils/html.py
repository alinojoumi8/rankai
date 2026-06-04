import re
from bs4 import BeautifulSoup, Tag


def get_soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def extract_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def count_words(text: str) -> int:
    return len(text.split()) if text.strip() else 0


def get_meta(soup: BeautifulSoup, name: str) -> str | None:
    tag = soup.find("meta", attrs={"name": name}) or soup.find("meta", attrs={"property": name})
    if tag and isinstance(tag, Tag):
        return tag.get("content", "").strip() or None
    return None


def get_title(soup: BeautifulSoup) -> str | None:
    tag = soup.find("title")
    if tag:
        return tag.get_text(strip=True) or None
    return None


def get_headings(soup: BeautifulSoup) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for level in ("h1", "h2", "h3", "h4", "h5", "h6"):
        result[level] = [tag.get_text(strip=True) for tag in soup.find_all(level)]
    return result


def get_images(soup: BeautifulSoup) -> list[dict]:
    images = []
    for img in soup.find_all("img"):
        if isinstance(img, Tag):
            images.append({
                "src": img.get("src", ""),
                "alt": img.get("alt", None),
                "has_alt": img.has_attr("alt"),
                "alt_empty": img.get("alt", None) == "",
            })
    return images


def get_links(soup: BeautifulSoup, base_url: str) -> list[dict]:
    from rankai.utils.url import resolve_url, is_same_domain
    links = []
    for a in soup.find_all("a", href=True):
        if not isinstance(a, Tag):
            continue
        href = a.get("href", "")
        resolved = resolve_url(base_url, href)
        if resolved:
            links.append({
                "href": resolved,
                "text": a.get_text(strip=True),
                "internal": is_same_domain(base_url, resolved),
                "nofollow": "nofollow" in (a.get("rel") or []),
            })
    return links


def get_canonical(soup: BeautifulSoup) -> str | None:
    tag = soup.find("link", attrs={"rel": "canonical"})
    if tag and isinstance(tag, Tag):
        return tag.get("href", "").strip() or None
    return None


def get_json_ld_blocks(soup: BeautifulSoup) -> list[dict]:
    import json
    blocks = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, dict):
                blocks.append(data)
            elif isinstance(data, list):
                blocks.extend(data)
        except Exception:
            pass
    return blocks


def get_open_graph(soup: BeautifulSoup) -> dict[str, str]:
    og: dict[str, str] = {}
    for tag in soup.find_all("meta", property=re.compile(r"^og:")):
        if isinstance(tag, Tag):
            prop = tag.get("property", "")
            content = tag.get("content", "")
            if prop and content:
                og[prop] = content
    return og
