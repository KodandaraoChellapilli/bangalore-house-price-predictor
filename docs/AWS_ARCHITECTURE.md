# EstateIQ AWS Architecture (Reference Design)

## Implemented vs Proposed
- Implemented now: local + containerized architecture, Kubernetes manifests, MLOps training artifacts.
- Proposed in this document: production AWS mapping.

## Reference Architecture
1. **Frontend**
   - S3 + CloudFront (static React build) or Amplify Hosting.
2. **Backend API**
   - ECS/Fargate or EKS deployment for Flask API.
3. **Artifacts & Data**
   - S3 buckets for model artifacts, reports, and datasets.
4. **MLOps**
   - Scheduled training jobs via ECS tasks or GitHub Actions.
   - MLflow tracking (self-hosted or managed equivalent).
5. **Event-driven Workloads**
   - Lambda for asynchronous tasks (webhook processing, report generation).
6. **Observability**
   - CloudWatch logs/metrics, alarms for error rate/latency.
7. **Secrets**
   - AWS Secrets Manager / SSM Parameter Store for API keys and payment secrets.

## Security Controls
- Principle of least privilege IAM roles.
- KMS encryption for S3 objects.
- WAF and throttling in front of API.
- TLS everywhere.

## Deployment Status
- AWS deployment is **documented**.
- No real AWS resources were provisioned from this environment.
