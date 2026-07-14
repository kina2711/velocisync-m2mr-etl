# Pipeline entrypoints

Thư mục này chỉ chứa entrypoint điều phối runtime. Business rule và data contract phải được triển khai trong `src/velocisync/` để test và tái sử dụng được.

## Batch backfill

`run_spark_backfill.sh` là entrypoint của Spark container. Luồng thực thi:

```text
data/raw/github-archive
  -> Spark source reader
  -> canonical validation
  -> MySQL staging
  -> database-side canonical merge
```

Docker Compose gọi entrypoint này; người dùng không cần chạy shell script trực tiếp trên Windows.

## CDC projection

CDC runner được đóng gói bằng `velocisync.cli.run_projections` trong Docker image. Nó đọc canonical change từ Kafka rồi cập nhật MongoDB và Redis trước khi checkpoint offset.

## Nguyên tắc mở rộng

- Mỗi pipeline có một entrypoint rõ ràng và một owner.
- Entrypoint chỉ parse argument, dựng dependency và gọi component; không chứa logic transform dài.
- Retry phải idempotent; checkpoint không được tiến lên khi một serving projection thất bại.
- Backfill và CDC dùng chung canonical contract nhưng không ghi song song vào cùng downstream store.
