# Product Requirement Summary — Trusted Activity Data

## Mục tiêu

Cho phép data consumer phân tích GitHub activity từ dữ liệu có lineage, có quality gate và có thể replay; đồng thời giữ entity lookup nhanh qua serving projections.

## User journey chính

1. Data owner chọn time partition và yêu cầu metric hoặc event lookup.
2. Pipeline dùng canonical data để quyết định correctness; MongoDB và Redis chỉ phục vụ read path đã phê duyệt.
3. Consumer nhận kết quả kèm phạm vi thời gian, freshness và caveat.
4. Khi projection trễ, owner nhìn thấy reconciliation status thay vì tin vào dữ liệu stale.

## Business flow

Source event → validate và giữ lineage → canonical acceptance → projection/cache → metric hoặc lookup → reconciliation → quyết định vận hành.

## Data flow

JSON Lines → Spark validation → MySQL staging/canonical → Debezium → Kafka → MongoDB/Redis → analytics metrics.

## Success metrics

- Reconciliation pass rate theo partition.
- Canonical freshness và projection lag.
- Valid, duplicate, rejected và conflict rate.
- Tỷ lệ metric có definition, owner, refresh logic và caveat.

## Rủi ro sản phẩm

- Cache nhanh có thể che dữ liệu stale nếu không có reconciliation.
- Payload variation làm metric sai khi transform không theo event type.
- Dataset lịch sử không trả lời current-state question.
- Một record đã được copy chưa tạo giá trị nếu không gắn với decision cụ thể.
