# Backup, rollback và disaster recovery

## Nguyên tắc

- MySQL canonical data và schema là ưu tiên recovery cao nhất.
- MongoDB là rebuildable projection; Redis là disposable cache.
- Không copy dữ liệu từ serving target ngược về canonical MySQL.

| Asset | Phương thức | Tần suất | Retention | Bằng chứng restore |
|---|---|---|---|---|
| MySQL schema/data | Logical dump và restore test | Hàng ngày; trước migration | 30 ngày | Restore isolated DB, count/checksum reconcile |
| Debezium config | Versioned registration script | Mỗi thay đổi | Git history, không chứa secret | Register vào Connect sạch |
| MongoDB projection | Snapshot tùy chọn | Hàng ngày nếu có external consumer | 7 ngày | Ưu tiên rebuild từ canonical |
| Redis | AOF snapshot tùy chọn | Chỉ để tiện vận hành | 1 ngày | Repopulate từ durable data |

## Backup local

```powershell
New-Item -ItemType Directory -Force backups | Out-Null
docker compose -f docker/docker-compose.yml --env-file .env exec -T mysql sh -c 'mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' > backups\canonical-latest.sql
```

`backups/` và `.env` không được commit.

## Rollback decision tree

1. **Lỗi projection code**: dừng runner, quay về image/code trước, reset projection/checkpoint bị ảnh hưởng, replay CDC và reconcile.
2. **Lỗi canonical migration**: dừng canonical writes, restore backup vào isolated database, validate rồi mới switch có kiểm soát.
3. **Source partition hỏng**: giữ nguyên file, quarantine dòng lỗi, sửa contract/parser và replay idempotently.
4. **Connector config lỗi**: giữ canonical writes, sửa config/privileges, restart connector và tiếp tục từ retained binlog position.

Trước khi xem xét triển khai thật, phải diễn tập restore trên stack sạch và ghi lại RTO/RPO quan sát được.
