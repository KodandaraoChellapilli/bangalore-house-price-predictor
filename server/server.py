from __future__ import annotations

import logging
import os
import time
import uuid
from hashlib import sha256
from datetime import datetime, timezone

from flask import Flask, Response, g, has_request_context, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
import requests

import util
from business_store import BusinessStore
from monitoring import MonitoringStore
from schemas import parse_prediction_payload

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def configure_logging() -> None:
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s",
    )


class RequestContextFilter(logging.Filter):
    def filter(self, record):
        if has_request_context():
            record.request_id = getattr(g, "request_id", "-")
        else:
            record.request_id = "-"
        return True


configure_logging()
for handler in logging.getLogger().handlers:
    handler.addFilter(RequestContextFilter())
LOGGER = logging.getLogger("estateiq.server")

# Configure CORS from env for production frontends.
raw_cors_origins = os.environ.get("CORS_ORIGINS", "*").strip()
if raw_cors_origins == "*":
    CORS(app)
else:
    origins = [origin.strip() for origin in raw_cors_origins.split(",") if origin.strip()]
    CORS(app, resources={r"/*": {"origins": origins}})

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[os.environ.get("RATE_LIMIT", "120 per hour")],
    storage_uri=os.environ.get("RATE_LIMIT_STORAGE_URI", "memory://"),
)

monitoring_store = MonitoringStore(data_dir=(util.BASE_DIR / "server" / "monitoring_data"))
business_store = BusinessStore(db_path=(util.BASE_DIR / "server" / "estateiq.duckdb"))

# Load model artifacts once when the worker starts.
try:
    util.load_saved_artifacts()
except Exception:
    LOGGER.exception("artifact_warmup_failed")

AB_TESTING_ENABLED = os.environ.get("AB_TESTING_ENABLED", "0") == "1"
AB_CHALLENGER_PERCENT = float(os.environ.get("AB_CHALLENGER_PERCENT", "10"))
APP_SECRET = os.environ.get("APP_SECRET_KEY", "estateiq-dev-secret")
TOKEN_TTL_SECONDS = int(os.environ.get("AUTH_TOKEN_TTL_SECONDS", "604800"))
serializer = URLSafeTimedSerializer(APP_SECRET)
DEV_TESTING_MODE = os.environ.get("DEV_TESTING_MODE", "0") == "1"


@app.before_request
def _before_request():
    g.request_started_at = time.perf_counter()
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))


