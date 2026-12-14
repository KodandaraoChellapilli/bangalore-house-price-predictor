import importlib
import sys
import uuid
from pathlib import Path


def _load_app():
    server_path = Path(__file__).resolve().parent.parent / "server"
    if str(server_path) not in sys.path:
        sys.path.insert(0, str(server_path))
    module = importlib.import_module("server")
    return module.app


def test_health_endpoint():
    app = _load_app()
    with app.test_client() as client:
        response = client.get("/health")
        assert response.status_code == 200
        payload = response.get_json()
        assert payload["status"] == "ok"


def test_model_info_endpoint():
    app = _load_app()
    with app.test_client() as client:
        response = client.get("/model/info")
        assert response.status_code == 200
        payload = response.get_json()
        assert "model" in payload
        assert "feature_schema" in payload


def test_predict_valid_request():
    app = _load_app()
    with app.test_client() as client:
        response = client.post(
            "/predict",
            json={
                "total_sqft": 1200,
                "bhk": 2,
                "bath": 2,
                "location": "whitefield",
            },
        )
        assert response.status_code == 200
        payload = response.get_json()
        assert isinstance(payload["predicted_price"], float)
        assert payload["currency"] == "INR"
        assert "model_version" in payload


def test_predict_invalid_request_missing_fields():
    app = _load_app()
    with app.test_client() as client:
        response = client.post("/predict", json={"total_sqft": 1200})
        assert response.status_code == 400
        payload = response.get_json()
        assert payload["error"] == "validation_error"


def test_predict_invalid_request_bad_types():
    app = _load_app()
    with app.test_client() as client:
        response = client.post(
            "/predict",
            json={"total_sqft": "bad", "bhk": 2, "bath": 2, "location": "whitefield"},
        )
        assert response.status_code == 400


def test_legacy_predict_endpoint_compatibility():
    app = _load_app()
    with app.test_client() as client:
        response = client.post(
            "/predict_home_price",
            json={
                "total_sqft": 1100,
                "bhk": 2,
                "bath": 2,
                "location": "indira nagar",
            },
        )
        assert response.status_code == 200
        payload = response.get_json()
        assert "estimated_price" in payload


def test_billing_plans_endpoint():
    app = _load_app()
    with app.test_client() as client:
        response = client.get("/billing/plans")
        assert response.status_code == 200
        payload = response.get_json()
        assert "plans" in payload
        assert isinstance(payload["plans"], list)


def test_billing_config_endpoint():
    app = _load_app()
    with app.test_client() as client:
        response = client.get("/billing/config")
        assert response.status_code == 200
        payload = response.get_json()
        assert "stripe_mode" in payload
        assert "developer_testing_enabled" in payload


def test_billing_history_requires_auth():
    app = _load_app()
    with app.test_client() as client:
        response = client.get("/billing/history")
        assert response.status_code == 401
        payload = response.get_json()
        assert payload["error"] == "unauthorized"


def test_auth_register_login_and_simulated_checkout_flow():
    app = _load_app()
    with app.test_client() as client:
        email = f"estateiq-test-{uuid.uuid4().hex[:8]}@example.com"
        password = "VerySafe123"

        register = client.post("/auth/register", json={"email": email, "password": password})
        assert register.status_code == 200
        register_payload = register.get_json()
        token = register_payload["token"]
        assert token

        login = client.post("/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200
        login_payload = login.get_json()
        assert login_payload["token"]

        checkout = client.post(
            "/billing/checkout-session",
            json={"plan_id": "pro"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert checkout.status_code == 200
        checkout_payload = checkout.get_json()
        assert checkout_payload["mode"] == "test"
        assert checkout_payload["session_id"]

        webhook = client.post(
            "/billing/webhook",
            json={"session_id": checkout_payload["session_id"], "status": "succeeded"},
        )
        assert webhook.status_code == 200

        history = client.get("/billing/history", headers={"Authorization": f"Bearer {token}"})
        assert history.status_code == 200
        history_payload = history.get_json()
        assert "history" in history_payload
        assert "subscription" in history_payload

        cancel = client.post(
            "/billing/subscription/cancel",
            json={"immediate": False},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert cancel.status_code == 200
        cancel_payload = cancel.get_json()
        assert cancel_payload["updated"] is True

        free_checkout = client.post(
            "/billing/checkout-session",
            json={"plan_id": "free"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert free_checkout.status_code == 200
        free_payload = free_checkout.get_json()
        assert free_payload["status"] == "activated"


def test_ai_chat_fallback_response():
    app = _load_app()
    with app.test_client() as client:
        response = client.post("/ai/chat", json={"query": "Where should I invest in Bangalore?"})
        assert response.status_code == 200
        payload = response.get_json()
        assert "reply" in payload
        assert payload["reply"]
        assert payload["mode"] in {"fallback", "openai", "gemini"}
