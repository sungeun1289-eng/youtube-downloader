"""YouTube Saver - 내 PC에서 실행하는 유튜브 다운로더 (로컬 서버)

실행: python server.py  →  브라우저에서 http://127.0.0.1:8000
"""
from __future__ import annotations

import asyncio
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path
from typing import Optional

import uvicorn
import yt_dlp
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# 가상환경의 실행 파일 폴더(deno 등)를 PATH 앞에 둔다. yt-dlp가 유튜브 처리에 deno를 쓴다.
os.environ["PATH"] = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
SETTINGS_FILE = DATA_DIR / "settings.json"
HISTORY_FILE = DATA_DIR / "history.json"
HISTORY_LIMIT = 50

YOUTUBE_RE = re.compile(
    r"^(https?://)?((www|m|music)\.)?(youtube\.com/(watch\?.*v=|shorts/|live/|embed/)|youtu\.be/)[\w\-]{6,}",
    re.IGNORECASE,
)


# ---------------------------------------------------------------- ffmpeg
def find_ffmpeg() -> Optional[str]:
    """pip로 설치된 imageio-ffmpeg를 먼저 쓰고, 없으면 PC에 설치된 ffmpeg를 찾는다."""
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    from shutil import which

    return which("ffmpeg")


FFMPEG = find_ffmpeg()


# ---------------------------------------------------------------- 저장소 (JSON)
_file_lock = threading.Lock()


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, data) -> None:
    with _file_lock:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)


def default_folder() -> str:
    return str(Path.home() / "Downloads" / "YouTube")


def load_settings() -> dict:
    s = _read_json(SETTINGS_FILE, {})
    s.setdefault("folder", default_folder())
    return s


def save_settings(s: dict) -> None:
    _write_json(SETTINGS_FILE, s)


def add_history(item: dict) -> None:
    h = _read_json(HISTORY_FILE, [])
    h.insert(0, item)
    _write_json(HISTORY_FILE, h[:HISTORY_LIMIT])


# ---------------------------------------------------------------- 오류 메시지
def friendly_error(msg: str) -> str:
    m = msg.lower()
    if "private video" in m:
        return "비공개 영상이라 받을 수 없어요."
    if "sign in to confirm your age" in m or "age-restricted" in m:
        return "연령 제한 영상이라 받을 수 없어요."
    if "members-only" in m or "join this channel" in m:
        return "채널 멤버 전용 영상이라 받을 수 없어요."
    if "video unavailable" in m or "removed" in m or "does not exist" in m:
        return "삭제되었거나 볼 수 없는 영상이에요."
    if "not a bot" in m or "429" in m:
        return "유튜브가 잠시 요청을 막았어요. 몇 분 뒤 다시 시도해 주세요."
    if "no space left" in m or "errno 28" in m:
        return "디스크 공간이 부족해요."
    if "unable to download" in m or "connection" in m or "timed out" in m:
        return "인터넷 연결을 확인하고 다시 시도해 주세요."
    if "ffmpeg" in m:
        return "고화질 저장에 필요한 ffmpeg가 없어요. start 파일로 다시 실행해 주세요."
    return "유튜브가 바뀌었을 수 있어요. 설정에서 yt-dlp 업데이트를 눌러 주세요."


# ---------------------------------------------------------------- 영상 정보
def fmt_duration(sec) -> str:
    if not sec:
        return ""
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _size(f: dict, duration) -> Optional[int]:
    size = f.get("filesize") or f.get("filesize_approx")
    rate = f.get("tbr") or f.get("vbr") or f.get("abr")
    if not size and rate and duration:
        size = int(rate * 1000 / 8 * duration)
    return int(size) if size else None


