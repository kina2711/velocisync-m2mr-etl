# VeloCiSync M2MR ETL Pipeline

<p align="left">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white" alt="Python 3.14"></a>
  <a href="https://spark.apache.org/"><img src="https://img.shields.io/badge/Apache%20Spark-4.1.2-E25A1C?logo=apachespark&logoColor=white" alt="Apache Spark"></a>
  <a href="https://www.mysql.com/"><img src="https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white" alt="MySQL"></a>
  <a href="https://debezium.io/"><img src="https://img.shields.io/badge/Debezium-CDC-4C8CBF" alt="Debezium"></a>
  <a href="https://kafka.apache.org/"><img src="https://img.shields.io/badge/Apache%20Kafka-3.0-231F20?logo=apachekafka&logoColor=white" alt="Kafka"></a>
  <a href="https://www.mongodb.com/"><img src="https://img.shields.io/badge/MongoDB-8.0-47A248?logo=mongodb&logoColor=white" alt="MongoDB"></a>
  <a href="https://redis.io/"><img src="https://img.shields.io/badge/Redis-7.4-DC382D?logo=redis&logoColor=white" alt="Redis"></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker"></a>
</p>

VeloCiSync M2MR là một project Data Engineering mô phỏng một bài toán rất quen thuộc: dữ liệu lịch sử nằm trong file, còn hệ thống phục vụ cần dữ liệu mới được đồng bộ nhanh và nhất quán đến nhiều nơi.

Project không cố gắng biến mọi thứ thành một pipeline duy nhất. Batch và CDC giải hai vấn đề khác nhau:

- Spark xử lý backfill từ GitHub Archive JSON Lines.
- MySQL lưu mô hình canonical và là nguồn dữ liệu đáng tin cậy.
- Debezium, Kafka và projection runner đưa thay đổi từ MySQL đến MongoDB và Redis.

## Bối cảnh

GitHub Archive cung cấp event theo giờ dưới dạng JSON Lines. Đây là nguồn phù hợp để học cách xử lý dữ liệu semi-structured, nhưng bản thân file không giải quyết được các câu hỏi vận hành:

- Nếu backfill bị chạy lại, có tạo duplicate không?
- Một event ID trùng nhưng payload khác thì xử lý thế nào?
- Làm sao đưa cùng một thay đổi sang document store và cache mà không dual-write từ Spark?
- Khi projection bị chậm, làm sao biết dữ liệu đang ở chặng nào?

VeloCiSync giải bài toán này bằng canonical data model, staging boundary, batch audit, rejected records và CDC.

## Luồng pipeline

![VeloCiSync pipeline architecture](docs/assets/pipeline-architecture.png)

```mermaid
flowchart LR
    A[GitHub Archive JSONL] --> B[Apache Spark]
    B --> C[MySQL Staging]
    C --> D[Canonical MySQL]
    D --> E[Debezium]
    E --> F[Kafka]
    F --> G[Projection Runner]
    G --> H[MongoDB]
    G --> I[Redis]
    B -. rejects and audit .-> J[Batch audit]
    D -. lineage .-> J
```

### 1. Backfill dữ liệu lịch sử

Spark đọc các partition JSONL, chuẩn hóa event theo canonical contract và tách record không hợp lệ ra khỏi record hợp lệ. Record hợp lệ được đưa vào MySQL staging cùng `batch_run_id`; staging là ranh giới để kiểm tra, replay và điều tra trước khi dữ liệu được merge vào canonical tables.

### 2. Canonical MySQL

`canonical_activity_event` là system of record. Event ID là immutable. Cùng ID và cùng payload là retry hợp lệ; cùng ID với payload khác là conflict cần quarantine. Dimension `actor` và `repository` được upsert, còn event chỉ được insert một lần.

### 3. CDC và các serving store

Debezium đọc MySQL binlog và publish thay đổi canonical event vào Kafka. Projection runner xử lý Kafka theo batch, checkpoint offset sau khi MongoDB và Redis đã nhận projection. MongoDB giữ event document để truy vấn linh hoạt; Redis giữ cache event theo key `activity-event:<event_id>` với TTL.

### 4. Data quality và reconciliation

Mỗi batch có audit counts cho source, accepted, inserted, duplicate, rejected và conflict. Malformed JSON hay contract violation không làm hỏng toàn bộ batch; chúng được giữ lại với lý do để có thể điều tra và sửa nguồn.

## Những gì đã được kiểm chứng

