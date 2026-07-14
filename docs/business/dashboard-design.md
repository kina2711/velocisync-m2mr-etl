# Thiết kế dashboard

## 1. Executive Dashboard — Tổng quan activity

**Đối tượng**: Data/Product leadership.  
**Mục đích**: Đánh giá activity coverage và mức độ tin cậy của dữ liệu trước khi dùng để ra quyết định.

| Khu vực | Metric | Filter | Quyết định | Caveat |
|---|---|---|---|---|
| Activity theo thời gian | Event volume, active actors, active repositories | UTC hour, event type | Xác định thời điểm cao điểm và bất thường | Dataset chỉ có một ngày lịch sử |
| Workflow mix | Push, PR, issue event share | UTC hour | Nhận diện activity mode chính | Event count không phải business outcome |
| Concentration | Top actor/repository share | Top-N | Đánh giá sự phụ thuộc vào nhóm nhỏ | Bot chưa được classification |
| Trust panel | Valid rate, accounting rate, duplicate rate, data period | Partition | Publish, gắn caveat hoặc giữ báo cáo | Source validity không thay thế reconciliation |

Notebook dựng một executive view gồm KPI cards, hourly activity, event mix và top repository để dùng làm prototype.

## 2. Operational Dashboard — Độ tin cậy pipeline

**Đối tượng**: Data Platform / SRE.  
**Mục đích**: Phát hiện data-quality và projection incident trước khi consumer dùng stale data.

| Khu vực | Metric | Quyết định | Alert condition |
|---|---|---|---|
| Batch accounting | Source, valid, inserted, duplicate, rejected | Retry, quarantine hoặc điều tra source | Accounting mismatch hoặc rejection-rate vượt ngưỡng |
| Reconciliation | Canonical/target count, checksum, status | Replay projection | Status `fail` sau SLA window |
| CDC health | Connector/task status, Kafka lag, checkpoint lag | Repair connector hoặc scale consumer | Task không `RUNNING` hoặc lag vượt SLO |
| Serving health | Mongo projection count, Redis availability | Rebuild projection/cache | Durable target mismatch hoặc cache failure lặp lại |

Notebook hiện trả lời phần source quality. Connector status, Kafka lag và serving health là runtime metrics, phải lấy từ hệ thống đang chạy thay vì suy diễn từ static dataset.

## 3. Analytical Dashboard — Khám phá engineering activity

**Đối tượng**: Analyst và engineering manager.  
**Mục đích**: Khám phá activity theo thời gian, event type, actor và repository.

| Khu vực | Metric | Filter | Quyết định |
|---|---|---|---|
| Event-type trend | Hourly volume theo type | UTC hour, event type | Điều tra workflow shift |
| Actor concentration | Event share theo actor, active actors | Top-N | Đánh giá concentration và nhu cầu bot classification |
| Repository concentration | Event share theo repository, active repositories | Top-N | Chọn repository cần support hoặc quality review |
| Data coverage | Valid, malformed, missing-field, duplicate rate | Partition | Giới hạn mức tin cậy của insight |

## Quy tắc UX và governance

- Timezone mặc định là UTC, khớp `created_at` của source.
- Mỗi visual hiển thị data period và coverage.
- Event type, actor và repository filter không được làm rejected data biến mất khỏi trust panel.
- Organization segmentation phải ghi rõ “partial source coverage”.
- KPI card phải liên kết về metric definition và caveat.
- Không dùng màu xanh/đỏ để biểu thị tốt/xấu nếu chưa có approved target hoặc baseline.
