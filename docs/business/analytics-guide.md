# Hướng dẫn phân tích và ra quyết định

## Mục tiêu

Lớp analytics chuyển canonical GitHub activity events thành thông tin hỗ trợ ba nhóm quyết định: theo dõi mức độ hoạt động, đánh giá mức độ tập trung của cộng đồng và kiểm soát độ tin cậy trước khi publish dashboard.

Source hiện chỉ bao phủ ngày `2015-03-01` theo UTC. Vì vậy, phân tích có thể mô tả biến động theo giờ trong ngày nhưng chưa đủ dữ liệu để kết luận xu hướng tăng hoặc giảm theo ngày, tuần hay tháng.

## Câu hỏi nghiệp vụ

| Câu hỏi | Metric / segmentation | Quyết định được hỗ trợ | Phần tương ứng trong notebook |
|---|---|---|---|
| Activity thay đổi thế nào trong ngày? | Event volume theo giờ và event type | Xác định khung giờ cao điểm, chuẩn bị capacity hoặc điều tra bất thường | Phân tích 1 |
| Cộng đồng đóng góp có rộng không? | Active actors, top-N share, actor concentration | Đánh giá activity có phụ thuộc vào một nhóm account nhỏ hay không | Phân tích 2 |
| Activity tập trung ở bao nhiêu repository? | Active repositories, top-N share, repository concentration | Xác định repository cần ưu tiên hỗ trợ hoặc quality review | Phân tích 3 |
| Push, pull request và issue chiếm tỷ trọng bao nhiêu? | Event mix và workflow-event share | Hiểu tín hiệu delivery, review và issue management | Phân tích 4 |
| Dữ liệu có đủ tin cậy để publish không? | Valid-record rate, duplicate rate, accounting rate, organization coverage | Publish, gắn caveat hoặc tạm giữ dashboard | Phân tích 5 |

## Semantic contract

Metric chính thức phải được tính từ accepted canonical events, deduplicate theo `event_id` và dùng UTC theo `created_at`. Notebook đọc source JSONL để exploratory analysis; khi vận hành, dashboard phải truy vấn canonical MySQL hoặc curated analytics table.

| Metric | Công thức | Grain | Caveat |
|---|---|---|---|
| `event_volume` | Số distinct accepted `event_id` | UTC hour/day | Event volume không phải số người dùng |
| `active_actors` | Số distinct `actor_id` | UTC hour/day | Có thể bao gồm bot nếu chưa classification |
| `active_repositories` | Số distinct `repository_id` | UTC hour/day | Repository name có thể thay đổi; ID mới ổn định |
| `push_event_share` | `PushEvent / accepted events` | UTC hour/day | Không đại diện cho release hoặc commit count |
| `pull_request_event_share` | `PullRequestEvent / accepted events` | UTC hour/day | Một event không đồng nghĩa một merged pull request |
| `issue_event_share` | `IssuesEvent / accepted events` | UTC hour/day | Muốn phân tích open/close cần parse payload sâu hơn |
| `valid_record_rate` | `valid records / source records` | partition/run | Valid envelope không chứng minh semantic accuracy |
| `source_accounting_rate` | `(valid + rejected) / source records` | partition/run | Phải bằng 100%; duplicate là classification bên trong valid flow |

## Insight ban đầu đã có bằng chứng

| Observation | Giải thích / giả thuyết nguyên nhân | Business impact | Khuyến nghị | Ưu tiên |
|---|---|---|---|---|
| `PushEvent` chiếm khoảng 49,42% dataset một ngày | Git workflow tạo push activity thường xuyên | Ingestion và dashboard phải xử lý tốt event type thống trị | Tối ưu và test PushEvent trước; không đồng nhất push với release | Cao |
| Dataset có 438.018 events và số actor/repository lớn | Activity có quan hệ many-to-many | Event count không thể thay thế active-entity count | Luôn dùng distinct stable ID | Cao |
| Organization chỉ xuất hiện ở khoảng 22,25% event | `org` là field optional trong source envelope | Organization leaderboard có thể gây hiểu nhầm | Hiển thị coverage và không dùng org làm filter mặc định | Trung bình |

## Guardrail khi publish

Dashboard không được đánh dấu “đủ tin cậy” nếu source accounting khác 100%, relevant partition chưa reconciliation pass hoặc freshness chưa xác định. Mỗi dashboard phải hiển thị data period, timezone, last successful load và limitation của source coverage.

## Source code phân tích

Notebook [github_activity_analysis.ipynb](../../notebooks/github_activity_analysis.ipynb) triển khai trực tiếp các câu hỏi, metric, biểu đồ và decision note trong tài liệu này.
