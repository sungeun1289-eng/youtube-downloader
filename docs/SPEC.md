# YouTube Saver 기능명세서

> 2026-12-18 작성, 실제 구현에 맞게 갱신.

## 개요

YouTube Saver는 내 PC에서 실행하는 웹페이지 형태의 유튜브 다운로더다. URL을 붙여넣으면 영상 정보를 보여주고, 원하는 화질·포맷으로 내 PC에 저장한다. 기능 흐름은 ssyoutube.to를, 디자인은 밝은 웜그레이 점 배경 + 큰 헤드라인 + 가운데 검색창의 미니멀 랜딩 스타일이다([스크린샷](screenshots/home.png)).

- **목표:** "URL 붙여넣기 → 화질 고르기 → 다운로드"를 10초 안에 끝낸다.
- **실행 방식:** 내 PC에서 로컬 서버가 창 없이 뒤에서 돌고, 브라우저로 `http://localhost:8000`에 접속한다. 인터넷에 공개하지 않는다.
- **사용 범위:** 본인 영상, 다운로드가 허용된 영상 위주. 화면 하단에 안내 문구를 둔다.
- **이번 범위에서 제외:** 회원가입·로그인, 광고, 외부 공개 배포, 모바일 앱.

## 시스템 구성

```
브라우저 화면 (HTML/CSS/JS)  ⇄  로컬 서버 (Python FastAPI, 127.0.0.1:8000)  ⇄  yt-dlp  ⇄  YouTube
                                         │                                  │
                                         └── 저장 폴더 + data/*.json  ◀── ffmpeg (합치기·MP3 변환)
```

| 구성 | 기술 | 역할 |
| --- | --- | --- |
| 화면 | HTML, CSS, JavaScript (프레임워크 없음) | 입력, 결과 카드, 진행률, 인터랙션 |
| 로컬 서버 | Python 3.11+ / FastAPI / uvicorn | API, 다운로드 작업 관리, 화면 파일 제공 |
| 다운로드 엔진 | yt-dlp[default] (+ yt-dlp-ejs) | 영상 정보·포맷 조회, 다운로드 |
| JS 런타임 | deno (pip 패키지) | yt-dlp가 YouTube 처리에 필요로 함 (2025-11부터) |
| 변환 | ffmpeg (imageio-ffmpeg가 바이너리 제공) | 고화질 영상+음성 합치기, MP3 변환 |
| 트레이 | pystray + Pillow | 작업 표시줄/메뉴 막대 아이콘 |
| 저장 | 로컬 폴더 + `data/settings.json`, `data/history.json` | 받은 파일, 기록, 설정 |

## 화면 구성 및 디자인 가이드

1. **헤더:** 로고(아이콘 + "YouTube Saver"), 메뉴(다운로드, 기록, 사용법), 검정 버튼 "저장 폴더 열기", 흰 테두리 버튼 "설정 →". 모바일은 햄버거 메뉴.
2. **히어로:** 옅은 선화(다운로드 화살표 모양), 헤드라인 "붙여넣기 한 번으로 / 영상 저장 끝".
3. **URL 입력 바:** 흰 둥근 카드 + 붙여넣기 아이콘 + 검정 "다운로드" 버튼. 아래 보조 문구 "✶ 유튜브 영상 · 쇼츠 · 음원을 내 PC에 저장 ✶".
4. **결과 카드:** 썸네일, 제목, 채널명·업로드일, 길이, 탭(영상 MP4 / 음원 MP3·M4A), 화질별 행(예상 용량 + 다운로드 버튼), 진행률/완료/오류 패널.
5. **최근 다운로드:** 카드 그리드(폴더 열기, 다시 받기, 삭제).
6. **사용법:** 3단계 카드.
7. **푸터:** 사용 범위 안내, 저장 위치.

| 디자인 토큰 | 값 |
| --- | --- |
| 배경 | #F2F1EF + 22px 간격 점 패턴(#E4E1DC) |
| 카드 | #FFFFFF, 모서리 12~16px, 옅은 그림자 |
| 주 버튼 | #1F1F1F 배경, 흰 글자, 모서리 8px |
| 보조 버튼 | 흰 배경, 1px #E4E2DE 테두리 |
| 헤드라인 | clamp(38px, 7vw, 70px), 굵기 500, 자간 -0.035em |
| 본문 | 15px #333 / 보조 13px #8A8A8A |
| 글꼴 | Pretendard(CDN), 대체 Inter·시스템 글꼴 |
| 강조색 | 없음(흑백), 오류만 #C8372D |

### 인터랙션 (`static/interactions.js`)

- 배경 점 캔버스: 마우스 반경 150px 안의 점이 1px → 최대 2.1px로 커지고 살짝 진해짐(smoothstep, 지연 추적).
- 헤드라인 글자 단위 등장, 입력창·보조 문구 순차 등장, 선화·헤드라인 마우스 패럴랙스.
- 마그넷 버튼, 클릭 물결, 입력창 커서 하이라이트, 잘못된 URL 흔들기.
- 기록·사용법 카드와 썸네일 3D 틸트 + 광택, 화질 행 순차 등장, 스크롤 등장, 진행 바 광택, 완료 체크 팝.
- `prefers-reduced-motion`이면 모두 끔. 터치 기기(pointer: coarse)에서는 마우스 전용 효과 끔.

## 기능 명세

