# Cấu hình runtime

Thư mục này giữ template cấu hình có thể commit. Credential thật không được đặt tại đây hoặc trong source code.

## Cách dùng

```powershell
Copy-Item config\.env.example .env
```

Điền giá trị local vào `.env`, sau đó kiểm tra cấu hình trước khi khởi động stack:

```powershell
docker compose -f docker/docker-compose.yml --env-file .env config --quiet
```

`.env` là cấu hình theo máy và đã được ignore. Trong môi trường triển khai thực tế, các giá trị tương đương phải đến từ secret manager; không copy file local lên server.

## Quy tắc

- Chỉ thêm biến khi có consumer cụ thể trong Compose hoặc application code.
- Tên biến phải thể hiện hệ thống sở hữu, ví dụ `MYSQL_`, `MONGO_`, `REDIS_`.
- Template chỉ chứa placeholder hoặc giá trị development không nhạy cảm.
- Khi đổi tên biến, cập nhật Compose, script, CI và runbook trong cùng một pull request.
