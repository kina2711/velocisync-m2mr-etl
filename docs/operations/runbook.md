# Runbook vận hành

## Health check thông thường

```powershell
docker compose -f docker/docker-compose.yml --env-file .env ps
powershell -ExecutionPolicy Bypass -File scripts\register_debezium_connector.ps1
python -m pytest -q
```

Kết quả mong đợi: MySQL `healthy`, services đang chạy, connector/task `RUNNING`, test pass.

## Lỗi thường gặp

| Triệu chứng | Nguyên nhân thường gặp | Chẩn đoán | Recovery |
|---|---|---|---|
| `Kafka records observed: 0` | Sai topic hoặc offset đã commit | Kiểm tra topic `velocisync.{MYSQL_DATABASE}.canonical_activity_event` và connector status | Dùng group/checkpoint đúng; chỉ tạo checkpoint mới cho smoke test |
| Connector RUNNING nhưng không có record | Snapshot xong trước write hoặc thiếu binlog privileges | Xem Connect logs và task status | Grant privileges, register lại rồi tạo canonical event mới |
| `RELOAD/FLUSH_TABLES` error | MySQL user thiếu Debezium privilege | Xem connector error | Chạy `scripts/grant_debezium_privileges.ps1` |
| MongoDB/Redis không có projection | Runner cũ, sai topic/checkpoint hoặc target lỗi | Chạy runner và verify event | Rebuild runner, replay và reconcile |
| Reconciliation fail | Projection lag, code lỗi hoặc source/canonical mismatch | So audit, count và checksum | Dừng publish, repair/replay target; không mutate canonical |
| Đổi credential nhưng service dùng giá trị cũ | Docker volume đã initialize | Kiểm tra active user/database | Migrate credential hoặc reset volume có chủ đích |

## Severity

- **SEV-1**: mất/corrupt canonical data hoặc lộ credential — dừng write và xử lý ngay.
- **SEV-2**: reconciliation fail quá SLA hoặc CDC unavailable — dừng publish output bị ảnh hưởng.
- **SEV-3**: Redis unavailable khi canonical và MongoDB vẫn tốt — khôi phục cache và theo dõi.

## Postmortem template

```markdown
# Incident: <title>
Thời gian UTC:
Severity:
Business impact:
Detection signal:
Timeline:
What happened:
Five whys / system root cause:
Business root cause:
Immediate remediation:
Preventive actions (owner, due date):
Technical debt còn lại:
```
