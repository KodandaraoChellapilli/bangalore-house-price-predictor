#!/usr/bin/env bash
set -euo pipefail

python -m pytest tests -q
cd client
npm run test:run
npm run build
