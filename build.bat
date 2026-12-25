@echo off
rem Tao dist\Montier.exe: mot file duy nhat, may khac khong can cai Python.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || python -m venv .venv || goto :error
)
".venv\Scripts\python.exe" -m pip install -r requirements-build.txt || goto :error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --distpath dist --workpath build packaging\Montier.spec || goto :error
echo.
echo Xong: dist\Montier.exe
explorer dist
pause
exit /b 0

:error
echo.
echo Dong goi khong thanh cong. Neu Montier.exe dang chay thi thoat no roi thu lai.
pause
exit /b 1
