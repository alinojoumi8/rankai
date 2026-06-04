import json
from datetime import datetime
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def generate_json_report(results: dict[str, Any]) -> bytes:
    report = {
        "generated_at": datetime.utcnow().isoformat(),
        "version": "1.0",
        "report": results,
    }
    return json.dumps(report, indent=2, default=str).encode("utf-8")


def generate_pdf_report(results: dict[str, Any]) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    accent = colors.HexColor("#C9F31D")
    dark = colors.HexColor("#0A0A0F")
    gray = colors.HexColor("#6B7280")
    white = colors.white

    title_style = ParagraphStyle("Title", parent=styles["Title"], textColor=dark, fontSize=20, spaceAfter=6)
    h1_style = ParagraphStyle("H1", parent=styles["Heading1"], textColor=dark, fontSize=14, spaceBefore=16, spaceAfter=6)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], textColor=dark, fontSize=11, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, spaceAfter=4)
    small_style = ParagraphStyle("Small", parent=styles["Normal"], fontSize=8, textColor=gray)

    story = []

    url = results.get("url", "Unknown URL")
    analyzed_at = results.get("analyzed_at", "")
    scores = results.get("scores", {})
    overall = scores.get("overall", {})

    # Header
    story.append(Paragraph("RankAI — SEO & AI Readiness Report", title_style))
    story.append(Paragraph(f"<b>URL:</b> {url}", body_style))
    story.append(Paragraph(f"<b>Analyzed:</b> {analyzed_at}", small_style))
    story.append(Spacer(1, 0.1 * inch))
    story.append(HRFlowable(width="100%", thickness=2, color=accent))
    story.append(Spacer(1, 0.15 * inch))

    # Overall score
    story.append(Paragraph("Overall Score", h1_style))
    overall_score = overall.get("score", 0)
    grade = overall.get("grade", "N/A")
    score_data = [[
        Paragraph(f"<b>{overall_score}/100</b>", ParagraphStyle("Big", fontSize=28, textColor=dark)),
        Paragraph(f"Grade: <b>{grade}</b>", ParagraphStyle("Grade", fontSize=18, textColor=dark)),
        Paragraph(overall.get("label", ""), body_style),
    ]]
    score_table = Table(score_data, colWidths=[1.5 * inch, 1.5 * inch, 4 * inch])
    story.append(score_table)
    story.append(Spacer(1, 0.15 * inch))

    # Dimension scores
    story.append(Paragraph("Dimension Scores", h1_style))
    dims = [
        ("Technical SEO", "technical_seo"),
        ("Content Quality", "content_quality"),
        ("AI Search Readiness", "ai_readiness"),
        ("Performance", "performance"),
        ("E-E-A-T", "eeat"),
    ]
    dim_rows = [["Dimension", "Score", "Grade"]]
    for label, key in dims:
        dim = scores.get(key, {})
        dim_rows.append([label, str(dim.get("score", 0)), dim.get("grade", "N/A")])

    dim_table = Table(dim_rows, colWidths=[3 * inch, 1.5 * inch, 1.5 * inch])
    dim_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), dark),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F9FAFB"), white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(dim_table)
    story.append(Spacer(1, 0.2 * inch))

    # Issues by dimension
    for label, key in dims:
        dim = scores.get(key, {})
        dim_issues = dim.get("issues", [])
        if not dim_issues:
            continue
        story.append(Paragraph(f"{label} Issues", h1_style))
        issue_rows = [["Severity", "Category", "Issue"]]
        for issue in dim_issues[:15]:
            issue_rows.append([
                issue.get("severity", "").upper(),
                issue.get("category", ""),
                issue.get("title", "")[:80],
            ])
        issue_table = Table(issue_rows, colWidths=[1 * inch, 1.5 * inch, 4.5 * inch])
        severity_colors = {
            "CRITICAL": colors.HexColor("#FEE2E2"),
            "HIGH": colors.HexColor("#FEF3C7"),
            "MEDIUM": colors.HexColor("#DBEAFE"),
            "LOW": colors.HexColor("#F3F4F6"),
        }
        row_styles = [
            ("BACKGROUND", (0, 0), (-1, 0), dark),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        for idx, issue in enumerate(dim_issues[:15], start=1):
            sev = issue.get("severity", "").upper()
            if sev in severity_colors:
                row_styles.append(("BACKGROUND", (0, idx), (0, idx), severity_colors[sev]))
        issue_table.setStyle(TableStyle(row_styles))
        story.append(issue_table)
        story.append(Spacer(1, 0.1 * inch))

    # AI Action Plan
    ai_insights = results.get("ai_insights")
    if ai_insights and ai_insights.get("action_plan"):
        story.append(Paragraph("Prioritized Action Plan", h1_style))
        plan = ai_insights["action_plan"]
        plan_rows = [["Priority", "Impact", "Effort", "Action"]]
        for item in plan[:12]:
            plan_rows.append([
                str(item.get("priority", "")),
                item.get("impact", "").upper(),
                item.get("effort", "").upper(),
                item.get("title", "")[:70],
            ])
        plan_table = Table(plan_rows, colWidths=[0.6 * inch, 0.8 * inch, 0.8 * inch, 4.8 * inch])
        plan_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), dark),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F9FAFB"), white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("ALIGN", (0, 0), (2, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(plan_table)

    story.append(Spacer(1, 0.3 * inch))
    story.append(HRFlowable(width="100%", thickness=1, color=gray))
    story.append(Paragraph(f"Generated by RankAI — {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", small_style))

    doc.build(story)
    return buffer.getvalue()
