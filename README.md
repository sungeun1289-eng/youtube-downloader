# YouTube Saver

내 PC에서 실행하는 유튜브 다운로더예요. 유튜브 주소를 붙여넣고 화질을 고르면 내 PC에 저장돼요.
브라우저로 `http://localhost:8000` 을 열어 쓰고, 프로그램은 창 없이 뒤에서 돌아가요.

![디자인 참고 이미지](docs/design-reference.png)

- 기능명세서: [docs/SPEC.md](docs/SPEC.md)
- 인수인계 문서: [docs/HANDOFF.md](docs/HANDOFF.md)

## 처음 한 번 준비

**Python 3.11 이상**이 필요해요. [python.org/downloads](https://www.python.org/downloads/)에서 설치해 주세요.
- Windows: 설치 첫 화면에서 **"Add python.exe to PATH"를 꼭 체크**하세요.
- Mac: macOS용 설치 파일을 받아 설치하면 돼요. (Mac에 기본으로 있는 Python은 버전이 낮아서 쓸 수 없어요.)

나머지(yt-dlp, ffmpeg, deno 등)는 처음 실행할 때 자동으로 설치돼요. 1~3분 걸려요.

## 실행 (처음 한 번만)

| PC | 실행 방법 |
| --- | --- |
| Windows | `start.bat` 더블클릭 |
| Mac | `start.command` 더블클릭 |

처음 한 번만 실행하면 다음이 자동으로 설정돼요.
- 프로그램이 **창 없이 뒤에서** 돌아가요. Windows는 작업 표시줄 오른쪽 아래, Mac은 화면 위 메뉴 막대에 아이콘이 생겨요.
- **PC를 켜면 자동으로 실행**돼요. (설정 화면이나 아이콘 메뉴에서 끌 수 있어요.)
- 바탕화면에 **"YouTube Saver" 링크 바로가기**가 생겨요.

## 평소 사용
브라우저에서 **http://localhost:8000** 을 열면 끝이에요. 북마크해 두거나 바탕화면 바로가기를 누르세요.

아이콘 메뉴: YouTube Saver 열기 · 저장 폴더 열기 · PC 켜면 자동 실행 · 종료

### Mac에서 열리지 않을 때
- "확인되지 않은 개발자" 경고가 나오면: `start.command`를 **오른쪽 클릭 → 열기 → 열기**.
- "권한이 없다"고 나오면: 터미널을 열고 아래를 입력한 뒤 다시 더블클릭하세요.
  ```
  chmod +x ~/경로/youtube-saver/start.command
  ```

## 기능
- 유튜브 영상·쇼츠 주소 붙여넣기 → 바로 조회
- MP4 영상 360p ~ 4K, 음원 MP3(128/192/320kbps)·M4A
- 고화질 영상+음성 자동 합치기, 진행률·속도·남은 시간, 취소
- 저장 폴더 설정(기본: 다운로드/YouTube), 폴더 열기, 최근 다운로드 기록
- 창 없이 백그라운드 실행, 트레이 아이콘, PC 켜면 자동 실행
- 마우스를 따라 커지는 배경 점 등 인터랙션

## 다운로드가 갑자기 안 될 때
유튜브가 바뀌면 yt-dlp를 업데이트해야 해요. 화면 오른쪽 위 **설정 → yt-dlp 업데이트**를 누른 뒤 프로그램을 껐다 켜 주세요.

## 사용 범위
본인 영상이나 다운로드가 허용된 영상만 받아 주세요. 저작권이 있는 영상의 무단 저장·배포는 YouTube 약관과 저작권법에 어긋날 수 있어요.

## 개발

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   /  Mac: source .venv/bin/activate
pip install -r requirements.txt
python server.py              # 창(콘솔)에서 실행, 로그가 보임
python server.py --tray       # 트레이 아이콘으로 실행
python server.py --no-browser # 브라우저 자동으로 안 열기
```

### 폴더 구조

```
youtube-saver/
├─ server.py          FastAPI 로컬 서버 + yt-dlp 작업 + 트레이/자동 실행
├─ requirements.txt
├─ start.bat          Windows 설치·실행 (CRLF 유지)
├─ start.command      Mac 설치·실행 (LF, 실행 권한 필요)
├─ static/
│  ├─ index.html
│  ├─ style.css
│  ├─ app.js          화면 로직 (조회, 다운로드, 진행률, 기록, 설정)
│  └─ interactions.js 인터랙션 (배경 점, 패럴랙스, 마그넷, 틸트 등)
├─ docs/
│  ├─ SPEC.md
│  ├─ HANDOFF.md
│  └─ design-reference.png
└─ data/              실행 중 생성 (settings.json, history.json, log.txt) · git 제외
```

Mac에서 `start.command` 실행 권한을 저장소에 기록하려면 처음 커밋 전에 한 번 실행하세요.

```bash
git update-index --chmod=+x start.command
```
