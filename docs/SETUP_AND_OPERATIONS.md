# EstateIQ Setup and Operations

## Local Setup (Windows PowerShell)

## 1) Python and Backend

```powershell
python -m venv .venv_ci
.\.venv_ci\Scripts\activate
python -m pip install -r requirements-dev.txt
```

Run backend:

```powershell
python server/server.py
```

Backend default URL:
- `http://127.0.0.1:5000`

## 2) Frontend

```powershell
cd client
npm install
npm run dev
```

Frontend default URL:
- `http://127.0.0.1:5173`

Set frontend API base:
- `client/.env`
- `VITE_API_BASE_URL=http://127.0.0.1:5000`

## 3) Model Training Pipeline

```powershell
python model/train_model.py
```

Optional training dependencies:

```powershell
python -m pip install -r model/requirements-train.txt
```

## 4) Docker Compose

```powershell
docker compose up --build
```

Expected:
- frontend: `http://localhost:8080`
- backend: `http://localhost:5000`

## 5) Kubernetes (Local cluster)

```powershell
kubectl apply -k k8s/
```

Before apply:
- update image references in manifests to your tagged images.

## 6) Billing/Stripe Test Mode Configuration

`server/.env` examples:

- `STRIPE_SECRET_KEY=sk_test_...`
- `STRIPE_WEBHOOK_SECRET=whsec_...`
- `APP_BASE_URL=http://127.0.0.1:5173`
- `DEV_TESTING_MODE=1`

Webhook forwarding (example with Stripe CLI):

```powershell
stripe listen --forward-to localhost:5000/billing/webhook
```

## 7) Verification Commands

Backend + ML tests:

```powershell
.\.venv_ci\Scripts\python.exe -m pytest tests -q
```

Frontend tests:

```powershell
cd client
npm run test:run
```

Frontend production build:

```powershell
cd client
npm run build
```

## 8) Core Manual Smoke Workflow

1. Open frontend.
2. Run one prediction.
3. Confirm dashboard updates.
4. Register and login in billing section.
5. Select plan and start checkout.
6. Confirm webhook-updated subscription status.
7. Check payment history.

## 9) Incident/Debug Checklist

- Health endpoint down:
  - check backend process and `PORT`.
- Pricing/checkout API failures:
  - verify auth token, stripe envs, and CORS origins.
- Webhook not updating subscription:
  - verify webhook secret and forwarded endpoint.
- Prediction endpoint errors:
  - confirm model artifacts exist and are loadable.
