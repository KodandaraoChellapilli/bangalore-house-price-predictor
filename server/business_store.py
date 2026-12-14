from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

import duckdb
from werkzeug.security import check_password_hash, generate_password_hash


@dataclass
class UserRecord:
    user_id: str
    email: str
    role: str


DEFAULT_PLANS = [
    {
        "plan_id": "free",
        "name": "Free",
        "price_inr_monthly": 0,
        "prediction_limit_monthly": 30,
        "features": ["Basic predictions", "Recent history", "Community support"],
    },
    {
        "plan_id": "pro",
        "name": "Professional",
        "price_inr_monthly": 1499,
        "prediction_limit_monthly": 1000,
        "features": ["Advanced analytics", "A/B insights", "Priority support"],
    },
    {
        "plan_id": "business",
        "name": "Business",
        "price_inr_monthly": 5999,
        "prediction_limit_monthly": 10000,
        "features": ["Team access", "Monitoring exports", "Dedicated support"],
    },
]


class BusinessStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self):
        return duckdb.connect(str(self.db_path))

    def _init_schema(self) -> None:
        with self._connect() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id VARCHAR PRIMARY KEY,
                    email VARCHAR UNIQUE NOT NULL,
                    password_hash VARCHAR NOT NULL,
                    role VARCHAR NOT NULL DEFAULT 'customer',
                    created_at_utc VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS plans (
                    plan_id VARCHAR PRIMARY KEY,
                    name VARCHAR NOT NULL,
                    price_inr_monthly INTEGER NOT NULL,
                    prediction_limit_monthly INTEGER NOT NULL,
                    features_json VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS subscriptions (
                    subscription_id VARCHAR PRIMARY KEY,
                    user_id VARCHAR NOT NULL,
                    plan_id VARCHAR NOT NULL,
                    status VARCHAR NOT NULL,
                    cancel_at_period_end BOOLEAN NOT NULL DEFAULT FALSE,
                    starts_at_utc VARCHAR NOT NULL,
                    ends_at_utc VARCHAR,
                    created_at_utc VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS payments (
                    payment_id VARCHAR PRIMARY KEY,
                    user_id VARCHAR NOT NULL,
                    plan_id VARCHAR NOT NULL,
                    provider VARCHAR NOT NULL,
                    provider_event_id VARCHAR,
                    provider_session_id VARCHAR,
                    provider_customer_id VARCHAR,
                    provider_subscription_id VARCHAR,
                    provider_payment_intent_id VARCHAR,
                    amount_inr INTEGER NOT NULL,
                    status VARCHAR NOT NULL,
                    mode VARCHAR NOT NULL,
                    created_at_utc VARCHAR NOT NULL,
                    updated_at_utc VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS experiment_events (
                    event_id VARCHAR PRIMARY KEY,
                    request_id VARCHAR NOT NULL,
                    variant VARCHAR NOT NULL,
                    model_version VARCHAR NOT NULL,
                    latency_ms DOUBLE NOT NULL,
                    predicted_price DOUBLE NOT NULL,
                    ground_truth_price DOUBLE,
                    location VARCHAR,
                    created_at_utc VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_eval_events (
                    eval_id VARCHAR PRIMARY KEY,
                    prompt_version VARCHAR NOT NULL,
                    query_text VARCHAR NOT NULL,
                    response_text VARCHAR NOT NULL,
                    relevance_score DOUBLE,
                    groundedness_score DOUBLE,
                    latency_ms DOUBLE,
                    created_at_utc VARCHAR NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS webhook_events (
                    provider VARCHAR NOT NULL,
                    event_id VARCHAR NOT NULL,
                    created_at_utc VARCHAR NOT NULL,
                    PRIMARY KEY(provider, event_id)
                )
                """
            )
            con.execute("ALTER TABLE subscriptions ADD COLUMN IF NOT EXISTS cancel_at_period_end BOOLEAN DEFAULT FALSE")
            con.execute("ALTER TABLE payments ADD COLUMN IF NOT EXISTS provider_event_id VARCHAR")
            con.execute("ALTER TABLE payments ADD COLUMN IF NOT EXISTS provider_customer_id VARCHAR")
            con.execute("ALTER TABLE payments ADD COLUMN IF NOT EXISTS provider_subscription_id VARCHAR")
            for plan in DEFAULT_PLANS:
                con.execute(
                    """
                    INSERT OR REPLACE INTO plans(plan_id, name, price_inr_monthly, prediction_limit_monthly, features_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        plan["plan_id"],
                        plan["name"],
                        plan["price_inr_monthly"],
                        plan["prediction_limit_monthly"],
                        json.dumps(plan["features"]),
                    ],
                )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def register_user(self, email: str, password: str, role: str = "customer") -> UserRecord:
        user_id = str(uuid.uuid4())
        with self._connect() as con:
            exists = con.execute("SELECT 1 FROM users WHERE lower(email)=lower(?)", [email]).fetchone()
            if exists:
                raise ValueError("Email already exists")
            con.execute(
                """
                INSERT INTO users(user_id, email, password_hash, role, created_at_utc)
                VALUES (?, ?, ?, ?, ?)
                """,
                [user_id, email, generate_password_hash(password), role, self._now()],
            )
            # Assign default free subscription.
            con.execute(
                """
                INSERT INTO subscriptions(subscription_id, user_id, plan_id, status, starts_at_utc, ends_at_utc, created_at_utc)
                VALUES (?, ?, 'free', 'active', ?, NULL, ?)
                """,
                [str(uuid.uuid4()), user_id, self._now(), self._now()],
            )
        return UserRecord(user_id=user_id, email=email, role=role)

    def authenticate_user(self, email: str, password: str) -> Optional[UserRecord]:
        with self._connect() as con:
            row = con.execute(
                "SELECT user_id, email, password_hash, role FROM users WHERE lower(email)=lower(?)",
                [email],
            ).fetchone()
        if not row:
            return None
        user_id, user_email, password_hash, role = row
        if not check_password_hash(password_hash, password):
            return None
        return UserRecord(user_id=user_id, email=user_email, role=role)

    def get_plans(self) -> List[Dict[str, object]]:
        with self._connect() as con:
            rows = con.execute(
                "SELECT plan_id, name, price_inr_monthly, prediction_limit_monthly, features_json FROM plans ORDER BY price_inr_monthly ASC"
            ).fetchall()
        return [
            {
                "plan_id": row[0],
                "name": row[1],
                "price_inr_monthly": row[2],
                "prediction_limit_monthly": row[3],
                "features": json.loads(row[4]),
            }
            for row in rows
        ]

    def get_plan(self, plan_id: str) -> Dict[str, object]:
        with self._connect() as con:
            row = con.execute(
                "SELECT plan_id, name, price_inr_monthly, prediction_limit_monthly, features_json FROM plans WHERE plan_id=?",
                [plan_id],
            ).fetchone()
        if not row:
            raise ValueError("Unknown plan_id")
        return {
            "plan_id": row[0],
            "name": row[1],
            "price_inr_monthly": row[2],
            "prediction_limit_monthly": row[3],
            "features": json.loads(row[4]),
        }

    def create_payment(
        self,
        *,
        user_id: str,
        plan_id: str,
        provider: str,
        amount_inr: int,
        status: str,
        mode: str,
        provider_event_id: Optional[str] = None,
        provider_session_id: Optional[str] = None,
        provider_customer_id: Optional[str] = None,
        provider_subscription_id: Optional[str] = None,
        provider_payment_intent_id: Optional[str] = None,
    ) -> str:
        payment_id = str(uuid.uuid4())
        now = self._now()
        with self._connect() as con:
            con.execute(
                """
                INSERT INTO payments(
                    payment_id, user_id, plan_id, provider, provider_event_id, provider_session_id, provider_customer_id, provider_subscription_id, provider_payment_intent_id,
                    amount_inr, status, mode, created_at_utc, updated_at_utc
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    payment_id,
                    user_id,
                    plan_id,
                    provider,
                    provider_event_id,
                    provider_session_id,
                    provider_customer_id,
                    provider_subscription_id,
                    provider_payment_intent_id,
                    amount_inr,
                    status,
                    mode,
                    now,
                    now,
                ],
            )
        return payment_id

    def update_payment_status(
        self,
        *,
        provider_session_id: str,
        status: str,
        provider_event_id: Optional[str] = None,
        provider_customer_id: Optional[str] = None,
        provider_subscription_id: Optional[str] = None,
        provider_payment_intent_id: Optional[str] = None,
    ) -> Optional[Dict[str, str]]:
        now = self._now()
        with self._connect() as con:
            row = con.execute(
                "SELECT payment_id, user_id, plan_id, status FROM payments WHERE provider_session_id=?",
                [provider_session_id],
            ).fetchone()
            if not row:
                return None
            payment_id, user_id, plan_id, existing_status = row
            # Idempotency: repeated terminal events should not duplicate activation.
            if existing_status == status:
                return {"payment_id": payment_id, "user_id": user_id, "plan_id": plan_id}
            con.execute(
                """
                UPDATE payments
                SET status=?,
                    provider_event_id=COALESCE(?, provider_event_id),
                    provider_customer_id=COALESCE(?, provider_customer_id),
                    provider_subscription_id=COALESCE(?, provider_subscription_id),
                    provider_payment_intent_id=COALESCE(?, provider_payment_intent_id),
                    updated_at_utc=?
                WHERE payment_id=?
                """,
                [
                    status,
                    provider_event_id,
                    provider_customer_id,
                    provider_subscription_id,
                    provider_payment_intent_id,
                    now,
                    payment_id,
                ],
            )
            return {"payment_id": payment_id, "user_id": user_id, "plan_id": plan_id}

    def activate_subscription(self, *, user_id: str, plan_id: str) -> None:
        now = self._now()
        with self._connect() as con:
            con.execute(
                "UPDATE subscriptions SET status='inactive', cancel_at_period_end=FALSE, ends_at_utc=? WHERE user_id=? AND status='active'",
                [now, user_id],
            )
            con.execute(
                """
                INSERT INTO subscriptions(subscription_id, user_id, plan_id, status, cancel_at_period_end, starts_at_utc, ends_at_utc, created_at_utc)
                VALUES (?, ?, ?, 'active', FALSE, ?, NULL, ?)
                """,
                [str(uuid.uuid4()), user_id, plan_id, now, now],
            )

    def cancel_subscription(self, *, user_id: str, immediate: bool) -> Dict[str, object]:
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        with self._connect() as con:
            row = con.execute(
                """
                SELECT subscription_id, plan_id, status, starts_at_utc, ends_at_utc, cancel_at_period_end
                FROM subscriptions
                WHERE user_id=? AND status='active'
                ORDER BY created_at_utc DESC
                LIMIT 1
                """,
                [user_id],
            ).fetchone()
            if not row:
                return {"updated": False, "message": "No active subscription"}
            subscription_id, plan_id, status, starts_at_utc, ends_at_utc, cancel_at_period_end = row
            if immediate:
                con.execute(
                    """
                    UPDATE subscriptions
                    SET status='canceled', cancel_at_period_end=FALSE, ends_at_utc=?
                    WHERE subscription_id=?
                    """,
                    [now, subscription_id],
                )
                return {"updated": True, "plan_id": plan_id, "status": "canceled", "ends_at_utc": now}
            next_billing = _compute_next_billing(starts_at_utc)
            con.execute(
                """
                UPDATE subscriptions
                SET cancel_at_period_end=TRUE, ends_at_utc=COALESCE(ends_at_utc, ?)
                WHERE subscription_id=?
                """,
                [next_billing, subscription_id],
            )
            return {
                "updated": True,
                "plan_id": plan_id,
                "status": status,
                "cancel_at_period_end": True,
                "ends_at_utc": ends_at_utc or next_billing,
            }

    def get_subscription(self, user_id: str) -> Dict[str, object]:
        with self._connect() as con:
            row = con.execute(
                """
                SELECT s.plan_id, s.status, s.starts_at_utc, s.ends_at_utc, s.cancel_at_period_end, p.name, p.prediction_limit_monthly
                FROM subscriptions s
                JOIN plans p ON p.plan_id = s.plan_id
                WHERE s.user_id=? AND s.status='active'
                ORDER BY s.created_at_utc DESC
                LIMIT 1
                """,
                [user_id],
            ).fetchone()
        if not row:
            return {"plan_id": "free", "status": "inactive"}
        next_billing_date = _compute_next_billing(row[2])
        return {
            "plan_id": row[0],
            "status": row[1],
            "starts_at_utc": row[2],
            "ends_at_utc": row[3],
            "cancel_at_period_end": bool(row[4]),
            "plan_name": row[5],
            "prediction_limit_monthly": row[6],
            "next_billing_at_utc": next_billing_date,
            "is_paid_active": row[0] != "free" and row[1] == "active",
        }

    def get_payment_history(self, user_id: str) -> List[Dict[str, object]]:
        with self._connect() as con:
            rows = con.execute(
                """
                SELECT payment_id, plan_id, amount_inr, status, provider, mode, provider_session_id, provider_subscription_id, provider_payment_intent_id, created_at_utc
                FROM payments
                WHERE user_id=?
                ORDER BY created_at_utc DESC
                """,
                [user_id],
            ).fetchall()
        return [
            {
                "payment_id": row[0],
                "plan_id": row[1],
                "amount_inr": row[2],
                "status": row[3],
                "provider": row[4],
                "mode": row[5],
                "provider_session_id": row[6],
                "provider_subscription_id": row[7],
                "provider_payment_intent_id": row[8],
                "created_at_utc": row[9],
            }
            for row in rows
        ]

    def mark_webhook_event_processed(self, *, provider: str, event_id: str) -> bool:
        with self._connect() as con:
            exists = con.execute(
                "SELECT 1 FROM webhook_events WHERE provider=? AND event_id=?",
                [provider, event_id],
            ).fetchone()
            if exists:
                return False
            con.execute(
                "INSERT INTO webhook_events(provider, event_id, created_at_utc) VALUES (?, ?, ?)",
                [provider, event_id, self._now()],
            )
            return True

    def add_experiment_event(
        self,
        *,
        request_id: str,
        variant: str,
        model_version: str,
        latency_ms: float,
        predicted_price: float,
        location: str,
    ) -> None:
        with self._connect() as con:
            con.execute(
                """
                INSERT INTO experiment_events(event_id, request_id, variant, model_version, latency_ms, predicted_price, ground_truth_price, location, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                [
                    str(uuid.uuid4()),
                    request_id,
                    variant,
                    model_version,
                    latency_ms,
                    predicted_price,
                    location,
                    self._now(),
                ],
            )

    def add_outcome(self, request_id: str, ground_truth_price: float) -> bool:
        with self._connect() as con:
            updated = con.execute(
                """
                UPDATE experiment_events SET ground_truth_price=? WHERE request_id=? AND ground_truth_price IS NULL
                """,
                [ground_truth_price, request_id],
            ).rowcount
        return bool(updated)

    def get_ab_results(self) -> Dict[str, object]:
        with self._connect() as con:
            variant_counts = con.execute(
                """
                SELECT variant, COUNT(*) AS total
                FROM experiment_events
                GROUP BY variant
                ORDER BY total DESC
                """
            ).fetchall()
            outcome_rows = con.execute(
                """
                SELECT
                    variant,
                    COUNT(*) AS labeled_samples,
                    AVG(ABS(ground_truth_price - predicted_price)) AS mae,
                    AVG((ground_truth_price - predicted_price) * (ground_truth_price - predicted_price)) AS mse
                FROM experiment_events
                WHERE ground_truth_price IS NOT NULL
                GROUP BY variant
                """
            ).fetchall()

        return {
            "variant_counts": [{"variant": row[0], "samples": row[1]} for row in variant_counts],
            "labeled_metrics": [
                {"variant": row[0], "labeled_samples": row[1], "mae": row[2], "mse": row[3]} for row in outcome_rows
            ],
            "note": "Model superiority should be measured with labeled outcomes, not prediction-only comparisons.",
        }

    def add_llm_eval_event(
        self,
        *,
        prompt_version: str,
        query_text: str,
        response_text: str,
        relevance_score: float | None,
        groundedness_score: float | None,
        latency_ms: float | None,
    ) -> None:
        with self._connect() as con:
            con.execute(
                """
                INSERT INTO llm_eval_events(eval_id, prompt_version, query_text, response_text, relevance_score, groundedness_score, latency_ms, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    str(uuid.uuid4()),
                    prompt_version,
                    query_text,
                    response_text,
                    relevance_score,
                    groundedness_score,
                    latency_ms,
                    self._now(),
                ],
            )


def _compute_next_billing(starts_at_utc: str) -> str:
    try:
        start_dt = datetime.fromisoformat(starts_at_utc.replace("Z", "+00:00"))
    except ValueError:
        start_dt = datetime.now(timezone.utc)
    return (start_dt + timedelta(days=30)).isoformat()
