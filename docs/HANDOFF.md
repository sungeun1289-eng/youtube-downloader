# 인수인계: YouTube Saver

작성: 2026-12-18 (최종 갱신 08:20 UTC)

> 다음 에이전트에게: 아래 내용은 작성 시점에는 사실이었지만 그 뒤에 바뀌었을 수 있다. 저장소 상태, 브랜치, 이슈, 사용자의 결정은 작업 전에 직접 확인할 것.

## 배경

ssyoutube.to 같은 유튜브 다운로드 사이트를 원했지만, 공개 사이트는 YouTube의 데이터센터 IP 차단, 약관·저작권 문제, 트래픽 비용 때문에 어렵다. 그래서 **각자 자기 PC에서 돌리는 로컬 웹페이지**로 만들고, 공개 GitHub 저장소(https://github.com/sungeun1289-eng/youtube-downloader)로 친구들이 받아 쓰게 했다.

- 기능·API·디자인 명세: [SPEC.md](SPEC.md)
- 사용자 안내: [../README.md](../README.md) (친구용. 비개발자 대상)

## 결정 사항

| 항목 | 결정 |
| --- | --- |
| 형태 | 브라우저로 여는 로컬 웹페이지 (`http://localhost:8000`, 포트 고정) |
| OS | Windows와 Mac 둘 다 |
| 이름 | YouTube Saver |
| 실행 경험 | 콘솔 창 없이 백그라운드, 트레이 아이콘, 로그인 시 자동 실행, 바탕화면 링크 바로가기 |
| 설치 | 받는 사람은 Python이 뭔지 모른다. `start.bat`/`start.command` 더블클릭만으로 Python까지 자동 설치 (README에 Python 언급 금지) |
| 디자인 | 밝은 웜그레이 + 아주 연한 점 배경, 흑백, 큰 헤드라인. 마우스 주변 점이 아주 살짝 커지는 인터랙션 |
| 배포 | 공개 GitHub 저장소. 친구들이 Download ZIP으로 받음 |
| 소통 | 한국어, 짧고 쉬운 말. 사용자는 개발자가 아님 |

## 현재 상태

- 저장소의 코드가 최신.
- 확인됨: 사용자 Windows PC에서 실제 YouTube 영상 1080p 다운로드 성공(초기 버전, 시스템 Python 사용).
- 헤드리스 Chrome + 가짜 API로 화면·인터랙션·스크린샷 확인. Linux에서 `start.command`의 uv → 관리형 Python 3.12 → 라이브러리 설치 흐름 확인.
- **아직 확인 안 됨:** uv 기반 새 `start.bat`(Python 없는 Windows), Mac 전체 흐름(`start.command`, 메뉴 막대 아이콘, LaunchAgent 자동 실행), 트레이 아이콘 동작.

## 구현 메모 (코드만 봐서는 알기 어려운 것)

- yt-dlp는 2025-11부터 YouTube 처리에 외부 JS 런타임이 필요하다. `yt-dlp[default]`(yt-dlp-ejs 포함) + pip `deno` 패키지로 해결했고, `server.py` 맨 위에서 venv 실행 파일 폴더를 `PATH` 앞에 넣어 yt-dlp가 deno를 찾게 했다.
- ffmpeg는 `imageio-ffmpeg`가 내려받는 바이너리를 쓴다.
- 설치는 uv: start 스크립트가 GitHub 릴리스(`astral-sh/uv/releases/latest/download/uv-<target>`)에서 uv를 `.tools/`에 받는다. `UV_PYTHON_INSTALL_DIR`, `UV_CACHE_DIR`도 `.tools/` 아래라 폴더만 지우면 흔적이 없다. `UV_PYTHON_PREFERENCE=only-managed`로 시스템 Python(Windows Store 스텁 등)을 피한다. `--seed`로 venv에 pip을 넣는 이유는 설정 화면의 "yt-dlp 업데이트"가 `python -m pip`을 쓰기 때문. `.tools/`는 약 500MB.
- Windows 창 없는 실행은 `pythonw.exe`. 이때 `sys.stdout`이 `None`이라 uvicorn 로깅이 깨지므로 `data/log.txt`로 돌린다.
- 이미 떠 있으면 `/api/ping`으로 확인하고 브라우저만 연다.
- `start.bat`은 CRLF, `start.command`는 LF + 실행 권한(git 모드 100755)이 필요하다. `.gitattributes`로 줄바꿈 고정.
- `data/`(설정·기록·로그)에는 개인 다운로드 기록이 들어가므로 절대 커밋하지 않는다(`.gitignore`).
- 인터랙션은 `static/interactions.js`. 헤드리스 Chrome은 `pointer: fine`이 false라 효과가 꺼지므로, 스크린샷 시 `--blink-settings=primaryPointerType=4,availablePointerTypes=4,primaryHoverType=2,availableHoverTypes=2`가 필요하다.
- README 스크린샷(`docs/screenshots/`)은 가짜 API와 직접 그린 썸네일로 찍었다. 실제 유튜브 썸네일은 저작권 때문에 쓰지 않았다.

## 열린 질문 / 다음 할 일

1. Python 없는 Windows PC, Mac에서 새 설치 흐름 실제 테스트.
2. "PC가 켜져 있을 때만 쓸 수 있다"는 아쉬움. 상시 서버(집의 미니 PC·NAS + Tailscale 등, 또는 클라우드)로 옮기려면 인증 추가가 필수이고, 클라우드 IP는 YouTube 차단이 잦다. 방향 미정.
3. 2단계 기능: 구간 자르기, 자막·썸네일 저장(SPEC.md F-11~F-13).
4. 라이선스 파일 없음.

## 추천 스킬

- `run`: 앱을 띄워 화면과 동작을 확인할 때.
- `code-review`: 큰 변경 전 검토.
- `security-review`: 외부 접속을 열게 되면 반드시.