def build_formats(info: dict) -> list[dict]:
    formats = info.get("formats") or []
    duration = info.get("duration")
    audio = [f for f in formats if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")]
    best_audio = max(audio, key=lambda f: f.get("abr") or 0, default=None)
    audio_size = _size(best_audio, duration) if best_audio else 0

    out: list[dict] = []
    by_height: dict[int, dict] = {}
    for f in formats:
        h = f.get("height")
        if not h or f.get("vcodec") in (None, "none"):
            continue
        progressive = f.get("acodec") not in (None, "none")
        if not FFMPEG and not progressive:
            continue  # ffmpeg가 없으면 영상+음성이 합쳐진 포맷만 쓸 수 있다
        size = _size(f, duration)
        if size and not progressive and audio_size:
            size += audio_size
        cur = by_height.get(h)
        # 같은 화질이면 mp4(h264) 쪽을 우선
        better = cur is None or (f.get("ext") == "mp4" and cur.get("_ext") != "mp4")
        if better:
            by_height[h] = {"_ext": f.get("ext"), "size": size, "fps": f.get("fps")}

    for h in sorted(by_height, reverse=True):
        d = by_height[h]
        label = f"{h}p"
        if h >= 2160:
            label += " 4K"
        elif h >= 1440:
            label += " 2K"
        elif h >= 1080:
            label += " Full HD"
        elif h >= 720:
            label += " HD"
        if d["fps"] and d["fps"] > 30:
            label += f" {int(d['fps'])}fps"
        out.append({"id": f"v{h}", "type": "video", "quality": label, "ext": "mp4", "size": d["size"]})

    if audio:
        if FFMPEG:
            for br in (320, 192, 128):
                size = int(br * 1000 / 8 * duration) if duration else None
                out.append({"id": f"mp3-{br}", "type": "audio", "quality": f"MP3 {br}kbps", "ext": "mp3", "size": size})
        m4a = [f for f in audio if f.get("ext") == "m4a"]
        if m4a:
            b = max(m4a, key=lambda f: f.get("abr") or 0)
            out.append({"id": "m4a", "type": "audio", "quality": f"M4A {int(b.get('abr') or 128)}kbps (원본)", "ext": "m4a", "size": _size(b, duration)})
    return out


# ---------------------------------------------------------------- 다운로드 작업
class Canceled(Exception):
    pass


JOBS: dict[str, dict] = {}


def run_job(job_id: str, url: str, format_id: str) -> None:
    job = JOBS[job_id]
    folder = Path(load_settings()["folder"]).expanduser()
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except Exception:
        job.update(status="error", error="저장 폴더를 만들 수 없어요. 설정에서 폴더를 바꿔 주세요.")
        return

    opts: dict = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "windowsfilenames": True,
        "overwrites": False,
        "paths": {"home": str(folder)},
        "progress_hooks": [lambda d: on_progress(job, d)],
        "postprocessor_hooks": [lambda d: on_post(job, d)],
    }
    if FFMPEG:
        opts["ffmpeg_location"] = FFMPEG

    if format_id.startswith("v"):
        h = int(format_id[1:])
        tag = f"{h}p"
        if FFMPEG:
            opts["format"] = f"bv*[height<={h}]+ba/b[height<={h}]"
            opts["format_sort"] = [f"res:{h}", "vcodec:h264", "ext:mp4:m4a"]
            opts["merge_output_format"] = "mp4"
        else:
            opts["format"] = f"b[height<={h}][acodec!=none]"
    elif format_id.startswith("mp3-"):
        br = format_id.split("-")[1]
        tag = f"MP3 {br}k"
        opts["format"] = "ba/b"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": br}]
    elif format_id == "m4a":
        tag = "M4A"
        opts["format"] = "ba[ext=m4a]/ba"
    else:
        job.update(status="error", error="알 수 없는 형식이에요.")
        return
    opts["outtmpl"] = {"default": f"%(title).150B [{tag}].%(ext)s"}

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
        path = None
        req = (info or {}).get("requested_downloads") or []
        if req:
            path = req[-1].get("filepath")
        job.update(status="done", percent=100, filePath=path, fileName=Path(path).name if path else None)
        add_history({
            "id": job_id,
            "url": url,
            "title": job.get("title"),
            "thumbnail": job.get("thumbnail"),
            "format": tag,
            "filePath": path,
            "at": time.strftime("%Y-%m-%d %H:%M"),
        })
    except Canceled:
        job.update(status="canceled")
        _cleanup_parts(folder)
    except Exception as e:  # yt_dlp.DownloadError 등
        if job.get("cancel"):
            job.update(status="canceled")
            _cleanup_parts(folder)
        else:
            job.update(status="error", error=friendly_error(str(e)), detail=str(e)[:500])


