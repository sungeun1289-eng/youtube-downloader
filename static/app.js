// YouTube Saver 화면 로직
const $ = (id) => document.getElementById(id);
const YT_RE = /^(https?:\/\/)?((www|m|music)\.)?(youtube\.com\/(watch\?.*v=|shorts\/|live\/|embed\/)|youtu\.be\/)[\w\-]{6,}/i;

const state = { info: null, tab: "video", jobId: null, es: null, lastFormat: null };

// ---------- 공통 ----------
async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "문제가 생겼어요. 다시 시도해 주세요.");
  return data;
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), 2600);
}

function fmtBytes(n) {
  if (!n) return "";
  const u = ["B", "KB", "MB", "GB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return `${n.toFixed(i >= 2 ? 1 : 0)} ${u[i]}`;
}
function fmtEta(s) {
  if (s == null) return "";
  s = Math.round(s);
  return s >= 60 ? `${Math.floor(s / 60)}분 ${s % 60}초 남음` : `${s}초 남음`;
}
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ---------- URL 입력 & 조회 ----------
function setUrlError(msg) {
  $("urlError").textContent = msg || "";
  $("searchForm").classList.toggle("invalid", !!msg);
}

async function lookup(url) {
  url = url.trim();
  if (!url) return setUrlError("유튜브 영상 주소를 넣어 주세요.");
  if (!YT_RE.test(url)) return setUrlError("유튜브 영상 주소를 넣어 주세요. (youtube.com, youtu.be, 쇼츠 주소)");
  setUrlError("");
  closeStream();
  $("result").hidden = true;
  $("skeleton").hidden = false;
  $("goBtn").disabled = true;
  try {
    const info = await api("/api/info", { method: "POST", body: { url } });
    state.info = info;
    renderInfo(info);
  } catch (e) {
    setUrlError(e.message);
  } finally {
    $("skeleton").hidden = true;
    $("goBtn").disabled = false;
  }
}

function renderInfo(info) {
  if (info.thumbnail) $("rThumb").src = info.thumbnail; else $("rThumb").removeAttribute("src");
  $("rDuration").textContent = info.duration || "";
  $("rDuration").hidden = !info.duration;
  $("rTitle").textContent = info.title;
  $("rChannel").textContent = [info.channel, info.uploadDate].filter(Boolean).join(" · ");
  resetPanels();
  setTab("video");
  $("result").hidden = false;
  $("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function setTab(tab) {
  state.tab = tab;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  renderFormats();
}

function renderFormats() {
  const info = state.info;
  const list = $("rFormats");
  const notice = $("rNotice");
  notice.hidden = true;
  if (info.isLive) {
    notice.textContent = "라이브 방송 중이에요. 방송이 끝난 뒤 다시 시도해 주세요.";
    notice.hidden = false;
    list.innerHTML = "";
    return;
  }
  const rows = info.formats.filter((f) => f.type === state.tab);
  if (!rows.length) {
    notice.textContent = state.tab === "audio" ? "받을 수 있는 음원 형식이 없어요." : "받을 수 있는 영상 화질이 없어요.";
    notice.hidden = false;
  }
  list.innerHTML = rows.map((f) => `
    <li>
      <span class="f-quality">${esc(f.quality)}</span>
      <span class="f-ext">${esc(f.ext)}</span>
      <span class="f-size">${f.size ? "약 " + fmtBytes(f.size) : ""}</span>
      <button class="btn btn-dark" data-fid="${esc(f.id)}">다운로드</button>
    </li>`).join("");
}

// ---------- 다운로드 ----------
function resetPanels() {
  $("progress").hidden = true;
  $("done").hidden = true;
  $("fail").hidden = true;
  $("rFormats").hidden = false;
  document.querySelector(".tabs").hidden = false;
}

async function startDownload(formatId) {
  const info = state.info;
  state.lastFormat = formatId;
  resetPanels();
  $("rFormats").hidden = true;
  document.querySelector(".tabs").hidden = true;
  $("progress").hidden = false;
  updateProgress({ status: "queued" });
  try {
    const { jobId } = await api("/api/download", {
      method: "POST",
      body: { url: info.url, formatId, title: info.title, thumbnail: info.thumbnail },
    });
    state.jobId = jobId;
    openStream(jobId);
  } catch (e) {
    showFail(e.message);
  }
}

function openStream(jobId) {
  closeStream();
  const es = new EventSource(`/api/progress/${jobId}`);
  state.es = es;
  es.onmessage = (ev) => {
    const job = JSON.parse(ev.data);
    if (job.status === "done") { closeStream(); showDone(job); loadHistory(); }
    else if (job.status === "error") { closeStream(); showFail(job.error); }
    else if (job.status === "canceled") { closeStream(); resetPanels(); toast("다운로드를 취소했어요."); }
    else updateProgress(job);
  };
  es.onerror = () => {
    // 서버가 꺼졌거나 연결이 끊긴 경우
    if (state.es === es) { closeStream(); showFail("프로그램과 연결이 끊겼어요. 실행 창이 켜져 있는지 확인해 주세요."); }
  };
}
function closeStream() {
  if (state.es) { state.es.close(); state.es = null; }
}

function updateProgress(job) {
  const fill = $("pFill");
  let label = "준비 중";
  if (job.status === "downloading") {
    const isVideo = state.lastFormat && state.lastFormat.startsWith("v");
    label = isVideo && job.step > 1 ? "음성 받는 중" : "받는 중";
  }
  if (job.status === "merging") label = state.lastFormat.startsWith("mp3") ? "MP3로 변환 중" : "영상과 음성 합치는 중";
  $("pLabel").textContent = label;

  const indeterminate = job.percent == null || job.status === "queued" || job.status === "merging";
  fill.classList.toggle("indeterminate", indeterminate);
  if (!indeterminate) fill.style.width = `${job.percent}%`;
  $("pPercent").textContent = indeterminate ? "" : `${Math.floor(job.percent)}%`;

  const bits = [];
  if (job.downloaded) bits.push(job.total ? `${fmtBytes(job.downloaded)} / ${fmtBytes(job.total)}` : fmtBytes(job.downloaded));
  if (job.speed) bits.push(`${fmtBytes(job.speed)}/s`);
  if (job.eta != null && job.status === "downloading") bits.push(fmtEta(job.eta));
  $("pDetail").textContent = bits.join(" · ");
  $("cancelBtn").hidden = job.status === "merging";
}

function showDone(job) {
  $("progress").hidden = true;
  $("done").hidden = false;
  $("doneText").textContent = "저장했어요";
  $("doneFile").textContent = job.fileName || "";
  $("openDoneBtn").dataset.path = job.filePath || "";
}

function showFail(msg) {
  $("progress").hidden = true;
  $("fail").hidden = false;
  $("failText").textContent = msg || "문제가 생겼어요.";
}

// ---------- 기록 ----------
async function loadHistory() {
  const items = await api("/api/history").catch(() => []);
  $("historyEmpty").hidden = items.length > 0;
  $("historyList").innerHTML = items.slice(0, 12).map((h) => `
    <div class="h-item">
      <img src="${esc(h.thumbnail)}" alt="" loading="lazy" onerror="this.style.visibility='hidden'" />
      <div class="h-body">
        <div class="h-title">${esc(h.title)}</div>
        <div class="h-meta">${esc(h.format)} · ${esc(h.at)}</div>
        <div class="h-actions">
          <button class="link-btn" data-open="${esc(h.filePath || "")}">폴더 열기</button>
          <button class="link-btn" data-reload="${esc(h.url)}">다시 받기</button>
          <button class="link-btn" data-del="${esc(h.id)}">삭제</button>
        </div>
      </div>
    </div>`).join("");
}

async function openFolder(path) {
  try { await api("/api/open-folder", { method: "POST", body: { path: path || null } }); }
  catch (e) { toast(e.message); }
}

// ---------- 설정 ----------
async function loadSettings() {
  const s = await api("/api/settings");
  $("folderInput").value = s.folder;
  $("footerFolder").textContent = s.folder;
  $("ffmpegState").textContent = s.ffmpeg ? "사용 가능" : "없음 (360p 이하만 가능)";
  $("ytdlpVer").textContent = s.ytdlpVersion;
  $("appUrl").textContent = s.url || location.origin;
  $("autostartInput").checked = !!s.autostart;
  $("autostartInput").disabled = !["Windows", "Darwin"].includes(s.os);
  return s;
}

// ---------- 이벤트 ----------
$("searchForm").addEventListener("submit", (e) => { e.preventDefault(); lookup($("urlInput").value); });
$("urlInput").addEventListener("paste", () => setTimeout(() => lookup($("urlInput").value), 0));
$("urlInput").addEventListener("input", () => setUrlError(""));
$("pasteBtn").addEventListener("click", async () => {
  try {
    const text = await navigator.clipboard.readText();
    $("urlInput").value = text.trim();
    lookup(text);
  } catch { toast("클립보드를 읽을 수 없어요. Ctrl+V(⌘+V)로 붙여넣어 주세요."); }
});

document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));
$("rFormats").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-fid]");
  if (btn) startDownload(btn.dataset.fid);
});
$("cancelBtn").addEventListener("click", () => state.jobId && api(`/api/cancel/${state.jobId}`, { method: "POST" }).catch(() => {}));
$("againBtn").addEventListener("click", resetPanels);
$("retryBtn").addEventListener("click", () => state.lastFormat ? startDownload(state.lastFormat) : resetPanels());
$("openDoneBtn").addEventListener("click", (e) => openFolder(e.currentTarget.dataset.path));
$("openFolderBtn").addEventListener("click", () => openFolder(null));

