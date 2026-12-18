#!/bin/bash
# YouTube Saver (Mac) - 더블클릭으로 실행
# Python이 없어도 됩니다. 필요한 것(uv, Python, 라이브러리)을 이 폴더 안 .tools 에 자동으로 받아요.
cd "$(dirname "$0")" || exit 1
APP_DIR="$(pwd)"
TOOLS="$APP_DIR/.tools"
export UV_PYTHON_INSTALL_DIR="$TOOLS/python"
export UV_CACHE_DIR="$TOOLS/cache"
export UV_PYTHON_PREFERENCE=only-managed
UV="$TOOLS/uv"

fail() {
  echo ""
  echo " 준비하다가 문제가 생겼어요: $1"
  echo " 인터넷 연결을 확인하고 다시 더블클릭해 주세요."
  read -n 1 -s -r -p " 아무 키나 누르면 닫혀요."
  exit 1
}

if [ ! -x "$UV" ]; then
  echo ""
  echo " YouTube Saver 처음 실행이라 준비하고 있어요. (2~5분, 창을 닫지 말아 주세요)"
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64)  T="aarch64-apple-darwin" ;;
    Darwin-x86_64) T="x86_64-apple-darwin" ;;
    Linux-x86_64)  T="x86_64-unknown-linux-gnu" ;;
    Linux-aarch64) T="aarch64-unknown-linux-gnu" ;;
    *) fail "지원하지 않는 컴퓨터예요 ($(uname -s) $(uname -m))" ;;
  esac
  mkdir -p "$TOOLS"
  curl -fsSL "https://github.com/astral-sh/uv/releases/latest/download/uv-$T.tar.gz" -o "$TOOLS/uv.tar.gz" || fail "다운로드 실패"
  tar -xzf "$TOOLS/uv.tar.gz" -C "$TOOLS" --strip-components 1 || fail "압축 풀기 실패"
  rm -f "$TOOLS/uv.tar.gz"
fi

if [ ! -x ".venv/bin/python" ]; then
  "$UV" venv .venv --python 3.12 --seed --quiet || fail "Python 설치 실패"
fi
"$UV" pip install --quiet --python .venv/bin/python -r requirements.txt || fail "프로그램 설치 실패"

nohup .venv/bin/python server.py --tray --setup >/dev/null 2>&1 &
disown
echo ""
echo " YouTube Saver를 켰어요. 잠시 뒤 브라우저가 열려요."
echo " 다음부터는 http://localhost:8000 만 열면 돼요. (바탕화면 'YouTube Saver' 바로가기)"
echo " 끄려면 화면 위 메뉴 막대의 아이콘 → 종료"
echo ""
echo " 이 창은 닫아도 돼요."