def _cleanup_parts(folder: Path) -> None:
    for p in folder.glob("*.part"):
        try:
            p.unlink()
        except Exception:
            pass


def on_progress(job: dict, d: dict) -> None:
    if job.get("cancel"):
        raise Canceled()
    if d["status"] == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        done = d.get("downloaded_bytes") or 0
        # 영상+음성을 따로 받는 경우 두 번째 파일부터 이어서 계산
        part = job.setdefault("_parts", {})
        part[d.get("filename", "")] = (done, total)
        all_done = sum(v[0] for v in part.values())
        all_total = sum(v[1] for v in part.values())
        job.update(
            status="downloading",
            downloaded=all_done,
            total=all_total or None,
            percent=round(done / total * 100, 1) if total else None,
            speed=d.get("speed"),
            eta=d.get("eta"),
            step=len(part),
        )


def on_post(job: dict, d: dict) -> None:
    if d["status"] == "started" and d.get("postprocessor") in ("Merger", "ExtractAudio", "FFmpegMerger", "FFmpegExtractAudio"):
        job.update(status="merging", percent=100)


# ---------------------------------------------------------------- API
app = FastAPI(title="YouTube Saver")


class InfoReq(BaseModel):
    url: str


class DownloadReq(BaseModel):
    url: str
    formatId: str
    title: Optional[str] = None
    thumbnail: Optional[str] = None


class SettingsReq(BaseModel):
    folder: str


def check_url(url: str) -> str:
    url = url.strip()
    if not YOUTUBE_RE.match(url):
        raise HTTPException(400, "유튜브 영상 주소를 넣어 주세요.")
    if not url.startswith("http"):
        url = "https://" + url
    return url


@app.post("/api/info")
def api_info(req: InfoReq):
    url = check_url(req.url)
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        raise HTTPException(422, friendly_error(str(e)))
    is_live = bool(info.get("is_live"))
    upload = info.get("upload_date") or ""
    return {
        "url": url,
        "id": info.get("id"),
        "title": info.get("title"),
        "channel": info.get("channel") or info.get("uploader"),
        "duration": fmt_duration(info.get("duration")),
        "uploadDate": f"{upload[:4]}.{upload[4:6]}.{upload[6:]}" if len(upload) == 8 else "",
        "thumbnail": info.get("thumbnail"),
        "isLive": is_live,
        "formats": [] if is_live else build_formats(info),
    }


@app.post("/api/download")
def api_download(req: DownloadReq):
    url = check_url(req.url)
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"status": "queued", "percent": 0, "title": req.title, "thumbnail": req.thumbnail}
    threading.Thread(target=run_job, args=(job_id, url, req.formatId), daemon=True).start()
    return {"jobId": job_id}


@app.get("/api/progress/{job_id}")
async def api_progress(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "작업을 찾을 수 없어요.")

    async def stream():
        last = None
        while True:
            job = JOBS.get(job_id, {})
            data = {k: v for k, v in job.items() if not k.startswith("_") and k not in ("cancel",)}
            payload = json.dumps(data, ensure_ascii=False)
            if payload != last:
                yield f"data: {payload}\n\n"
                last = payload
            if job.get("status") in ("done", "error", "canceled"):
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/api/cancel/{job_id}")
def api_cancel(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "작업을 찾을 수 없어요.")
    job["cancel"] = True
    return {"ok": True}


@app.get("/api/history")
def api_history():
    return _read_json(HISTORY_FILE, [])


