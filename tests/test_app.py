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
    assert response.json["payments_enabled"] is False


def test_process_text_rejects_empty_without_gemini_call():
    response = app.test_client().post("/api/process-text", json={"transcript": "  "})
    assert response.status_code in (400, 503)


def test_favicon_is_served():
    response = app.test_client().get("/static/favicon.svg")
    assert response.status_code == 200
