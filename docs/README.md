# Tài liệu dự án

Tài liệu được tổ chức theo câu hỏi cần trả lời và trách nhiệm vận hành.

## Bắt đầu từ đâu

- [Cấu trúc repository](engineering/project-structure.md): file nào thuộc về đâu và ranh giới giữa ETL, orchestration, analytics.
- [CDC và serving projections](architecture/cdc-projections.md): luồng MySQL đến Kafka, MongoDB và Redis.
- [Spark và MySQL staging](architecture/spark-mysql-staging.md): backfill lịch sử và canonical merge.
- [Runbook](operations/runbook.md): health check, lỗi thường gặp và recovery.

## Business và analytics

- [Business requirements](business/brd.md)
- [Product requirement summary](business/prs.md)
- [Cây KPI](business/kpi-tree.md)
- [Danh mục metric](business/metric-catalog.md)
- [Hướng dẫn phân tích](business/analytics-guide.md)
- [Thiết kế dashboard](business/dashboard-design.md)
- [Analytics notebook](../notebooks/github_activity_analysis.ipynb)

## Data contract và quality

- [Source inventory](data/source-inventory.md)
- [Data dictionary](data/data-dictionary.md)
- [Canonical model và lineage](data/canonical-model.md)
- [Data quality audit](data/data-quality-audit.md)
- [Batch foundation](data/batch-foundation.md)

## Vận hành

- [Monitoring và alerting](operations/monitoring.md)
- [Backup, rollback và disaster recovery](operations/disaster-recovery.md)
- [Validation evidence](operations/validation-evidence.md)
- [Hồ sơ tổng hợp](final-project-dossier.md)