@app.after_request
def _after_request(response):
    duration_ms = (time.perf_counter() - g.request_started_at) * 1000
    monitoring_store.record_request(duration_ms=duration_ms, status_code=response.status_code)
    response.headers["X-Request-ID"] = g.request_id
    response.headers["X-Response-Time-MS"] = f"{duration_ms:.2f}"
    LOGGER.info(
        "request_complete method=%s path=%s status=%s duration_ms=%.2f",
        request.method,
        request.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.errorhandler(429)
def handle_rate_limit(error):
    return jsonify({"error": "rate_limit_exceeded", "message": str(error.description)}), 429


@app.errorhandler(500)
def handle_internal_error(_error):
    LOGGER.exception("unhandled_internal_error")
    return jsonify({"error": "internal_server_error", "message": "Unexpected server error."}), 500


@app.get("/")
def index():
    return jsonify(
        {
            "status": "ok",
            "service": "EstateIQ Prediction API",
            "endpoints": [
                "/health",
                "/model/info",
                "/predict",
                "/get_location_names",
                "/monitoring/summary",
                "/monitoring/drift",
                "/openapi.json",
            ],
        }
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok", "timestamp_utc": datetime.now(timezone.utc).isoformat()})


@app.get("/model/info")
def model_info():
    info = util.get_model_info()
    schema = util.get_feature_schema()
    variants = util.get_available_model_variants()
    return jsonify(
        {
            "model": info,
            "feature_schema": schema,
            "ab_testing": {
                "enabled": AB_TESTING_ENABLED,
                "challenger_percent": AB_CHALLENGER_PERCENT,
                "available_variants": variants,
            },
        }
    )


@app.get("/monitoring/summary")
def monitoring_summary():
    summary = monitoring_store.summary()
    summary["model_version"] = util.get_model_info().get("model_version", "unknown")
    return jsonify(summary)


@app.get("/monitoring/drift")
def monitoring_drift():
    model_info_payload = util.get_model_info()
    training_feature_stats = model_info_payload.get("feature_stats", {})
    report = monitoring_store.drift_report(training_feature_stats=training_feature_stats)
    report["model_version"] = model_info_payload.get("model_version", "unknown")
    report["note"] = "Drift compares incoming feature distributions against training distribution proxies. This is input drift, not model performance."
    return jsonify(report)


@app.get("/get_location_names")
def get_location_names():
    return jsonify({"locations": util.get_location_names()})


def _parse_payload():
    payload = request.get_json(silent=True) or {}
    if not payload:
        payload = request.form.to_dict()
    return payload


def _issue_token(user_id: str, email: str, role: str) -> str:
    return serializer.dumps({"user_id": user_id, "email": email, "role": role})


def _current_user(required: bool = True):
    auth_header = request.headers.get("Authorization", "").strip()
    if not auth_header.startswith("Bearer "):
        if required:
            raise ValueError("Missing Bearer token")
        return None
    token = auth_header.split(" ", 1)[1].strip()
    try:
        payload = serializer.loads(token, max_age=TOKEN_TTL_SECONDS)
        return payload
    except SignatureExpired as exc:
        raise ValueError("Token expired") from exc
    except BadSignature as exc:
        raise ValueError("Invalid token") from exc


def _stripe_mode() -> str:
    stripe_secret = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    if not stripe_secret:
        return "simulated"
    if stripe_secret.startswith("sk_test"):
        return "test"
    return "live"


def _is_dev_testing_enabled() -> bool:
    env_name = os.environ.get("ENVIRONMENT", "").strip().lower()
    flask_debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    return DEV_TESTING_MODE or flask_debug or env_name in {"dev", "development", "local", "staging"}


def _select_model_variant(request_id: str) -> str:
    variants = util.get_available_model_variants()
    has_challenger = "challenger" in variants
    if not AB_TESTING_ENABLED or not has_challenger:
        return "primary"
    bucket = int(sha256(request_id.encode("utf-8")).hexdigest()[:8], 16) % 100
    return "challenger" if bucket < AB_CHALLENGER_PERCENT else "primary"


def _predict_response(payload):
    try:
        validated = parse_prediction_payload(payload)
    except ValueError as exc:
        monitoring_store.record_invalid_input()
        return (
            jsonify({"error": "validation_error", "message": "Invalid prediction input", "details": exc.args[0]}),
            400,
        )

    variant = _select_model_variant(g.request_id)
    inference_started = time.perf_counter()
    estimated_price = util.predict_price_for_variant(
        variant=variant,
        location=validated.location,
        sqft=validated.total_sqft,
        bhk=validated.bhk,
        bath=validated.bath,
    )
    inference_ms = (time.perf_counter() - inference_started) * 1000
    info = util.get_variant_info(variant)
    monitoring_store.record_prediction(
        model_version=str(info.get("model_version", "unknown")),
        model_variant=variant,
        location=validated.location,
        total_sqft=validated.total_sqft,
        bhk=validated.bhk,
        bath=validated.bath,
        prediction_lakhs=estimated_price,
        request_id=g.request_id,
    )
    business_store.add_experiment_event(
        request_id=g.request_id,
        variant=variant,
        model_version=str(info.get("model_version", "unknown")),
        latency_ms=inference_ms,
        predicted_price=estimated_price,
        location=validated.location,
    )
    return (
        jsonify(
            {
                "predicted_price": estimated_price,
                "estimated_price": estimated_price,
                "currency": "INR",
                "unit": "lakhs",
                "model_version": info.get("model_version", "unknown"),
                "model_variant": variant,
                "prediction_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "validation": {"status": "ok"},
            }
        ),
        200,
    )


@app.post("/auth/register")
@limiter.limit("20 per hour")
def auth_register():
    payload = _parse_payload()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    if not email or "@" not in email:
        return jsonify({"error": "validation_error", "message": "Valid email is required"}), 400
    if len(password) < 8:
        return jsonify({"error": "validation_error", "message": "Password must be at least 8 characters"}), 400
    try:
        user = business_store.register_user(email=email, password=password)
    except ValueError as exc:
        return jsonify({"error": "conflict", "message": str(exc)}), 409
    token = _issue_token(user.user_id, user.email, user.role)
    return jsonify({"token": token, "user": {"user_id": user.user_id, "email": user.email, "role": user.role}})


@app.post("/auth/login")
@limiter.limit("50 per hour")
def auth_login():
    payload = _parse_payload()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    user = business_store.authenticate_user(email=email, password=password)
    if not user:
        return jsonify({"error": "unauthorized", "message": "Invalid credentials"}), 401
    token = _issue_token(user.user_id, user.email, user.role)
    subscription = business_store.get_subscription(user.user_id)
    return jsonify(
        {
            "token": token,
            "user": {"user_id": user.user_id, "email": user.email, "role": user.role},
            "subscription": subscription,
        }
    )


@app.get("/billing/plans")
def billing_plans():
    return jsonify({"plans": business_store.get_plans()})


@app.get("/billing/config")
def billing_config():
    mode = _stripe_mode()
    dev_enabled = _is_dev_testing_enabled() and mode in {"test", "simulated"}
    return jsonify(
        {
            "stripe_mode": mode,
            "stripe_configured": mode != "simulated",
            "developer_testing_enabled": dev_enabled,
            "autofill_supported": False,
            "test_card_guide": {
                "card_number": "4242 4242 4242 4242",
                "expiration": "Any future date",
                "cvc": "Any 3 digits",
                "postal_code": "Any valid postal code",
            }
            if dev_enabled
            else None,
        }
    )


@app.get("/billing/history")
def billing_history():
    try:
        user = _current_user(required=True)
    except ValueError as exc:
        return jsonify({"error": "unauthorized", "message": str(exc)}), 401
    history = business_store.get_payment_history(user["user_id"])
    subscription = business_store.get_subscription(user["user_id"])
    return jsonify({"history": history, "subscription": subscription})


@app.get("/billing/entitlements")
def billing_entitlements():
    try:
        user = _current_user(required=True)
    except ValueError as exc:
        return jsonify({"error": "unauthorized", "message": str(exc)}), 401
    subscription = business_store.get_subscription(user["user_id"])
    return jsonify(
        {
            "subscription": subscription,
            "can_access_paid_features": bool(subscription.get("is_paid_active")),
        }
    )


@app.post("/billing/checkout-session")
@limiter.limit("40 per hour")
def billing_checkout_session():
    try:
        user = _current_user(required=True)
    except ValueError as exc:
        return jsonify({"error": "unauthorized", "message": str(exc)}), 401
    payload = _parse_payload()
    plan_id = str(payload.get("plan_id", "")).strip()
    if not plan_id:
        return jsonify({"error": "validation_error", "message": "plan_id is required"}), 400
    try:
        plan = business_store.get_plan(plan_id)
    except ValueError as exc:
        return jsonify({"error": "validation_error", "message": str(exc)}), 400
    if plan_id == "free":
        business_store.activate_subscription(user_id=user["user_id"], plan_id="free")
        return jsonify(
            {
                "provider": "estateiq",
                "mode": "internal",
                "checkout_url": None,
                "session_id": None,
                "status": "activated",
                "message": "Free plan activated immediately.",
            }
        )

    stripe_secret = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    app_url = os.environ.get("APP_BASE_URL", "http://127.0.0.1:5173").rstrip("/")
    if stripe_secret:
        try:
            import stripe

            stripe.api_key = stripe_secret
            session = stripe.checkout.Session.create(
                mode="subscription",
                payment_method_types=["card"],
                customer_email=user.get("email"),
                billing_address_collection="required",
                success_url=f"{app_url}/?checkout=success&session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{app_url}/?checkout=cancelled",
                automatic_tax={"enabled": False},
                line_items=[
                    {
                        "price_data": {
                            "currency": "inr",
                            "unit_amount": int(plan["price_inr_monthly"] * 100),
                            "product_data": {"name": f"EstateIQ {plan['name']} Plan"},
                            "recurring": {"interval": "month"},
                        },
                        "quantity": 1,
                    }
                ],
                metadata={"plan_id": plan_id, "user_id": user["user_id"]},
            )
            business_store.create_payment(
                user_id=user["user_id"],
                plan_id=plan_id,
                provider="stripe",
                amount_inr=int(plan["price_inr_monthly"]),
                status="pending",
                mode="test" if stripe_secret.startswith("sk_test") else "live",
                provider_session_id=session.id,
                provider_customer_id=session.customer if isinstance(session.customer, str) else None,
                provider_subscription_id=session.subscription if isinstance(session.subscription, str) else None,
                provider_payment_intent_id=session.payment_intent if isinstance(session.payment_intent, str) else None,
            )
            return jsonify(
                {
                    "provider": "stripe",
                    "mode": "test" if stripe_secret.startswith("sk_test") else "live",
                    "checkout_url": session.url,
                    "session_id": session.id,
                    "status": "pending",
                }
            )
        except Exception as exc:
            LOGGER.exception("stripe_checkout_create_failed")
            return jsonify({"error": "checkout_error", "message": str(exc)}), 500

    # Safe local simulation for development without secrets.
    simulated_session_id = f"sim_{uuid.uuid4().hex[:20]}"
    business_store.create_payment(
        user_id=user["user_id"],
        plan_id=plan_id,
        provider="simulated",
        amount_inr=int(plan["price_inr_monthly"]),
        status="pending",
        mode="test",
        provider_session_id=simulated_session_id,
    )
    return jsonify(
        {
            "provider": "simulated",
            "mode": "test",
            "checkout_url": None,
            "session_id": simulated_session_id,
            "status": "pending",
            "message": "Stripe is not configured. Use simulated webhook to complete test flow.",
        }
    )


@app.get("/billing/checkout-status")
def billing_checkout_status():
    session_id = request.args.get("session_id", "").strip()
    if not session_id:
        return jsonify({"error": "validation_error", "message": "session_id query parameter is required"}), 400
    try:
        user = _current_user(required=True)
    except ValueError as exc:
        return jsonify({"error": "unauthorized", "message": str(exc)}), 401
    history = business_store.get_payment_history(user["user_id"])
    payment = next((item for item in history if item.get("provider_session_id") == session_id), None)
    if not payment:
        return jsonify({"error": "not_found", "message": "Checkout session not found"}), 404
    return jsonify({"payment": payment, "subscription": business_store.get_subscription(user["user_id"])})


@app.post("/billing/subscription/cancel")
@limiter.limit("20 per hour")
def billing_subscription_cancel():
    try:
        user = _current_user(required=True)
    except ValueError as exc:
        return jsonify({"error": "unauthorized", "message": str(exc)}), 401
    payload = _parse_payload()
    immediate = bool(payload.get("immediate", False))
    result = business_store.cancel_subscription(user_id=user["user_id"], immediate=immediate)
    return jsonify(result)


@app.post("/billing/webhook")
def billing_webhook():
    stripe_secret = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    stripe_webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get("Stripe-Signature", "")

    if stripe_secret and stripe_webhook_secret:
        try:
            import stripe

            event = stripe.Webhook.construct_event(payload=payload, sig_header=sig_header, secret=stripe_webhook_secret)
        except Exception as exc:
            return jsonify({"error": "invalid_webhook", "message": str(exc)}), 400
        event_id = event.get("id", "")
        if event_id:
            if not business_store.mark_webhook_event_processed(provider="stripe", event_id=event_id):
                return jsonify({"status": "ok", "duplicate": True})

        if event["type"] == "checkout.session.completed":
            session = event["data"]["object"]
            record = business_store.update_payment_status(
                provider_session_id=session.get("id", ""),
                status="succeeded",
                provider_event_id=event.get("id"),
                provider_customer_id=session.get("customer"),
                provider_subscription_id=session.get("subscription"),
                provider_payment_intent_id=session.get("payment_intent"),
            )
            if record:
                business_store.activate_subscription(user_id=record["user_id"], plan_id=record["plan_id"])
        elif event["type"] in {"checkout.session.expired", "checkout.session.async_payment_failed"}:
            session = event["data"]["object"]
            business_store.update_payment_status(
                provider_session_id=session.get("id", ""),
                status="failed" if event["type"].endswith("failed") else "expired",
                provider_event_id=event.get("id"),
                provider_customer_id=session.get("customer"),
                provider_subscription_id=session.get("subscription"),
                provider_payment_intent_id=session.get("payment_intent"),
            )
        elif event["type"] == "customer.subscription.deleted":
            session = event["data"]["object"]
            customer_id = session.get("customer")
            subscription_id = session.get("id")
            # Keep payment history immutable and mark subscription end via active cancel flow if applicable.
            # This event may arrive long after checkout; processing is idempotent.
            LOGGER.info(
                "stripe_subscription_deleted customer_id=%s subscription_id=%s",
                customer_id,
                subscription_id,
            )
        return jsonify({"status": "ok"})

    # Simulated webhook path for sandbox testing when Stripe keys are absent.
    try:
        body = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "validation_error", "message": "JSON body required for simulated webhook"}), 400
    session_id = str(body.get("session_id", "")).strip()
    status = str(body.get("status", "succeeded")).strip().lower()
    if not session_id:
        return jsonify({"error": "validation_error", "message": "session_id is required"}), 400
    record = business_store.update_payment_status(provider_session_id=session_id, status=status)
    if record and status == "succeeded":
        business_store.activate_subscription(user_id=record["user_id"], plan_id=record["plan_id"])
    return jsonify({"status": "ok", "mode": "simulated"})


