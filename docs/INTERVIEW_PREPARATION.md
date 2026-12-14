# EstateIQ Interview Preparation

## 2-Minute Project Explanation

EstateIQ is a Bengaluru house-price intelligence platform that I built as an end-to-end ML product.  
It starts from data cleaning and feature engineering, trains and compares multiple regression models, and serves predictions through a Flask API consumed by a React TypeScript frontend.  
I productionized the system with model artifact versioning, MLflow tracking, request validation, monitoring endpoints, and a subscription workflow with Stripe test-mode checkout and webhook-driven activation.  
I also added CI checks, containerization, and Kubernetes manifests to show deployment readiness.  
The project demonstrates not only model building, but also how to operate ML systems with reliability, testing, and business workflows.

## End-to-End Technical Walkthrough

1. Raw CSV is validated and cleaned.
2. Features are engineered and encoded with a reusable preprocessing pipeline.
3. Models are trained and evaluated with metrics and cross-validation.
4. Best model pipeline + schema + metadata are serialized as artifacts.
5. Flask loads artifacts once and exposes prediction and model info APIs.
6. React app submits property input and renders valuation + analytics.
7. Monitoring captures request/error/latency/drift proxies.
8. Billing/auth APIs manage subscription lifecycle and checkout.
9. Stripe webhooks verify payment outcomes and activate subscriptions.

## How to Explain Key DS/ML Sections

## Data Cleaning
- Remove inconsistent/missing values and normalize location fields.
- Handle outliers to reduce model instability.
- Keep transformations reproducible in code, not ad-hoc notebook edits.

## EDA
- Understand target distribution and feature ranges.
- Check location-level variation and potential skew.
- Identify potential data quality risks before training.

## Feature Engineering
- Structured numeric + categorical processing.
- Location encoding and schema tracking.
- Train/inference parity via serialized pipeline.

## Model Selection
- Compare linear and nonlinear candidates.
- Use multiple metrics (R2 + error metrics), not one score.
- Prefer stable generalization over overfit holdout spikes.

## How to Explain MLOps

## MLflow
- Track model runs, params, metrics, and artifacts.
- Keep model lineage and reproducibility.

## Monitoring
- API-level health, latency, errors, and invalid inputs.
- Input drift proxy endpoint for data-distribution shift detection.

## Drift vs Performance
- Drift does not automatically mean model quality drop.
- True performance degradation needs ground-truth labels.

## A/B Testing
- Champion/challenger routing is implemented as controlled traffic split foundation.
- Model superiority should be measured with labeled outcomes, not prediction-only comparisons.

## How to Explain Platform Engineering

## APIs
- Flask endpoints for prediction, model info, monitoring, auth, billing.
- Pydantic/validation + structured error responses + rate limiting.

## Docker and CI/CD
- Dockerfiles and compose for reproducible runtime.
- CI runs backend tests, frontend tests, and build verification.

## Stripe/Billing
- Checkout session created only on backend.
- Webhooks verify event signatures.
- Subscription activation happens after successful verified payment event.

## Implemented vs Experimental vs Planned (Be Honest)

Implemented:
- Production-style prediction + monitoring + subscription workflow.

Experimental:
- PyTorch/RL/state-space experiment modules.

Planned:
- Full cloud production rollout and richer observability stack.

## 40 Interview Questions with Answers

1. **What problem does EstateIQ solve?**  
   It provides quick, data-driven Bengaluru property valuations through an ML-powered product workflow.

2. **Why not only use a notebook?**  
   Notebooks are good for exploration, but production needs APIs, validation, testing, and monitoring.

3. **How did you prevent data leakage?**  
   Preprocessing is fit on train data and serialized; inference uses the same pipeline object.

4. **Why compare multiple models?**  
   To avoid assuming one algorithm is always best and validate tradeoffs across metrics.

5. **Which metrics did you track?**  
   R2, MAE, MSE, RMSE, and MAPE where mathematically appropriate.

6. **What is your best model?**  
   The selected model is based on evaluated run artifacts, not assumption.

7. **How do you version models?**  
   By storing pipeline artifact, schema, and metadata together in versioned artifact folders.

8. **How does MLflow help you?**  
   It tracks runs, metrics, and artifacts so experiments are reproducible and auditable.

9. **How does inference work?**  
   Frontend sends validated request, backend applies serialized pipeline, returns prediction metadata.

10. **How do you validate input data?**  
    API payload validation rejects missing/invalid types and bad numeric ranges.

