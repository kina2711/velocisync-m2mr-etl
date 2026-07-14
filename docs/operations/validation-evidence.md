# Bằng chứng kiểm chứng

**Ngày kiểm tra**: 2026-07-14  
**Phạm vi**: local development stack cho `velocisync_m2mr`.

| Control | Lệnh hoặc kiểm tra | Kết quả |
|---|---|---|
| Unit và integration tests | `python -m pytest -q` | Pass: 14 tests |
| Syntax compilation | `python -m compileall -q src` | Pass |
| Compose configuration | `docker compose -f docker/docker-compose.yml --env-file .env --profile runner config --quiet` | Pass |
| Debezium connector | `scripts/register_debezium_connector.ps1` | Connector và task `RUNNING` |
| End-to-end projection | `python -m velocisync.cli.verify_projections --event-id 2614940515` | Có trong MongoDB và Redis |
| Source analytics | Notebook trên 24 partitions | 438.018 records, quality gate pass |

Local proof xác nhận luồng MySQL → Debezium → Kafka → projection runner → MongoDB/Redis. Trường hợp runner báo zero record sau lần consume thành công là expected khi offset đã được commit.

## Release gates còn mở

- Chưa lưu run evidence từ GitHub Actions.
- Backup/restore chưa được diễn tập trên stack sạch.
- Chưa có load test cho latency, throughput và resource usage ở x10, x100, x1000.

Không mô tả môi trường local này là production-ready trước khi ba gate trên có bằng chứng.
