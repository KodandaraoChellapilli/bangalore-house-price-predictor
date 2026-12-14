# ClickHouse Evaluation for EstateIQ

## Goal
Assess whether ClickHouse should replace or complement DuckDB for high-scale analytical workloads.

## Current State
- Implemented analytical store: DuckDB (`server/estateiq.duckdb`, `data/analytics.duckdb`)
- Typical workload today: local development analytics, A/B experiment summaries, payment/event history reporting.

## Candidate ClickHouse Use Cases
- High-throughput prediction event ingestion at production traffic scale.
- Long-retention analytical queries across millions of events.
- Real-time BI dashboards with multi-dimensional filters.
- Multi-tenant reporting for enterprise customers.

## Tradeoff Summary
- **DuckDB strengths:** simple local embedding, low ops overhead, excellent dev velocity.
- **ClickHouse strengths:** distributed OLAP performance, high ingestion rate, scalable retention.
- **DuckDB limits:** not ideal for always-on multi-user cloud analytics at very high scale.
- **ClickHouse limits:** additional infra complexity and operational burden.

## Recommendation
1. Keep DuckDB as the default analytics engine for portfolio/local/staging workflows.
2. Introduce ClickHouse in production when:
   - prediction events exceed current DB throughput targets, or
   - BI latency/retention requirements outgrow DuckDB limits.

## Implementation Status
- ClickHouse integration is **evaluated/documented**.
- ClickHouse deployment is **not yet implemented** in this repository.
