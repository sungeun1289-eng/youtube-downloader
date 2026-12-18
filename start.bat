@echo off
chcp 65001 >nul
title YouTube Saver
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && python -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo  [YouTube Saver] Python 3.11 이상이 필요해요.
  echo  https://www.python.org/downloads/ 에서 설치할 때
  echo  "Add python.exe to PATH" 를 꼭 체크한 뒤 이 파일을 다시 실행해 주세요.
  echo.
  start "" https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo  처음 실행이라 필요한 프로그램을 설치하고 있어요. 1~3분 걸려요...
  %PY% -m venv .venv || (echo 가상환경을 만들지 못했어요. & pause & exit /b 1)
)

".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo  설치에 실패했어요. 인터넷 연결을 확인하고 다시 실행해 주세요.
  pause
  exit /b 1
)

start "" ".venv\Scripts\pythonw.exe" server.py --tray --setup
echo.
echo  YouTube Saver를 켰어요. 잠시 뒤 브라우저가 열려요.
echo  이제부터는 링크(http://localhost:8000)만 열면 돼요.
echo   - 바탕화면의 "YouTube Saver" 바로가기를 눌러도 돼요.
echo   - PC를 켜면 자동으로 실행돼요.
echo   - 끄려면 작업 표시줄 오른쪽 아래 아이콘 → 종료
echo.
echo  이 창은 5초 뒤 저절로 닫혀요.
timeout /t 5 >nul
