# Decision log

| ID | Quyết định | Lý do | Hệ quả |
|---|---|---|---|
| D-001 | MySQL là canonical; MongoDB và Redis là projections | Reconciliation cần một authority | Không business-write trực tiếp vào projection |
| D-002 | `event_id` là deduplication key | Recovery cần replay | Cùng ID khác payload phải fail/quarantine |
| D-003 | Giữ raw event, normalize actor và repository | Payload biến đổi; analytics cần stable dimensions | Chấp nhận thêm storage để giữ lineage |
| D-004 | Source raw bất biến | Cần reproducibility và audit | Mọi cleaning diễn ra trong versioned transform |
| D-005 | Batch và CDC dùng chung canonical contract | Tránh hai định nghĩa event | Không dual-write từ Spark sang serving stores |
| D-006 | Dataset 2015 chỉ phục vụ historical use case | Không có live freshness | Dashboard phải ghi rõ phạm vi thời gian |

## Quyết định còn mở

- Retention cho raw, staging, audit và Kafka topic.
- SLO chính thức sau khi có baseline load test.
- Secret manager và deployment target ngoài local Docker.
- Công cụ BI sau khi metric consumer và refresh requirement được xác nhận.