@app.delete("/api/history/{item_id}")
def api_history_delete(item_id: str):
    h = [x for x in _read_json(HISTORY_FILE, []) if x.get("id") != item_id]
    _write_json(HISTORY_FILE, h)
    return {"ok": True}


@app.get("/api/settings")
def api_settings():
    s = load_settings()
    return {
        **s,
        "ffmpeg": bool(FFMPEG),
        "ytdlpVersion": yt_dlp.version.__version__,
        "os": platform.system(),
        "autostart": autostart_enabled(),
        "url": URL,
    }


@app.put("/api/settings")
def api_settings_put(req: SettingsReq):
    folder = req.folder.strip()
    if not folder:
        raise HTTPException(400, "폴더 경로를 넣어 주세요.")
    try:
        Path(folder).expanduser().mkdir(parents=True, exist_ok=True)
    except Exception:
        raise HTTPException(400, "그 경로에는 폴더를 만들 수 없어요.")
    s = load_settings()
    s["folder"] = folder
    save_settings(s)
    return api_settings()


class OpenReq(BaseModel):
    path: Optional[str] = None


def _open_in_os(target: str, reveal: bool = False) -> None:
    system = platform.system()
    if system == "Windows":
        if reveal and os.path.isfile(target):
            subprocess.Popen(["explorer", "/select,", target])
        else:
            os.startfile(target)  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", "-R", target] if reveal and os.path.isfile(target) else ["open", target])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(target) if os.path.isfile(target) else target])


@app.post("/api/open-folder")
def api_open_folder(req: OpenReq):
    if req.path and os.path.exists(req.path):
        _open_in_os(req.path, reveal=True)
    else:
        folder = Path(load_settings()["folder"]).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        _open_in_os(str(folder))
    return {"ok": True}


@app.post("/api/update-ytdlp")
def api_update_ytdlp():
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise HTTPException(500, "업데이트에 실패했어요. 인터넷 연결을 확인해 주세요.")
    return {"ok": True, "message": "업데이트했어요. 프로그램을 껐다 켜면 적용돼요."}


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ---------------------------------------------------------------- 자동 실행 / 바로가기
PORT = 8000
URL = f"http://localhost:{PORT}"
SYSTEM = platform.system()
MAC_PLIST = Path.home() / "Library" / "LaunchAgents" / "com.youtubesaver.app.plist"


def _win_startup_file() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "YouTube Saver.vbs"


def _background_python() -> str:
    """창 없이 돌릴 파이썬 실행 파일 (Windows는 pythonw.exe)."""
    exe = Path(sys.executable)
    if SYSTEM == "Windows":
        w = exe.with_name("pythonw.exe")
        if w.exists():
            return str(w)
    return str(exe)


def autostart_enabled() -> bool:
    if SYSTEM == "Windows":
        return _win_startup_file().exists()
    if SYSTEM == "Darwin":
        return MAC_PLIST.exists()
    return False


def set_autostart(on: bool) -> None:
    script = str(APP_DIR / "server.py")
    if SYSTEM == "Windows":
        f = _win_startup_file()
        if on:
            f.parent.mkdir(parents=True, exist_ok=True)
            vbs = (
                'Set sh = CreateObject("WScript.Shell")\r\n'
                f'sh.CurrentDirectory = "{APP_DIR}"\r\n'
                f'sh.Run """{_background_python()}"" ""{script}"" --tray --no-browser", 0, False\r\n'
            )
            f.write_text(vbs, encoding="utf-16")
        elif f.exists():
            f.unlink()
    elif SYSTEM == "Darwin":
        if on:
            MAC_PLIST.parent.mkdir(parents=True, exist_ok=True)
            MAC_PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.youtubesaver.app</string>
  <key>ProgramArguments</key><array>
    <string>{sys.executable}</string><string>{script}</string><string>--tray</string><string>--no-browser</string>
  </array>
  <key>WorkingDirectory</key><string>{APP_DIR}</string>
  <key>RunAtLoad</key><true/>
