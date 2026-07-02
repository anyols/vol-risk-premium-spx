"""
make_pdf.py

Renders reports/one_pager.md into a clean, single-page reports/one_pager.pdf
for cold-email attachment. Content lives in the markdown file (source of
truth); this script only handles layout. Re-run after editing one_pager.md.

Usage:
    python reports/make_pdf.py
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "reports" / "one_pager.pdf"

NAVY = colors.HexColor("#1a2b4c")
GREY = colors.HexColor("#444444")
LIGHT_GREY = colors.HexColor("#888888")
RULE_GREY = colors.HexColor("#cccccc")

title_style = ParagraphStyle(
    "Title", fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=NAVY,
    spaceAfter=2,
)
byline_style = ParagraphStyle(
    "Byline", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=GREY,
    spaceAfter=0,
)
contact_style = ParagraphStyle(
    "Contact", fontName="Helvetica", fontSize=9, leading=12, textColor=LIGHT_GREY,
    spaceAfter=10,
)
h2_style = ParagraphStyle(
    "H2", fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=NAVY,
    spaceBefore=10, spaceAfter=4,
)
body_style = ParagraphStyle(
    "Body", fontName="Helvetica", fontSize=9, leading=12.5, textColor=colors.black,
    spaceAfter=4,
)
bullet_style = ParagraphStyle(
    "Bullet", parent=body_style, leftIndent=12, bulletIndent=0, spaceAfter=3,
)
footer_style = ParagraphStyle(
    "Footer", fontName="Helvetica", fontSize=8.5, leading=11, textColor=GREY,
    spaceBefore=8,
)


def build() -> None:
    doc = SimpleDocTemplate(
        str(OUT_PATH),
        pagesize=LETTER,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        title="SPX Volatility Risk Premium - Arnau Anols",
    )

    story = []

    story.append(Paragraph(
        "SPX Volatility Risk Premium: Is Implied Vol Systematically Rich?",
        title_style,
    ))
    story.append(Paragraph(
        "Arnau Añols &nbsp;|&nbsp; Master in Finance, ESSEC (Financial Markets)",
        byline_style,
    ))
    story.append(Paragraph(
        'anyols.arnau@gmail.com &nbsp;|&nbsp; +34 638950459 &nbsp;|&nbsp; '
        '<link href="https://www.linkedin.com/in/arnau-anols" color="#444444">'
        'linkedin.com/in/arnau-anols</link>',
        contact_style,
    ))
    story.append(HRFlowable(width="100%", thickness=0.75, color=RULE_GREY, spaceAfter=6))

    story.append(Paragraph("Question", h2_style))
    story.append(Paragraph(
        "Has SPX implied volatility (VIX) traded systematically above realized "
        "volatility over 1990-2026, and what does harvesting that premium "
        "actually cost you in the tails?",
        body_style,
    ))

    story.append(Paragraph("Method", h2_style))
    story.append(Paragraph(
        "IV = VIX close (30-day forward-looking implied vol). RV = trailing "
        "21-day realized vol on SPX, computed three ways (close-to-close, "
        "Parkinson, Garman-Klass) to cross-check robustness. VRP = IV − RV. "
        "A hypothetical ATM straddle is priced via Black-Scholes using VIX as "
        "the vol input (no historical option premium data was used — "
        "explicitly flagged simplification, see full write-up) to illustrate "
        "the P&amp;L and tail-risk consequences of systematically harvesting "
        "that premium.",
        body_style,
    ))

    story.append(Paragraph("Key findings", h2_style))
    findings = [
        "Mean VRP over the sample: <b>4.04</b> vol points (positive = IV richer "
        "than subsequently realized vol on average).",
        "VRP was positive in <b>87.98%</b> of observations.",
        "VRP spiked hardest during <b>GFC (2008-2009)</b> (peak ~<b>24.40</b> vol "
        "pts) and <b>2022 rate-hike vol</b> (peak ~<b>18.67</b> vol pts) — "
        "consistent with IV overreacting to realized stress before RV catches up.",
        "VRP turned <b>negative on average</b> during the two sharpest crashes — "
        "GFC (<b>-1.43</b> mean) and COVID (<b>-14.56</b> mean) — because "
        "trailing 21-day RV, computed almost entirely from the crash days "
        "themselves, briefly overshot an already-elevated VIX. A tenor-mismatch "
        "effect (forward IV vs. backward RV), not a modeling error — full "
        "explanation in the README.",
    ]
    for f in findings:
        story.append(Paragraph(f"• {f}", bullet_style))

    story.append(Paragraph("Short-vol illustration (not a trading recommendation)", h2_style))
    table_data = [
        ["", "Base case (unconditional)", "Conditioned (VRP > 0 only)"],
        ["Sharpe (annualized)", "0.94", "1.13"],
        ["Max drawdown", "-752.97", "-411.45"],
        ["Worst single cycle", "-259.67", "-259.67"],
        ["CVaR (5%)", "-130.16", "-104.64"],
    ]
    tbl = Table(table_data, colWidths=[1.9 * inch, 2.3 * inch, 2.3 * inch])
    tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.7),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f7")]),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, RULE_GREY),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE_GREY),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The March 2020 window produced a <b>-259.67</b> single-cycle loss, "
        "driven by the negative-gamma profile inherent to any short options "
        "position — the point of this exercise is demonstrating that tail "
        "dynamic clearly, not claiming an exploitable edge net of real "
        "transaction costs, skew, and execution.",
        body_style,
    ))

    story.append(Paragraph("Explicit simplifications", h2_style))
    story.append(Paragraph(
        "VIX used as a flat single-tenor IV proxy (not a literal ATM quote); "
        "straddle prices are Black-Scholes model output, not observed option "
        "premiums (no bid-ask, no skew); flat risk-free rate assumption. Full "
        "discussion in the repo README.",
        body_style,
    ))

    story.append(HRFlowable(width="100%", thickness=0.75, color=RULE_GREY, spaceBefore=8, spaceAfter=4))
    story.append(Paragraph(
        'Full repo, methodology, and code: '
        '<link href="https://github.com/anyols/vol-risk-premium-spx" color="#1a2b4c">'
        'github.com/anyols/vol-risk-premium-spx</link>',
        footer_style,
    ))

    doc.build(story)
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    build()
