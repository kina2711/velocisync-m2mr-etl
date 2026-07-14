# CDC Projections theo Batch

Projection runner gom CDC record theo batch trước khi checkpoint Kafka offset. Cách này giảm Kafka commit overhead sau Spark backfill lớn, đồng thời giữ quy tắc safety: offset chỉ được commit sau khi MongoDB và Redis đã áp dụng projection.

Chạy một operational batch có giới hạn:

```powershell
docker compose -f docker/docker-compose.yml --env-file .env --profile runner run --rm projection-runner --checkpoint-db var\m10-cdc.db --max-messages 1000 --batch-size 100
```

Runner phát JSON throughput evidence. Ở quy mô lớn hơn, hướng tối ưu tiếp theo là MongoDB `bulk_write` và Redis pipelining; batching Kafka commit tăng throughput mà không làm giảm correctness của từng record.