@app.get("/experiments/ab/results")
def experiments_ab_results():
    return jsonify(business_store.get_ab_results())


@app.post("/experiments/ab/outcome")
@limiter.limit("200 per hour")
def experiments_ab_outcome():
    payload = _parse_payload()
    request_id = str(payload.get("request_id", "")).strip()
    ground_truth_price = payload.get("ground_truth_price")
    if not request_id:
        return jsonify({"error": "validation_error", "message": "request_id is required"}), 400
    try:
        ground_truth_price = float(ground_truth_price)
    except (TypeError, ValueError):
        return jsonify({"error": "validation_error", "message": "ground_truth_price must be numeric"}), 400
    updated = business_store.add_outcome(request_id=request_id, ground_truth_price=ground_truth_price)
    return jsonify({"updated": updated})


@app.post("/ai/chat")
@limiter.limit("120 per hour")
def ai_chat():
    payload = _parse_payload()
    query = str(payload.get("query", "")).strip()
    if not query:
        return jsonify({"error": "validation_error", "message": "query is required"}), 400

    prompt_version = str(payload.get("prompt_version", "v1"))
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    system_prompt = (
        "You are EstateIQ AI, a concise Bangalore property intelligence assistant. "
        "Focus on practical investment insights and avoid unsupported claims."
    )

    started = time.perf_counter()
    mode = "fallback"
    answer = (
        "I can help with Bangalore real estate analysis. Share budget, location, and intent "
        "(investment or self-use) for tailored guidance."
    )
    query_lc = query.lower()
    if "what does this model do" in query_lc or ("model" in query_lc and "do" in query_lc):
        model_info_payload = util.get_model_info()
        metrics = model_info_payload.get("metrics", {})
        model_name = model_info_payload.get("model_name", "house price model")
        model_version = model_info_payload.get("model_version", "unknown")
        metric_text = ", ".join(
            [f"{key.upper()} {value:.3f}" for key, value in metrics.items() if isinstance(value, (int, float))]
        )
        answer = (
            f"EstateIQ uses a supervised regression model ({model_name}, version {model_version}) "
            "to estimate Bangalore home prices from location, total square feet, BHK, and bathrooms. "
            "It is a valuation estimate to support decision-making, not a final market guarantee."
        )
        if metric_text:
            answer += f" Latest tracked metrics: {metric_text}."

    try:
        if openai_key:
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"},
                json={
                    "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": query}],
                    "temperature": 0.3,
                },
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            answer = data.get("choices", [{}])[0].get("message", {}).get("content", answer)
            mode = "openai"
        elif gemini_key:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get('GEMINI_MODEL', 'gemini-1.5-flash')}:generateContent?key={gemini_key}",
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": f"{system_prompt}\n\nUser question: {query}"}]}],
                },
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            answer = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", answer)
            mode = "gemini"
    except Exception:
        LOGGER.exception("ai_chat_provider_failed")

    latency_ms = (time.perf_counter() - started) * 1000
    business_store.add_llm_eval_event(
        prompt_version=prompt_version,
        query_text=query,
        response_text=answer,
        relevance_score=None,
        groundedness_score=None,
        latency_ms=latency_ms,
    )
    return jsonify({"reply": answer, "mode": mode, "latency_ms": round(latency_ms, 2)})


