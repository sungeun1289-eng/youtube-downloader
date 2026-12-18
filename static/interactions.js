// YouTube Saver 인터랙션 레이어
// - 마우스 주변 배경 점이 살짝 커지는 도트 필드 (canvas)
// - 헤드라인 글자 등장, 배경 그림 패럴랙스
// - 마그넷 버튼, 카드 틸트, 스크롤 등장
// 움직임 줄이기(prefers-reduced-motion) 설정이면 정적인 화면만 보여 준다.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  const lerp = (a, b, t) => a + (b - a) * t;

  const mouse = { x: -9999, y: -9999, tx: -9999, ty: -9999, inside: false };
  window.addEventListener("pointermove", (e) => {
    mouse.tx = e.clientX; mouse.ty = e.clientY;
    if (!mouse.inside) { mouse.x = e.clientX; mouse.y = e.clientY; mouse.inside = true; }
    wake();
  }, { passive: true });
  document.addEventListener("pointerleave", () => { mouse.inside = false; wake(); });

  // ---------------------------------------------------------------- 도트 필드
  const GAP = 22, BASE_R = 1, MAX_R = 2.1, RADIUS = 150;
  const canvas = document.createElement("canvas");
  canvas.className = "dot-field";
  canvas.setAttribute("aria-hidden", "true");
  document.body.prepend(canvas);
  document.body.classList.add("has-dot-field");
  const ctx = canvas.getContext("2d");
  let W = 0, H = 0, dpr = 1, influence = 0, running = false;

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.width = W + "px"; canvas.style.height = H + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    // 스크롤해도 점이 페이지와 함께 움직이는 것처럼 보이도록 오프셋
    const oy = -(window.scrollY % GAP);
    const R2 = RADIUS * RADIUS;
    ctx.fillStyle = "#e4e1dc";
    ctx.beginPath();
    for (let y = GAP / 2 + oy; y < H + GAP; y += GAP) {
      for (let x = GAP / 2; x < W + GAP; x += GAP) {
        let r = BASE_R;
        if (influence > 0.001) {
          const dx = x - mouse.x, dy = y - mouse.y, d2 = dx * dx + dy * dy;
          if (d2 < R2) {
            const t = 1 - Math.sqrt(d2) / RADIUS;
            r += (MAX_R - BASE_R) * t * t * (3 - 2 * t) * influence; // smoothstep
          }
        }
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, Math.PI * 2);
      }
    }
    ctx.fill();
    // 커서에 가까울수록 점이 한 톤 진해진다 (가장자리는 자연스럽게 사라짐)
    if (influence > 0.02) {
      for (let y = GAP / 2 + oy; y < H + GAP; y += GAP) {
        if (Math.abs(y - mouse.y) > RADIUS) continue;
        for (let x = GAP / 2; x < W + GAP; x += GAP) {
          const dx = x - mouse.x, dy = y - mouse.y, d = Math.sqrt(dx * dx + dy * dy);
          if (d >= RADIUS) continue;
          const t = 1 - d / RADIUS, e = t * t * (3 - 2 * t);
          const r = BASE_R + (MAX_R - BASE_R) * e * influence;
          ctx.fillStyle = `rgba(150, 146, 140, ${0.38 * e * e * influence})`;
          ctx.beginPath();
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }
  }

  function tick() {
    const targetInf = mouse.inside && finePointer && !reduce ? 1 : 0;
    mouse.x = lerp(mouse.x, mouse.tx, 0.14);
    mouse.y = lerp(mouse.y, mouse.ty, 0.14);
    influence = lerp(influence, targetInf, 0.08);
    draw();
    parallax();
    const settled = Math.abs(mouse.x - mouse.tx) < 0.3 && Math.abs(mouse.y - mouse.ty) < 0.3 && Math.abs(influence - targetInf) < 0.002;
    if (settled || document.hidden) { running = false; return; }
    requestAnimationFrame(tick);
  }
  function wake() {
    if (reduce || running) return;
    running = true;
    requestAnimationFrame(tick);
  }
  window.addEventListener("resize", resize);
  window.addEventListener("scroll", () => { reduce ? draw() : wake(); }, { passive: true });
  document.addEventListener("visibilitychange", () => !document.hidden && wake());
  resize();

  // ---------------------------------------------------------------- 히어로
  const art = document.querySelector(".hero-art");
  const h1 = document.querySelector(".hero h1");
  function parallax() {
    if (!art || reduce || !finePointer) return;
    const nx = mouse.inside ? mouse.x / W - 0.5 : 0;
    const ny = mouse.inside ? mouse.y / H - 0.5 : 0;
    art.style.transform = `translate(calc(-50% + ${nx * -18}px), ${ny * -12}px) rotate(${nx * -2}deg)`;
    if (h1) h1.style.transform = `translate(${nx * 4}px, ${ny * 3}px)`;
  }

  // 헤드라인: 글자 단위로 아래에서 떠오르기
  if (h1 && !reduce) {
    let i = 0;
    const wrap = (node) => {
      [...node.childNodes].forEach((n) => {
        if (n.nodeType === 3) {
          const frag = document.createDocumentFragment();
          [...n.textContent].forEach((ch) => {
            if (ch === " ") { frag.append(" "); return; }
            const s = document.createElement("span");
            s.className = "ch";
            s.textContent = ch;
            s.style.animationDelay = `${120 + i++ * 38}ms`;
            frag.append(s);
          });
          n.replaceWith(frag);
        }
      });
    };
    wrap(h1);
    h1.setAttribute("aria-label", h1.textContent);
    [[".searchbar", ["intro"]], [".subline", ["intro", "intro-late"]]].forEach(([sel, cls]) => {
      const el = document.querySelector(sel);
      if (!el) return;
      el.classList.add(...cls);
      // 등장 애니메이션이 끝나면 클래스를 지워 다른 애니메이션(흔들기 등)과 겹치지 않게 한다
      el.addEventListener("animationend", (e) => { if (e.animationName === "fadeUp") el.classList.remove(...cls); });
    });
  }

  // ---------------------------------------------------------------- 마그넷 버튼
  function magnet(el, strength = 0.25) {
    if (!finePointer || reduce) return;
    el.classList.add("magnet");
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left - r.width / 2) * strength;
      const y = (e.clientY - r.top - r.height / 2) * strength;
      el.style.transform = `translate(${x}px, ${y}px)`;
    });
    el.addEventListener("pointerleave", () => (el.style.transform = ""));
  }
  document.querySelectorAll(".btn-go, #openFolderBtn, #settingsBtn").forEach((b) => magnet(b, 0.22));

  // 검색창: 커서 위치를 따라가는 은은한 하이라이트
  const bar = document.querySelector(".searchbar");
  if (bar && finePointer && !reduce) {
    bar.addEventListener("pointermove", (e) => {
      const r = bar.getBoundingClientRect();
      bar.style.setProperty("--mx", `${e.clientX - r.left}px`);
      bar.style.setProperty("--my", `${e.clientY - r.top}px`);
    });
  }

  // 버튼 눌렀을 때 퍼지는 물결
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn");
    if (!b || reduce) return;
    const r = b.getBoundingClientRect();
    const s = document.createElement("span");
    s.className = "ripple";
    const size = Math.max(r.width, r.height) * 2;
    s.style.cssText = `width:${size}px;height:${size}px;left:${e.clientX - r.left - size / 2}px;top:${e.clientY - r.top - size / 2}px`;
    b.append(s);
    s.addEventListener("animationend", () => s.remove());
  });

  // ---------------------------------------------------------------- 카드 틸트 (기록, 사용법, 결과 썸네일)
  function tilt(el, max = 5) {
    if (!finePointer || reduce || el.dataset.tilt) return;
    el.dataset.tilt = "1";
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width - 0.5;
      const py = (e.clientY - r.top) / r.height - 0.5;
      el.style.transform = `perspective(700px) rotateX(${-py * max}deg) rotateY(${px * max}deg) translateY(-3px)`;
      el.style.setProperty("--gx", `${(px + 0.5) * 100}%`);
      el.style.setProperty("--gy", `${(py + 0.5) * 100}%`);
    });
    el.addEventListener("pointerleave", () => (el.style.transform = ""));
  }
  const tiltAll = () => document.querySelectorAll(".h-item, .steps li, .thumb-wrap").forEach((el) => tilt(el));
  tiltAll();

  // ---------------------------------------------------------------- 스크롤 등장
  const io = "IntersectionObserver" in window && !reduce
    ? new IntersectionObserver((entries) => entries.forEach((en) => {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      }), { threshold: 0.12, rootMargin: "0px 0px -40px 0px" })
    : null;
  const reveal = () => document.querySelectorAll(".reveal:not(.in), .h-item:not(.in), .steps li:not(.in)").forEach((el, i) => {
    if (!io) { el.classList.add("in"); return; }
    el.classList.add("reveal");
    el.style.transitionDelay = `${(i % 6) * 60}ms`;
    io.observe(el);
  });
  document.querySelectorAll(".section-head").forEach((el) => el.classList.add("reveal"));
  reveal();

  // 기록 목록, 화질 목록처럼 나중에 그려지는 요소도 따라잡기
  new MutationObserver(() => { tiltAll(); reveal(); }).observe(document.querySelector("main"), { childList: true, subtree: true });

  // 헤더: 스크롤하면 아래 그림자
  const top = document.querySelector(".topbar");
  const onScroll = () => top.classList.toggle("scrolled", window.scrollY > 8);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
})();
