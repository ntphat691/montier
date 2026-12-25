# Montier

Ba bé pet sống trên màn hình máy tính (Mực Mơ, Bánh Bao Mây, Đốm). Python + PyQt6, chạy trên Windows. Cách chơi và mô tả data nằm trong `README.md`.

## Quy tắc của chủ dự án

- Dùng Python + PyQt; được thêm thư viện khác khi thật sự cần.
- File chỉ dành cho Claude (nháp, ảnh xem trước, ghi chú) để trong `claude-outputs/`, không commit.
- Data mỗi bé tách riêng trong `pets/<id>/`: nạp nhanh, sửa riêng được, chép thư mục sang máy khác là chạy. Không gộp data nhiều bé vào một file, không ghi đường dẫn tuyệt đối vào data.
- Chủ dự án tự quản lý git. Chỉ commit khi được yêu cầu.

## Lệnh

```bat
run.bat                                                      :: cài lần đầu rồi chạy
.venv\Scripts\python -m montier                              :: chạy, thấy được lỗi
.venv\Scripts\python -m pip install -r requirements-dev.txt  :: cài pytest
.venv\Scripts\python -m pytest
```

## Cấu trúc

| File | Vai trò |
|---|---|
| `montier/store.py` | Đọc, ghi, kiểm tra data. Không import Qt |
| `montier/brain.py` | Luật chơi: chỉ số, phản ứng, lời thoại. Không import Qt |
| `montier/art.py` | `look.svg` thành ảnh, có cache theo mắt, màu, độ nét |
| `montier/window.py` | Cửa sổ của một bé: đi, kéo thả, rơi, bong bóng thoại, menu |
| `montier/app.py` | Khởi động, khay hệ thống, chuyển sự kiện giữa các bé |
| `montier/idle.py` | Thời gian người dùng rời máy (Windows) |

## Cần nhớ khi sửa

- Tính cách và lời thoại sửa trong `pet.json`, không viết cứng tên bé vào code.
- Bé này tác động bé khác qua sự kiện: `emit` ở một bé, `reacts` ở bé kia.
- `state.json` do ứng dụng ghi. `Pet.save()` nhận bản trên đĩa nếu file vừa bị sửa từ ngoài, đừng bỏ bước này.
- Một bé lỗi data không được làm hỏng các bé khác.
- Đọc JSON và SVG bằng `utf-8-sig` vì Notepad có thể thêm BOM.
- Trong `QWidget`, tránh đặt thuộc tính trùng tên hàm của Qt (`grab`, `move`, `size`...).
- `run.bat` phải giữ xuống dòng CRLF.

## Chưa kiểm tra trên Windows

- Nền quanh các bé trong suốt.
- Bấm vào vùng trống xuyên xuống cửa sổ bên dưới.
- Các bé đứng đúng trên taskbar, kể cả khi dùng nhiều màn hình hoặc phóng to 125%/150%.
