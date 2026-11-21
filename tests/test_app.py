from app import CommandPayload, app
from app import _local_text_command
from payments.service import payhero_authorization


def test_home_page_loads():
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"VoiceDesk" in response.data
    assert b"Payments" in response.data
    assert b"Assistant" in response.data


def test_health_does_not_expose_key():
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert b"GEMINI_API_KEY" not in response.data
    assert response.json["payments_enabled"] is True


def test_process_text_rejects_empty_without_gemini_call():
    response = app.test_client().post("/api/process-text", json={"transcript": "  "})
    assert response.status_code in (400, 503)


def test_favicon_is_served():
    response = app.test_client().get("/static/favicon.svg")
    assert response.status_code == 200


def test_assistant_and_settings_routes_load():
    client = app.test_client()
    assert client.get("/assistant").status_code == 200
    assert client.get("/settings").status_code == 200


def test_aliases_api_is_available():
    response = app.test_client().get("/api/aliases")
    assert response.status_code == 200
    assert isinstance(response.json["aliases"], list)


def test_payhero_callback_endpoint_accepts_unknown_reference():
    response = app.test_client().post(
        "/api/payments/payhero/callback",
        json={"external_reference": "other-payment", "success": True},
    )
    assert response.status_code == 200
    assert response.json["status"] == "ignored"


def test_payhero_meta_reports_configuration_separately():
    response = app.test_client().get("/api/meta")
    assert response.status_code == 200
    assert "payhero_connected" in response.json
    assert "payhero_channel_configured" in response.json
    assert "payhero_callback_configured" in response.json
    assert "payhero_api_configured" in response.json


def test_receive_payhero_requires_phone_and_amount():
    response = app.test_client().post(
        "/api/payments/receive/payhero",
        json={"party": "Test customer", "phone": "", "amount": ""},
    )
    assert response.status_code == 422
    assert response.json["status"] == "error"


def test_local_agent_recognizes_request_payment_command():
    command = _local_text_command("Request 5000 from Otieno Hardware")
    assert command.command == "request_incoming_payment"
    assert command.parameters.party == "otieno hardware"
    assert command.parameters.amount == "5000"


def test_agent_payment_command_requires_recipient_and_amount():
    response = app.test_client().post(
        "/api/process-text",
        json={"transcript": "pay Kisumu Dairy 16800 now"},
    )
    assert response.status_code == 200
    assert response.json["command"]["command"] == "schedule_payment"
    assert response.json["command"]["parameters"]["recipient"]
    assert response.json["command"]["parameters"]["amount"] == "16800"
    assert response.json["command"]["parameters"]["when"] == "now"


def test_payhero_supports_username_password_basic_auth(monkeypatch):
    monkeypatch.setenv("PAYHERO_API_USERNAME", "merchant")
    monkeypatch.setenv("PAYHERO_API_PASSWORD", "secret")
    monkeypatch.delenv("PAYHERO_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("PAYHERO_API_KEY", raising=False)
    assert payhero_authorization() == "Basic bWVyY2hhbnQ6c2VjcmV0"


def test_payhero_supports_copied_basic_auth_token(monkeypatch):
    monkeypatch.delenv("PAYHERO_API_USERNAME", raising=False)
    monkeypatch.delenv("PAYHERO_API_PASSWORD", raising=False)
    monkeypatch.setenv("PAYHERO_AUTH_TOKEN", "Basic bWVyY2hhbnQ6c2VjcmV0")
    assert payhero_authorization() == "Basic bWVyY2hhbnQ6c2VjcmV0"


def test_payhero_explicit_token_takes_priority(monkeypatch):
    monkeypatch.setenv("PAYHERO_AUTH_TOKEN", "Basic ZXhwbGljaXQtdG9rZW4=")
    monkeypatch.setenv("PAYHERO_API_USERNAME", "wrong-username")
    monkeypatch.setenv("PAYHERO_API_PASSWORD", "wrong-password")
    assert payhero_authorization() == "Basic ZXhwbGljaXQtdG9rZW4="


def test_gemini_command_schema_has_no_dynamic_properties():
    schema = CommandPayload.model_json_schema()

    def find_dynamic_properties(node):
        if isinstance(node, dict):
            assert "additionalProperties" not in node
            for value in node.values():
                find_dynamic_properties(value)
        elif isinstance(node, list):
            for value in node:
                find_dynamic_properties(value)

    find_dynamic_properties(schema)


def test_text_command_pipeline_works_without_gemini():
    response = app.test_client().post("/api/process-text", json={"transcript": "show my pending payments"})
    assert response.status_code == 200
    assert response.json["command"]["command"] == "list_payments"
    assert "outcome" in response.json
    assert response.json["models"]["command_processing"] == "local"


def test_financial_pdf_export():
    response = app.test_client().get("/api/reports/financial.pdf?period=month")
    assert response.status_code == 200
    assert response.content_type == "application/pdf"
    assert response.data.startswith(b"%PDF")
