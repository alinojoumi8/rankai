import asyncio
import json
from datetime import datetime
from typing import AsyncGenerator, Any

from openai import AsyncOpenAI

from rankai.config import get_settings
from rankai.schemas.analysis import AIInsights
from rankai.schemas.scores import ActionItem

settings = get_settings()

MINIMAX_BASE_URL = "https://api.minimaxi.chat/v1"
_STREAM_TIMEOUT = 120  # seconds before giving up on a stream


def _get_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.MINIMAX_API_KEY,
        base_url=MINIMAX_BASE_URL,
    )


def _truncate(data: Any, max_chars: int = 4000) -> str:
    s = json.dumps(data, default=str)
    return s[:max_chars] + ("..." if len(s) > max_chars else "")


class _ThinkStripper:
    """Strips <think>...</think> reasoning blocks from MiniMax-M3 stream."""

    def __init__(self):
        self._buf = ""
        self._in_think = False

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        out = ""
        while True:
            if self._in_think:
                end = self._buf.find("</think>")
                if end == -1:
                    self._buf = ""
                    break
                self._buf = self._buf[end + 8:]
                self._in_think = False
            else:
                start = self._buf.find("<think>")
                if start == -1:
                    out += self._buf
                    self._buf = ""
                    break
                out += self._buf[:start]
                self._buf = self._buf[start + 7:]
                self._in_think = True
        return out


async def stream_technical_narrative(
    url: str,
    tech_seo: dict,
    ai_readiness: dict,
    scores: dict,
) -> AsyncGenerator[str, None]:
    client = _get_client()

    top_issues = sorted(
        tech_seo.get("issues", []) + ai_readiness.get("issues", []),
        key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x.get("severity", "low"), 3),
    )[:10]

    prompt = f"""You are an expert SEO consultant and AI search optimization specialist analyzing {url}.

TECHNICAL SEO SCORES: Technical SEO={scores.get('technical_seo', 0)}/100, AI Readiness={scores.get('ai_readiness', 0)}/100

TOP ISSUES (most critical first):
{_truncate(top_issues, 3000)}

AI READINESS DATA:
{_truncate(ai_readiness.get('raw', {}), 1500)}

Provide:
1. **Executive Summary** (2 sentences): The site's biggest risks and most important opportunity
2. **Top 3 Critical Technical SEO Fixes** — for each: exact code example and why it matters for AI search
3. **Top 3 AI Search Visibility Actions** — specific steps to improve visibility in ChatGPT, Perplexity, and Gemini answers

Rules:
- Name actual page URLs from the issue data above
- Include real, copy-paste-ready code snippets
- Be direct and actionable — no generic advice
- Format with markdown headers and code blocks"""

    stream = await client.chat.completions.create(
        model=settings.MINIMAX_MODEL,
        max_tokens=settings.MINIMAX_MAX_TOKENS,
        stream=True,
        messages=[
            {
                "role": "system",
                "content": "You are an expert SEO consultant specializing in AI search optimization. Always provide specific, actionable recommendations with real code examples. Reference actual URLs and data from the audit.",
            },
            {"role": "user", "content": prompt},
        ],
    )

    stripper = _ThinkStripper()
    try:
        async with asyncio.timeout(_STREAM_TIMEOUT):
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    clean = stripper.feed(delta)
                    if clean:
                        yield clean
    except asyncio.TimeoutError:
        yield "\n\n*(AI response timed out — partial results shown)*"


async def stream_content_narrative(
    url: str,
    content_quality: dict,
    eeat: dict,
    scores: dict,
) -> AsyncGenerator[str, None]:
    client = _get_client()

    prompt = f"""You are an expert SEO consultant analyzing content quality for {url}.

CONTENT QUALITY SCORE: {scores.get('content_quality', 0)}/100
E-E-A-T SCORE: {scores.get('eeat', 0)}/100

CONTENT DATA:
{_truncate(content_quality.get('raw', {}), 2000)}

EEAT SIGNALS:
{_truncate(eeat.get('raw', {}), 1500)}

Provide:
1. **Top 3 Content Improvements** — each with a before/after example showing the improvement
2. **E-E-A-T Enhancement Plan** — 3 specific, implementable steps to boost credibility signals
3. **Suggested FAQPage JSON-LD** — write a complete, valid JSON-LD FAQ schema block appropriate for this site's content
4. **Meta Description Rewrite** — identify a page with a weak/missing meta description and write an optimized replacement

Format with markdown. Include actual JSON-LD code. Be specific to this site."""

    stream = await client.chat.completions.create(
        model=settings.MINIMAX_MODEL,
        max_tokens=settings.MINIMAX_MAX_TOKENS,
        stream=True,
        messages=[
            {
                "role": "system",
                "content": "You are an expert content strategist and SEO specialist. Provide specific, actionable recommendations with real examples and code.",
            },
            {"role": "user", "content": prompt},
        ],
    )

    stripper = _ThinkStripper()
    try:
        async with asyncio.timeout(_STREAM_TIMEOUT):
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    clean = stripper.feed(delta)
                    if clean:
                        yield clean
    except asyncio.TimeoutError:
        yield "\n\n*(AI response timed out — partial results shown)*"


