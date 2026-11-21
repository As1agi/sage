from __future__ import annotations

import json
import logging
import os
import re
import base64
from datetime import date, datetime, timedelta
from typing import Any, Optional
from urllib import error as url_error
from urllib import request as url_request

from payments.db import BUSINESS, HISTORY_STATUSES, UPCOMING_STATUSES, connection

logger = logging.getLogger("voice-command-pipeline")

MAX_AMOUNT = 5_000_000
EDITABLE = set(UPCOMING_STATUSES)
YES_WORDS = {"yes", "yeah", "yep", "confirm", "ok", "okay", "sawa", "ndio", "ndiyo", "correct"}
NO_WORDS = {"no", "nope", "cancel", "stop", "hapana", "sitaki"}
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
STOPWORDS = {"the", "a", "an", "to", "for", "my", "our", "please", "supplier", "pay", "send"}
NEW_COMMAND = re.compile(
    r"\b(pay|send|tuma|record|received|alias|cancel|change|correct|report|how much|made|spent|money|pending|upcoming)\b",
    re.I,
)
STATUS_LABELS = {
    "awaiting_confirmation": "Needs confirmation",
    "awaiting_recipient": "Needs a recipient",
    "pending": "Pending",
    "scheduled": "Scheduled",
    "completed": "Recorded",
    "cancelled": "Cancelled",
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEKDAYS = "Mon Tue Wed Thu Fri Sat Sun".split()


def now_stamp() -> str:
    return datetime.now().isoformat(timespec="seconds")


def kes(amount: int) -> str:
    return f"KES {int(amount):,}"


def norm(value: object) -> str:
    text = str(value or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def human_when(iso_day: Optional[str]) -> str:
    if not iso_day:
        return "now"
    day = date.fromisoformat(iso_day)
    today = date.today()
    if day == today:
        return "today"
    if day == today + timedelta(days=1):
        return "tomorrow"
    return f"{day.day} {MONTHS[day.month - 1]}"


def parse_amount(value: object) -> Optional[int]:
    if value is None or value is False:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        amount = int(round(float(value)))
        return amount if amount > 0 else None
    text = str(value).lower().replace(",", "").replace("kes", "").replace("ksh", "").strip()
    thousands = re.fullmatch(r"(\d+(?:\.\d+)?)\s*k", text)
    if thousands:
        return int(round(float(thousands.group(1)) * 1000))
    match = re.search(r"\d+(?:\.\d+)?", text)
    if not match:
        return None
    amount = int(round(float(match.group(0))))
    return amount if amount > 0 else None


def normalize_phone(value: object) -> Optional[str]:
    digits = re.sub(r"\D", "", str(value or ""))
    if digits.startswith("254") and len(digits) == 12:
        digits = "0" + digits[3:]
    elif len(digits) == 9 and digits.startswith(("7", "1")):
        digits = "0" + digits
    if len(digits) == 10 and digits.startswith("0"):
        return digits
    return None


def payhero_authorization() -> Optional[str]:
    token = os.getenv("PAYHERO_AUTH_TOKEN", "").strip()
    if token:
        return token if token.lower().startswith("basic ") else f"Basic {token}"

    username = os.getenv("PAYHERO_API_USERNAME", "").strip()
    password = os.getenv("PAYHERO_API_PASSWORD", "").strip()
    if username or password:
        if not username or not password:
            return None
        encoded = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        return f"Basic {encoded}"

    token = os.getenv("PAYHERO_API_KEY", "").strip()
    if not token:
        return None
    if token.lower().startswith("basic "):
        return token
    return f"Basic {token}"


def parse_when(value: object) -> tuple[str, Optional[str]]:
    """Return (empty|ok|invalid, ISO date or None). None means send now."""
    if value is None or str(value).strip() == "":
        return "empty", None
    text = str(value).strip().lower()
    today = date.today()
    if text in {"now", "immediately", "sasa", "right now"}:
        return "ok", None
    if text in {"today", "leo"}:
        return "ok", today.isoformat()
    if text in {"tomorrow", "kesho"}:
        return "ok", (today + timedelta(days=1)).isoformat()
    if text in {"next week", "wiki ijayo"}:
        return "ok", (today + timedelta(days=7)).isoformat()
    try:
        return "ok", date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return "invalid", None


def _outcome(
    status: str,
    message: str,
    *,
    payment: Optional[dict[str, Any]] = None,
    claim: Optional[dict[str, Any]] = None,
    report_url: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "message": message,
        "payment": payment,
        "claim": claim,
        "report_url": report_url,
    }


def _first(params: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if params.get(key) not in (None, ""):
            return params[key]
    return None


def _public_payment(row: Any) -> Optional[dict[str, Any]]:
    if row is None:
        return None
    item = dict(row)
    return {
        "id": item["id"],
        "direction": item["direction"],
        "amount": item["amount"],
        "currency": item["currency"],
        "alias_id": item["alias_id"],
        "alias": item.get("alias_label"),
        "party_name": item["party_name"],
        "phone": item["phone"],
        "purpose": item["purpose"] or "",
        "method": item["method"],
        "status": item["status"],
        "status_label": STATUS_LABELS.get(item["status"], item["status"]),
        "scheduled_for": item["scheduled_for"],
        "when_label": human_when(item["scheduled_for"]),
        "source": item["source"],
        "created_at": item["created_at"],
    }


def _public_alias(row: Any) -> dict[str, Any]:
    item = dict(row)
    return {
        "id": item["id"],
        "alias": item["alias"],
        "display_name": item["display_name"],
        "phone": item["phone"],
        "channel": item["channel"],
        "created_at": item["created_at"],
    }


def _public_claim(row: Any) -> dict[str, Any]:
    item = dict(row)
    try:
        options = json.loads(item["options_json"] or "[]")
    except json.JSONDecodeError:
        options = []
    return {
        "id": item["id"],
        "kind": item["kind"],
        "status": item["status"],
        "question": item["question"],
        "payment_id": item["payment_id"],
        "options": options,
        "created_at": item["created_at"],
    }


def _get_payment(conn, payment_id: int):
    return conn.execute(
        """
        SELECT p.*, a.alias AS alias_label, a.phone AS alias_phone
        FROM payments p
        LEFT JOIN aliases a ON a.id = p.alias_id
        WHERE p.id = ?
        """,
        (payment_id,),
    ).fetchone()


def _insert_claim(
    conn,
    *,
    kind: str,
    question: str,
    payment_id: Optional[int],
    options: Optional[list[dict[str, Any]]] = None,
    draft: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    cur = conn.execute(
        """
        INSERT INTO claims (kind, status, question, payment_id, options_json, draft_json, created_at)
        VALUES (?,?,?,?,?,?,?)
        """,
        (
            kind,
            "open",
            question,
            payment_id,
            json.dumps(options or []),
            json.dumps(draft or {}),
            now_stamp(),
        ),
    )
    row = conn.execute("SELECT * FROM claims WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _public_claim(row)


def _close_claim(conn, claim_id: int, resolution: dict[str, Any]) -> None:
    conn.execute(
        """
        UPDATE claims
        SET status = 'resolved', resolution_json = ?, resolved_at = ?
        WHERE id = ? AND status = 'open'
        """,
        (json.dumps(resolution), now_stamp(), claim_id),
    )


def _close_payment_claims(conn, payment_id: int, resolution: dict[str, Any]) -> None:
    conn.execute(
        """
        UPDATE claims
        SET status = 'resolved', resolution_json = ?, resolved_at = ?
        WHERE payment_id = ? AND status = 'open'
        """,
        (json.dumps(resolution), now_stamp(), payment_id),
    )


def _save_payment(conn, payment_id: int, **fields: Any) -> None:
    allowed = {
        "direction",
        "amount",
        "alias_id",
        "party_name",
        "phone",
        "purpose",
        "method",
        "status",
        "scheduled_for",
        "updated_at",
    }
    fields["updated_at"] = now_stamp()
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"Unexpected payment fields: {sorted(unknown)}")
    assignments = ", ".join(f"{key} = ?" for key in fields)
    conn.execute(
        f"UPDATE payments SET {assignments} WHERE id = ?",
        (*fields.values(), payment_id),
    )


def _insert_payment(
    conn,
    *,
    direction: str,
    amount: int,
    party_name: str,
    status: str,
    source: str,
    transcript: str,
    alias_id: Optional[int] = None,
    phone: Optional[str] = None,
    purpose: str = "",
    method: Optional[str] = None,
    scheduled_for: Optional[str] = None,
) -> int:
    stamp = now_stamp()
    cur = conn.execute(
        """
        INSERT INTO payments (
            direction, amount, currency, alias_id, party_name, phone, purpose, method,
            status, scheduled_for, source, transcript, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            direction,
            amount,
            "KES",
            alias_id,
            party_name,
            phone,
            purpose,
            method,
            status,
            scheduled_for,
            source,
            transcript,
            stamp,
            stamp,
        ),
    )
    return int(cur.lastrowid)


def _insert_ledger(
    conn,
    *,
    direction: str,
    amount: int,
    party_name: str,
    method: Optional[str],
    payment_id: Optional[int],
    source: str,
    note: str = "",
    occurred_on: Optional[str] = None,
) -> None:
    conn.execute(
        """
        INSERT INTO ledger (
            direction, amount, party_name, method, occurred_on, payment_id, source, note, created_at
        ) VALUES (?,?,?,?,?,?,?,?,?)
        """,
        (
            direction,
            amount,
            party_name,
            method,
            occurred_on or date.today().isoformat(),
            payment_id,
            source,
            note,
            now_stamp(),
        ),
    )


def _load_aliases(conn) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM aliases ORDER BY alias COLLATE NOCASE").fetchall()
    return [_public_alias(row) for row in rows]


def resolve_alias(query: str, aliases: list[dict[str, Any]]) -> tuple[Optional[dict[str, Any]], list[dict[str, Any]]]:
    raw = norm(query)
    tokens = [token for token in raw.split() if token not in STOPWORDS]
    q = " ".join(tokens) or raw
    if not q:
        return None, []

    def names(alias: dict[str, Any]) -> list[str]:
        return [norm(alias["alias"]), norm(alias["display_name"])]

    exact: list[dict[str, Any]] = []
    prefix: list[dict[str, Any]] = []
    for alias in aliases:
        label_names = names(alias)
        if any(name == q for name in label_names):
            exact.append(alias)
        elif any(name.startswith(q + " ") or (len(q) >= 4 and name.startswith(q)) for name in label_names):
            prefix.append(alias)
    if len(exact) == 1 and not prefix:
        return exact[0], []
    strong = _dedupe(exact + prefix)
    if len(strong) > 1:
        return None, strong
    if len(strong) == 1:
        return strong[0], []

    loose: list[dict[str, Any]] = []
    q_tokens = set(q.split())
    for alias in aliases:
        label_tokens: set[str] = set()
        for name in names(alias):
            label_tokens.update(name.split())
        if q in {norm(alias["alias"]), norm(alias["display_name"])}:
            loose.append(alias)
        elif q_tokens and q_tokens <= label_tokens:
            loose.append(alias)
        elif len(q_tokens) == 1 and q in label_tokens:
            loose.append(alias)
    loose = _dedupe(loose)
    if len(loose) == 1:
        return loose[0], []
    if len(loose) > 1:
        return None, loose
    return None, []


def _dedupe(aliases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[int] = set()
    unique: list[dict[str, Any]] = []
    for alias in aliases:
        if alias["id"] in seen:
            continue
        seen.add(alias["id"])
        unique.append(alias)
    return unique


def _option_from_alias(alias: dict[str, Any], index: int) -> dict[str, Any]:
    phone = f" · {alias['phone']}" if alias.get("phone") else ""
    return {
        "alias_id": alias["id"],
        "label": f"{index}. {alias['display_name']} ({alias['alias']}){phone}",
    }


def _confirm_copy(payment: dict[str, Any]) -> str:
    phone = f" ({payment['phone']})" if payment.get("phone") else ""
    purpose = f" for {payment['purpose']}" if payment.get("purpose") else ""
    return (
        f"Confirm {kes(payment['amount'])} to {payment['party_name']}{phone} "
        f"{human_when(payment['scheduled_for'])}{purpose}? "
        "Reply yes to record the instruction, or no to cancel."
    )


def _open_confirmation(conn, payment_id: int, draft: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    _close_payment_claims(conn, payment_id, {"reason": "replaced"})
    _save_payment(conn, payment_id, status="awaiting_confirmation")
    payment = _public_payment(_get_payment(conn, payment_id))
    assert payment is not None
    return _insert_claim(
        conn,
        kind="confirm_recipient",
        question=_confirm_copy(payment),
        payment_id=payment_id,
        draft=draft,
    )


def _finish_confirmed(conn, payment_id: int) -> dict[str, Any]:
    row = _get_payment(conn, payment_id)
    if row is None:
        raise LookupError(payment_id)
    scheduled_for = row["scheduled_for"]
    status = "pending"
    if scheduled_for and date.fromisoformat(scheduled_for) > date.today():
        status = "scheduled"
    _save_payment(conn, payment_id, status=status)
    _close_payment_claims(conn, payment_id, {"action": "confirm"})
    payment = _public_payment(_get_payment(conn, payment_id))
    assert payment is not None
    where = "scheduled" if status == "scheduled" else "pending"
    return _outcome(
        status,
        (
            f"Recorded. {kes(payment['amount'])} to {payment['party_name']} is {where} "
            f"({payment['when_label']}). It is on the payments page. PayHero has not been asked to send it."
        ),
        payment=payment,
    )


def _amount_problem(amount: Optional[int]) -> Optional[str]:
    if amount is None:
        return "How much is it, in shillings?"
    if amount > MAX_AMOUNT:
        return f"That amount is above the demo limit of {kes(MAX_AMOUNT)}. What amount should I use?"
    return None


def _begin_schedule(conn, params: dict[str, Any], transcript: str, source: str) -> dict[str, Any]:
    draft = {
        "op": "schedule_payment",
        "recipient": str(_first(params, "recipient", "recipient_alias", "alias", "party", "payee", "name") or "").strip(),
        "amount": parse_amount(_first(params, "amount", "value")),
        "purpose": str(_first(params, "purpose", "reason", "memo", "for") or "").strip(),
        "when_raw": _first(params, "when", "date", "scheduled_for"),
        "transcript": transcript,
        "source": source,
    }
    return _continue_schedule(conn, draft)


def _continue_schedule(conn, draft: dict[str, Any]) -> dict[str, Any]:
    recipient = str(draft.get("recipient") or "").strip()
    if not recipient:
        claim = _insert_claim(
            conn,
            kind="missing_recipient",
            question="Who should I pay? Say the alias or the person's name.",
            payment_id=None,
            draft=draft,
        )
        return _outcome("clarification", claim["question"], claim=claim)

    problem = _amount_problem(draft.get("amount"))
    if problem:
        claim = _insert_claim(
            conn,
            kind="missing_amount",
            question=problem,
            payment_id=draft.get("payment_id"),
            draft=draft,
        )
        return _outcome("clarification", claim["question"], claim=claim)

    when_state, when_iso = parse_when(draft.get("when_raw"))
    if when_state == "invalid":
        claim = _insert_claim(
            conn,
            kind="missing_when",
            question="When should I send it? Say today, tomorrow, or a date like 2026-11-25.",
            payment_id=draft.get("payment_id"),
            draft=draft,
        )
        return _outcome("clarification", claim["question"], claim=claim)
    draft["scheduled_for"] = when_iso

    aliases = _load_aliases(conn)
    match, options = resolve_alias(recipient, aliases)
    if match is None and options:
        payment_id = _ensure_outgoing_payment(conn, draft, party_name=recipient, status="awaiting_recipient")
        claim_options = [_option_from_alias(alias, index) for index, alias in enumerate(options, start=1)]
        question = f'I found more than one match for "{recipient}". Reply with a number.\n' + "\n".join(
            item["label"] for item in claim_options
        )
        claim = _insert_claim(
            conn,
            kind="ambiguous_recipient",
            question=question,
            payment_id=payment_id,
            options=claim_options,
            draft=draft,
        )
        payment = _public_payment(_get_payment(conn, payment_id))
        return _outcome("awaiting_recipient", question, payment=payment, claim=claim)
    if match is None:
        payment_id = _ensure_outgoing_payment(conn, draft, party_name=recipient, status="awaiting_recipient")
        question = (
            f'I do not have an alias for "{recipient}". '
            "Reply with their M-Pesa number to save it, or say cancel."
        )
        claim = _insert_claim(
            conn,
            kind="unknown_recipient",
            question=question,
            payment_id=payment_id,
            draft=draft,
        )
        payment = _public_payment(_get_payment(conn, payment_id))
        return _outcome("awaiting_recipient", question, payment=payment, claim=claim)

    payment_id = _ensure_outgoing_payment(
        conn,
        draft,
        party_name=match["display_name"],
        status="awaiting_confirmation",
        alias_id=match["id"],
        phone=match.get("phone"),
        method=match.get("channel") or "mpesa",
    )
    claim = _open_confirmation(conn, payment_id, draft)
    payment = _public_payment(_get_payment(conn, payment_id))
    return _outcome("awaiting_confirmation", claim["question"], payment=payment, claim=claim)


def _ensure_outgoing_payment(
    conn,
    draft: dict[str, Any],
    *,
    party_name: str,
    status: str,
    alias_id: Optional[int] = None,
    phone: Optional[str] = None,
    method: Optional[str] = None,
) -> int:
    existing = draft.get("payment_id")
    fields = {
        "party_name": party_name,
        "status": status,
        "amount": int(draft["amount"]),
        "purpose": draft.get("purpose") or "",
        "scheduled_for": draft.get("scheduled_for"),
        "alias_id": alias_id,
        "phone": phone,
        "method": method or "mpesa",
    }
    if existing:
        _save_payment(conn, int(existing), **fields)
        return int(existing)
    payment_id = _insert_payment(
        conn,
        direction="out",
        amount=int(draft["amount"]),
        party_name=party_name,
        status=status,
        source=draft.get("source") or "text",
        transcript=draft.get("transcript") or "",
        alias_id=alias_id,
        phone=phone,
        purpose=draft.get("purpose") or "",
        method=method or "mpesa",
        scheduled_for=draft.get("scheduled_for"),
    )
    draft["payment_id"] = payment_id
    return payment_id


def _begin_incoming(conn, params: dict[str, Any], transcript: str, source: str) -> dict[str, Any]:
    payer = str(_first(params, "payer", "party", "recipient", "name", "from", "from_") or "").strip()
    amount = parse_amount(_first(params, "amount", "value"))
    problem = _amount_problem(amount)
    if not payer:
        return _outcome("clarification", "Who did the money come from?")
    if problem or amount is None:
        return _outcome("clarification", problem or "How much came in?")
    method = str(_first(params, "method", "channel") or "M-Pesa").strip() or "M-Pesa"
    purpose = str(_first(params, "purpose", "reason", "memo") or "").strip()
    aliases = _load_aliases(conn)
    match, options = resolve_alias(payer, aliases)
    if match is None and options:
        payment_id = _insert_payment(
            conn,
            direction="in",
            amount=amount,
            party_name=payer,
            status="awaiting_recipient",
            source=source,
            transcript=transcript,
            purpose=purpose,
            method=method,
        )
        claim_options = [_option_from_alias(alias, index) for index, alias in enumerate(options, start=1)]
        question = f'Which account sent {kes(amount)}? Reply with a number.\n' + "\n".join(
            item["label"] for item in claim_options
        )
        claim = _insert_claim(
            conn,
            kind="ambiguous_recipient",
            question=question,
            payment_id=payment_id,
            options=claim_options,
            draft={"op": "record_incoming", "method": method, "purpose": purpose},
        )
        return _outcome(
            "awaiting_recipient",
            question,
            payment=_public_payment(_get_payment(conn, payment_id)),
            claim=claim,
        )
    party_name = match["display_name"] if match else payer
    alias_id = match["id"] if match else None
    phone = match.get("phone") if match else None
    return _complete_incoming(
        conn,
        amount=amount,
        party_name=party_name,
        alias_id=alias_id,
        phone=phone,
        method=method,
        purpose=purpose,
        source=source,
        transcript=transcript,
        payment_id=None,
    )


def _complete_incoming(
    conn,
    *,
    amount: int,
    party_name: str,
    alias_id: Optional[int],
    phone: Optional[str],
    method: str,
    purpose: str,
    source: str,
    transcript: str,
    payment_id: Optional[int],
) -> dict[str, Any]:
    if payment_id:
        _save_payment(
            conn,
            payment_id,
            status="completed",
            party_name=party_name,
            alias_id=alias_id,
            phone=phone,
            method=method,
            amount=amount,
            purpose=purpose,
        )
        _close_payment_claims(conn, payment_id, {"action": "recorded"})
    else:
        payment_id = _insert_payment(
            conn,
            direction="in",
            amount=amount,
            party_name=party_name,
            status="completed",
            source=source,
            transcript=transcript,
            alias_id=alias_id,
            phone=phone,
            purpose=purpose,
            method=method,
        )
    _insert_ledger(
        conn,
        direction="in",
        amount=amount,
        party_name=party_name,
        method=method,
        payment_id=payment_id,
        source=source,
        note=purpose,
    )
    payment = _public_payment(_get_payment(conn, payment_id))
    return _outcome(
        "recorded",
        f"Recorded {kes(amount)} in from {party_name}. It is on the dashboard as money in.",
        payment=payment,
    )


def _begin_alias(conn, params: dict[str, Any], source: str) -> dict[str, Any]:
    draft = {
        "op": "add_alias",
        "alias": str(_first(params, "alias", "short_name") or "").strip(),
        "name": str(_first(params, "name", "display_name", "recipient") or "").strip(),
        "phone": _first(params, "phone", "msisdn", "number"),
        "channel": str(_first(params, "channel", "method") or "mpesa").strip().lower() or "mpesa",
        "source": source,
    }
    if not draft["alias"] and draft["name"]:
        draft["alias"] = draft["name"]
    if not draft["name"] and draft["alias"]:
        draft["name"] = draft["alias"]
    if not draft["alias"]:
        return _outcome("clarification", "What alias should I save? For example: alias dairy for Kisumu Dairy.")
    phone = normalize_phone(draft["phone"]) if draft["phone"] else None
    if draft["phone"] and not phone:
        return _outcome("clarification", "That phone number does not look like a Kenyan number. Try 07… or 2547….")
    if not phone:
        claim = _insert_claim(
            conn,
            kind="missing_phone",
            question=f"What phone number should I save for {draft['alias']}?",
            payment_id=None,
            draft=draft,
        )
        return _outcome("clarification", claim["question"], claim=claim)
    return _create_alias(conn, draft["alias"], draft["name"], phone, draft["channel"])


def _create_alias(conn, alias: str, display_name: str, phone: Optional[str], channel: str) -> dict[str, Any]:
    key = norm(alias)
    if not key:
        return _outcome("clarification", "What alias should I save?")
    if channel not in {"mpesa", "bank", "till", "cash"}:
        channel = "mpesa"
    existing = conn.execute("SELECT * FROM aliases WHERE alias = ?", (key,)).fetchone()
    if existing:
        return _outcome(
            "error",
            f'Alias "{key}" is already {existing["display_name"]}. Pick a different short name.',
        )
    phone_value = normalize_phone(phone) if phone else None
    if phone and not phone_value:
        return _outcome("clarification", "That phone number does not look like a Kenyan number.")
    cur = conn.execute(
        "INSERT INTO aliases (alias, display_name, phone, channel, created_at) VALUES (?,?,?,?,?)",
        (key, display_name.strip() or key, phone_value, channel, now_stamp()),
    )
    row = conn.execute("SELECT * FROM aliases WHERE id = ?", (cur.lastrowid,)).fetchone()
    saved = _public_alias(row)
    phone_bit = f" ({saved['phone']})" if saved["phone"] else ""
    return _outcome(
        "saved_alias",
        f"Saved alias {saved['alias']} for {saved['display_name']}{phone_bit}. You can say pay {saved['alias']}.",
        claim=None,
    )


def _match_open_payments(conn, recipient: str) -> list[Any]:
    rows = conn.execute(
        f"""
        SELECT p.*, a.alias AS alias_label
        FROM payments p
        LEFT JOIN aliases a ON a.id = p.alias_id
        WHERE p.direction = 'out' AND p.status IN ({",".join("?" for _ in UPCOMING_STATUSES)})
        ORDER BY p.id
        """,
        UPCOMING_STATUSES,
    ).fetchall()
    if not recipient:
        return list(rows)
    payment_id = None
    if str(recipient).strip().isdigit():
        payment_id = int(str(recipient).strip())
    if payment_id is not None:
        chosen = [row for row in rows if row["id"] == payment_id]
        if chosen:
            return chosen
    aliases = _load_aliases(conn)
    match, options = resolve_alias(recipient, aliases)
    if match is not None:
        chosen = [
            row
            for row in rows
            if row["alias_id"] == match["id"] or norm(row["party_name"]) == norm(match["display_name"])
        ]
        if chosen:
            return chosen
    if options:
        ids = {alias["id"] for alias in options}
        chosen = [row for row in rows if row["alias_id"] in ids or norm(row["party_name"]) == norm(recipient)]
        if chosen:
            return chosen
    q = norm(recipient)
    return [row for row in rows if q and (q in norm(row["party_name"]) or q in norm(row["alias_label"] or ""))]


def _ambiguous_payment_claim(conn, rows: list[Any], draft: dict[str, Any], intro: str) -> dict[str, Any]:
    options = []
    for index, row in enumerate(rows, start=1):
        payment = _public_payment(row)
        assert payment is not None
        options.append(
            {
                "payment_id": payment["id"],
                "label": (
                    f"{index}. #{payment['id']} {kes(payment['amount'])} to {payment['party_name']} "
                    f"({payment['when_label']})"
                ),
            }
        )
    question = intro + "\n" + "\n".join(item["label"] for item in options)
    claim = _insert_claim(
        conn,
        kind="ambiguous_payment",
        question=question,
        payment_id=None,
        options=options,
        draft=draft,
    )
    return _outcome("clarification", question, claim=claim)


def _cancel_rows(conn, rows: list[Any], recipient: str, transcript: str, source: str) -> dict[str, Any]:
    if not rows:
        who = f" for {recipient}" if recipient else ""
        return _outcome("info", f"I could not find an open payment{who}.")
    if len(rows) > 1:
        return _ambiguous_payment_claim(conn, rows, {"op": "cancel"}, "Which payment should I cancel? Reply with a number.")
    row = rows[0]
    _save_payment(conn, row["id"], status="cancelled")
    _close_payment_claims(conn, row["id"], {"action": "cancel", "source": source, "transcript": transcript})
    payment = _public_payment(_get_payment(conn, row["id"]))
    assert payment is not None
    return _outcome(
        "cancelled",
        f"Cancelled #{payment['id']}, {kes(payment['amount'])} to {payment['party_name']}.",
        payment=payment,
    )


def _correct_rows(conn, rows: list[Any], params: dict[str, Any], transcript: str, source: str) -> dict[str, Any]:
    if not rows:
        return _outcome("info", "I could not find an open payment to change.")
    changes = {
        "amount": parse_amount(_first(params, "amount", "value")),
        "purpose": _first(params, "purpose", "reason", "memo"),
        "when_raw": _first(params, "when", "date", "scheduled_for"),
        "recipient": _first(params, "new_recipient"),
    }
    if len(rows) > 1:
        return _ambiguous_payment_claim(
            conn,
            rows,
            {"op": "correct", "changes": {key: value for key, value in changes.items() if value not in (None, "")}, "source": source, "transcript": transcript},
            "Which payment should I change? Reply with a number.",
        )
    return _apply_correction(conn, int(rows[0]["id"]), changes, source)


def _apply_correction(conn, payment_id: int, changes: dict[str, Any], source: str) -> dict[str, Any]:
    row = _get_payment(conn, payment_id)
    if row is None:
        raise LookupError(payment_id)
    if row["status"] not in EDITABLE:
        return _outcome("error", "That payment can no longer be changed.")
    fields: dict[str, Any] = {}
    if changes.get("amount"):
        problem = _amount_problem(changes["amount"])
        if problem and changes["amount"] and changes["amount"] > MAX_AMOUNT:
            return _outcome("error", problem)
        fields["amount"] = changes["amount"]
    if changes.get("purpose") not in (None, ""):
        fields["purpose"] = str(changes["purpose"]).strip()
    if changes.get("when_raw") not in (None, ""):
        state, iso_day = parse_when(changes["when_raw"])
        if state == "invalid":
            return _outcome("clarification", "I could not read that date. Use today, tomorrow, or YYYY-MM-DD.")
        fields["scheduled_for"] = iso_day
        if row["status"] in {"pending", "scheduled"} and iso_day and date.fromisoformat(iso_day) > date.today():
            fields["status"] = "scheduled"
        elif row["status"] in {"pending", "scheduled"}:
            fields["status"] = "pending"
    recipient_changed = False
    spoken = str(changes.get("recipient") or "").strip()
    if spoken and norm(spoken) not in {norm(row["party_name"]), norm(row["alias_label"] or "")}:
        match, options = resolve_alias(spoken, _load_aliases(conn))
        if options and match is None:
            claim_options = [_option_from_alias(alias, index) for index, alias in enumerate(options, start=1)]
            question = f'Which recipient should replace {row["party_name"]}? Reply with a number.\n' + "\n".join(
                item["label"] for item in claim_options
            )
            if fields:
                _save_payment(conn, payment_id, **fields)
            claim = _insert_claim(
                conn,
                kind="ambiguous_recipient",
                question=question,
                payment_id=payment_id,
                options=claim_options,
                draft={"op": "retarget"},
            )
            return _outcome(
                "awaiting_recipient",
                question,
                payment=_public_payment(_get_payment(conn, payment_id)),
                claim=claim,
            )
        if match is None:
            return _outcome(
                "clarification",
                f'I do not have an alias for "{spoken}". Add the alias first, then change this payment.',
            )
        fields["alias_id"] = match["id"]
        fields["party_name"] = match["display_name"]
        fields["phone"] = match.get("phone")
        fields["method"] = match.get("channel") or "mpesa"
        recipient_changed = True
    if not fields:
        return _outcome("clarification", "What should I change: the amount, the date, the purpose, or the recipient?")
    _save_payment(conn, payment_id, **fields)
    if recipient_changed or row["status"] == "awaiting_confirmation":
        claim = _open_confirmation(conn, payment_id, {"op": "correct", "source": source})
        return _outcome(
            "awaiting_confirmation",
            claim["question"],
            payment=_public_payment(_get_payment(conn, payment_id)),
            claim=claim,
        )
    payment = _public_payment(_get_payment(conn, payment_id))
    assert payment is not None
    return _outcome(
        "updated",
        f"Updated #{payment['id']} to {kes(payment['amount'])} for {payment['party_name']} ({payment['when_label']}).",
        payment=payment,
    )


def _period_from_text(text: str, explicit: object = None) -> str:
    if explicit in {"today", "week", "month"}:
        return str(explicit)
    lowered = text.lower()
    if any(word in lowered for word in ("month", "mwezi")):
        return "month"
    if any(word in lowered for word in ("week", "wiki")):
        return "week"
    return "today"


def _summary_text(period: str) -> dict[str, Any]:
    figures = dashboard(period)
    message = (
        f"{figures['label']}: money in {kes(figures['money_in'])}, "
        f"money out {kes(figures['money_out'])}, net {kes(figures['net'])}. "
        f"Upcoming payments {kes(figures['upcoming_out'])}."
    )
    return message


def _keyword_or_summary(transcript: str, period: str, kind: str) -> dict[str, Any]:
    message = _summary_text(period)
    if kind == "report":
        return _outcome("report", message + " The PDF is ready.", report_url=f"/api/reports/financial.pdf?period={period}")
    if kind == "pending":
        lists = list_payments()
        upcoming = lists["upcoming"]
        if not upcoming:
            return _outcome("summary", "There are no upcoming payments.")
        preview = ", ".join(f"{item['party_name']} {kes(item['amount'])}" for item in upcoming[:3])
        return _outcome("summary", f"You have {len(upcoming)} upcoming payments: {preview}.")
    return _outcome("summary", message)


def _unknown(command: dict[str, Any], transcript: str) -> dict[str, Any]:
    lowered = transcript.lower()
    if re.search(r"\b(pending|upcoming)\b", lowered):
        return _keyword_or_summary(transcript, "today", "pending")
    if re.search(r"\b(report|pdf)\b", lowered):
        return _keyword_or_summary(transcript, _period_from_text(transcript), "report")
    if re.search(r"\b(how much|made|spent|money in|money out|revenue|profit|sales)\b", lowered):
        return _keyword_or_summary(transcript, _period_from_text(transcript), "summary")
    if command.get("requires_clarification") and command.get("clarification_question"):
        return _outcome("clarification", str(command["clarification_question"]))
    feedback = str(command.get("user_feedback") or "").strip()
    return _outcome("info", feedback or "I can record a payment, save an alias, or read money in and money out.")


def apply_command(command: dict[str, Any], transcript: str, source: str = "text") -> dict[str, Any]:
    if not isinstance(command, dict):
        return _outcome("error", "The command was not a JSON object.")
    name = str(command.get("command") or "unknown").strip().lower()
    params = command.get("parameters") if isinstance(command.get("parameters"), dict) else {}
    transcript = (transcript or "").strip()
    logger.info("Applying command=%s source=%s", name, source)
    if name == "resolve_claim":
        return _resolve_from_command(params, source)
    if name == "summarize":
        return _keyword_or_summary(transcript, _period_from_text(transcript, params.get("period")), "summary")
    if name == "generate_report":
        return _keyword_or_summary(transcript, _period_from_text(transcript, params.get("period")), "report")
    if name == "list_payments":
        return _keyword_or_summary(transcript, "today", "pending")
    if name == "request_incoming_payment":
        return _begin_request_incoming(params)
    if name == "unknown":
        return _unknown(command, transcript)
    should_initiate = None
    with connection() as conn:
        if name == "schedule_payment":
            outcome = _begin_schedule(conn, params, transcript, source)
            if (
                str(_first(params, "when", "date", "scheduled_for") or "").strip().lower()
                in {"now", "immediately", "sasa", "right now", "today", "leo"}
                and outcome.get("status") == "awaiting_confirmation"
                and outcome.get("payment")
            ):
                should_initiate = int(outcome["payment"]["id"])
            else:
                should_initiate = None
            if should_initiate is None:
                return outcome
        if name == "record_incoming":
            return _begin_incoming(conn, params, transcript, source)
        if name == "add_alias":
            return _begin_alias(conn, params, source)
        if name == "cancel_payment":
            recipient = str(_first(params, "recipient", "party", "payment_id", "alias") or "").strip()
            return _cancel_rows(conn, _match_open_payments(conn, recipient), recipient, transcript, source)
        if name == "correct_payment":
            recipient = str(_first(params, "payment_id", "target", "party") or "").strip()
            if not recipient:
                recipient = str(_first(params, "recipient", "alias") or "").strip()
            return _correct_rows(conn, _match_open_payments(conn, recipient), params, transcript, source)
    if should_initiate is not None:
        return record_payment(should_initiate)
    return _unknown(command, transcript)


def _resolve_from_command(params: dict[str, Any], source: str) -> dict[str, Any]:
    action = str(params.get("decision") or params.get("action") or "").strip().lower()
    action = {"yes": "confirm", "confirm": "confirm", "no": "reject", "reject": "reject"}.get(action, action)
    claim_id = params.get("claim_id")
    if not claim_id:
        with connection() as conn:
            row = conn.execute(
                "SELECT id FROM claims WHERE status = 'open' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            claim_id = row["id"] if row else None
    if not claim_id:
        return _outcome("info", "There is no open question to answer.")
    if action not in {"confirm", "reject", "select", "phone", "amount", "recipient", "when"}:
        return _outcome("clarification", "Reply yes, no, or the option number.")
    try:
        return resolve_claim(
            int(claim_id),
            action,
            alias_id=params.get("alias_id"),
            payment_id=params.get("payment_id"),
            phone=params.get("phone"),
            amount=params.get("amount"),
            recipient=params.get("recipient"),
            when=params.get("when"),
            source=source,
        )
    except LookupError:
        return _outcome("error", "That question is no longer open.")


def try_followup(transcript: str, source: str = "text") -> Optional[dict[str, Any]]:
    text = (transcript or "").strip()
    if not text or NEW_COMMAND.search(text):
        return None
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM claims WHERE status = 'open' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        claim = _public_claim(row)
        payment = _public_payment(_get_payment(conn, row["payment_id"])) if row["payment_id"] else None
        decision = _interpret_reply(row, text)
    if decision is None:
        return _outcome(
            "clarification",
            "I still need an answer. " + claim["question"],
            payment=payment,
            claim=claim,
        )
    action = decision.pop("action")
    return resolve_claim(claim["id"], action, source=source, **decision)


def _is_yes(text: str) -> bool:
    cleaned = norm(text)
    if cleaned in YES_WORDS:
        return True
    parts = cleaned.split()
    return len(parts) == 2 and parts[0] in YES_WORDS and parts[1] == "please"


def _is_no(text: str) -> bool:
    cleaned = norm(text)
    if cleaned in NO_WORDS:
        return True
    return cleaned in {"no thanks", "cancel it", "dont", "do not"}


def _choice_index(text: str) -> Optional[int]:
    cleaned = norm(text)
    if cleaned in ORDINALS:
        return ORDINALS[cleaned]
    match = re.fullmatch(r"(?:option|number|no)?\s*([1-9])", cleaned)
    if match:
        return int(match.group(1))
    ordinal = re.fullmatch(r"(?:the\s+)?(first|second|third|fourth|fifth)(?:\s+one)?", cleaned)
    if ordinal:
        return ORDINALS[ordinal.group(1)]
    return None


def _interpret_reply(row: Any, text: str) -> Optional[dict[str, Any]]:
    kind = row["kind"]
    if kind == "confirm_recipient":
        if _is_yes(text):
            return {"action": "confirm"}
        if _is_no(text):
            return {"action": "reject"}
        return None
    if kind in {"ambiguous_recipient", "ambiguous_payment"}:
        try:
            options = json.loads(row["options_json"] or "[]")
        except json.JSONDecodeError:
            options = []
        index = _choice_index(text)
        if index and 1 <= index <= len(options):
            chosen = options[index - 1]
            if chosen.get("alias_id"):
                return {"action": "select", "alias_id": chosen["alias_id"]}
            if chosen.get("payment_id"):
                return {"action": "select", "payment_id": chosen["payment_id"]}
        reply = norm(text)
        hits = []
        for option in options:
            label = norm(option.get("label"))
            if reply and reply in label:
                hits.append(option)
        if len(hits) == 1:
            chosen = hits[0]
            if chosen.get("alias_id"):
                return {"action": "select", "alias_id": chosen["alias_id"]}
            if chosen.get("payment_id"):
                return {"action": "select", "payment_id": chosen["payment_id"]}
        return None
    if kind in {"unknown_recipient", "missing_phone"}:
        if _is_no(text):
            return {"action": "reject"}
        phone = normalize_phone(text)
        if phone:
            return {"action": "phone", "phone": phone}
        return None
    if kind == "missing_amount":
        amount = parse_amount(text)
        if amount:
            return {"action": "amount", "amount": amount}
        return None
    if kind == "missing_recipient":
        if _is_no(text):
            return {"action": "reject"}
        if len(norm(text)) >= 2:
            return {"action": "recipient", "recipient": text.strip()}
        return None
    if kind == "missing_when":
        state, _iso = parse_when(text)
        if state == "ok":
            return {"action": "when", "when": text.strip()}
        return None
    return None


def resolve_claim(
    claim_id: int,
    action: str,
    *,
    alias_id: Optional[int] = None,
    payment_id: Optional[int] = None,
    phone: Optional[str] = None,
    amount: Optional[int] = None,
    recipient: Optional[str] = None,
    when: Optional[str] = None,
    source: str = "text",
) -> dict[str, Any]:
    with connection() as conn:
        row = conn.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if row is None:
            raise LookupError(claim_id)
        if row["status"] != "open":
            return _outcome("info", "That question is already closed.")
        try:
            draft = json.loads(row["draft_json"] or "{}")
        except json.JSONDecodeError:
            draft = {}
        try:
            options = json.loads(row["options_json"] or "[]")
        except json.JSONDecodeError:
            options = []

        if action == "reject":
            _close_claim(conn, claim_id, {"action": "reject"})
            if row["payment_id"]:
                _save_payment(conn, row["payment_id"], status="cancelled")
                _close_payment_claims(conn, row["payment_id"], {"action": "reject"})
                payment = _public_payment(_get_payment(conn, row["payment_id"]))
                return _outcome("cancelled", "Cancelled. Nothing was sent.", payment=payment)
            return _outcome("cancelled", "Cancelled. I did not save that request.")

        if action == "confirm":
            if row["kind"] != "confirm_recipient" or not row["payment_id"]:
                return _outcome("clarification", row["question"], claim=_public_claim(row))
            return _finish_confirmed(conn, int(row["payment_id"]))

        if action == "select" and alias_id is not None:
            allowed = {int(item["alias_id"]) for item in options if item.get("alias_id") is not None}
            if int(alias_id) not in allowed:
                return _outcome("clarification", "Pick one of the listed recipients. " + row["question"], claim=_public_claim(row))
            alias = conn.execute("SELECT * FROM aliases WHERE id = ?", (int(alias_id),)).fetchone()
            if alias is None:
                return _outcome("error", "That alias is no longer available.")
            if draft.get("op") == "record_incoming" and row["payment_id"]:
                payment_row = _get_payment(conn, row["payment_id"])
                return _complete_incoming(
                    conn,
                    amount=int(payment_row["amount"]),
                    party_name=alias["display_name"],
                    alias_id=alias["id"],
                    phone=alias["phone"],
                    method=draft.get("method") or payment_row["method"] or "M-Pesa",
                    purpose=draft.get("purpose") or payment_row["purpose"] or "",
                    source=source,
                    transcript=payment_row["transcript"] or "",
                    payment_id=int(row["payment_id"]),
                )
            if not row["payment_id"]:
                return _outcome("error", "There is no payment attached to that question.")
            _save_payment(
                conn,
                row["payment_id"],
                alias_id=alias["id"],
                party_name=alias["display_name"],
                phone=alias["phone"],
                method=alias["channel"] or "mpesa",
            )
            claim = _open_confirmation(conn, int(row["payment_id"]), draft)
            return _outcome(
                "awaiting_confirmation",
                claim["question"],
                payment=_public_payment(_get_payment(conn, row["payment_id"])),
                claim=claim,
            )

        if action == "select" and payment_id is not None:
            allowed = {int(item["payment_id"]) for item in options if item.get("payment_id") is not None}
            if int(payment_id) not in allowed:
                return _outcome("clarification", "Pick one of the listed payments. " + row["question"], claim=_public_claim(row))
            _close_claim(conn, claim_id, {"action": "select", "payment_id": int(payment_id)})
            if draft.get("op") == "cancel":
                return _cancel_rows(conn, [_get_payment(conn, int(payment_id))], "", "", source)
            changes = draft.get("changes") or {}
            return _apply_correction(conn, int(payment_id), changes, source)

        if action == "phone":
            number = normalize_phone(phone)
            if not number:
                return _outcome("clarification", "Reply with a Kenyan phone number, starting with 07 or 254.", claim=_public_claim(row))
            if draft.get("op") == "add_alias":
                _close_claim(conn, claim_id, {"action": "phone"})
                return _create_alias(conn, draft.get("alias") or "", draft.get("name") or "", number, draft.get("channel") or "mpesa")
            if not row["payment_id"]:
                return _outcome("error", "There is no payment to attach that number to.")
            payment_row = _get_payment(conn, row["payment_id"])
            display = payment_row["party_name"]
            key = norm(display) or f"contact {number[-4:]}"
            existing = conn.execute("SELECT * FROM aliases WHERE alias = ?", (key,)).fetchone()
            if existing:
                alias_id_value = existing["id"]
                display = existing["display_name"]
            else:
                cur = conn.execute(
                    "INSERT INTO aliases (alias, display_name, phone, channel, created_at) VALUES (?,?,?,?,?)",
                    (key, display, number, "mpesa", now_stamp()),
                )
                alias_id_value = cur.lastrowid
            _save_payment(
                conn,
                row["payment_id"],
                alias_id=alias_id_value,
                party_name=display,
                phone=number,
                method="mpesa",
            )
            claim = _open_confirmation(conn, int(row["payment_id"]), draft)
            return _outcome(
                "awaiting_confirmation",
                f"Saved {display} as {key}. {claim['question']}",
                payment=_public_payment(_get_payment(conn, row["payment_id"])),
                claim=claim,
            )

        if action == "amount":
            parsed = parse_amount(amount)
            problem = _amount_problem(parsed)
            if problem:
                return _outcome("clarification", problem, claim=_public_claim(row))
            draft["amount"] = parsed
            _close_claim(conn, claim_id, {"action": "amount"})
            return _continue_schedule(conn, draft)

        if action == "recipient":
            draft["recipient"] = str(recipient or "").strip()
            _close_claim(conn, claim_id, {"action": "recipient"})
            return _continue_schedule(conn, draft)

        if action == "when":
            draft["when_raw"] = when
            _close_claim(conn, claim_id, {"action": "when"})
            return _continue_schedule(conn, draft)

        return _outcome("clarification", row["question"], claim=_public_claim(row))


def list_aliases() -> list[dict[str, Any]]:
    with connection() as conn:
        return _load_aliases(conn)


def create_alias(alias: str, display_name: str, phone: str, channel: str = "mpesa") -> dict[str, Any]:
    with connection() as conn:
        result = _create_alias(conn, alias, display_name or alias, phone, channel)
    if result["status"] == "error":
        return result
    if result["status"] != "saved_alias":
        return result
    saved = None
    with connection() as conn:
        row = conn.execute("SELECT * FROM aliases WHERE alias = ?", (norm(alias),)).fetchone()
        saved = _public_alias(row) if row else None
    result["alias"] = saved
    return result


def delete_alias(alias_id: int) -> None:
    with connection() as conn:
        row = conn.execute("SELECT id FROM aliases WHERE id = ?", (alias_id,)).fetchone()
        if row is None:
            raise LookupError(alias_id)
        conn.execute("DELETE FROM aliases WHERE id = ?", (alias_id,))


def list_claims(status: str = "open") -> list[dict[str, Any]]:
    with connection() as conn:
        if status == "all":
            rows = conn.execute("SELECT * FROM claims ORDER BY id DESC LIMIT 50").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM claims WHERE status = ? ORDER BY id DESC LIMIT 50",
                (status,),
            ).fetchall()
        return [_public_claim(row) for row in rows]


def list_payments() -> dict[str, Any]:
    with connection() as conn:
        upcoming_rows = conn.execute(
            f"""
            SELECT p.*, a.alias AS alias_label, a.phone AS alias_phone
            FROM payments p LEFT JOIN aliases a ON a.id = p.alias_id
            WHERE p.status IN ({",".join("?" for _ in UPCOMING_STATUSES)})
            ORDER BY COALESCE(p.scheduled_for, p.created_at), p.id
            """,
            UPCOMING_STATUSES,
        ).fetchall()
        history_rows = conn.execute(
            f"""
            SELECT p.*, a.alias AS alias_label
            FROM payments p LEFT JOIN aliases a ON a.id = p.alias_id
            WHERE p.status IN ({",".join("?" for _ in HISTORY_STATUSES)})
            ORDER BY p.updated_at DESC, p.id DESC
            LIMIT 30
            """,
            HISTORY_STATUSES,
        ).fetchall()
        claims = conn.execute(
            "SELECT * FROM claims WHERE status = 'open' ORDER BY id DESC"
        ).fetchall()
        return {
            "upcoming": [_public_payment(row) for row in upcoming_rows],
            "history": [_public_payment(row) for row in history_rows],
            "claims": [_public_claim(row) for row in claims],
        }


def cancel_payment(payment_id: int) -> dict[str, Any]:
    with connection() as conn:
        row = _get_payment(conn, payment_id)
        if row is None:
            raise LookupError(payment_id)
        if row["status"] not in EDITABLE:
            return _outcome("error", "That payment can no longer be cancelled.")
        return _cancel_rows(conn, [row], "", "", "ui")


def update_payment(payment_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    changes = {
        "amount": parse_amount(fields.get("amount")) if fields.get("amount") not in (None, "") else None,
        "purpose": fields.get("purpose"),
        "when_raw": fields.get("scheduled_for"),
        "recipient": None,
    }
    with connection() as conn:
        row = _get_payment(conn, payment_id)
        if row is None:
            raise LookupError(payment_id)
        if fields.get("alias_id") not in (None, ""):
            alias = conn.execute("SELECT * FROM aliases WHERE id = ?", (int(fields["alias_id"]),)).fetchone()
            if alias is None:
                return _outcome("error", "Choose a saved alias.")
            if alias["id"] != row["alias_id"]:
                changes["recipient"] = alias["alias"]
        if fields.get("scheduled_for") == "":
            changes["when_raw"] = "now"
        return _apply_correction(conn, payment_id, changes, "ui")


def _begin_request_incoming(params: dict[str, Any]) -> dict[str, Any]:
    party = str(_first(params, "party", "payer", "recipient", "name", "from", "from_") or "").strip()
    amount = _first(params, "amount", "value")
    phone = _first(params, "phone", "msisdn", "number")

    if party:
        with connection() as conn:
            match, options = resolve_alias(party, _load_aliases(conn))
        if match:
            party = match["display_name"]
            if not phone:
                phone = match.get("phone")
        elif options:
            return _outcome(
                "clarification",
                f'Multiple customers match "{party}". Add a phone number or choose a more specific customer name.',
            )

    if not party and not phone:
        return _outcome("clarification", "Which customer should I request payment from?")
    if parse_amount(amount) is None:
        return _outcome("clarification", "How much should I request?")

    if not phone:
        return _outcome(
            "clarification",
            f'Add a phone number for {party or "the customer"} before I send the M-Pesa STK push.',
        )

    note = str(_first(params, "purpose", "reason", "memo", "note") or "").strip()
    return request_incoming_payment(party or "Customer", phone, amount, note)


def request_incoming_payment(party: str, phone: object, amount: object, note: str = "") -> dict[str, Any]:
    parsed = parse_amount(amount)
    problem = _amount_problem(parsed)
    if problem or parsed is None:
        return _outcome("error", problem or "Enter an amount greater than zero.")

    normalized_phone = normalize_phone(phone)
    if not normalized_phone:
        return _outcome("error", "Enter a valid Kenyan customer phone number, starting with 07 or 254.")
    if not payhero_authorization():
        return _outcome(
            "error",
            "PayHero is not configured. Add PAYHERO_API_USERNAME and PAYHERO_API_PASSWORD "
            "(or PAYHERO_AUTH_TOKEN) to .env.",
        )
    channel_id = os.getenv("PAYHERO_CHANNEL_ID", "").strip()
    if not channel_id:
        return _outcome("error", "PayHero is not configured. Add PAYHERO_CHANNEL_ID to .env.")
    try:
        int(channel_id)
    except ValueError:
        return _outcome("error", "PAYHERO_CHANNEL_ID must be a numeric channel ID.")

    party_name = str(party or "").strip() or "Customer"
    with connection() as conn:
        payment_id = _insert_payment(
            conn,
            direction="in",
            amount=parsed,
            party_name=party_name,
            phone=normalized_phone,
            purpose=note.strip(),
            status="pending",
            source="payhero",
            transcript="",
            method="M-Pesa",
        )
    return record_payment(payment_id)


def record_payment(payment_id: int) -> dict[str, Any]:
    with connection() as conn:
        row = _get_payment(conn, payment_id)
        if row is None:
            raise LookupError(payment_id)
        if row["status"] not in {"pending", "scheduled"}:
            return _outcome("error", "That payment can no longer be initiated.")

        authorization = payhero_authorization()
        channel_id = os.getenv("PAYHERO_CHANNEL_ID", "").strip()
        callback_url = os.getenv("PAYHERO_CALLBACK_URL", "").strip()
        if not authorization:
            return _outcome(
                "error",
                "PayHero is not configured. Add PAYHERO_API_USERNAME and PAYHERO_API_PASSWORD "
                "(or PAYHERO_AUTH_TOKEN) to .env.",
            )
        if not channel_id:
            return _outcome("error", "PayHero is not configured. Add PAYHERO_CHANNEL_ID to .env.")
        try:
            channel = int(channel_id)
        except ValueError:
            return _outcome("error", "PAYHERO_CHANNEL_ID must be a numeric channel ID.")

        phone = normalize_phone(row["phone"] or row["alias_phone"])
        if not phone:
            return _outcome("error", f"Add a valid Kenyan phone number for {row['party_name']} before paying.")

        base_url = os.getenv("PAYHERO_API_BASE_URL", "https://backend.payhero.co.ke").strip().rstrip("/")
        if base_url.endswith("/api/v2"):
            base_url = base_url[:-len("/api/v2")]
        payment_endpoint = f"{base_url}/api/v2/payments"
        provider_name = os.getenv("PAYHERO_PROVIDER", "m-pesa").strip() or "m-pesa"
        payload: dict[str, Any] = {
            "amount": int(row["amount"]),
            "phone_number": phone,
            "channel_id": channel,
            "provider": provider_name,
            "external_reference": f"voicedesk-payment-{payment_id}",
            "customer_name": row["party_name"],
        }
        if callback_url:
            payload["callback_url"] = callback_url
        credential_id = os.getenv("PAYHERO_CREDENTIAL_ID", "").strip()
        if credential_id:
            payload["credential_id"] = credential_id
        try:
            timeout_seconds = int(os.getenv("PAYHERO_REQUEST_TIMEOUT_SECONDS", "20").strip())
            if timeout_seconds <= 0:
                timeout_seconds = 20
        except ValueError:
            timeout_seconds = 20

        req = url_request.Request(
            payment_endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": authorization,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with url_request.urlopen(req, timeout=timeout_seconds) as response:
                raw = response.read().decode("utf-8")
                provider = json.loads(raw or "{}")
        except url_error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                detail = json.loads(raw)
            except json.JSONDecodeError:
                detail = {"message": raw or exc.reason}
            message = detail.get("message") or detail.get("error") or f"PayHero rejected the request ({exc.code})."
            _save_payment(conn, payment_id, status="cancelled")
            return _outcome("error", str(message))
        except (url_error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            logger.exception("PayHero payment initiation failed")
            return _outcome("error", f"Could not reach PayHero: {exc}")

        payment = _public_payment(_get_payment(conn, payment_id))
        provider_status = provider.get("status")
        provider_message = provider.get("message") or "M-Pesa STK push sent. Waiting for confirmation."
        if provider_status is False:
            _save_payment(conn, payment_id, status="cancelled")
            return _outcome("error", str(provider_message))
        return _outcome(
            "processing",
            str(provider_message),
            payment=payment,
        )


def handle_payhero_callback(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    external_reference = str(
        data.get("ExternalReference")
        or data.get("external_reference")
        or payload.get("external_reference")
        or ""
    )
    prefix = "voicedesk-payment-"
    if not external_reference.startswith(prefix):
        return _outcome("ignored", "Callback did not reference a VoiceDesk payment.")
    try:
        payment_id = int(external_reference.removeprefix(prefix))
    except ValueError:
        return _outcome("ignored", "Callback contained an invalid payment reference.")

    status = str(data.get("Status") or data.get("status") or "").strip().lower()
    result_code = data.get("ResultCode")
    if result_code is not None:
        success = str(result_code) == "0"
    elif status in {"success", "successful", "completed"}:
        success = True
    elif status in {"queued", "pending", "processing"}:
        success = None
    elif payload.get("success") is True:
        success = True
    else:
        success = False

    with connection() as conn:
        row = _get_payment(conn, payment_id)
        if row is None:
            return _outcome("ignored", "Payment not found.")
        if row["status"] == "completed":
            return _outcome("recorded", "Payment callback was already recorded.")
        if success is None:
            return _outcome("processing", "PayHero has queued the payment and is waiting for confirmation.")

        if success:
            _save_payment(conn, payment_id, status="completed", method="M-Pesa")
            _close_payment_claims(conn, payment_id, {"action": "payhero_success"})
            _insert_ledger(
                conn,
                direction=str(row["direction"] or "out"),
                amount=int(row["amount"]),
                party_name=row["party_name"],
                method="M-Pesa",
                payment_id=payment_id,
                source="payhero",
                note=row["purpose"] or "Paid with PayHero",
                occurred_on=date.today().isoformat(),
            )
            return _outcome("recorded", "PayHero confirmed the payment.")

        _save_payment(conn, payment_id, status="cancelled")
        _close_payment_claims(conn, payment_id, {"action": "payhero_failed"})
        return _outcome("cancelled", "PayHero reported that the payment failed or was cancelled.")


def record_receipt(party: str, amount: object, method: str = "M-Pesa", note: str = "", source: str = "payhero_demo") -> dict[str, Any]:
    parsed = parse_amount(amount)
    problem = _amount_problem(parsed)
    if problem or parsed is None:
        return _outcome("error", problem or "Enter an amount greater than zero.")
    name = (party or "").strip() or "PayHero receipt"
    with connection() as conn:
        return _complete_incoming(
            conn,
            amount=parsed,
            party_name=name,
            alias_id=None,
            phone=None,
            method=method or "M-Pesa",
            purpose=note,
            source=source,
            transcript="",
            payment_id=None,
        )


def dashboard(period: str) -> dict[str, Any]:
    if period not in {"today", "week", "month"}:
        period = "today"
    today = date.today()
    start = {"today": today, "week": today - timedelta(days=6), "month": today - timedelta(days=29)}[period]
    labels = {"today": "Today", "week": "Last 7 days", "month": "Last 30 days"}
    with connection() as conn:
        rows = conn.execute(
            "SELECT direction, amount, occurred_on FROM ledger WHERE occurred_on >= ? AND occurred_on <= ?",
            (start.isoformat(), today.isoformat()),
        ).fetchall()
        money_in = sum(row["amount"] for row in rows if row["direction"] == "in")
        money_out = sum(row["amount"] for row in rows if row["direction"] == "out")
        upcoming = conn.execute(
            f"""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM payments
            WHERE direction = 'out' AND status IN ({",".join("?" for _ in UPCOMING_STATUSES)})
            """,
            UPCOMING_STATUSES,
        ).fetchone()["total"]
        recent_rows = conn.execute(
            """
            SELECT direction, amount, party_name, method, occurred_on, source
            FROM ledger
            ORDER BY occurred_on DESC, id DESC
            LIMIT 8
            """
        ).fetchall()
        series = []
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            day_rows = conn.execute(
                "SELECT direction, amount FROM ledger WHERE occurred_on = ?",
                (day.isoformat(),),
            ).fetchall()
            series.append(
                {
                    "day": day.strftime("%a"),
                    "date": day.isoformat(),
                    "money_in": sum(item["amount"] for item in day_rows if item["direction"] == "in"),
                    "money_out": sum(item["amount"] for item in day_rows if item["direction"] == "out"),
                }
            )
        open_claims = conn.execute("SELECT COUNT(*) AS n FROM claims WHERE status = 'open'").fetchone()["n"]
    return {
        "business": BUSINESS,
        "period": period,
        "label": labels[period],
        "money_in": money_in,
        "money_out": money_out,
        "net": money_in - money_out,
        "upcoming_out": upcoming,
        "series": series,
        "recent": [dict(row) for row in recent_rows],
        "open_claims": open_claims,
        "payhero_connected": False,
    }


def interpreter_context() -> str:
    with connection() as conn:
        aliases = _load_aliases(conn)
        claims = conn.execute(
            "SELECT id, kind, question FROM claims WHERE status = 'open' ORDER BY id DESC LIMIT 5"
        ).fetchall()
    alias_lines = [
        f"- {item['alias']}: {item['display_name']}, phone {item['phone'] or 'unknown'}, {item['channel']}"
        for item in aliases
    ] or ["- none saved"]
    claim_lines = [f"- claim {row['id']} ({row['kind']}): {row['question']}" for row in claims] or ["- none"]
    return (
        "KNOWN RECIPIENT ALIASES (use the spoken name in parameters.recipient; do not guess when several could match):\n"
        + "\n".join(alias_lines)
        + "\n\nOPEN QUESTIONS (if the transcript is clearly answering one, use command resolve_claim):\n"
        + "\n".join(claim_lines)
    )
