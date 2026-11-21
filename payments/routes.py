from __future__ import annotations

import os

from flask import Blueprint, jsonify, request, send_file
import io

from payments.db import BUSINESS
from payments.pdf import build_report
from payments.service import (
    apply_command,
    cancel_payment,
    create_alias,
    dashboard,
    delete_alias,
    handle_payhero_callback,
    list_aliases,
    list_claims,
    list_payments,
    record_payment,
    record_receipt,
    request_incoming_payment,
    resolve_claim,
    update_payment,
)

bp = Blueprint("payments", __name__, url_prefix="/api")


def _json_body() -> dict:
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


@bp.get("/business")
def business():
    return jsonify(BUSINESS)


@bp.get("/dashboard")
def dashboard_route():
    return jsonify(dashboard(request.args.get("period", "today")))


@bp.get("/payments")
def payments():
    return jsonify(list_payments())


@bp.post("/payments/<int:payment_id>/cancel")
def cancel(payment_id: int):
    try:
        result = cancel_payment(payment_id)
    except LookupError:
        return jsonify({"error": "Payment not found."}), 404
    if result["status"] == "error":
        return jsonify(result), 422
    return jsonify(result)


@bp.patch("/payments/<int:payment_id>")
def patch_payment(payment_id: int):
    try:
        result = update_payment(payment_id, _json_body())
    except LookupError:
        return jsonify({"error": "Payment not found."}), 404
    if result["status"] in {"error", "clarification"}:
        return jsonify(result), 422
    return jsonify(result)


@bp.post("/payments/<int:payment_id>/record")
def mark_paid(payment_id: int):
    try:
        result = record_payment(payment_id)
    except LookupError:
        return jsonify({"error": "Payment not found."}), 404
    if result["status"] == "error":
        return jsonify(result), 422
    return jsonify(result)


@bp.post("/payments/payhero/callback")
def payhero_callback():
    result = handle_payhero_callback(_json_body())
    return jsonify(result)


@bp.post("/payments/receive/payhero")
def receive_payhero():
    body = _json_body()
    result = request_incoming_payment(
        str(body.get("party") or ""),
        body.get("phone"),
        body.get("amount"),
        str(body.get("note") or ""),
    )
    status = 200 if result["status"] in {"processing", "recorded"} else 422
    return jsonify(result), status


@bp.get("/aliases")
def aliases():
    return jsonify({"aliases": list_aliases()})


@bp.post("/aliases")
def add_alias():
    body = _json_body()
    result = create_alias(
        str(body.get("alias") or ""),
        str(body.get("display_name") or ""),
        str(body.get("phone") or ""),
        str(body.get("channel") or "mpesa"),
    )
    status = 201 if result["status"] == "saved_alias" else 422
    return jsonify(result), status


@bp.delete("/aliases/<int:alias_id>")
def remove_alias(alias_id: int):
    try:
        delete_alias(alias_id)
    except LookupError:
        return jsonify({"error": "Alias not found."}), 404
    return jsonify({"status": "deleted"})


@bp.get("/claims")
def claims():
    status = request.args.get("status", "open")
    return jsonify({"claims": list_claims(status)})


@bp.post("/claims/<int:claim_id>/resolve")
def resolve(claim_id: int):
    body = _json_body()
    try:
        result = resolve_claim(
            claim_id,
            str(body.get("action") or ""),
            alias_id=body.get("alias_id"),
            payment_id=body.get("payment_id"),
            phone=body.get("phone"),
            amount=body.get("amount"),
            recipient=body.get("recipient"),
            when=body.get("when"),
            source="ui",
        )
    except LookupError:
        return jsonify({"error": "Question not found."}), 404
    return jsonify(result)


@bp.post("/commands")
def commands():
    body = _json_body()
    command = body.get("command")
    if not isinstance(command, dict):
        return jsonify({"error": "Send a JSON object with a command object."}), 400
    outcome = apply_command(command, str(body.get("transcript") or ""), str(body.get("source") or "text"))
    return jsonify(outcome)


@bp.post("/receipts")
def receipts():
    body = _json_body()
    result = record_receipt(
        str(body.get("party") or ""),
        body.get("amount"),
        str(body.get("method") or "M-Pesa"),
        str(body.get("note") or "PayHero demo receipt"),
        "payhero_demo",
    )
    if result["status"] == "error":
        return jsonify(result), 422
    return jsonify(result), 201


@bp.get("/reports/financial.pdf")
def financial_pdf():
    period = request.args.get("period", "month")
    payload = build_report(period)
    return send_file(
        io.BytesIO(payload),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"financial-{period}.pdf",
    )


@bp.get("/meta")
def meta():
    return jsonify(
        {
            "payhero_connected": bool(
                (
                    os.getenv("PAYHERO_API_USERNAME", "").strip()
                    and os.getenv("PAYHERO_API_PASSWORD", "").strip()
                )
                or os.getenv("PAYHERO_AUTH_TOKEN", "").strip()
                or os.getenv("PAYHERO_API_KEY", "").strip()
            ),
            "payhero_channel_configured": bool(os.getenv("PAYHERO_CHANNEL_ID", "").strip()),
            "payhero_callback_configured": bool(os.getenv("PAYHERO_CALLBACK_URL", "").strip()),
            "payhero_api_configured": bool(os.getenv("PAYHERO_API_BASE_URL", "").strip()),
            "payments_enabled": True,
        }
    )
