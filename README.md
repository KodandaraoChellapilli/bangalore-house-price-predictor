## EstateIQ - Production-Ready ML System

EstateIQ is an end-to-end machine learning system for Bangalore house price prediction, upgraded for ML Engineering and MLOps portfolio use.

### Business Problem

House pricing in Bangalore varies significantly by locality and property characteristics. EstateIQ estimates property price (INR lakhs) from:

- `total_sqft`
- `bhk`
- `bath`
- `location`

---

## Architecture

```mermaid
flowchart LR
  A[Dataset CSV] --> B[Data Validation - Pandera]
  B --> C[Preprocessing + Feature Engineering]
  C --> D[Train/Test Split]
  D --> E[Model Training + CV]
  E --> F[Evaluation + Reports]
  F --> G[MLflow Tracking]
  E --> H[Versioned Artifacts]
  H --> I[Flask API]
  I --> J[React Frontend]
  I --> K[Monitoring + Drift]
```

---

## Repository Structure

- `model/`: reproducible ML pipeline, evaluation, artifacts, MLflow integration
- `server/`: Flask API, request validation, model loading, monitoring endpoints, rate limiting
- `client/`: React + TypeScript UI with prediction flow and analytics
- `tests/`: backend integration tests and ML unit tests
- `.github/workflows/`: CI and deployment workflow templates
- `docker-compose.yml`: local production-style multi-service runtime

---

## ML Pipeline

Pipeline files:

- `model/preprocessing.py`
- `model/evaluate_model.py`
- `model/train_model.py`
- `model/requirements-train.txt`

Stages implemented:

1. Data ingestion
2. Data validation (Pandera)
3. Cleaning + feature engineering
4. Train/test split with reproducible seed
5. Model training and CV (Linear, Ridge, Lasso, ElasticNet, RandomForest, XGBoost when available)
6. Evaluation (`R2`, `MAE`, `MSE`, `RMSE`, `MAPE`)
7. Residual + actual-vs-predicted reporting
8. Per-location error analysis
9. Artifact versioning and model registration metadata

### Reproducibility

- Configurable seed via `--random-seed`
- Strict schema checks before training
- Preprocessing fit only on training folds through sklearn `Pipeline`
- Inference uses the same serialized pipeline artifact

---

## Model Tracking and Artifacts

Training output:

- `model/artifacts/latest/model_pipeline.joblib`
- `model/artifacts/latest/model_info.json`
- `model/artifacts/latest/feature_schema.json`
- `model/artifacts/latest/metrics.json`
- `model/artifacts/latest/reports/model_comparison.csv`
- `model/artifacts/latest/reports/residuals.png`
- `model/artifacts/latest/reports/actual_vs_predicted.png`
- `model/artifacts/latest/reports/per_location_error.csv`

MLflow logs:

- experiment name
- model and hyperparameters
- dataset fingerprint
- metrics
- run artifacts
- git commit hash

---

## Current Model Results

Most recent training selected model: `lasso` (based on blended holdout and CV error stability).

From latest `model_info.json`:

- `R2`: `0.8505`
- `MAE`: `18.4084`
- `RMSE`: `43.9248`
- `MAPE`: `0.2067`

Dataset metadata:

- raw rows: `13320`
- cleaned rows: `7239`
- location cardinality: `241`

---

## Backend API (Flask)

### Endpoints

- `GET /health`
- `GET /model/info`
- `GET /get_location_names`
- `POST /predict`
- `POST /predict_home_price` (legacy compatibility)
- `GET /monitoring/summary`
- `GET /monitoring/drift`
- `GET /openapi.json`
- `GET /docs`

### Production Improvements Added

- Pydantic request validation
- Structured logging with request IDs
- Rate limiting (`flask-limiter`)
- OpenAPI spec endpoint
- Monitoring counters (requests, errors, invalid inputs, latency)
- Prediction event logging and drift summary

Prediction response includes:

- predicted price
- currency/unit
- model version
- timestamp
- validation status

---

## Frontend (React + TypeScript)

Enhancements:

- Preserved existing UX and prediction workflow
- Uses new `/predict` and `/model/info` backend endpoints
- API health + model version indicator in UI
- Monitoring summary surfaced in dashboard
- Currency-aware prediction metadata support
- Removed direct client-side LLM key usage pattern in AI assistant service

---

