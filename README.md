# EstateIQ: Bangalore House Price Prediction

An end-to-end machine learning system that estimates Bangalore property prices (INR lakhs) from area, bedrooms, bathrooms and locality. It covers data validation, model comparison, a Flask prediction API with monitoring, and a React + TypeScript web client.

[Live demo](https://bangalore-house-price-predictor-nu.vercel.app) · [Deployment guide](DEPLOYMENT.md) · [Technical guide](docs/PROJECT_TECHNICAL_GUIDE.md)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?logo=mlflow&logoColor=white)

## Problem

Property prices in Bangalore vary heavily by locality and size, and listing prices are hard to sanity-check. EstateIQ gives buyers and analysts a quick, data-driven estimate for a given location, total square feet, BHK and bathroom count.

## Solution

1. **Data pipeline.** The raw Bengaluru listings CSV is schema-validated with Pandera, then cleaned and feature-engineered. This includes parsing ranged square footage, normalising BHK, outlier rules and one-hot location encoding.
2. **Model selection.** Linear, Lasso, ElasticNet, Ridge and Random Forest are compared with cross-validation and a held-out test set. XGBoost is included when installed. The best model is saved as a single sklearn `Pipeline`, so training and inference share the same preprocessing.
3. **Serving.** A Flask API validates requests (Pydantic), rate-limits, logs structured request IDs and exposes monitoring and drift summaries.
4. **Client.** A React + TypeScript app calls the API, shows prediction history and charts, and displays API health and model version.

## Architecture

```mermaid
flowchart LR
  A[Bengaluru listings CSV] --> B[Pandera validation]
  B --> C[Cleaning and feature engineering]
  C --> D[Train / test split]
  D --> E[Model training and cross-validation]
  E --> F[Evaluation reports]
  E --> G[MLflow tracking]
  E --> H[Versioned artifacts]
  H --> I[Flask API]
  I --> J[React client]
  I --> K[Monitoring and drift summary]
```

## Results

Latest committed training run (`model/artifacts/latest/model_info.json`, model `estateiq-20261214T201627Z`, seed 42, 25% test split, 3-fold CV):

| Metric (selected model: Lasso) | Test set |
|---|---|
| R² | 0.851 |
| MAE | 18.15 lakhs |
| RMSE | 41.52 lakhs |
| MAPE | 20.5% |

Dataset: 13,320 raw rows, 7,239 after cleaning, 241 distinct locations.

Model comparison (`model/artifacts/latest/reports/model_comparison.csv`):

| Model | CV R² | Test R² | Test RMSE (lakhs) |
|---|---|---|---|
| Linear regression | 0.824 | 0.851 | 41.62 |
| **Lasso** | 0.824 | **0.851** | **41.52** |
| ElasticNet | 0.821 | 0.847 | 42.15 |
| Random forest | 0.798 | 0.643 | 64.31 |
| Ridge | 0.666 | 0.761 | 52.63 |

Notes:
- The linear models are close, and Lasso edges ahead on test RMSE. Random Forest and Ridge perform clearly worse in this configuration and were not tuned further.
- The committed artifact was produced with the CI settings (`--cv-folds 3 --test-size 0.25`). The default training script uses 5 folds and a 20% test split, so re-running it will give slightly different numbers.
- Diagnostic plots are generated to `model/artifacts/latest/reports/` (`residuals.png`, `actual_vs_predicted.png`) along with a per-location error table.

## Tech stack

| Area | Tools |
|---|---|
| ML | Python, pandas, NumPy, scikit-learn, Pandera, MLflow |
| API | Flask, Pydantic, flask-limiter |
| Client | React, TypeScript, Vite, Tailwind CSS, Chart.js, Framer Motion, Vitest |
| Delivery | Docker Compose, Kubernetes manifests, GitHub Actions |

## Repository layout

```text
model/       training pipeline, preprocessing, evaluation, explainability, artifacts
  experiments/   exploratory scripts (PyTorch, Kalman filter, RL simulation)
server/      Flask API, request schemas, monitoring, billing and auth modules
client/      React + TypeScript web app
data/        Bengaluru house prices dataset
tests/       preprocessing, training-pipeline and API tests
k8s/         Kubernetes manifests (namespace, deployments, HPA, ingress)
docs/        technical and operations notes
scripts/     helper scripts for training, tests and deployment
```

## Getting started

Requirements: Python 3.11+, Node.js 18+.

```bash
# 1. Python environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# 2. Train (writes model/artifacts/latest/)
python model/train_model.py --random-seed 42 --cv-folds 5 --test-size 0.2

# 3. Run the API (http://127.0.0.1:5000)
cp server/.env.example server/.env
python server/server.py

# 4. Run the client (http://127.0.0.1:5173)
cd client
cp .env.example .env
npm install
npm run dev
```

With Docker: `docker compose up --build` (API on port 5000, client on port 8080).

### Example request

```bash
curl -X POST http://127.0.0.1:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"total_sqft": 1200, "bhk": 2, "bath": 2, "location": "indira nagar"}'
```

The response contains the predicted price (INR lakhs), model version, variant and timestamp.

### API overview

| Endpoint | Purpose |
|---|---|
| `GET /health`, `GET /model/info` | service status, active model metadata |
| `GET /get_location_names` | supported localities |
| `POST /predict` | price estimate (`/predict_home_price` kept for legacy clients) |
| `GET /monitoring/summary`, `GET /monitoring/drift` | request metrics, input-drift summary |
| `GET /experiments/ab/results` | champion/challenger results (when `AB_TESTING_ENABLED=1`) |

The server also contains optional auth, billing (Stripe, only active when keys are set) and AI-chat routes. See `server/.env.example` for configuration. No secrets are committed.

## Testing

```bash
pytest tests -q            # backend and ML tests
cd client && npm run test:run   # frontend tests
```

GitHub Actions (`.github/workflows/ci.yml`) retrains with a smoke configuration, runs both test suites, type-checks and builds the client, and builds Docker images.

## Limitations

- Drift monitoring compares incoming inputs with training-set statistics. It does not measure true model degradation, which would need labelled outcomes.
- Predictions come from a tabular linear model on public listing data. Treat them as rough estimates, not valuations.
- Docker images and the Kubernetes manifests have not been verified end to end. Update image references in `k8s/` before applying.
- The live demo hosts the client. The API URL it uses depends on your deployment settings.

## License

No license file is included yet. All rights reserved by the author until one is added.
