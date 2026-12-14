#!/usr/bin/env bash
set -euo pipefail

kubectl apply -k k8s/
kubectl rollout status deployment/estateiq-backend -n estateiq
kubectl rollout status deployment/estateiq-frontend -n estateiq
