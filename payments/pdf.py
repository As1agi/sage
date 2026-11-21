from __future__ import annotations

from datetime import date

from fpdf import FPDF

from payments.db import BUSINESS, connection
from payments.service import dashboard


def _safe(value: object) -> str:
    return str(value).encode("latin-1", "replace").decode("latin-1")


def _kes(amount: int) -> str:
    return f"KES {int(amount):,}"


def build_report(period: str) -> bytes:
    period = period if period in {"today", "week", "month"} else "month"
    figures = dashboard(period)
    today = date.today()
    start = {
        "today": today,
        "week": today.fromordinal(today.toordinal() - 6),
        "month": today.fromordinal(today.toordinal() - 29),
    }[period]
    with connection() as conn:
        received = conn.execute(
            """
            SELECT occurred_on, party_name, amount, method, note
            FROM ledger
            WHERE direction = 'in' AND occurred_on >= ? AND occurred_on <= ?
            ORDER BY occurred_on DESC, id DESC
            """,
            (start.isoformat(), today.isoformat()),
        ).fetchall()
        sent = conn.execute(
            """
            SELECT occurred_on, party_name, amount, method, note
            FROM ledger
            WHERE direction = 'out' AND occurred_on >= ? AND occurred_on <= ?
            ORDER BY occurred_on DESC, id DESC
            """,
            (start.isoformat(), today.isoformat()),
        ).fetchall()
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(pdf.epw, 9, _safe(BUSINESS["name"]))
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(pdf.epw, 7, _safe(f"Financial report / Balance sheet · {figures['label']}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Prepared {date.today().isoformat()} for {BUSINESS['owner']}"))
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(pdf.epw, 8, "Balance summary")
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(pdf.epw, 7, _safe(f"Total money received: {_kes(figures['money_in'])}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Total money sent: {_kes(figures['money_out'])}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Net balance: {_kes(figures['net'])}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Upcoming money commitments: {_kes(figures['upcoming_out'])}"))
    pdf.multi_cell(pdf.epw, 7, _safe(f"Estimated available balance: {_kes(figures['net'] - figures['upcoming_out'])}"))
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(pdf.epw, 8, "Money received")
    pdf.set_font("Helvetica", size=10)
    if not received:
        pdf.multi_cell(pdf.epw, 6, "No money received in this period.")
    for row in received:
        pdf.multi_cell(
            pdf.epw,
            6,
            _safe(f"{row['occurred_on']}  {_kes(row['amount'])}  from {row['party_name']}  ({row['method'] or 'n/a'})"),
        )
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(pdf.epw, 8, "Money sent")
    pdf.set_font("Helvetica", size=10)
    if not sent:
        pdf.multi_cell(pdf.epw, 6, "No money sent in this period.")
    for row in sent:
        pdf.multi_cell(
            pdf.epw,
            6,
            _safe(f"{row['occurred_on']}  {_kes(row['amount'])}  to {row['party_name']}  ({row['method'] or 'n/a'})"),
        )
    pdf.ln(4)
    pdf.set_font("Helvetica", size=9)
    pdf.multi_cell(
        pdf.epw,
        5,
        "This balance sheet is generated from money received, money sent, and pending commitments recorded in the ledger.",
    )
    return bytes(pdf.output())
