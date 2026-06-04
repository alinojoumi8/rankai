from typing import Any
from rankai.schemas.scores import DimensionScore, ScoreCard, IssueItem


def _grade(score: int) -> str:
    if score >= 90: return "A+"
    if score >= 80: return "A"
    if score >= 70: return "B+"
    if score >= 60: return "B"
    if score >= 50: return "C+"
    if score >= 40: return "C"
    return "D"


def _score_technical_seo(result: dict[str, Any]) -> tuple[int, list[IssueItem]]:
    issues = [IssueItem(**i) for i in result.get("issues", [])]
    raw = result.get("raw", {})

    score = 100
    for issue in issues:
        if issue.severity == "critical":
            score -= 12
        elif issue.severity == "high":
            score -= 7
        elif issue.severity == "medium":
            score -= 4
        elif issue.severity == "low":
            score -= 2

    if raw.get("sitemap_xml_present") or raw.get("sitemap_url"):
        score += 5
    if raw.get("has_https"):
        score += 5
    if raw.get("broken_pages", 1) == 0:
        score += 5

    return max(0, min(100, score)), issues


def _score_content_quality(result: dict[str, Any]) -> tuple[int, list[IssueItem]]:
    raw = result.get("raw", {})
    issues = [IssueItem(**i) for i in result.get("issues", [])]

    # A: readability (0-25)
    flesch = raw.get("avg_flesch", 50)
    a = max(0, min(25, int(flesch * 25 / 100)))

    # B: content depth (0-25)
    avg_words = raw.get("avg_word_count", 0)
    if avg_words >= 1500: b = 25
    elif avg_words >= 1000: b = 20
    elif avg_words >= 500: b = 15
    elif avg_words >= 300: b = 10
    else: b = 5

    # C: thin content penalty (0-25)
    pages_data = result.get("pages_data", [])
    total_pages = max(1, len(pages_data))
    thin_count = raw.get("thin_pages_count", 0)
    thin_pct = thin_count / total_pages
    c = max(0, int(25 * (1 - thin_pct)))

    # D: duplicate content penalty (0-25)
    dup_pairs = raw.get("duplicate_pairs", 0)
    dup_pct = min(1.0, dup_pairs / max(1, total_pages))
    d = max(0, int(25 * (1 - dup_pct)))

    return max(0, min(100, a + b + c + d)), issues


def _score_ai_readiness(result: dict[str, Any]) -> tuple[int, list[IssueItem]]:
    raw = result.get("raw", {})
    issues = [IssueItem(**i) for i in result.get("issues", [])]

    score = 0
    if raw.get("pages_with_schema", 0) > 0:
        score += 15
    schema_types = len(raw.get("schema_types_found", []))
    score += min(15, schema_types * 3)
    if raw.get("pages_with_faq_schema", 0) > 0:
        score += 10
    if raw.get("pages_with_answer_patterns", 0) > 0:
        score += 15
    if raw.get("citation_links", 0) > 0:
        score += 10
    days = raw.get("days_since_update")
    if days is not None:
        score += 10  # freshness signal present
        if days < 90:
            score += 10  # fresh content bonus
    else:
        pass  # no date signal

    return max(0, min(100, score)), issues


def _score_performance(result: dict[str, Any]) -> tuple[int, list[IssueItem]]:
    issues_raw = result.get("issues", [])
    issues = [IssueItem(**i) for i in issues_raw] if issues_raw and isinstance(issues_raw[0], dict) else []
    mobile_score = result.get("mobile_score", 0) or 0
    return max(0, min(100, mobile_score)), issues


def _score_eeat(result: dict[str, Any]) -> tuple[int, list[IssueItem]]:
    raw = result.get("raw", {})
    issues = [IssueItem(**i) for i in result.get("issues", [])]

    score = 0
    if raw.get("pages_with_author", 0) > 0: score += 15
    if raw.get("author_schema_pages", 0) > 0: score += 10
    if raw.get("has_about_page"): score += 10
    if raw.get("pages_with_credentials", 0) > 0: score += 15
    if raw.get("has_trust_pages"): score += 10
    if raw.get("has_contact_page"): score += 5
    if raw.get("has_https"): score += 10
    if raw.get("editorial_links", 0) > 0: score += 15
    if raw.get("pages_with_first_person", 0) > 0: score += 10

    return max(0, min(100, score)), issues


def calculate_scores(
    technical_seo: dict,
    content_quality: dict,
    ai_readiness: dict,
    performance: dict,
    eeat: dict,
) -> ScoreCard:
    t_score, t_issues = _score_technical_seo(technical_seo)
    c_score, c_issues = _score_content_quality(content_quality)
    a_score, a_issues = _score_ai_readiness(ai_readiness)
    p_score, p_issues = _score_performance(performance)
    e_score, e_issues = _score_eeat(eeat)

    overall = int(
        t_score * 0.25 +
        c_score * 0.20 +
        a_score * 0.25 +
        p_score * 0.15 +
        e_score * 0.15
    )

    return ScoreCard(
        overall=DimensionScore(
            score=overall, grade=_grade(overall), label="Overall AI SEO Score",
            issues=t_issues + c_issues + a_issues + p_issues + e_issues,
            highlights=(
                technical_seo.get("highlights", []) +
                content_quality.get("highlights", []) +
                ai_readiness.get("highlights", []) +
                eeat.get("highlights", [])
            ),
        ),
        technical_seo=DimensionScore(
            score=t_score, grade=_grade(t_score), label="Technical SEO",
            issues=t_issues, highlights=technical_seo.get("highlights", []),
        ),
        content_quality=DimensionScore(
            score=c_score, grade=_grade(c_score), label="Content Quality",
            issues=c_issues, highlights=content_quality.get("highlights", []),
        ),
        ai_readiness=DimensionScore(
            score=a_score, grade=_grade(a_score), label="AI Search Readiness",
            issues=a_issues, highlights=ai_readiness.get("highlights", []),
        ),
        performance=DimensionScore(
            score=p_score, grade=_grade(p_score), label="Performance",
            issues=p_issues, highlights=performance.get("highlights", []),
        ),
        eeat=DimensionScore(
            score=e_score, grade=_grade(e_score), label="E-E-A-T",
            issues=e_issues, highlights=eeat.get("highlights", []),
        ),
    )
