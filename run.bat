@echo off
cd /d "%~dp0"
if not exist ".venv\installed.txt" (
  echo Dang cai dat lan dau, vui long doi...
  py -3 -m venv .venv || python -m venv .venv || goto :error
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
  echo ok> ".venv\installed.txt"
)
start "" ".venv\Scripts\pythonw.exe" -m montier
exit /b 0

:error
echo.
echo Cai dat khong thanh cong. Can Python 3.10 tro len, tai o python.org.
pause
exit /b 1
