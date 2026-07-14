# Đánh giá chất lượng dữ liệu

**Evidence**: [source-profile.json](source-profile.json), sinh bởi `src/velocisync/etl/extract/profile_source.py`.  
**Phạm vi**: 438.018 JSON Lines records trong 24 partitions.

| Dimension | Kết quả | Mức độ | Business impact | Hành động |
|---|---|---|---|---|
| Completeness | Envelope fields chính đạt 100%; `org` đạt 22,25% | Low | Core activity metrics dùng được; org segmentation bị bias | Giữ `org` optional và công bố coverage |
| Accuracy | Không thể đối chiếu độc lập từ static snapshot | Medium | Record đúng cấu trúc vẫn có thể sai nghĩa nghiệp vụ | Giữ raw payload, provenance và sample-check khi có authoritative source |
| Validity | 100% JSON object; timestamp và common field types hợp lệ | Low | Parser v1 có thể xử lý toàn bộ input hiện tại | Validate mọi partition mới và quarantine violation |
| Consistency | Envelope ổn định; payload khác nhau giữa 14 event types | Medium | Generic flattening gây schema drift và null giả | Tách envelope/dimension, giữ payload JSON, tạo view theo event type |
| Uniqueness | HLL không cho thấy duplicate rõ ràng nhưng chỉ là estimate | Medium | Duplicate làm phồng KPI | Primary key `event_id`, audit duplicate và conflict khi load |
| Timeliness | Chỉ có một ngày lịch sử năm 2015 | High cho live use | Không hỗ trợ quyết định current activity | Gắn nhãn historical; không trình bày như dữ liệu live |

## Root-cause analysis

**What happened:** source sạch về cấu trúc nhưng heterogeneous ở payload và cũ về event time.

**Why:** GitHub phát nhiều loại activity trên một envelope chung; mỗi action có payload riêng.

**Why behind the why:** event stream tối ưu cho việc publish hành vi, không tối ưu cho một warehouse schema duy nhất.

**System root cause:** nếu chỉ copy một vài field phổ biến, pipeline sẽ mất event semantics và lineage.

**Business root cause:** khi chưa xác định decision và KPI, thiết kế dễ tối ưu cho “đồng bộ được dữ liệu” thay vì “dữ liệu hỗ trợ quyết định nào”.

## Quyết định sử dụng

Dataset được chấp nhận cho historical replay, data-quality validation và analytical exploration. Dataset không được chấp nhận làm nguồn live cho đến khi có ingestion hiện tại, freshness SLO và source ownership rõ ràng.
