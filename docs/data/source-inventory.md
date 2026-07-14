# Kiểm kê nguồn GitHub Activity

**Profile artifact**: [source-profile.json](source-profile.json)  
**Ngày profile**: 2026-07-14  
**Phạm vi**: toàn bộ partition trong `data/raw/github-archive/`

## Tổng quan dataset

| Thuộc tính | Giá trị quan sát | Diễn giải |
|---|---:|---|
| Partition | 24 | Mỗi file tương ứng một giờ của ngày 2015-03-01 |
| Format | JSON Lines | Mỗi dòng vật lý chứa một JSON object |
| Tổng số dòng | 438.018 | Candidate source records |
| JSON object hợp lệ | 438.018 (100%) | Có thể đưa qua structural validation |
| Dòng malformed hoặc blank | 0 | Không phát hiện parse failure |
| Event-time range | 00:00:00Z–23:59:59Z | Đủ một ngày UTC |
| Grain | Một GitHub activity event | Canonical key đề xuất: `id` |
| Event type | 14 | `payload` thay đổi theo event type |

## Phân bố event type

| Event type | Records | Tỷ trọng |
|---|---:|---:|
| PushEvent | 216.461 | 49,42% |
| IssueCommentEvent | 55.524 | 12,68% |
| CreateEvent | 46.646 | 10,65% |
| IssuesEvent | 36.491 | 8,33% |
| WatchEvent | 33.984 | 7,76% |
| PullRequestEvent | 16.527 | 3,77% |
| Các type còn lại | 32.385 | 7,39% |

## Cardinality và cách đọc kết quả

Profiler bounded-memory ước tính 438.557 event ID, 95.561 actor và 111.846 repository bằng HyperLogLog. Estimate event ID cao hơn row count là sai số của thuật toán approximate, không phải bằng chứng có record phát sinh. Exact uniqueness được cưỡng chế bằng primary key `event_id` trong canonical store.

## Rủi ro dữ liệu

- `payload` có trong mọi record nhưng nested schema phụ thuộc event type; không flatten toàn bộ vào một bảng cứng.
- `org` chỉ xuất hiện ở 97.451 records (22,25%); đây là field optional và không được dùng làm required key.
- Dataset thuộc năm 2015. Nó phù hợp với backfill, replay và architecture demo, không đại diện cho GitHub activity hiện tại.
