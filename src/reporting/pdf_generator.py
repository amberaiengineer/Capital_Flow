"""Optional PDF export (requires reportlab)."""

from __future__ import annotations

from pathlib import Path

from src.reporting.report_generator import InvestmentReport


def write_pdf(report: InvestmentReport, path: Path | str) -> Path:
    out = Path(path)
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise ImportError("pip install reportlab for PDF export") from exc

    c = canvas.Canvas(str(out), pagesize=letter)
    width, height = letter
    y = height - 72
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, y, report.title[:80])
    y -= 24
    c.setFont("Helvetica", 10)
    for line in report.executive_summary.split(". "):
        if y < 72:
            c.showPage()
            y = height - 72
        c.drawString(72, y, line[:100])
        y -= 14
    c.save()
    return out
