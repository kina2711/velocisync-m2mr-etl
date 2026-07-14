# Tài liệu yêu cầu nghiệp vụ — VeloCiSync

**Phiên bản**: 1.0 | **Trạng thái**: Đã phê duyệt cho môi trường local | **Ngày**: 2026-07-14

## Bối cảnh

Nguồn dữ liệu là một ngày GitHub activity events. Project tham chiếu chỉ sao chép một user view rút gọn sang MySQL, MongoDB và Redis; nó không xác định bản sao nào đúng khi lỗi một phần, retry hoặc schema thay đổi.

## Vấn đề

Platform và analytics cần khám phá GitHub activity, đồng thời truy vấn entity thường dùng mà không gây tải cho một operational datastore. Direct multi-store write khiến không thể xác định bản sao đáng tin cậy sau partial failure.

## Mục tiêu

Xây dựng activity-data foundation đáng tin cậy cho governed analysis và fast read, với một authoritative history và giải thích được mọi discrepancy.

## Phạm vi

- GitHub activity events từ JSON Lines partitions được cung cấp.
- Actor, repository đã normalize và raw-event lineage có thể audit.
- Canonical ingestion, MongoDB/Redis projections có thể rebuild, quality controls và activity metrics.

## Ngoài phạm vi

- Public UI, authentication, real-time GitHub API collection và production SLA.
- Xem Redis hoặc MongoDB là authoritative record.

## Stakeholder và tiêu chí thành công

| Stakeholder | Quyết định chịu trách nhiệm | Tiêu chí thành công |
|---|---|---|
| Data Platform Owner | Phê duyệt canonical model và recovery policy | Mọi target variance đều phát hiện và giải thích được |
| Analytics Owner | Publish governed activity metrics | Mỗi metric có owner, grain, input, refresh rule và caveat |
| Operations/Engineering | Vận hành và khôi phục pipeline | Failed load và lag breach được nhìn thấy qua runbook |
| Product/Consumer | Dùng fast, consistent retrieval | Cache miss degrade gracefully, không mất dữ liệu |

## Rủi ro và phụ thuộc

- Semi-structured payload có thể thay đổi theo event type; raw lineage và versioned contract giảm rủi ro.
- Source partition có thể thiếu, malformed hoặc duplicate; audit accounting và quarantine giảm rủi ro.
- Docker services và local compute là phụ thuộc của integration flow.
- Project tham chiếu chỉ là demonstration; mọi quyết định cần được local validation.
