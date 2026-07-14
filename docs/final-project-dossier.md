# Hồ sơ tổng hợp VeloCiSync M2MR

## Tóm tắt

VeloCiSync xử lý hai nhu cầu khác nhau trên cùng một canonical contract: Spark backfill dữ liệu GitHub Archive lịch sử vào MySQL, còn Debezium và Kafka vận chuyển thay đổi mới đến MongoDB và Redis. Thiết kế tránh dual-write từ batch job và giữ MySQL là system of record.

Kết quả local đã chứng minh được tính replay-safe, accounting cho record hợp lệ và bị reject, CDC end-to-end, cùng analytical notebook trên 438.018 events. Đây là project portfolio chạy local; chưa có bằng chứng để tuyên bố production-ready.

## Phạm vi tài liệu

### Business và sản phẩm

- [Business requirements](business/brd.md)
- [Product requirement summary](business/prs.md)
- [Cây KPI](business/kpi-tree.md)
- [Danh mục metric](business/metric-catalog.md)
- [Hướng dẫn phân tích](business/analytics-guide.md)
- [Thiết kế dashboard](business/dashboard-design.md)

### Data và analytics

- [Source inventory](data/source-inventory.md)
- [Data dictionary](data/data-dictionary.md)
- [Data quality audit](data/data-quality-audit.md)
- [Canonical model](data/canonical-model.md)
- [Analytics notebook](../notebooks/github_activity_analysis.ipynb)

### Architecture và engineering

- [Cấu trúc repository](engineering/project-structure.md)
- [Spark đến MySQL staging](architecture/spark-mysql-staging.md)
- [CDC projections](architecture/cdc-projections.md)
- [Batch projection](architecture/m10-batch-projections.md)
- [Docker Compose](../docker/docker-compose.yml)
- [CI workflow](../.github/workflows/ci.yml)

### Operations

- [Monitoring](operations/monitoring.md)
- [Disaster recovery](operations/disaster-recovery.md)
- [Runbook](operations/runbook.md)
- [Validation evidence](operations/validation-evidence.md)

## Quyết định thiết kế chính

| Quyết định | Lý do | Trade-off còn lại |
|---|---|---|
| MySQL giữ canonical authority | Một nơi quyết định tính đúng của event | Write throughput bị giới hạn trước khi scale database |
| Staging theo `batch_run_id` | Cho phép audit, replay và điều tra batch | Cần retention policy để staging không tăng vô hạn |
| CDC thay cho dual-write | Giảm inconsistency giữa canonical và serving stores | Phải giám sát connector status và consumer lag |
| MongoDB, Redis là rebuildable projections | Recovery không làm thay đổi canonical data | Rebuild lớn cần bulk writer và capacity plan |
| Source raw bất biến | Bảo toàn lineage và khả năng tái hiện | Cần object storage và lifecycle policy khi dữ liệu tăng |

## Release gates còn mở

- CI cần có run evidence trên GitHub Actions.
- Backup và restore cần được diễn tập trên stack sạch.
- Chưa có load test cho latency, throughput và resource usage ở x10, x100, x1000.
- Spark hiện materialize accepted events tại driver trước khi ghi MySQL; phải chuyển sang distributed write trước khi tăng volume đáng kể.
- Projection writes vẫn theo record; cần MongoDB bulk write, Redis pipeline và DLQ trước khi vận hành dài hạn.
