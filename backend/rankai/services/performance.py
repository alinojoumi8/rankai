import time
from typing import Any

import httpx

from rankai.config import get_settings

settings = get_settings()


async def analyze_performance(url: str) -> dict[str, Any]:
    if settings.PAGESPEED_API_KEY:
        return await _pagespeed_analysis(url)
    return await _response_time_fallback(url)


async def _pagespeed_analysis(url: str) -> dict[str, Any]:
    api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
    params_mobile = {"url": url, "strategy": "mobile", "key": settings.PAGESPEED_API_KEY}
    params_desktop = {"url": url, "strategy": "desktop", "key": settings.PAGESPEED_API_KEY}

    highlights = []
    issues = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            r_mobile, r_desktop = await _parallel_fetch(client, api_url, params_mobile, params_desktop)

            mobile = r_mobile.json() if r_mobile and r_mobile.status_code == 200 else {}
            desktop = r_desktop.json() if r_desktop and r_desktop.status_code == 200 else {}

            mobile_score = _extract_lighthouse_score(mobile, "performance")
            desktop_score = _extract_lighthouse_score(desktop, "performance")
            accessibility_score = _extract_lighthouse_score(mobile, "accessibility")
            seo_score = _extract_lighthouse_score(mobile, "seo")

            cwv = _extract_cwv(mobile)

            if mobile_score >= 80:
                highlights.append(f"Good mobile performance score: {mobile_score}")
            if cwv.get("lcp_ms") and cwv["lcp_ms"] < 2500:
                highlights.append(f"Excellent LCP: {cwv['lcp_ms']}ms (under 2.5s threshold)")

            return {
                "source": "pagespeed",
                "mobile_score": mobile_score,
                "desktop_score": desktop_score,
                "accessibility_score": accessibility_score,
                "seo_lighthouse_score": seo_score,
                "core_web_vitals": cwv,
                "highlights": highlights,
                "issues": issues,
                "raw": {"mobile": _extract_audits(mobile), "desktop": _extract_audits(desktop)},
            }
        except Exception as e:
            return await _response_time_fallback(url, error=str(e))


async def _parallel_fetch(client, url, params_a, params_b):
    import asyncio
    async def fetch(p):
        try:
            return await client.get(url, params=p)
        except Exception:
            return None
    return await asyncio.gather(fetch(params_a), fetch(params_b))


def _extract_lighthouse_score(data: dict, category: str) -> int:
    try:
        score = data["lighthouseResult"]["categories"][category]["score"]
        return int((score or 0) * 100)
    except (KeyError, TypeError):
        return 0


def _extract_cwv(data: dict) -> dict[str, Any]:
    try:
        audits = data["lighthouseResult"]["audits"]
        return {
            "lcp_ms": _audit_value(audits, "largest-contentful-paint"),
            "fid_ms": _audit_value(audits, "max-potential-fid"),
            "cls": _audit_value(audits, "cumulative-layout-shift"),
            "ttfb_ms": _audit_value(audits, "server-response-time"),
            "fcp_ms": _audit_value(audits, "first-contentful-paint"),
            "tti_ms": _audit_value(audits, "interactive"),
        }
    except Exception:
        return {}


def _audit_value(audits: dict, key: str) -> Any:
    try:
        return audits[key]["numericValue"]
    except (KeyError, TypeError):
        return None


def _extract_audits(data: dict) -> list[dict]:
    try:
        audits = data["lighthouseResult"]["audits"]
        result = []
        important_keys = [
            "render-blocking-resources", "unused-javascript", "unused-css-rules",
            "uses-optimized-images", "uses-webp-images", "efficiently-encode-images",
            "dom-size", "bootup-time",
        ]
        for key in important_keys:
            audit = audits.get(key, {})
            if audit.get("score") is not None and audit["score"] < 0.9:
                result.append({
                    "id": key,
                    "title": audit.get("title", key),
                    "description": audit.get("description", ""),
                    "score": audit.get("score"),
                    "display_value": audit.get("displayValue", ""),
                })
        return result
    except Exception:
        return []


async def _response_time_fallback(url: str, error: str | None = None) -> dict[str, Any]:
    t0 = time.time()
    score = 0
    ttfb_ms = None
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url)
            ttfb_ms = int((time.time() - t0) * 1000)
            if ttfb_ms < 500:
                score = 90
            elif ttfb_ms < 1000:
                score = 75
            elif ttfb_ms < 2000:
                score = 55
            elif ttfb_ms < 3000:
                score = 35
            else:
                score = 15
    except Exception:
        ttfb_ms = int((time.time() - t0) * 1000)
        score = 10

    highlights = []
    issues = []
    if ttfb_ms and ttfb_ms > 600:
        issues.append({
            "id": str(__import__("uuid").uuid4()),
            "severity": "medium",
            "category": "performance",
            "title": f"Slow server response time: {ttfb_ms}ms",
            "description": "Google recommends TTFB under 600ms for a good user experience.",
            "affected_url": url,
            "recommended_fix": "Optimize server configuration, enable caching, use a CDN.",
        })

    return {
        "source": "response_time_proxy",
        "mobile_score": score,
        "desktop_score": score,
        "accessibility_score": None,
        "seo_lighthouse_score": None,
        "core_web_vitals": {"ttfb_ms": ttfb_ms},
        "highlights": highlights,
        "issues": issues,
        "fallback_reason": error or "No PageSpeed API key configured",
        "raw": {},
    }
