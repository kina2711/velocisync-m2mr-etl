# Vùng dữ liệu local

```text
data/
├── raw/
│   └── github-archive/   JSON Lines nguyên bản theo giờ
└── processed/            Output trung gian có thể tái tạo
```

`raw/` là landing zone bất biến. Pipeline chỉ đọc source tại đây; không sửa file để “làm sạch” dữ liệu. Validation và normalization phải diễn ra trong ETL để mọi thay đổi đều có lineage.

`processed/` chỉ chứa output có thể tái tạo từ source và code hiện tại. Artifact phân tích được chọn để công bố nằm trong `docs/analytics/`, còn fixture nhỏ, ổn định phục vụ test nằm trong `tests/fixtures/`.

Hai vùng local được Git ignore để tránh commit dataset lớn hoặc output tạm. Khi bổ sung nguồn mới, tạo một thư mục con theo source system thay vì trộn nhiều contract trong cùng một thư mục.
