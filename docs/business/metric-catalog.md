# Danh mục metric ban đầu

| Metric | Định nghĩa nghiệp vụ | Định nghĩa kỹ thuật | Grain | Owner | Refresh | Caveat |
|---|---|---|---|---|---|---|
| Event volume | Số accepted activity event | `COUNT(DISTINCT event_id)` | hour/day/event type | Analytics Owner | Mỗi completed load | Không gồm quarantine record |
| Active actors | Số account có activity | `COUNT(DISTINCT actor_id)` | day/event type | Analytics Owner | Mỗi completed load | Dùng ID, không dùng login |
| Active repositories | Số repository có activity | `COUNT(DISTINCT repository_id)` | day/event type | Analytics Owner | Mỗi completed load | Rename không tạo ID mới |
| Valid-record rate | Tỷ lệ input dùng được theo v1 contract | `valid_count / source_count` từ LoadAudit | source partition | Data Platform Owner | Mỗi load | Valid envelope không chứng minh semantic accuracy |
| Reconciliation pass rate | Độ tin cậy của projection | `pass comparisons / comparisons due` | partition/target | Data Platform Owner | Mỗi reconciliation | Redis là cache, cần đo durable projection riêng |
| Projection lag | Độ trễ của target copy | target watermark − canonical watermark | target/partition | Operations Owner | Streaming/batch cycle | Giá trị âm hoặc unknown là incident |

## SQL minh họa

```sql
SELECT DATE(occurred_at) AS event_date,
       COUNT(DISTINCT event_id) AS event_volume,
       COUNT(DISTINCT actor_id) AS active_actors,
       COUNT(DISTINCT repository_id) AS active_repositories
FROM canonical_activity_event
GROUP BY DATE(occurred_at);
```
