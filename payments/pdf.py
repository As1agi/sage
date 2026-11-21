from __future__ import annotations

from datetime import date

from fpdf import FPDF

from payments.db import BUSINESS
from payments.service import dashboard, list_payments


def _safe(value: object) -> str:
    return str(value).encode("latin-1", "replace").decode("latin-1")


def _kes(amount: int) -> str:
    return f"KES {int(amount):,}"


def build_report(period: str) -> bytes:
    period = period if period in {"today", "week", "month"} else "month"
    figures = dashboard(period)
    lists = list_payments()
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(pdf.epw, 9, _safe(BUSINESS["name"]))
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(pdf.epw, 7, _safe(f"Financial report · {figures['label']}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Prepared {date.today().isoformat()} for {BUSINESS['owner']}"))
    pdf.ln(2)
    pdf.set_font("Helvetica", size=12)
    for line in (
        f"Money in: {_kes(figures['money_in'])}",
        f"Money out: {_kes(figures['money_out'])}",
        f"Net: {_kes(figures['net'])}",
        f"Upcoming payments (not sent): {_kes(figures['upcoming_out'])}",
    ):
        pdf.multi_cell(pdf.epw, 8, _safe(line))
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(pdf.epw, 8, "Recorded movements")
    pdf.set_font("Helvetica", size=10)
    recent = figures["recent"]
    if not recent:
        pdf.multi_cell(pdf.epw, 6, "No recorded movements in this period.")
    for row in recent:
        direction = "IN" if row["direction"] == "in" else "OUT"
        pdf.multi_cell(
            pdf.epw,
            6,
            _safe(
                f"{row['occurred_on']}  {direction}  {_kes(row['amount'])}  {row['party_name']}  ({row['method'] or 'n/a'})"
            ),
        )
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(pdf.epw, 8, "Upcoming payment instructions")
    pdf.set_font("Helvetica", size=10)
    upcoming = lists["upcoming"]
    if not upcoming:
        pdf.multi_cell(pdf.epw, 6, "No upcoming payments.")
    for row in upcoming:
        pdf.multi_cell(
            pdf.epw,
            6,
            _safe(
                f"#{row['id']}  {_kes(row['amount'])} to {row['party_name']}  {row['when_label']}  {row['status_label']}"
                + (f"  · {row['purpose']}" if row.get("purpose") else "")
            ),
        )
    pdf.ln(4)
    pdf.set_font("Helvetica", size=9)
    pdf.multi_cell(
        pdf.epw,
        5,
        "PayHero has not been asked to send these payments. "
        "This PDF is generated from instructions and receipts stored for the demo.",
    )
    return bytes(pdf.output())