- Spark dry-run đọc 438,018 GitHub events từ 24 source partitions.
- Một partition 17,786 events được backfill vào MySQL staging và canonical model.
- Replay cùng input không tạo canonical event mới.
- Fixture mixed-quality trả về 2 inserted, 1 duplicate và 2 rejected trên 5 source records.
- Event `2614940515` đã đi từ MySQL qua Debezium/Kafka đến cả MongoDB và Redis.
- Projection runner hỗ trợ Kafka offset commit theo batch và phát throughput metric.

## Cài đặt và khởi chạy

### Điều kiện cần có

- Docker Desktop đang chạy.
- Python 3.11 đến 3.14 để chạy tests và CLI local.
- GNU Make là tùy chọn; mọi lệnh đều có thể chạy trực tiếp bằng PowerShell.

### 1. Tạo cấu hình local và khởi động stack

```powershell
Copy-Item config\.env.example .env
docker compose -f docker/docker-compose.yml --env-file .env up -d
```

Điền thông tin local trong `.env`. File này không được commit.

### 2. Tạo database schema

```powershell
Get-Content -Raw migrations\001_canonical_schema.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
Get-Content -Raw migrations\002_spark_batch_audit.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
Get-Content -Raw migrations\003_spark_staging_merge.sql | docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
```

### 3. Đăng ký Debezium connector

```powershell
powershell -ExecutionPolicy Bypass -File scripts\register_debezium_connector.ps1
```

Kiểm tra connector:

```powershell
Invoke-RestMethod http://localhost:8083/connectors/velocisync-canonical-events/status | ConvertTo-Json -Depth 8
```

### 4. Chạy Spark backfill

Chạy một partition trước để quan sát nhanh:

```powershell
docker compose -f docker/docker-compose.yml --env-file .env --profile spark run --rm --build spark-backfill --input data/raw/github-archive/2015-03-01-0.json
```

Chạy lại cùng `--batch-run-id` để kiểm tra replay. Kết quả đúng có `merge_affected_rows: 0`.

### 5. Chạy projection runner

```powershell
docker compose -f docker/docker-compose.yml --env-file .env --profile runner run --rm --build projection-runner --checkpoint-db var\cdc-checkpoints.db --max-messages 1000 --batch-size 100
```

Verify một event đã được project:

```powershell
python -m velocisync.cli.verify_projections --event-id 2614940515
```

## Lệnh phát triển

```powershell
python -m pytest -q
python -m compileall -q src
docker compose -f docker/docker-compose.yml --env-file .env ps
```

Chạy notebook analytics:

```powershell
python -m pip install -e ".[analytics]"
jupyter notebook notebooks\github_activity_analysis.ipynb
```

Notebook trả lời các business questions trong `docs/business/analytics-guide.md`, dựng dashboard prototype và xuất analytical artifacts vào `docs/analytics/`.

Nếu đã cài GNU Make:

```powershell
make help
make test
make up
make migrate
```

## Cấu trúc project

```text
config/        Mẫu cấu hình runtime; secret local vẫn nằm trong .env
data/          Raw source bất biến và vùng processed có thể tái tạo
docker/        Docker Compose, container images và Debezium assets
migrations/    MySQL canonical, audit và staging schema
notebooks/     Source code phân tích và dashboard prototype
pipelines/     Entrypoint điều phối batch pipeline
scripts/       Script vận hành stack và Debezium
src/           Package ETL, analytics, CDC và serving projections
tests/         Unit test, integration test và fixture nhỏ
docs/          Business, architecture, data contract và runbook
```

## Tài liệu tham khảo

- [Documentation index](docs/README.md)
- [Project structure](docs/engineering/project-structure.md)
- [Data model](docs/data/canonical-model.md)
- [Spark staging design](docs/architecture/spark-mysql-staging.md)
- [CDC projections](docs/architecture/cdc-projections.md)
- [Operations runbook](docs/operations/runbook.md)
- [Analytics notebook](notebooks/github_activity_analysis.ipynb)

## Giới hạn hiện tại

Project chủ đích chạy local để chứng minh end-to-end flow trước khi triển khai distributed. Spark hiện vẫn materialize accepted events tại driver trước khi ghi staging. MongoDB và Redis projection write theo từng record, trong khi Kafka commit theo batch. Bước phát triển tiếp theo là distributed JDBC write, MongoDB bulk write, Redis pipelining, retry/DLQ và consumer-lag alerting.
