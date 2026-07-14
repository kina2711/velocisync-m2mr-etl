# Cấu trúc repository

Repository dùng `src layout` để package Python có thể cài đặt và test giống cách container sử dụng. Mẫu `etl/extract-transform-load` nằm bên trong `src/velocisync`, không lặp lại ở root.

```text
velocisync-m2mr-etl/
├── config/                     template cấu hình không chứa secret
├── data/
│   ├── raw/github-archive/     source JSON Lines bất biến
│   └── processed/              output local có thể tái tạo
├── docker/                     Compose, Dockerfile và Debezium asset
├── docs/                       business, data, architecture, operations
├── migrations/                 MySQL schema theo thứ tự áp dụng
├── notebooks/                  source code phân tích và dashboard prototype
├── pipelines/                  runtime entrypoint
├── scripts/                    thao tác quản trị và bootstrap
├── src/velocisync/
│   ├── analytics/              metric logic
│   ├── cli/                    adapter dòng lệnh
│   ├── domain/                 canonical entities và quality codes
│   ├── etl/
│   │   ├── extract/            source discovery và profiling
│   │   ├── transform/          validation và normalization
│   │   └── load/               staging, merge và persistence
│   ├── projections/            MongoDB và Redis serving models
│   ├── reconciliation/         audit và accounting controls
│   ├── spark/                  Spark runtime adapter
│   └── streaming/              CDC contract, consumer và checkpoint
├── tests/
│   ├── fixtures/               dữ liệu nhỏ, deterministic
│   ├── integration/            nhiều component trong process
│   └── unit/                   business rule độc lập
├── Makefile
├── pyproject.toml
└── README.md
```

## Quy tắc đặt file

| Loại thay đổi | Vị trí | Không đặt tại |
|---|---|---|
| Source adapter mới | `src/velocisync/etl/extract/` | notebook, `scripts/` |
| Business transform | `src/velocisync/etl/transform/` | CLI, Dockerfile |
| Sink hoặc staging writer | `src/velocisync/etl/load/` | migration SQL |
| Orchestration entrypoint | `pipelines/` hoặc `src/velocisync/cli/` | domain model |
| Schema change | `migrations/` | startup shell script |
| Analytical exploration | `notebooks/` | production consumer |
| Operational procedure | `docs/operations/` | README root nếu quá chi tiết |

## Những gì không được commit

- `.env`, password, token hoặc connection string thật.
- Dataset raw, output processed và checkpoint database.
- `__pycache__`, `.pyc`, `.pytest_cache`, notebook checkpoint và package metadata sinh ra khi cài editable.
- Snapshot debug lớn không có retention hoặc consumer rõ ràng.

## Ranh giới khi scale

- Ở x10, có thể giữ local Spark nhưng cần theo dõi thời gian batch và kích thước staging.
- Ở x100, phải thay việc materialize toàn bộ accepted event tại driver bằng distributed JDBC writer và partition strategy.
- Ở x1000, cần object storage, Spark cluster, schema registry, Kafka partitions theo throughput, bulk projection và observability tập trung.

Việc tăng scale không thay đổi canonical ownership: MySQL vẫn là authority trong phạm vi thiết kế hiện tại; MongoDB và Redis là projection có thể rebuild.
