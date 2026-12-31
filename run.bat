@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Dang cai dat lan dau, vui long doi...
  py -3 -m venv .venv || python -m venv .venv || goto :error
)
rem Thu vien thay doi thi cai lai.
fc /b requirements.txt ".venv\installed.txt" >nul 2>&1 && goto :start
echo Dang cai thu vien, vui long doi...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
copy /y requirements.txt ".venv\installed.txt" >nul

:start
start "" ".venv\Scripts\pythonw.exe" -m montier
exit /b 0

:error
echo.
echo Cai dat khong thanh cong. Can Python 3.10 tro len, tai o python.org.
pause
exit /b 1