@app.post("/predict")
@limiter.limit(os.environ.get("PREDICT_RATE_LIMIT", "60 per minute"))
def predict():
    payload = _parse_payload()
    return _predict_response(payload)


@app.post("/predict_home_price")
@limiter.limit(os.environ.get("PREDICT_RATE_LIMIT", "60 per minute"))
def predict_home_price():
    payload = _parse_payload()
    return _predict_response(payload)


@app.get("/openapi.json")
def openapi_spec():
    spec = {
        "openapi": "3.0.3",
        "info": {
            "title": "EstateIQ Prediction API",
            "version": "1.0.0",
            "description": "Production-ready house price prediction API for Bangalore properties.",
        },
        "paths": {
            "/health": {"get": {"summary": "Health check", "responses": {"200": {"description": "Service healthy"}}}},
            "/model/info": {"get": {"summary": "Model metadata", "responses": {"200": {"description": "Model info"}}}},
            "/predict": {
                "post": {
                    "summary": "Predict property price",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["total_sqft", "bhk", "bath", "location"],
                                    "properties": {
                                        "total_sqft": {"type": "number", "minimum": 200},
                                        "bhk": {"type": "integer", "minimum": 1},
                                        "bath": {"type": "integer", "minimum": 1},
                                        "location": {"type": "string"},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Prediction response"}, "400": {"description": "Validation error"}},
                }
            },
        },
    }
    return jsonify(spec)


@app.get("/docs")
def docs():
    html = """
<!doctype html>
<html>
  <head><title>EstateIQ API Docs</title></head>
  <body>
    <h1>EstateIQ API Docs</h1>
    <p>Download OpenAPI spec: <a href="/openapi.json">/openapi.json</a></p>
    <p>Use this spec with Swagger UI or Postman for full interactive docs.</p>
  </body>
</html>
"""
    return Response(html, mimetype="text/html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
