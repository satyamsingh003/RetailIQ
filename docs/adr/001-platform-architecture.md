# ADR 001: RetailIQ Platform Architecture

## Status
Accepted as the initial implementation direction.

## Context
RetailIQ needs to support batch and streaming data processing,
machine learning, business knowledge retrieval and AI-assisted
decision support.

## Decisions

1. Use Airflow for batch orchestration.
2. Use PySpark for distributed transformations.
3. Use PostgreSQL WAL and Debezium for CDC.
4. Use Kafka for event transport.
5. Use Spark Structured Streaming for streaming processing.
6. Adopt Bronze, Silver and Gold medallion layers.
7. Start with Parquet and MinIO, then introduce Iceberg.
8. Use Trino and dbt for analytical querying and transformations.
9. Use MLflow for ML experiment tracking and model lifecycle.
10. Use pgvector for RAG retrieval.
11. Use LangGraph for multi-agent orchestration.
12. Use FastAPI and Streamlit for application interfaces.
13. Use GitHub Actions and Jenkins for CI/CD.

## Design Principles

- Idempotent processing.
- Explicit data contracts.
- Source lineage.
- Tenant-aware data architecture.
- Observable pipelines.
- Testable business logic.
- Controlled agent tool execution.
- Human approval for consequential business actions.

## Consequences

The platform has multiple independently testable components.
Local infrastructure complexity will be managed by introducing
services in stages rather than starting every service at once.