## Monitoring and Drift

Monitoring data:

- request count
- error count and rate
- invalid input count
- average response time
- prediction distribution
- top locations

Drift endpoint:

- compares incoming feature distributions (`total_sqft`, `bhk`, `bath`) against training distribution proxies
- explicitly reports input drift status only (not true model performance drift)

---

## A/B Testing (Champion/Challenger)

EstateIQ backend now supports model-level A/B routing with deterministic request bucketing:

- champion variant: `primary`
- challenger variant: optional `challenger` artifact via env config
- response includes `model_variant` and `model_version`
- monitoring summary includes `variant_distribution`

Environment variables:

- `AB_TESTING_ENABLED=1`
- `AB_CHALLENGER_PERCENT=10`
- `CHALLENGER_PIPELINE_PATH=<path to challenger joblib>`
- `CHALLENGER_MODEL_INFO_PATH=<path to challenger model_info.json>`

---

## Kubernetes Deployment

Kubernetes manifests are included under `k8s/`:

- namespace + configmap
- backend deployment/service + HPA
- frontend deployment/service
- ingress
- `kustomization.yaml`

Apply to cluster:

```bash
kubectl apply -k k8s/
```

Update image references in deployment manifests before applying.

---

## Testing

### Python tests

Run:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest tests -q
```

Includes:

- preprocessing validation tests
- ML pipeline artifact-generation test
- backend integration tests (`/health`, `/model/info`, `/predict`, invalid payloads, legacy endpoint)

### Frontend tests

Run:

```bash
cd client
npm install
npm run test:run
```

Includes:

- prediction form validation and submit behavior
- app-level rendering and API/model status UI checks

---

## Docker

### Build and run locally

```bash
docker compose up --build
```

Services:

- backend: `http://localhost:5000`
- frontend: `http://localhost:8080`

### Verification

- health: `GET http://localhost:5000/health`
- predict: `POST http://localhost:5000/predict`

---

## CI/CD

Workflows:

- `.github/workflows/ci.yml`
  - Python deps install
  - pytest
  - ML smoke training run
  - frontend test + type-check + build
  - Docker image builds
- `.github/workflows/deploy.yml`
  - production build + deployment guard template
  - designed to use GitHub Secrets and controlled branch strategy

---

## Deployment Status

Local production preparation is complete (pipeline, API hardening, tests, Docker, CI).

Public deployment is **not performed in this environment** because account credentials/platform authorization are required.  
Use `DEPLOYMENT.md` plus CI workflows to deploy safely with real secrets and post-deploy health checks.

---

## Security Notes

- no API keys committed
- environment-variable based config
- backend input validation and error sanitization
- CORS configurable through `CORS_ORIGINS`
- rate limits enabled for prediction endpoints

---

## Known Limitations

- drift uses proxy baseline statistics; true model degradation needs delayed ground-truth labels
- Docker image build could not be executed here because Docker daemon was unavailable locally
- optional AI assistant is keyless fallback-only in frontend until a secure backend proxy is added

---

## Future Improvements

- champion/challenger online evaluation and canary rollouts
- feature store and dataset version registry
- model signature + input example in MLflow model logging
- persistent observability stack (Prometheus/Grafana/OpenTelemetry)
- automated retraining workflows and label backfill evaluation

---

> Legacy project README content from the initial version remains below for historical context.
# Bangalore Housing Price Prediction SaaS

Production-style end-to-end machine learning web app that predicts Bangalore house prices from:
- Total square feet
- BHK
- Bathrooms
- Location

Tech stack:
- Frontend: React + TypeScript + Vite + Tailwind CSS + Axios + Framer Motion
- Backend: Flask + Flask-CORS
- ML: Scikit-learn + NumPy + Pandas (model artifact loaded from pickle)

This project reuses the same modeling logic from your notebook (`FirstHousingprice (1) (1).ipynb`) with the same:
- cleaning steps
- feature engineering
- outlier rules
- one-hot encoding behavior
- feature column order

## Project Structure