$("historyList").addEventListener("click", async (e) => {
  const t = e.target;
  if (t.dataset.open !== undefined) openFolder(t.dataset.open);
  if (t.dataset.reload) { $("urlInput").value = t.dataset.reload; window.scrollTo({ top: 0, behavior: "smooth" }); lookup(t.dataset.reload); }
  if (t.dataset.del) { await api(`/api/history/${t.dataset.del}`, { method: "DELETE" }).catch(() => {}); loadHistory(); }
});

$("settingsBtn").addEventListener("click", async () => {
  $("settingsMsg").textContent = "";
  await loadSettings().catch(() => {});
  $("settingsModal").hidden = false;
});
$("closeSettings").addEventListener("click", () => ($("settingsModal").hidden = true));
$("settingsModal").addEventListener("click", (e) => { if (e.target.id === "settingsModal") e.target.hidden = true; });
$("saveSettings").addEventListener("click", async () => {
  try {
    await api("/api/settings", { method: "PUT", body: { folder: $("folderInput").value } });
    await loadSettings();
    $("settingsModal").hidden = true;
    toast("저장 폴더를 바꿨어요.");
  } catch (e) { $("settingsMsg").textContent = e.message; }
});
$("autostartInput").addEventListener("change", async (e) => {
  try {
    const r = await api("/api/autostart", { method: "PUT", body: { on: e.target.checked } });
    e.target.checked = r.autostart;
    toast(r.autostart ? "PC를 켜면 자동으로 실행돼요." : "자동 실행을 껐어요.");
  } catch (err) { e.target.checked = !e.target.checked; $("settingsMsg").textContent = err.message; }
});
$("updateBtn").addEventListener("click", async () => {
  $("settingsMsg").textContent = "업데이트 중이에요…";
  $("updateBtn").disabled = true;
  try { const r = await api("/api/update-ytdlp", { method: "POST" }); $("settingsMsg").textContent = r.message; }
  catch (e) { $("settingsMsg").textContent = e.message; }
  finally { $("updateBtn").disabled = false; }
});

$("menuToggle").addEventListener("click", () => $("nav").classList.toggle("open"));
$("nav").addEventListener("click", () => $("nav").classList.remove("open"));
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("settingsModal").hidden = true; });

loadSettings().catch(() => {});
loadHistory();
if (window.innerWidth < 480) $("urlInput").placeholder = "유튜브 주소 붙여넣기";
$("urlInput").focus();
