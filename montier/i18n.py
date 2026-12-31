"""Chữ trên giao diện, hai ngôn ngữ. Lời thoại của từng bé nằm trong thư mục của bé. Không dùng Qt."""
from __future__ import annotations

LANGUAGES = {"vi": "Tiếng Việt", "en": "English"}
DEFAULT = "vi"

_current = DEFAULT


def language() -> str:
    return _current


def set_language(code: str) -> None:
    global _current
    _current = code if code in LANGUAGES else DEFAULT


def t(key: str, **values) -> str:
    text = TEXT[key][list(LANGUAGES).index(_current)]
    return text.format(**values) if values else text


# key: (tiếng Việt, English)
TEXT = {
    "stat.food": ("No bụng", "Fullness"),
    "stat.joy": ("Vui vẻ", "Happiness"),
    "stat.energy": ("Tỉnh táo", "Energy"),
    "action.feed": ("Cho ăn", "Feed"),
    "action.pat": ("Vuốt ve", "Pet"),
    "action.play": ("Chơi cùng", "Play"),
    "action.sleep": ("Ru ngủ", "Put to sleep"),
    "say.full": ("No căng rồi, không ăn nổi nữa.", "So full! I can't eat another bite."),
    "say.too_tired": ("Buồn ngủ quá… ru ngủ đi.", "Too sleepy… tuck me in?"),
    "say.back": ("A, về rồi!", "Yay, you're back!"),
    "say.rested": ("Ngủ đã quá!", "What a good nap!"),
    "say.found": ("Nhặt được {item}!", "Found {item}!"),
    "ask.word": ("Cho bé ăn chữ gì? (để trống thì bé tự chọn)", "Which word should I eat? (leave empty and I'll pick)"),
    "button.ok": ("Cho ăn", "Feed"),
    "button.cancel": ("Thôi", "Cancel"),
    "menu.words": ("Chữ đã ăn", "Words eaten"),
    "menu.treasures": ("Kho báu", "Treasures"),
    "menu.settings": ("Cài đặt…", "Settings…"),
    "menu.hide_pet": ("Ẩn bé", "Hide"),
    "menu.quit": ("Thoát Montier", "Quit Montier"),
    "tray.hide_all": ("Ẩn tất cả", "Hide all"),
    "tray.show_all": ("Hiện tất cả", "Show all"),
    "tray.quit": ("Thoát", "Quit"),
    "error.data": ("Có data chưa nạp được:", "Some data could not be loaded:"),
    "error.missing": ("thiếu {what}", "is missing {what}"),
    "error.running": (
        "Các bé đang chạy rồi, bạn xem ở khay hệ thống nhé.",
        "The pets are already running. Look for them in the system tray.",
    ),
    "error.no_pets": ("Không tìm thấy bé nào trong {folder}", "No pets found in {folder}"),
    "settings.title": ("Montier: Cài đặt", "Montier: Settings"),
    "tab.pets": ("Các bé", "Pets"),
    "tab.general": ("Chung", "General"),
    "tab.guide": ("Cách chơi", "How to play"),
    "search": ("Tìm bé theo tên", "Find a pet by name"),
    "select_all": ("Chọn tất cả", "Select all"),
    "column.pet": ("Bé", "Pet"),
    "column.food": ("No", "Food"),
    "column.joy": ("Vui", "Joy"),
    "column.energy": ("Tỉnh", "Energy"),
    "column.size": ("Cỡ", "Size"),
    "column.doing": ("Đang làm", "Doing"),
    "column.pet_tip": ("Bỏ dấu tích để ẩn bé", "Untick to hide a pet"),
    "doing.hidden": ("Đang ẩn", "Hidden"),
    "doing.heavy": ("Quá nặng, tạm ẩn", "Too heavy, hidden"),
    "doing.asleep": ("Đang ngủ", "Asleep"),
    "doing.awake": ("Đang chơi", "Playing"),
    "show": ("Hiện", "Show"),
    "hide": ("Ẩn", "Hide"),
    "call": ("Gọi lại đây", "Call here"),
    "reload": ("Nạp lại data", "Reload data"),
    "reload_tip": (
        "Dùng sau khi sửa file, thêm hoặc xoá thư mục của bé",
        "Use after editing files, or adding or removing a pet folder",
    ),
    "open_folder": ("Mở thư mục pets", "Open pets folder"),
    "none_selected": (
        "Bấm vào một bé để chọn, giữ Ctrl để chọn nhiều bé",
        "Click a pet to select it, hold Ctrl to select several",
    ),
    "many_selected": ("Đã chọn {count} bé", "{count} pets selected"),
    "size": ("Cỡ", "Size"),
    "size_reset": ("Về 100%", "Reset to 100%"),
    "size_all": ("Kích thước chung", "Overall size"),
    "size_note": (
        "Áp dụng cho mọi bé trên máy này. Muốn chỉnh riêng một bé thì vào tab Các bé; "
        "cỡ riêng được nhân với cỡ chung, nhỏ nhất là 30%.",
        "Applies to every pet on this computer. To resize one pet, use the Pets tab; "
        "its own size is multiplied by the overall size, down to 30%.",
    ),
    "language": ("Ngôn ngữ", "Language"),
    "guide": (
        """
<h3>Chơi với các bé</h3>
<ul>
<li><b>Bấm trái</b> vào bé để vuốt ve.</li>
<li><b>Giữ và kéo</b> để nhấc bé đi chỗ khác. Thả ra thì bé rơi xuống.</li>
<li><b>Bấm phải</b> để cho ăn, chơi cùng, ru ngủ và xem bé đang thấy thế nào.</li>
</ul>
<h3>Chăm các bé</h3>
<ul>
<li>Bé đói, buồn hoặc mệt dần theo thời gian. Bé mệt quá thì không chơi nổi, hãy ru ngủ.</li>
<li>Bạn rời máy 5 phút thì các bé tự ngủ, bạn quay lại thì các bé dậy.</li>
<li>Tắt ứng dụng cũng không sao: các bé không bao giờ đói lả.</li>
</ul>
<h3>Vài điều để khám phá</h3>
<ul>
<li><b>Mực Mơ</b> ăn chữ. Chữ chưa ăn bao giờ thì bé thích hơn, và bé đổi màu theo tâm trạng.</li>
<li><b>Bánh Bao Mây</b> no thì phồng, đói thì xẹp.</li>
<li><b>Đốm</b> hay nhặt đồ lấp lánh khi chơi. Bé hắt xì thì để ý Bánh Bao Mây nhé.</li>
</ul>
<h3>Khi có nhiều bé</h3>
<ul>
<li>Bấm vào biểu tượng ở khay hệ thống để mở cửa sổ này.</li>
<li>Ở tab <b>Các bé</b>, giữ Ctrl hoặc Shift để chọn nhiều bé rồi làm một lần cho cả nhóm.</li>
<li>Không thấy bé đâu? Chọn bé rồi bấm <b>Gọi lại đây</b>.</li>
</ul>
""",
        """
<h3>Playing</h3>
<ul>
<li><b>Left-click</b> a pet to stroke it.</li>
<li><b>Hold and drag</b> to carry it somewhere else. Let go and it drops down.</li>
<li><b>Right-click</b> to feed it, play, put it to sleep, or see how it feels.</li>
</ul>
<h3>Taking care of them</h3>
<ul>
<li>Pets slowly get hungry, bored and tired. A pet that is too tired can't play, so put it to sleep.</li>
<li>Step away for 5 minutes and they nap. They wake up when you return.</li>
<li>Closing the app is fine: they never starve.</li>
</ul>
<h3>Things to discover</h3>
<ul>
<li><b>Dreamy Ink</b> eats words, likes new ones best, and changes colour with its mood.</li>
<li><b>Cloud Bun</b> puffs up when full and goes flat when hungry.</li>
<li><b>Spot</b> picks up shiny things while playing. When it sneezes, watch Cloud Bun.</li>
</ul>
<h3>When you have many pets</h3>
<ul>
<li>Click the system tray icon to open this window.</li>
<li>In the <b>Pets</b> tab, hold Ctrl or Shift to select several pets and act on them together.</li>
<li>Can't find a pet? Select it and press <b>Call here</b>.</li>
</ul>
""",
    ),
}