```text
HousingPriceModel/
├── client/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.tsx
│   │   │   ├── Hero.tsx
│   │   │   ├── PredictionForm.tsx
│   │   │   ├── PriceResult.tsx
│   │   │   ├── LoadingSpinner.tsx
│   │   │   └── Footer.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── types/
│   │   │   └── types.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── .env.example
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── server/
│   ├── server.py
│   ├── util.py
│   ├── requirements.txt
│   └── .env.example
├── model/
│   ├── train_model.py
│   ├── bangalore_home_prices_model.pickle
│   ├── banglore_home_prices_model.pickle
│   └── columns.json
├── data/
│   └── bengaluru_house_prices.csv
├── DEPLOYMENT.md
└── README.md
```

## Features

- Dark themed modern SaaS-style UI
- Glassmorphism cards and gradient backgrounds
- Responsive layout for mobile/desktop
- Location list loaded from backend API on page load
- Prediction form validation
- Loading spinner + skeleton loading states
- Toast notifications for success and failure
- Animated transitions using Framer Motion
- Dark/light mode toggle
- Prediction history persisted in localStorage
- Trend chart using Chart.js (`react-chartjs-2`)

## API Endpoints

### `GET /get_location_names`
Response:
```json
{
  "locations": ["1st phase jp nagar", "indira nagar", "whitefield"]
}
```

### `POST /predict_home_price`
Request body:
```json
{
  "total_sqft": 1200,
  "bhk": 2,
  "bath": 2,
  "location": "indira nagar"
}
```

Response:
```json
{
  "estimated_price": 125.67
}
```

## Local Setup

## 1) Train model artifacts from notebook-equivalent pipeline

The script below reproduces the notebook preprocessing and exports:
- `model/bangalore_home_prices_model.pickle`
- `model/banglore_home_prices_model.pickle` (notebook-compatible filename)
- `model/columns.json` (auto-generated with lowercased feature order)

```bash
python model/train_model.py
```

## 2) Backend setup

```bash
cd server
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install packages:
```bash
pip install -r requirements.txt
```

Run server:
```bash
python server.py
```

Backend runs on `http://127.0.0.1:5000`.

## 3) Frontend setup

```bash
cd client
npm install
```

Create `.env` from example:
```bash
cp .env.example .env
```
On Windows PowerShell:
```bash
Copy-Item .env.example .env
```

Run frontend:
```bash
npm run dev
```

Frontend runs on `http://127.0.0.1:5173`.

## Environment Variables

### Frontend (`client/.env`)
- `VITE_API_BASE_URL`: backend base URL (example: `http://127.0.0.1:5000`)

### Backend (`server/.env` optional)
- `PORT`: Flask port (default `5000`)

## Deployment

Detailed deployment instructions are available in `DEPLOYMENT.md`.

## Frontend Architecture (Interview Explanation)

- `App.tsx` is the orchestrator:
  - loads locations on mount
  - manages prediction request state
  - persists and restores prediction history
  - passes typed props to presentational components
- `services/api.ts` centralizes HTTP logic using an Axios instance.
- `types/types.ts` ensures strongly typed request/response contracts.
- Components are modular:
  - `Navbar`: branding + theme toggle
  - `Hero`: marketing heading and value proposition
  - `PredictionForm`: validated user input workflow
  - `PriceResult`: prediction output + trend + history
  - `Footer`: product footer

## Backend Architecture (Interview Explanation)

- `server.py` hosts API routes and request validation.
- `util.py` handles model artifact loading and prediction logic.
- Artifacts are loaded once in memory to avoid repeated disk I/O.
- API returns clean JSON responses and HTTP 400 on invalid inputs.

## End-to-End Request Lifecycle

1. User submits the form on frontend.
2. `PredictionForm` sends typed payload to `predictPrice()` in API service.
3. Axios performs POST to Flask `/predict_home_price`.
4. Flask validates payload and calls `util.get_estimated_price()`.
5. Utility builds NumPy feature vector and executes model prediction.
6. Backend returns `estimated_price` JSON.
7. Frontend shows result card, pushes to local history, updates chart, and shows toast.

## ML Prediction Workflow

- `columns.json` defines feature ordering.
- Model expects vector format:
  - index 0: `sqft`
  - index 1: `bath`
  - index 2: `bhk`
  - remaining one-hot encoded locations
- Unknown location fallback keeps one-hot vector all zeros.

## Real-world Production Considerations

- Add API authentication/rate limiting before public exposure.
- Add monitoring (request logs, model latency, error rates).
- Version model artifacts and support rollback.
- Add data drift checks and retraining pipeline.
- Move localStorage history to database for multi-device persistence.
