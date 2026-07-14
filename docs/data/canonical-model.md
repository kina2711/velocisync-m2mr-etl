# Canonical data model và lineage

## Lý do chọn mô hình

Source có envelope ổn định nhưng payload biến đổi. Canonical layer giữ nguyên raw event và chỉ normalize những identity ổn định cần cho metric và serving projection. Cách này tránh mất event semantics trong khi vẫn tạo được key và index có thể quản trị.

```text
actor (actor_id)
repository (repository_id)
canonical_activity_event (event_id)
  ├── actor_id → actor
  └── repository_id → repository
```

| Bảng | Grain | Primary key | Vai trò |
|---|---|---|---|
| `actor` | Một GitHub actor | `actor_id` | Current attributes và first/last observed time |
| `repository` | Một GitHub repository | `repository_id` | Current attributes và first/last observed time |
| `canonical_activity_event` | Một source event | `event_id` | Immutable event, provenance, raw envelope và fingerprint |

## Write rules

1. Validate envelope và normalize event, actor, repository identifiers.
2. Record không hợp lệ được giữ với stable reason code; không chặn record hợp lệ cùng batch.
3. Tính SHA-256 trên canonical JSON serialization của raw event.
4. Event ID mới: upsert dimensions rồi insert event.
5. Event ID đã có và cùng hash: ghi nhận duplicate, không write lại.
6. Event ID đã có nhưng khác hash: trả `CONFLICTING_EVENT_ID`, không overwrite lịch sử.

## Lineage

```text
data/raw/github-archive/2015-03-01-H.json : line N
  → normalize_event(raw event, partition, line)
  → CanonicalActivityEvent hoặc RejectedEvent
  → MySQL staging → canonical tables
  → Debezium/Kafka → MongoDB và Redis
  → governed metrics
```

`source_partition`, `source_line_number`, `contract_version`, `ingested_at`, `raw_event` và `payload_hash` cho phép trace và replay từng canonical row.

## Scale và trade-off

| Scale | Khả năng hiện tại | Thay đổi cần có |
|---|---|---|
| x10 | Indexed MySQL và partition load vẫn phù hợp | Batch insert, retention cho staging/audit |
| x100 | Event history lớn cho một relational node | Time partitioning, read replica, storage lifecycle |
| x1000 | MySQL không phù hợp cho raw analytical scan | Lakehouse cho history; MySQL giữ operational control plane |

Actor và repository hiện là current-state dimension, chưa phải full SCD. Hash chỉ phát hiện content conflict, không xác định source nào đúng.
