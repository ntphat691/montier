# PyInstaller: đóng gói thành một file chạy duy nhất.
from pathlib import Path

root = Path(SPECPATH).parent

# Trí nhớ (state*.json) là của riêng bạn nên không đi kèm bản cài.
pets = [
    (str(file), f"pets/{file.parent.name}")
    for file in (root / "pets").glob("*/*")
    if file.is_file() and not file.name.startswith("state")
]

analysis = Analysis(
    [str(root / "packaging" / "launch.py")],
    pathex=[str(root)],
    datas=pets,
    excludes=["tkinter", "PyQt6.QtNetwork", "PyQt6.QtQml", "PyQt6.QtQuick", "PyQt6.QtPdf"],
)
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    name="Montier",
    console=False,
    upx=False,
    icon=str(root / "packaging" / "montier.ico"),
)
