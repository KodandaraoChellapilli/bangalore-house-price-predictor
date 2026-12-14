# EstateIQ Technical Guide

## 1) Project Overview and Business Problem

EstateIQ is an end-to-end Bengaluru house price intelligence platform.  
It combines a supervised ML valuation model, a production-style API, a modern frontend, monitoring, and a subscription layer.

Business problem:
- Buyers, investors, and analysts need a quick valuation estimate based on property features.
- The project demonstrates how to move from notebook-style modeling to deployable ML systems with product workflows.

## 2) System Architecture

```mermaid
flowchart LR
  A[Dataset CSV] --> B[Validation and Cleaning]
  B --> C[Feature Engineering and Encoding]
  C --> D[Train/Test Split]
  D --> E[Model Training and Evaluation]
  E --> F[MLflow Tracking]
  E --> G[Versioned Artifacts]
  G --> H[Flask Inference API]
  H --> I[React Frontend]
  H --> J[Monitoring and Drift Signals]
  H --> K[Subscription and Billing APIs]
  K --> L[Stripe Checkout and Webhooks]
  L --> K
```

## 3) Technology Stack and Why It Is Used

- Python + Flask: lightweight API, fast iteration for ML-serving workflows.
- Scikit-learn + Pandas + NumPy: classical ML modeling and preprocessing.
- MLflow: experiment and artifact tracking.
- DuckDB + Parquet: embedded analytical and event storage with simple local ops.
- React + TypeScript + Vite: typed frontend with fast build/dev cycle.
- Tailwind: consistent design system implementation.
- Stripe (test mode): subscription checkout and payment lifecycle.
- Docker + Docker Compose: portable local environment.
- Kubernetes manifests: production-style deployment posture.
- GitHub Actions: CI checks for tests/build/smoke flows.

## 4) Dataset, Preprocessing, EDA, and Feature Engineering

Data source:
- Bengaluru house price dataset (~13k rows before cleaning).

Key transformations:
- Missing/invalid row handling.
- Location normalization and cardinality control.
- Outlier treatment for extreme sqft/price patterns.
- Structured numeric/categorical pipelines.

Leakage prevention:
- Training/inference preprocessing consistency via serialized pipeline artifacts.
- Fit/transform boundaries kept in sklearn pipeline flow.

## 5) ML Models, Training, and Evaluation

Compared models:
- Linear Regression
- Ridge
- Lasso
- ElasticNet
- Random Forest
- XGBoost (environment-dependent)

Evaluation:
- R2, MAE, MSE, RMSE, MAPE (where meaningful)
- Holdout and CV reporting
- Residual and actual-vs-predicted reports
- Per-location error analysis

Artifacts:
- Pipeline model
- Metrics JSON
- Feature schema
- Model metadata
- Evaluation report assets

## 6) Model Deployment, Monitoring, and MLOps

API deployment concerns addressed:
- Request validation
- Structured error handling
- Rate limiting
- Health and model metadata endpoints
- OpenAPI endpoint

Monitoring coverage:
- Request volume
- Error and invalid-input counts
- Latency
- Prediction-distribution signals
- Drift endpoint (input-distribution drift proxy, not ground-truth model degradation)

MLOps posture:
- Reproducible training scripts
- MLflow run tracking
- Artifact versioning
- A/B model routing foundations (champion/challenger hooks)

## 7) Backend, Frontend, DB, and API Architecture

Backend areas:
- Inference endpoints
- Monitoring endpoints
- Auth endpoints
- Billing/subscription endpoints
- Stripe webhook processing

Frontend areas:
- Prediction workflow
- Dashboard analytics
- AI assistant panel
- Pricing/checkout/account/billing panel

Database:
- DuckDB tables for users, plans, subscriptions, payments, events.

## 8) Authentication, Subscriptions, and Stripe Workflow

Auth:
- Register/login with signed token model.

Subscription flow:
1. User authenticates.
2. User selects plan.
3. Paid plans open Stripe Checkout (test/live by config).
4. Backend stores pending payment record.
5. Stripe webhook verifies event signature.
6. Successful verified event activates subscription.
7. Billing history and subscription status refresh through API.

Safety:
- No card number/CVV stored in app DB.
- Secret keys backend-only.
- Duplicate webhook event dedupe.

## 9) Docker, Kubernetes, CI/CD, Testing

Docker:
- Backend and frontend Dockerfiles.
- Compose orchestration for local stack.

Kubernetes:
- Deployments, services, ingress, HPA manifests.

CI/CD:
- Test + build pipelines in GitHub Actions.
- Deployment workflow scaffold with guarded branch strategy.

Testing coverage:
- Backend API tests
- ML pipeline tests
- Frontend component/app tests
- Build verification

## 10) Implemented vs Experimental vs Planned

Implemented and verified:
- End-to-end prediction app
- Model training/evaluation pipeline
- MLflow integration in training
- Monitoring endpoints
- Auth + billing + Stripe checkout integration path
- Subscription cancellation endpoints
- UI workflows for pricing and billing

Implemented but environment-dependent:
- Full Stripe checkout + webhook cycle needs valid Stripe test secrets and webhook forwarding setup.
- Provider-backed LLM responses need API keys.

Experimental modules:
- PyTorch experiment module
- RL simulation module
- State-space modeling module
- These are portfolio experiments and not in the core prediction serving path.

Planned/not fully operational in this environment:
- Public cloud deployment execution
- External BI integration runtime
- Ground-truth online model quality feedback loop

## 11) Limitations and Future Improvements

Current limitations:
- Drift endpoint measures feature distribution shifts, not true post-label performance.
- Stripe full end-to-end verification requires credentials and webhook tunnel in runtime.
- Some advanced modules are exploratory and not productionized.

Priority improvements:
- Add richer role-based access control.
- Add reconciliation jobs for billing/subscription consistency.
- Add stronger observability stack (Prometheus/Grafana/OpenTelemetry).
- Add explicit paid-feature gate checks in all relevant API routes.
