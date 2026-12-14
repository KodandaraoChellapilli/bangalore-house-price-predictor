## EstateIQ Deployment (Updated Production Path)

This project now supports:

- reproducible ML training and versioned artifacts (`model/artifacts/latest`)
- hardened Flask API with `/predict`, `/model/info`, `/monitoring/*`
- Dockerized frontend/backend services
- CI validation workflows

### 1) Train and package artifacts

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r model/requirements-train.txt
python model/train_model.py
```

Ensure these are present before backend deploy:

- `model/artifacts/latest/model_pipeline.joblib`
- `model/artifacts/latest/model_info.json`
- `model/artifacts/latest/feature_schema.json`
- `model/columns.json`

### 2) Backend deploy

- Runtime: Python `3.11.9` recommended
- Install command: `pip install -r server/requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT server:app`
- Required env vars:
  - `PORT` (platform-supplied)
  - `CORS_ORIGINS` (set your frontend origin)
  - `RATE_LIMIT` (example: `500 per hour`)
  - `PREDICT_RATE_LIMIT` (example: `120 per minute`)

### 3) Frontend deploy

- Root: `client`
- Install: `npm install`
- Build: `npm run build`
- Set `VITE_API_BASE_URL=https://<your-backend-domain>`

### 4) Docker deployment option

```bash
docker compose up --build
```

Frontend: `http://localhost:8080`  
Backend: `http://localhost:5000`

### 5) Post-deploy smoke checks

1. `GET /health`
2. `GET /model/info`
3. `POST /predict` with valid payload
4. `GET /monitoring/summary`

Only mark deployment complete after these checks pass over HTTPS on live URLs.

---

# Deployment Guide

## Backend Deployment (Render / Railway / AWS EC2)

## Required files
- `server/server.py`
- `server/util.py`
- `server/requirements.txt`
- `model/bangalore_home_prices_model.pickle`
- `model/columns.json`

## Build/start commands
- Install: `pip install -r requirements.txt` (or `pip install -r server/requirements.txt`)
- Start (production): `gunicorn --bind 0.0.0.0:$PORT server:app`
- Start (local dev): `python server/server.py`

## Environment
- `PORT` is optional locally; platforms usually inject it automatically.
- Pin Python to `3.11.9` for hosted builds (Render dashboard `PYTHON_VERSION=3.11.9` or keep the repo `.python-version` file).
- Dependency markers in `server/requirements.txt` allow fallback installs on Python `3.12+` hosts, but `3.11.9` remains the recommended runtime for model compatibility.

## Notes
- Keep `model/` folder deployed with backend service.
- Enable HTTPS via platform defaults.
- Add request logging and rate limits for production.

## Frontend Deployment (Vercel / Netlify)

## Build settings
- Root directory: `client`
- Install command: `npm install`
- Build command: `npm run build`
- Publish directory: `client/dist` (Netlify) or auto-detected dist (Vercel)

## Environment variable
- `VITE_API_BASE_URL=https://<your-backend-domain>`

## Optional optimization
- Add CDN caching headers for static assets.
- Configure custom domain and strict HTTPS.

## Post-deploy verification

1. Open frontend and confirm location dropdown loads.
2. Call backend health endpoint:
   - `GET /health`
3. Run a sample prediction:
   - `POST /predict_home_price`
4. Verify CORS behavior from deployed frontend origin.
