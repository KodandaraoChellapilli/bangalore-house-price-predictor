# EstateIQ Advanced Platform Status

This document distinguishes what is implemented and tested versus what is planned or experimental.

## Implemented and Tested

- Reproducible training pipeline with validation and artifact versioning.
- Model comparison across linear models plus tree/boosting options when dependencies are available.
- MLflow run logging and artifact tracking from training pipeline.
- Flask production API hardening (validation, rate limiting, structured responses, health/model endpoints).
- A/B infrastructure:
  - deterministic variant routing support,
  - event capture,
  - outcome logging endpoint for later ground-truth evaluation.
- Monitoring endpoints for traffic, latency, invalid inputs, and drift proxies.
- DuckDB-backed operational analytics store for:
  - subscriptions, payments, and transaction history,
  - experiment events and outcomes,
  - LLM evaluation event logs.
- Backend auth and billing APIs:
  - register/login token flow,
  - plans listing,
  - checkout session creation (Stripe when configured; simulation fallback),
  - webhook processing with idempotent status updates.
- Frontend pricing/billing interface integrated into existing UI.
- Docker, Kubernetes manifests, and CI workflows present.
- Automated tests and frontend production build executed successfully.

## Implemented but Environment-Dependent

- Stripe Checkout and verified webhook signatures require sandbox keys/secrets.
- OpenAI/Gemini provider-backed AI responses require backend API keys.
- XGBoost usage requires compatible dependency installation in the runtime environment.

## Experimental Modules (Portfolio Demonstrations)

- PyTorch experiment module: `model/experiments/deep_learning_pytorch.py`
- RL simulation module: `model/experiments/rl_investment_sim.py`
- State-space modeling module: `model/experiments/state_space_kalman.py`

These modules are intentionally isolated from core production prediction flow.

## Documented, Not Provisioned Here

- AWS production architecture mapping.
- ClickHouse production-scale evaluation and adoption recommendation.
- Public cloud deployment and external billing infrastructure provisioning.

## Guardrails

- No secret keys are stored in frontend code.
- Payment flow is test/sandbox first.
- A/B comparison does not claim superiority without ground-truth outcomes.
- Drift indicators are treated as input drift signals, not direct model quality degradation.
