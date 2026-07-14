# Nền tảng batch replay-safe

| Control | Cách triển khai | Giá trị |
|---|---|---|
| Partition accounting | Audit source, inserted, duplicate, rejected và status | Phát hiện silent data loss |
| Quarantine | Giữ raw record, line và reason code | Điều tra lỗi mà không chặn record tốt |
| Idempotency | So sánh immutable event ID và full-event hash | Replay không làm phồng metric |
| Conflict protection | Cùng ID khác hash bị reject | Không overwrite lịch sử âm thầm |
| Reconciliation | Count và checksum trên immutable keys | Chứng minh canonical keys khớp accepted source |

Fixture `tests/fixtures/events_valid_duplicate_malformed.jsonl` cho kết quả:

| Run | Source | Inserted | Duplicate | Rejected | Canonical | Reconciliation |
|---|---:|---:|---:|---:|---:|---|
| First | 5 | 2 | 1 | 2 | 2 | pass |
| Replay | 5 | 0 | 3 | 2 | 2 | pass |

SQLite in-memory chỉ là test adapter để kiểm chứng logic nhanh và deterministic. Runtime batch chính dùng Spark, MySQL staging và stored procedure merge; SQLite không phải production data store.
