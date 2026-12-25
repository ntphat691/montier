# Montier

Ba bé pet sống trên màn hình máy tính: Mực Mơ, Bánh Bao Mây và Đốm. Viết bằng Python + PyQt6.

## Chạy

Có hai cách: chạy từ code như dưới đây, hoặc [đóng gói thành một file](#đóng-gói-để-chạy-trên-máy-khác).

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
- Bấm trái biểu tượng ở khay hệ thống: mở cửa sổ cài đặt. Bấm phải: menu nhanh (cài đặt, ẩn/hiện tất cả, thoát).
- Rời máy 5 phút thì các bé tự ngủ.

## Cài đặt

- **Các bé**: tìm, ẩn/hiện, gọi lại, cho ăn, ru ngủ, chỉnh cỡ một hoặc nhiều bé cùng lúc; nạp lại data.
- **Chung**: cỡ chung của mọi bé (30–200%) và ngôn ngữ (Tiếng Việt, English).
- **Cách chơi**: hướng dẫn ngắn.

Cỡ hiển thị = cỡ chung × cỡ riêng. Cỡ chung lưu ở `settings.json` (riêng từng máy, không commit); cỡ riêng lưu trong `state.json` nên đi theo bé.

## Data của từng bé

Mỗi bé là một thư mục độc lập trong `pets/`:

| File | Nội dung | Commit |
|---|---|---|
| `pet.json` | Tính cách, lời thoại, chỉ số | Có |
| `pet.en.json` | Bản tiếng Anh: chỉ ghi phần chữ khác với `pet.json`, cùng cấu trúc | Có |
| `look.svg` | Hình vẽ | Có |
| `state.json` | Trí nhớ: độ no, tâm trạng, cỡ riêng, chữ đã ăn, kho báu | Không |

- Sửa một bé: sửa file rồi bấm "Nạp lại data" trong cửa sổ cài đặt.
- Chuyển sang máy khác: thoát ứng dụng, rồi chép cả thư mục của bé.
- Chỉ chuyển trí nhớ: chép riêng `state.json`.
- Thêm bé mới: chép một thư mục có sẵn, đổi tên, xoá `state.json` rồi sửa các file còn lại. Không có `pet.en.json` thì bé vẫn chạy, chỉ là luôn nói lời trong `pet.json`.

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

## Đóng gói để chạy trên máy khác

Bấm đúp `build.bat` trên Windows. Kết quả là **một file** `dist/Montier.exe`; chép sang máy Windows khác rồi bấm đúp là chạy, không cần cài Python.

- Lần chạy đầu, ứng dụng tạo data ở `%LOCALAPPDATA%\Montier` (mở nhanh bằng nút "Mở thư mục pets").
- File `.exe` chỉ mang theo các bé mới tinh. Muốn đem cả trí nhớ sang, chép thêm thư mục của bé vào thư mục `pets` ở máy kia, lúc ứng dụng đã thoát.
- Cập nhật: thay file `.exe` mới. Trí nhớ, file bạn đã sửa và bé bạn đã xoá đều được giữ nguyên.
- Gỡ: xoá file `.exe` và thư mục `%LOCALAPPDATA%\Montier`.
- File chưa có chữ ký số nên Windows SmartScreen có thể cảnh báo ở lần mở đầu.

## Test

```bat
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
