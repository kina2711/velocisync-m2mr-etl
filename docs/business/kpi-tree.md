# Cây KPI và ownership

## North Star: Trusted Activity Data Availability

```text
Trusted Activity Data Availability
├── Data Quality
│   ├── Valid-record rate
│   ├── Source-accounting rate
│   ├── Duplicate-event rate
│   └── Reconciliation pass rate
├── Freshness
│   ├── Canonical ingestion lag
│   └── Projection convergence lag
└── Consumer Value
    ├── Governed metric coverage
    ├── Query success rate
    └── Cache-assisted read rate
```

North Star không đo “GitHub tốt hay xấu”. Nó đo khả năng cung cấp activity data đủ đúng, đủ mới và đủ rõ nghĩa để consumer sử dụng an toàn.

## KPI catalog

| KPI | Định nghĩa nghiệp vụ | Công thức kỹ thuật | Owner | Quyết định được hỗ trợ | Dependency / caveat |
|---|---|---|---|---|---|
| Valid-record rate | Tỷ lệ source record hợp lệ theo contract | `valid / source` | Data Platform | Accept, quarantine hoặc điều tra partition | Cần validation outcome |
| Source-accounting rate | Tỷ lệ source record được giải trình | `(valid + rejected) / source` | Data Platform | Xác định pipeline có làm mất record hay không | Phải bằng 100% |
| Duplicate-event rate | Tỷ lệ accepted event đã tồn tại | `duplicates / valid` | Data Platform | Đánh giá replay và upstream duplication | Duplicate policy phải rõ ràng |
| Reconciliation pass rate | Tỷ lệ target comparison đạt yêu cầu | `passed / comparisons due` | Data Platform | Restore hoặc replay projection | Redis eviction không phải durable loss |
| Canonical ingestion lag | Độ trễ từ source timestamp đến canonical acceptance | `ingested_at - occurred_at` | Operations | Scale hoặc sửa ingestion | Historical backfill có lag lớn theo thiết kế |
| Projection convergence lag | Độ trễ từ canonical acceptance đến target watermark | `target watermark - canonical watermark` | Operations | Scale hoặc sửa consumer | Eventually consistent theo thiết kế |
| Governed metric coverage | Tỷ lệ published metric có đủ metadata | `governed / published` | Analytics | Phê duyệt dashboard release | Không chứng minh metric hữu ích |
| Query success rate | Tỷ lệ query phục vụ thành công | `successful / total queries` | Product/Operations | Sửa serving layer | Cần application telemetry |
| Cache-assisted read rate | Tỷ lệ read được Redis phục vụ | `cache hits / cacheable reads` | Product/Operations | Điều chỉnh TTL/cache strategy | Không được tối ưu trái canonical correctness |

## KPI notebook có thể tính từ source

Notebook tính được valid-record rate, source-accounting rate, duplicate-event rate, event volume, active actors, active repositories và concentration. Reconciliation, lag, query success và cache hit rate cần runtime telemetry từ MySQL, Kafka, MongoDB và Redis.

## Guardrail

- Không publish metric nếu thiếu grain, owner, source fields, refresh rule hoặc caveat.
- Target count khớp canonical count vẫn chưa đủ nếu key checksum khác.
- Cache hit rate không được tối ưu bằng cách hy sinh canonical correctness.
- Không đặt target tăng trưởng từ một dataset chỉ có một ngày.
