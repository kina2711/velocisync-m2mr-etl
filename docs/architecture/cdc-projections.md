# CDC và Serving Projections

## Thiết kế

```text
canonical_activity_event trong MySQL
  → row-based binlog
  → Debezium MySQL connector
  → Kafka topic velocisync.{MYSQL_DATABASE}.canonical_activity_event
  → KafkaCdcRunner / ProjectionConsumer
  ├── MongoProjection: replace/delete theo event_id
  └── RedisProjection: cache set/delete activity-event:{event_id}
```

## Quy tắc correctness

1. CDC contract chỉ nhận operation `c`, `r`, `u`, `d` có `event_id` hợp lệ.
2. MongoDB dùng replacement upsert với `_id=event_id`; retry vì vậy là idempotent.
3. Redis dùng key theo event ID và delete invalidation; đây là cache state có thể tái tạo.
4. Checkpoint chỉ tiến lên sau khi tất cả projection cấu hình thành công.
5. Nếu projection lỗi, checkpoint không đổi và Kafka offset có thể retry an toàn.

## Cấu hình runtime

- [Docker Compose](../../docker/docker-compose.yml) bật MySQL row-based binlog, Kafka, Debezium Connect, MongoDB, Redis và Docker volumes.
- [config/.env.example](../../config/.env.example) chỉ chứa placeholder. Sao chép thành `.env` và không commit file này.
- [Script đăng ký connector](../../scripts/register_debezium_connector.ps1) dựng config từ `.env`; MySQL user cần replication privileges trước khi gọi Debezium REST API.
- [Kafka runner](../../src/velocisync/streaming/kafka_runner.py) cần dependency `.[cdc]` khi chạy local.
- Kafka dùng hostname nội bộ `kafka:9092`; `projection-runner` cần chạy trong Docker network.

## Trạng thái kiểm chứng

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| CDC contract, projection và checkpoint | Pass | `tests/integration/test_cdc_projections.py` |
| Retry sau Mongo outage mô phỏng | Pass | Checkpoint giữ nguyên đến khi retry thành công |
| Compose syntax và interpolation | Pass | `docker compose -f docker/docker-compose.yml --env-file .env config --quiet` |
| Containers và Debezium registration | Pass | MySQL healthy; connector và task `RUNNING` |
| MySQL → Debezium → Kafka | Pass | Event smoke đi qua Debezium envelope |
| Kafka → MongoDB và Redis | Pass | Event được kiểm tra ở cả hai serving store |

## Rủi ro vận hành

Smoke test chứng minh đường đi của event, không chứng minh throughput production, freshness SLO liên tục hay recovery dưới tải. Những nội dung này cần được theo dõi bằng lag metric, retry policy, DLQ và load test.
