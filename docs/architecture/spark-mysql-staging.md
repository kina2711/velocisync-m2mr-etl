# Spark đến MySQL Staging

Spark chỉ ghi các row đã qua validation và có canonical shape vào `spark_activity_event_staging`, được phân tách logic bằng `batch_run_id`. Sau đó `merge_spark_batch` upsert dimension và insert immutable event bằng `INSERT IGNORE`.

Thiết kế này giữ replay idempotent. Collision cùng ID nhưng payload khác không được procedure tự xử lý im lặng; writer phải phân loại thành reject trước khi ghi staging.

Staging là ranh giới cho replay, debug và reconciliation, không phải source of truth thứ hai. Debezium chỉ quan sát mutation trên canonical MySQL và tiếp tục sở hữu downstream projection.

Chạy backfill:

```powershell
docker compose -f docker/docker-compose.yml --env-file .env --profile spark run --rm --build spark-backfill --input data/raw/github-archive/2015-03-01-0.json
```
