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
build.bat                                                    :: đóng gói ra dist\Montier.exe
```

## Cấu trúc

| File | Vai trò |
|---|---|
| `montier/store.py` | Đọc, ghi, kiểm tra data. Không import Qt |
| `montier/brain.py` | Luật chơi: chỉ số, phản ứng, lời thoại. Không import Qt |
| `montier/art.py` | Chọn hình cho bé: `MovingLook` (có `anim.json`) hoặc `StillLook` (`look.svg`) |
| `montier/players.py` | Hai bộ phát động tác: bộ xương và chuỗi khung hình |
| `montier/window.py` | Cửa sổ của một bé: đi, kéo thả, rơi, bong bóng thoại, menu |
| `montier/i18n.py` | Chữ trên giao diện, vi và en. Không import Qt |
| `montier/paths.py` | Nơi đặt data; chép các bé ra ngoài khi chạy bản đóng gói. Không import Qt |
| `montier/settings.py` | Cài đặt chung của máy (`settings.json`). Không import Qt |
| `montier/settings_window.py` | Cửa sổ cài đặt: quản lý các bé, cỡ chung, cách chơi |
| `montier/app.py` | Khởi động, khay hệ thống, chuyển sự kiện giữa các bé |
| `montier/idle.py` | Thời gian người dùng rời máy (Windows) |

## Cần nhớ khi sửa

- Tính cách và lời thoại sửa trong `pet.json`, không viết cứng tên bé vào code.
- Bé này tác động bé khác qua sự kiện: `emit` ở một bé, `reacts` ở bé kia.
- `state.json` do ứng dụng ghi. `Pet.save()` nhận bản trên đĩa nếu file vừa bị sửa từ ngoài, đừng bỏ bước này.
- Cỡ hiển thị = cỡ chung (`settings.json`, theo máy) × cỡ riêng (`state.json`, theo bé). Đổi cỡ phải qua `PetWindow._fit()`.
- Chỉ hỗ trợ `vi` và `en`. Chữ giao diện luôn qua `t("...")` và có đủ hai bản; lời của bé: gốc ở `pet.json`, bản Anh ở `pet.en.json` (danh sách `collects.items` phải cùng thứ tự).
- Bản đóng gói không được kèm `state*.json`, và khi cập nhật không được ghi đè file người dùng đã sửa.
- Menu khay hệ thống giữ thật gọn; tính năng quản lý mới đặt trong cửa sổ cài đặt.
- Mỗi bé một phong cách: Đốm vector có xương, Bánh Bao Mây 3D (dựng bằng Blender), Mực Mơ pixel. Script tạo hình nằm trong `claude-outputs/nguon/`.
- Tốc độ vẽ tự đo trong `PetWindow._check_speed()`. Trạng thái "quá nặng" không ghi vào `state.json`.
- Một bé lỗi data không được làm hỏng các bé khác.
- Đọc JSON và SVG bằng `utf-8-sig` vì Notepad có thể thêm BOM.
- Trong `QWidget`, tránh đặt thuộc tính trùng tên hàm của Qt (`grab`, `move`, `size`...).
- `run.bat` và `build.bat` phải giữ xuống dòng CRLF.

## Chưa kiểm tra trên Windows

- Nền quanh các bé trong suốt.
- Bấm vào vùng trống xuyên xuống cửa sổ bên dưới.
- Các bé đứng đúng trên taskbar, kể cả khi dùng nhiều màn hình hoặc phóng to 125%/150%.