async def get_action_plan(
    url: str,
    scores: dict,
    all_issues: list[dict],
) -> list[ActionItem]:
    client = _get_client()

    top_issues = sorted(
        all_issues,
        key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x.get("severity", "low"), 3),
    )[:20]

    prompt = f"""Analyze this website audit for {url} and generate a prioritized action plan.

SCORES: Technical SEO={scores.get('technical_seo', 0)}, Content={scores.get('content_quality', 0)}, AI Readiness={scores.get('ai_readiness', 0)}, Performance={scores.get('performance', 0)}, EEAT={scores.get('eeat', 0)}

TOP ISSUES:
{_truncate(top_issues, 3000)}

Return ONLY a valid JSON array (no markdown, no explanation) with 8-12 action items:
[
  {{
    "priority": 1,
    "impact": "high",
    "effort": "low",
    "category": "structured_data",
    "title": "Add JSON-LD schema to homepage",
    "description": "Specific description of what to do and why",
    "code_example": "actual code if applicable"
  }}
]

Order by: high impact + low effort first. Use impact/effort values: high/medium/low."""

    response = await client.chat.completions.create(
        model=settings.MINIMAX_MODEL,
        max_tokens=2000,
        stream=False,
        messages=[
            {
                "role": "system",
                "content": "You are an SEO action plan generator. Return ONLY valid JSON arrays, no other text or markdown.",
            },
            {"role": "user", "content": prompt},
        ],
    )

    try:
        import re as _re
        text = response.choices[0].message.content.strip()
        # Strip <think> blocks from reasoning model output
        text = _re.sub(r"<think>.*?</think>", "", text, flags=_re.DOTALL).strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
        items = json.loads(text)
        return [ActionItem(**item) for item in items if isinstance(item, dict)]
    except Exception as e:
        print(f"[claude_ai] Action plan parse error: {e}")
        return []


async def generate_insights(
    url: str,
    tech_seo: dict,
    content_quality: dict,
    ai_readiness: dict,
    performance: dict,
    eeat: dict,
    scores: dict,
    on_technical_chunk: Any = None,
    on_content_chunk: Any = None,
) -> AIInsights:
    technical_parts: list[str] = []
    content_parts: list[str] = []

    async def consume_technical():
        async for chunk in stream_technical_narrative(url, tech_seo, ai_readiness, scores):
            technical_parts.append(chunk)
            if on_technical_chunk:
                await on_technical_chunk(chunk)

    async def consume_content():
        async for chunk in stream_content_narrative(url, content_quality, eeat, scores):
            content_parts.append(chunk)
            if on_content_chunk:
                await on_content_chunk(chunk)

    # Run both streams concurrently to cut total wait time in half
    await asyncio.gather(consume_technical(), consume_content())

    all_issues = (
        tech_seo.get("issues", []) +
        content_quality.get("issues", []) +
        ai_readiness.get("issues", []) +
        performance.get("issues", []) +
        eeat.get("issues", [])
    )
    try:
        action_plan = await asyncio.wait_for(
            get_action_plan(url, scores, all_issues), timeout=_STREAM_TIMEOUT
        )
    except asyncio.TimeoutError:
        print("[claude_ai] Action plan timed out")
        action_plan = []

    return AIInsights(
        technical_narrative="".join(technical_parts),
        content_narrative="".join(content_parts),
        action_plan=action_plan,
        generated_at=datetime.utcnow(),
        model=settings.MINIMAX_MODEL,
    )
