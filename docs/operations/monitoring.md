# Monitoring và alerting

## Observability model

Mỗi batch run, CDC consumer và serving projection cần phát structured event có `run_id` hoặc `load_id`, source partition/topic/offset, target, outcome, duration và reason code. Không log credential hoặc toàn bộ payload có thể chứa dữ liệu nhạy cảm.

| Signal | Định nghĩa | Warning | Critical | Owner và first action |
|---|---|---|---|---|
| Source accounting mismatch | `source != inserted + duplicate + rejected` | Không áp dụng | Bất kỳ lần nào | Data owner dừng publish và kiểm tra audit |
| Rejected-record rate | rejected ÷ source | >1% | >5% | Kiểm tra reason-code distribution |
| Reconciliation status | canonical so với target count/checksum | Trong SLA | Fail quá 5 phút | Replay projection; không sửa canonical theo target |
| Debezium state | Connector và task status | Không áp dụng | Không `RUNNING` quá 2 phút | Kiểm tra status, log và privileges |
| Consumer lag | Kafka latest offset trừ committed offset | >2 phút | >5 phút | Khôi phục hoặc scale consumer |
| MongoDB projection | Write và reconciliation result | Retry lặp lại | Unavailable quá 5 phút | Giữ checkpoint phía sau, cô lập target |
| Redis projection | Set/delete/read health | >1% lỗi | >5% lỗi | Khôi phục cache; canonical vẫn an toàn |
| Backup age | Thời gian từ backup thành công gần nhất | >24 giờ | >48 giờ | Thực hiện backup và kiểm tra storage |

## Dashboard vận hành

1. **Data Trust**: valid rate, rejected rate, reconciliation pass rate, canonical load gần nhất.
2. **CDC**: connector/task state, Kafka throughput, consumer lag.
3. **Serving**: MongoDB count/checksum, Redis error/eviction, projection duration.
4. **Capacity**: bytes và records theo partition, duplicate rate, batch duration.

## Incident flow

```text
Alert → xác định source/canonical/CDC/target → dừng publish không an toàn
→ bảo vệ canonical → replay partition hoặc projection → reconcile
→ ghi postmortem và preventive action
```

## Scale guardrails

- x10: theo dõi batch duration, staging growth và duplicate rate.
- x100: bổ sung consumer lag exporter, database capacity forecast và index monitoring.
- x1000: cần centralized telemetry, autoscaling policy, SLO error budget và analytical history store độc lập.
