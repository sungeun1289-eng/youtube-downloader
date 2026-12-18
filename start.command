#!/bin/bash
# YouTube Saver (Mac) - 더블클릭으로 실행
cd "$(dirname "$0")" || exit 1

PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done

if [ -z "$PY" ]; then
  echo ""
  echo " [YouTube Saver] Python 3.11 이상이 필요해요."
  echo " https://www.python.org/downloads/ 에서 macOS용을 설치한 뒤 다시 실행해 주세요."
  echo ""
  open "https://www.python.org/downloads/"
  read -n 1 -s -r -p " 아무 키나 누르면 닫혀요."
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo " 처음 실행이라 필요한 프로그램을 설치하고 있어요. 1~3분 걸려요..."
  "$PY" -m venv .venv || { echo " 가상환경을 만들지 못했어요."; read -n 1 -s; exit 1; }
fi

if ! .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt; then
  echo " 설치에 실패했어요. 인터넷 연결을 확인하고 다시 실행해 주세요."
  read -n 1 -s
  exit 1
fi

nohup .venv/bin/python server.py --tray --setup >/dev/null 2>&1 &
disown
echo ""
echo " YouTube Saver를 켰어요. 잠시 뒤 브라우저가 열려요."
echo " 이제부터는 링크(http://localhost:8000)만 열면 돼요."
echo "  - 바탕화면의 'YouTube Saver' 바로가기를 눌러도 돼요."
echo "  - Mac을 켜면 자동으로 실행돼요."
echo "  - 끄려면 화면 위 메뉴 막대의 아이콘 → 종료"
echo ""
echo " 이 창은 닫아도 돼요."
