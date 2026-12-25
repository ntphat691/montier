# Montier

Ba bé pet sống trên màn hình máy tính: Mực Mơ, Bánh Bao Mây và Đốm. Viết bằng Python + PyQt6.

## Chạy

Cần Python 3.10 trở lên. Bấm đúp `run.bat`; lần đầu sẽ tự tạo `.venv` và cài PyQt6.

Hoặc chạy tay, để thấy lỗi nếu có:

```bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m montier
```

## Chơi

- Bấm trái: vuốt ve. Giữ và kéo: nhấc bé đi chỗ khác.
- Bấm phải: cho ăn, chơi cùng, ru ngủ, xem chỉ số.
- Biểu tượng ở khay hệ thống: ẩn/hiện từng bé, nạp lại data, thoát.
- Rời máy 5 phút thì các bé tự ngủ.

## Data của từng bé

Mỗi bé là một thư mục độc lập trong `pets/`:

| File | Nội dung | Commit |
|---|---|---|
| `pet.json` | Tính cách, lời thoại, chỉ số | Có |
| `look.svg` | Hình vẽ | Có |
| `state.json` | Trí nhớ: độ no, tâm trạng, chữ đã ăn, kho báu | Không |

- Sửa một bé: sửa file rồi chọn "Nạp lại data" ở khay hệ thống.
- Chuyển sang máy khác: thoát ứng dụng, rồi chép cả thư mục của bé.
- Chỉ chuyển trí nhớ: chép riêng `state.json`.
- Thêm bé mới: chép một thư mục có sẵn, đổi tên, xoá `state.json` rồi sửa hai file còn lại.

### Các mục trong `pet.json`

| Mục | Ý nghĩa |
|---|---|
| `height`, `walk_speed` | Chiều cao (px), tốc độ đi (px/giây) |
| `start`, `decay_per_hour` | Chỉ số ban đầu, và mức giảm mỗi giờ (`food`, `joy`, `energy`) |
| `size_by` | Bé to nhỏ theo một chỉ số |
| `tints` | Đổi màu theo chỉ số, lấy dòng đầu tiên thoả `min` |
| `actions` | `feed`, `pat`, `play`, `sleep`: đổi chỉ số, chuyển động (`hop`, `wiggle`, `squash`), hiệu ứng, lời thoại |
| `emit`, `reacts` | Bé này phát sự kiện, bé khác phản ứng |
| `eats_words`, `collects` | Ăn chữ, nhặt đồ |
| `murmurs` | Câu bé tự nói |

Trong `look.svg`, nhóm mắt có `id="eyes-open"` và `id="eyes-shut"`; phần đổi màu có `class="tint-fill"` hoặc `class="tint-stroke"`.

## Test

```bat
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
