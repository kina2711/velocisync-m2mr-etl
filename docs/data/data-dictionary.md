# Data dictionary cho source event contract v1

**Grain**: một GitHub activity event trên mỗi record.  
**Business key**: `id`, được map thành `event_id`; source type là string.

| Field | Ý nghĩa | Type quan sát | Completeness | Rule và rủi ro |
|---|---|---|---:|---|
| `id` | Source event identifier | string | 100% | Canonical deduplication key |
| `type` | GitHub event classification | string | 100% | Quyết định cách đọc payload; có 14 types |
| `created_at` | Event time UTC | ISO-8601 string | 100% valid | Không đồng nghĩa với ingestion time |
| `public` | Public visibility flag | boolean | 100% | Giữ để filter; không suy diễn privacy policy |
| `payload` | Chi tiết theo event type | object | 100% | Semi-structured; giữ raw JSON |
| `actor.id` | Stable actor identifier | integer | 100% | Dimension key; không dùng login làm identity |
| `actor.login` | Tên đăng nhập hiển thị | string | 100% | Mutable attribute |
| `actor.gravatar_id` | Legacy avatar hash | string | 100% | Có thể rỗng; không phải identity key |
| `actor.url` | Actor API URL | string | 100% | Descriptive attribute |
| `actor.avatar_url` | Avatar URL | string | 100% | Mutable external URL; không dùng join |
| `repo.id` | Stable repository identifier | integer | 100% | Repository dimension key |
| `repo.name` | Tên đầy đủ repository | string | 100% | Có thể thay đổi |
| `repo.url` | Repository API URL | string | 100% | Descriptive attribute |
| `org` | Organization gắn với event | object | 22,25% | Optional; không dùng làm required field |

## Canonical naming

Pipeline map `id → event_id`, `type → event_type`, `created_at → occurred_at`, `actor.id → actor_id`, `repo.id → repository_id`. Các field `source_partition`, `source_line_number`, `ingested_at`, `contract_version`, `raw_event` và `payload_hash` được bổ sung để đảm bảo lineage và replay.
