# YouTube Saver

유튜브 주소를 붙여넣고 화질만 고르면 영상이 내 컴퓨터에 저장돼요.
설치할 것 없이 **파일 하나 더블클릭**이면 시작할 수 있어요.

![YouTube Saver 첫 화면](docs/screenshots/home.png)

## 시작하기

### Windows

1. 이 페이지 위쪽의 초록색 **Code** 버튼 → **Download ZIP**을 눌러 받으세요.
2. 받은 zip 파일을 오른쪽 클릭 → **압축 풀기**.
3. 압축을 푼 폴더에서 **`start.bat`** 을 더블클릭하세요.
   - 파란 "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요.
   - 보안 경고 창이 뜨면 **실행**을 누르세요.
4. 처음 한 번은 필요한 프로그램을 알아서 준비해요. **2~5분** 정도 걸리니 검은 창을 닫지 말고 기다려 주세요.
5. 준비가 끝나면 브라우저가 열려요. 끝!

### Mac

1. 위쪽의 초록색 **Code** 버튼 → **Download ZIP**을 눌러 받고, 받은 파일을 더블클릭해 압축을 푸세요.
2. 폴더 안의 **`start.command`** 를 **오른쪽 클릭 → 열기 → 열기**. (처음 한 번만 이렇게 열면 돼요.)
   - "권한이 없어 열 수 없다"는 메시지가 나오면: **터미널** 앱을 열고 `bash ` (bash 다음에 한 칸 띄우기)를 입력한 뒤, `start.command` 파일을 터미널 창으로 끌어다 놓고 **엔터**를 누르세요.
3. 처음 한 번은 **2~5분** 정도 준비해요. 끝나면 브라우저가 열려요.

## 다음부터는

- 바탕화면의 **YouTube Saver** 바로가기를 누르거나, 브라우저에서 **http://localhost:8000** 을 열면 돼요.
- 컴퓨터를 켜면 자동으로 준비돼 있어요. 따로 실행할 필요 없어요.
- 프로그램은 화면 오른쪽 아래(Mac은 화면 위 메뉴 막대)의 작은 아이콘으로 조용히 돌아가요.

## 이렇게 써요

1. 유튜브에서 **공유 → 링크 복사**
2. YouTube Saver 입력창에 **붙여넣기**
3. 원하는 화질의 **다운로드** 버튼 누르기

![영상 정보와 화질 목록](docs/screenshots/result.png)

![다운로드 진행 화면](docs/screenshots/downloading.png)

받은 영상은 **다운로드 → YouTube** 폴더에 저장돼요. 위쪽의 **저장 폴더 열기** 버튼으로 바로 열 수 있어요.

## 할 수 있는 것

- 일반 영상, 쇼츠 모두 가능
- MP4 영상: 360p부터 4K까지
- 음원만: MP3(128/192/320kbps), M4A
- 진행률, 남은 시간 표시와 취소
- 최근에 받은 영상 목록, 다시 받기
- 휴대폰 크기 화면도 지원

<img src="docs/screenshots/mobile.png" alt="휴대폰 크기 화면" width="280">

## 자주 묻는 질문

**다운로드가 갑자기 안 돼요.**
유튜브가 바뀌면 생길 수 있어요. 오른쪽 위 **설정 → yt-dlp 업데이트**를 누르고, 아이콘 메뉴에서 **종료**한 뒤 `start.bat`(Mac은 `start.command`)을 다시 더블클릭하세요.

**끄고 싶어요.**
오른쪽 아래(Mac은 위쪽 메뉴 막대) 아이콘 → **종료**. 컴퓨터를 켤 때 자동으로 켜지는 것도 싫다면 **설정**에서 "PC를 켜면 자동으로 실행"을 끄세요.

**저장 폴더를 바꾸고 싶어요.**
오른쪽 위 **설정**에서 바꿀 수 있어요.

**지우고 싶어요.**
설정에서 자동 실행을 끄고 → 아이콘 메뉴에서 종료 → 폴더와 바탕화면 바로가기를 지우면 끝이에요. 컴퓨터의 다른 곳에는 아무것도 설치하지 않아요.

## 꼭 지켜 주세요

본인 영상이나 다운로드가 허용된 영상만 받아 주세요. 저작권이 있는 영상을 허락 없이 저장하거나 다시 올리는 건 YouTube 약관과 저작권법에 어긋날 수 있어요.

---

<details>
<summary>개발자용 정보</summary>

로컬에서만 도는 FastAPI 서버(`127.0.0.1:8000`)가 [yt-dlp](https://github.com/yt-dlp/yt-dlp)로 영상을 받고, 화면은 프레임워크 없는 HTML/CSS/JS예요.

- `start.bat` / `start.command`는 [uv](https://github.com/astral-sh/uv)를 이 폴더의 `.tools/`에 받아 Python 3.12와 라이브러리를 설치하고, 창 없이(`pythonw`) 트레이 아이콘 모드로 실행해요. 시스템 Python은 쓰지 않아요.
- 기능명세서: [docs/SPEC.md](docs/SPEC.md) · 인수인계 메모: [docs/HANDOFF.md](docs/HANDOFF.md)

```bash
uv venv .venv --python 3.12 --seed
uv pip install --python .venv -r requirements.txt
.venv/bin/python server.py              # 콘솔에서 실행 (로그 보임)
.venv/bin/python server.py --tray       # 트레이 아이콘으로 실행
.venv/bin/python server.py --no-browser # 브라우저 자동으로 안 열기
```

```
├─ server.py           로컬 서버, 다운로드 작업, 트레이·자동 실행
├─ requirements.txt
├─ start.bat           Windows 설치·실행 (CRLF)
├─ start.command       Mac 설치·실행 (LF, 실행 권한)
├─ static/             index.html, style.css, app.js, interactions.js
├─ docs/               SPEC.md, HANDOFF.md, screenshots/
├─ .tools/             자동으로 받는 uv·Python (git 제외)
└─ data/               설정·기록·로그 (git 제외)
```

</details>