11. **How do you monitor the API?**  
    Request counts, error rates, invalid inputs, and response times are tracked.

12. **How do you detect drift?**  
    Input feature distributions are compared to training baseline proxies.

13. **How do you handle unknown locations?**  
    Through preprocessing schema handling and controlled encoding strategy.

14. **How do you secure secrets?**  
    Environment variables only; no secret keys in frontend code.

15. **Why rate limiting?**  
    To protect API availability and reduce abuse risks.

16. **How is auth implemented?**  
    Token-based signed payload approach for account endpoints.

17. **How do subscriptions activate?**  
    After verified successful payment webhook event.

18. **What if webhook is delivered twice?**  
    Event dedupe/idempotent processing avoids duplicate state changes.

19. **How do you support free plan?**  
    Free plan can activate without paid checkout.

20. **How do cancellations work?**  
    Both immediate cancel and cancel-at-period-end are supported via backend endpoints.

21. **How do you store payments?**  
    Transaction references and statuses in DuckDB; no card PAN/CVV storage.

22. **Why DuckDB?**  
    Simple embedded analytics/event storage with low operational overhead.

23. **Where is Parquet used?**  
    In data engineering pipeline layers for efficient tabular storage.

24. **How do you test backend correctness?**  
    Pytest integration tests for health, prediction, auth, billing, and webhook flows.

25. **How do you test frontend?**  
    Vitest-based component/app tests and production build checks.

26. **How do you verify full stack quickly?**  
    Smoke flow: prediction, login, checkout initiation, webhook status refresh, billing history.

27. **What CI checks are configured?**  
    Automated tests and build validations for backend/frontend pipelines.

28. **How did you keep UI professional?**  
    Consistent design system, clear status labels, clean billing/checkout sections.

29. **How do you avoid fake billing data?**  
    Customer payment history shows backend transactions, filtered for verified records.

30. **What does A/B testing support currently?**  
    Controlled routing foundation and outcome logging hooks.

31. **How is ML model loaded in backend?**  
    Loaded once at startup to avoid repetitive I/O and reduce latency.

32. **How do you handle model schema mismatch risk?**  
    Persist feature schema with artifacts and validate expected input fields.

33. **How do you explain model limitations?**  
    Predictions are approximations; local market shocks and latent variables can reduce fidelity.

34. **How do you prepare this for cloud?**  
    Container images, environment configs, CI pipelines, K8s manifests, and secret management.

35. **What production risk remains highest?**  
    Real-world drift/performance needs label feedback loop and retraining governance.

36. **How do you improve observability next?**  
    Add Prometheus/Grafana/OpenTelemetry and alerting thresholds.

37. **How do you prevent broken customer billing UX?**  
    Checkout status refresh endpoints and clear status transitions in UI.

38. **How do you handle declined payments?**  
    Payment status remains non-success, subscription not promoted to paid.

39. **How do you keep claims honest in interviews?**  
    Separate implemented features from experimental and planned items explicitly.

40. **What did this project teach you most?**  
    Building ML products requires equal focus on software reliability, not only model accuracy.

## 10 Scenario-Based ML Engineering Questions

1. **Traffic doubles and latency spikes. What do you do first?**  
   Check p95/p99 latency, identify bottleneck (model inference vs I/O), scale workers, and add caching where safe.

2. **Data drift alert fires but business says output seems fine. Next steps?**  
   Validate drift feature-specific impact, segment predictions, wait for labeled outcomes before model rollback.

3. **Webhook events are missing intermittently. How do you harden?**  
   Add event audit/retry monitoring, idempotent processing, and dead-letter style reconciliation job.

4. **A new location appears frequently. How do you adapt?**  
   Track unknown-category rate, retrain with refreshed data, update encoding schema and artifact version.

5. **Model artifact corruption in production.**  
   Roll back to last known good artifact version and trigger incident response.

6. **A/B challenger wins on MAE but has higher tail error.**  
   Evaluate risk appetite and business cost of tail failures before full promotion.

7. **Payment says succeeded but user not upgraded.**  
   Compare checkout session id with payment table + webhook logs, run reconciliation updater.

8. **Prediction endpoint suddenly returns more 400s.**  
   Inspect input validation logs, identify frontend payload regression or schema mismatch.

9. **Need to add SHAP explanations safely.**  
   Add async/background computation and cache to avoid hurting online latency.

10. **CI passes but prod build fails.**  
    Check environment parity, pinned dependency drift, runtime Python/Node mismatch.
