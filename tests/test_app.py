from app import app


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