</dict></plist>
""", encoding="utf-8")
        elif MAC_PLIST.exists():
            MAC_PLIST.unlink()


def _desktop_dir() -> Path:
    for d in (Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop", Path.home() / "OneDrive" / "바탕 화면"):
        if d.is_dir():
            return d
    return APP_DIR


def make_desktop_link() -> None:
    """바탕화면에 'YouTube Saver' 링크 바로가기를 만든다."""
    d = _desktop_dir()
    try:
        if SYSTEM == "Darwin":
            (d / "YouTube Saver.webloc").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>URL</key>'
                f"<string>{URL}</string></dict></plist>\n", encoding="utf-8")
        else:
            (d / "YouTube Saver.url").write_text(f"[InternetShortcut]\r\nURL={URL}\r\n", encoding="utf-8")
    except Exception:
        pass


@app.get("/api/ping")
def api_ping():
    return {"app": "youtube-saver"}


class AutostartReq(BaseModel):
    on: bool


@app.put("/api/autostart")
def api_autostart(req: AutostartReq):
    try:
        set_autostart(req.on)
    except Exception:
        raise HTTPException(500, "자동 실행 설정을 바꾸지 못했어요.")
    return {"autostart": autostart_enabled()}


# ---------------------------------------------------------------- 작업 표시줄 아이콘
def tray_image():
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 8, 60, 56), radius=12, fill=(31, 31, 31, 255))
    d.line((32, 18, 32, 38), fill="white", width=5)
    d.line((22, 30, 32, 40, 42, 30), fill="white", width=5, joint="curve")
    d.line((20, 46, 44, 46), fill="white", width=5)
    return img


def run_tray(server: "uvicorn.Server") -> bool:
    """아이콘을 띄운다. 쓸 수 없는 환경이면 False."""
    try:
        import pystray
    except Exception:
        return False

    def open_page(icon=None, item=None):
        webbrowser.open(URL)

    def open_folder(icon=None, item=None):
        folder = Path(load_settings()["folder"]).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        _open_in_os(str(folder))

    def toggle_auto(icon, item):
        set_autostart(not autostart_enabled())

    def quit_app(icon, item):
        server.should_exit = True
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("YouTube Saver 열기", open_page, default=True),
        pystray.MenuItem("저장 폴더 열기", open_folder),
        pystray.MenuItem("PC 켜면 자동 실행", toggle_auto, checked=lambda item: autostart_enabled()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("종료", quit_app),
    )
    icon = pystray.Icon("YouTube Saver", tray_image(), f"YouTube Saver ({URL})", menu)
    try:
        icon.run()  # 메인 스레드에서 돌아야 한다 (특히 Mac)
    except Exception:
        return False
    return True


# ---------------------------------------------------------------- 실행
def already_running() -> bool:
    import urllib.request

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ping", timeout=1.5) as r:
            return b"youtube-saver" in r.read()
    except Exception:
        return False


def main() -> None:
    # 창 없이(pythonw) 실행하면 출력 창이 없으므로 로그 파일로 돌린다
    if sys.stdout is None or sys.stderr is None:
        log = open(DATA_DIR / "log.txt", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log
    args = sys.argv[1:]
    open_browser = "--no-browser" not in args

    if "--setup" in args:
        set_autostart(True)
        make_desktop_link()

    if already_running():
        # 이미 켜져 있으면 페이지만 연다
        if open_browser:
            webbrowser.open(URL)
        return

    config = uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)

    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(URL)).start()

    if "--tray" in args:
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        if run_tray(server):
            server.should_exit = True
            t.join(timeout=5)
            return
        t.join()  # 아이콘을 못 띄우면 서버만 계속 돈다
    else:
        print(f"\n  YouTube Saver 실행 중  →  {URL}\n  종료하려면 이 창을 닫거나 Ctrl+C\n")
        server.run()


if __name__ == "__main__":
    main()
