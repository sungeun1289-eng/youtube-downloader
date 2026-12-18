# 인수인계: YouTube Saver

작성: 2026-12-18 07:05 UTC (한국 시간 16:05)

> 다음 에이전트에게: 아래 내용은 작성 시점에는 사실이었지만 그 뒤에 바뀌었을 수 있다. 저장소 상태, 브랜치, 원격 저장소, 사용자의 결정은 작업 전에 직접 확인할 것.

## 배경

사용자는 ssyoutube.to 같은 유튜브 다운로드 사이트를 원했다. 공개 사이트는 YouTube의 데이터센터 IP 차단, 약관·저작권 문제, 트래픽 비용 때문에 어렵다는 설명을 듣고 **내 PC에서 돌리는 로컬 웹페이지**로 방향을 정했다. 이 저장소는 그 1단계 결과물이다. 이전 작업은 교육용 Claude 계정에서 했고, 사용자가 개인 계정으로 옮기면서 이 문서를 남긴다.

- 기능·API·디자인 명세: [SPEC.md](SPEC.md) (원본 Claude Docs 문서는 교육용 계정에 있어 새 계정에서는 열리지 않음. SPEC.md가 최신.)
- 디자인 참고 이미지: [design-reference.png](design-reference.png) (사용자가 준 랜딩 페이지 캡처. 이 "스타일"만 참고, 브랜드는 쓰지 않음)
- 실행·개발 방법: [../README.md](../README.md)

## 사용자가 정한 것

| 항목 | 결정 |
| --- | --- |
| 형태 | 브라우저로 여는 로컬 웹페이지 (.exe 앱 아님) |
| OS | Windows와 Mac 둘 다 |
| 이름 | YouTube Saver |
| 1단계 범위 | P0 기능만으로 시작 (결과적으로 기록·클립보드·yt-dlp 업데이트도 들어감) |
| 실행 경험 | 검은 콘솔 창 없이, 링크(`http://localhost:8000`)만 열면 쓰게. 트레이 아이콘, 자동 실행, 바탕화면 바로가기 |
| 인터랙션 | "10년차 인터랙션 개발자" 수준으로. 특히 마우스 주변 배경 점이 아주 살짝 커지는 효과 |
| 소통 | 한국어, 짧고 쉬운 말. 사용자는 개발자가 아님 (터미널 사용에 익숙하지 않음) |

## 현재 상태

- 코드는 이 저장소에 있는 그대로가 최신. 사용자 Windows PC의 `바탕화면\youtube-saver`에도 같은 파일을 복사해 뒀다(`.venv`, `data/`는 PC에서 생성).
- **아직 Git 저장소로 만들지 않았고, 원격 저장소 생성·push도 하지 않았다.** 사용자가 직접 올릴 예정.
- 검증한 것: 서버 기동, `/api/settings`·`/api/ping`·URL 검증·오류 문구, 포맷 목록 생성(가짜 데이터), 중복 실행 방지, Windows 자동 실행 .vbs 생성 로직, 화면·설정 모달·인터랙션(헤드리스 Chrome + 가짜 API로 스크린샷).
- **검증 못 한 것 (가장 중요):** 실제 YouTube 다운로드. 작업 환경에서 youtube.com 접속이 막혀 있었다. 사용자 PC에서 실제로 받아지는지, 트레이 아이콘이 Windows/Mac에서 제대로 뜨는지, Mac `start.command`·LaunchAgent 동작은 아직 아무도 확인하지 않았다.

## 구현 메모 (코드만 봐서는 알기 어려운 것)

- yt-dlp는 2025-11부터 YouTube 처리에 외부 JS 런타임이 필요하다. `yt-dlp[default]`(yt-dlp-ejs 포함) + pip `deno` 패키지로 해결했고, `server.py` 맨 위에서 venv의 실행 파일 폴더를 `PATH` 앞에 넣어 yt-dlp가 deno를 찾게 했다.
- ffmpeg는 `imageio-ffmpeg`가 내려받는 바이너리를 쓴다(사용자가 따로 설치할 필요 없음).
- yt-dlp 2026.x는 Python 3.11 이상 필요. Mac 기본 python3(3.9)로는 안 돼서 start 스크립트가 버전을 확인하고 python.org로 안내한다.
- Windows 창 없는 실행은 `pythonw.exe`. 이때 `sys.stdout`이 `None`이라 uvicorn 로깅이 깨지므로 `data/log.txt`로 돌린다.
- 포트는 8000 고정(북마크 유지 목적). 이미 떠 있으면 `/api/ping`으로 확인하고 브라우저만 연다.
- `start.bat`은 CRLF, `start.command`는 LF + 실행 권한이 필요하다(`.gitattributes`와 README의 `git update-index --chmod=+x` 참고).
- 인터랙션은 `static/interactions.js`에 분리. 헤드리스 Chrome은 `pointer: fine`이 false라 효과가 꺼지므로, 스크린샷 테스트 시 `--blink-settings=primaryPointerType=4,availablePointerTypes=4,primaryHoverType=2,availableHoverTypes=2` 플래그가 필요했다.
- Pretendard 글꼴은 jsDelivr CDN에서 불러온다(오프라인이면 시스템 글꼴로 대체).

## 열린 질문 / 다음 할 일

1. **"내 PC가 켜져 있을 때만 쓸 수 있는 건 아쉽다"** (사용자 마지막 요청). PC 없이 쓰려면 서버를 어딘가에 계속 켜 둬야 한다. 아직 방향을 정하지 않았다. 사용자와 정할 선택지:
   - 집의 상시 켜진 기기(미니 PC, NAS, 라즈베리파이)에 올리고 같은 와이파이·Tailscale 등으로 접속: 집 IP라 YouTube 차단이 적고 비용이 거의 없음. 가장 현실적.
   - 클라우드 서버(VPS 등): 데이터센터 IP는 YouTube 봇 확인에 자주 막혀 쿠키·프록시 등 유지보수가 계속 필요하고, 공개하면 저작권·약관 위험이 커짐.
   - 어느 쪽이든 외부 접속을 허용하면 로그인(비밀번호) 등 접근 제한이 필요하다. 지금 코드는 127.0.0.1 전용이라 인증이 없다.
2. 사용자 PC에서 실제 다운로드 확인(위 "검증 못 한 것").
3. 2단계 기능: 구간 자르기, 자막·썸네일 저장(SPEC.md F-11~F-13).
4. 라이선스 파일 없음. 공개 저장소로 올릴지 정해지면 추가.

## Git에 올리는 방법 (사용자 안내용)

```bash
cd youtube-saver
git init
git update-index --add --chmod=+x start.command   # git add 이후 실행해도 됨
git add .
git commit -m "YouTube Saver 1단계"
# GitHub에서 빈 저장소를 만든 뒤
git remote add origin https://github.com/<계정>/youtube-saver.git
git push -u origin main
```

## 추천 스킬

- `run`: 앱을 띄워 화면과 동작을 확인할 때.
- `code-review`: 서버 공개(인증 추가 등) 작업 전 변경 검토.
- `security-review`: 외부 접속을 열게 되면 반드시.
- `anthropic-skills:built-in-browser`: 사용자 PC에서 띄운 페이지를 직접 보며 확인할 수 있을 때.