| ID | 기능 | 상세 동작 | 우선순위 | 상태 |
| --- | --- | --- | --- | --- |
| F-01 | URL 입력 | 붙여넣으면 바로 조회. youtube.com/watch, youtu.be, /shorts/, /live/, m.·music. 인식. 잘못되면 빨간 안내 | P0 | 구현 |
| F-02 | 클립보드 붙여넣기 버튼 | 아이콘 누르면 클립보드 URL로 조회 | P1 | 구현 |
| F-03 | 영상 정보 조회 | 썸네일, 제목, 채널, 길이, 업로드일. 스켈레톤 로딩 | P0 | 구현 |
| F-04 | 화질·포맷 목록 | MP4 144p~4K(높이별 1행), MP3 128/192/320, M4A 원본. 예상 용량 | P0 | 구현 |
| F-05 | 영상+음성 합치기 | 분리 스트림을 ffmpeg로 MP4 병합. h264·m4a 우선 | P0 | 구현 |
| F-06 | MP3 변환 | FFmpegExtractAudio | P0 | 구현 |
| F-07 | 진행률 | 퍼센트, 용량, 속도, 남은 시간(SSE), 취소 | P0 | 구현 |
| F-08 | 저장 위치 | 기본 `~/Downloads/YouTube`, 설정에서 변경, 폴더 열기 | P0 | 구현 |
| F-09 | 파일명 규칙 | `제목 [화질].확장자`, windowsfilenames로 금지 문자 제거, 기존 파일 덮어쓰지 않음 | P0 | 구현 |
| F-10 | 다운로드 기록 | 최근 50건, 다시 받기·폴더 열기·삭제 | P1 | 구현 |
| F-11 | 구간 자르기 | 시작·끝 시간 구간만 저장 | P1 | 미구현 |
| F-12 | 자막 저장 | SRT(한국어·영어 우선) | P1 | 미구현 |
| F-13 | 썸네일 저장 | 원본 해상도 JPG | P1 | 미구현 |
| F-14 | 재생목록 일괄 다운로드 | 목록에서 체크한 항목만 | P2 | 미구현 |
| F-15 | 대기열 | 최대 2개 동시 | P2 | 미구현 |
| F-16 | yt-dlp 업데이트 | 설정 화면 버튼(pip -U) | P1 | 구현 |
| F-17 | 백그라운드 실행 | 창 없이 실행 + 트레이 아이콘(열기, 저장 폴더, 자동 실행, 종료) | 추가 | 구현 |
| F-18 | 자동 실행·바로가기 | 로그인 시 자동 실행(Win 시작프로그램 .vbs / Mac LaunchAgent), 바탕화면 링크 | 추가 | 구현 |

## API 명세

모든 요청은 `127.0.0.1:8000`에서만 받는다.

| 메서드 | 경로 | 요청 | 응답 |
| --- | --- | --- | --- |
| POST | `/api/info` | `{ url }` | `{ url, id, title, channel, duration, uploadDate, thumbnail, isLive, formats: [{ id, type, quality, ext, size }] }` |
| POST | `/api/download` | `{ url, formatId, title?, thumbnail? }` | `{ jobId }` |
| GET | `/api/progress/{jobId}` | SSE | `{ status, percent, downloaded, total, speed, eta, step, filePath?, fileName?, error? }` |
| POST | `/api/cancel/{jobId}` | - | `{ ok }` |
| GET / DELETE | `/api/history`, `/api/history/{id}` | - | 기록 목록 / `{ ok }` |
| GET / PUT | `/api/settings` | `{ folder }` | `{ folder, ffmpeg, ytdlpVersion, os, autostart, url }` |
| PUT | `/api/autostart` | `{ on }` | `{ autostart }` |
| POST | `/api/open-folder` | `{ path? }` | `{ ok }` |
| POST | `/api/update-ytdlp` | - | `{ ok, message }` |
| GET | `/api/ping` | - | `{ app: "youtube-saver" }` (중복 실행 확인용) |

`formatId`: `v{높이}`(예: `v1080`), `mp3-{128|192|320}`, `m4a`. `status`: `queued`, `downloading`, `merging`, `done`, `error`, `canceled`.

## 예외 처리

| 상황 | 화면 안내 |
| --- | --- |
| 유튜브 URL 아님 | "유튜브 영상 주소를 넣어 주세요." (조회 안 함, 입력창 흔들림) |
| 비공개 / 연령 제한 / 멤버 전용 / 삭제 | 각각 받을 수 없다는 한 줄 안내 |
| 라이브 진행 중 | "방송이 끝난 뒤 다시 시도해 주세요." (다운로드 목록 숨김) |
| 봇 확인·429 | "잠시 요청을 막았어요. 몇 분 뒤 다시" |
| 그 밖의 추출 실패 | "설정에서 yt-dlp 업데이트" 안내 |
| ffmpeg 없음 | 합쳐진(progressive) 포맷만 표시 |
| 디스크 부족·네트워크 | 원인 문구 + 다시 시도, `.part` 정리 |

## 비기능 요구사항

- Windows 10/11, macOS 13+. 사용자는 Python을 설치할 필요 없음.
- 설치: `start.bat` / `start.command` 첫 실행 시 uv를 GitHub 릴리스에서 `.tools/`에 받고 → uv가 관리형 Python 3.12(`UV_PYTHON_PREFERENCE=only-managed`) + `.venv` + requirements 설치 → 백그라운드 실행 + 자동 실행 등록 + 바탕화면 바로가기.
- 보안: 127.0.0.1 바인딩. 외부로 데이터를 보내지 않음.
- 포트 8000 고정(북마크 링크 유지). 이미 실행 중이면 새로 띄우지 않고 브라우저만 연다.

## 개발 단계

1. **1단계 (완료):** P0 + 기록, 클립보드, yt-dlp 업데이트, 백그라운드·자동 실행, 인터랙션.
2. **2단계:** 구간 자르기, 자막·썸네일 저장.
3. **3단계:** 재생목록, 대기열.
