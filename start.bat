@echo off
chcp 65001 >nul
title YouTube Saver
cd /d "%~dp0"
rem Python이 없어도 됩니다. 필요한 것(uv, Python, 라이브러리)을 이 폴더 안 .tools 에 자동으로 받아요.
set "TOOLS=%~dp0.tools"
set "UV=%TOOLS%\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%TOOLS%\python"
set "UV_CACHE_DIR=%TOOLS%\cache"
set "UV_PYTHON_PREFERENCE=only-managed"

if exist "%UV%" goto venv
echo.
echo  YouTube Saver 처음 실행이라 준비하고 있어요. (2~5분, 창을 닫지 말아 주세요)
set "UVT=x86_64-pc-windows-msvc"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "UVT=aarch64-pc-windows-msvc"
if not exist "%TOOLS%" mkdir "%TOOLS%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; $z=Join-Path $env:TOOLS 'uv.zip'; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-%UVT%.zip' -OutFile $z; Expand-Archive -Force $z $env:TOOLS; Remove-Item $z"
if not exist "%UV%" goto fail

:venv
if not exist ".venv\Scripts\python.exe" (
  "%UV%" venv .venv --python 3.12 --seed --quiet || goto fail
)
"%UV%" pip install --quiet --python ".venv\Scripts\python.exe" -r requirements.txt || goto fail

start "" ".venv\Scripts\pythonw.exe" server.py --tray --setup
echo.
echo  YouTube Saver를 켰어요. 잠시 뒤 브라우저가 열려요.
echo  다음부터는 http://localhost:8000 만 열면 돼요. (바탕화면 "YouTube Saver" 바로가기)
echo  끄려면 작업 표시줄 오른쪽 아래 아이콘 → 종료
echo.
echo  이 창은 5초 뒤 저절로 닫혀요.
timeout /t 5 >nul
exit /b 0

:fail
echo.
echo  준비하다가 문제가 생겼어요. 인터넷 연결을 확인하고 다시 더블클릭해 주세요.
pause
exit /b 1
