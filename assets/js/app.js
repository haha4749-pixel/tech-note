/* 테크노트 — 공통 스크립트 (외부 요청 없음)
   테마 전환 · 홈 검색/필터 · 목차 · 읽기 진행률 · 코드 복사 · 그림 크게 보기 */
(function () {
  "use strict";

  var root = document.documentElement;

  /* ---------- 테마 ---------- */
  function applyTheme(theme) {
    if (theme === "light" || theme === "dark") {
      root.setAttribute("data-theme", theme);
    } else {
      root.removeAttribute("data-theme");
    }
    var btn = document.querySelector("[data-theme-toggle]");
    if (btn) {
      var isDark = theme === "dark" ||
        (!theme && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
      btn.setAttribute("aria-label", isDark ? "라이트 모드로 전환" : "다크 모드로 전환");
      btn.title = isDark ? "라이트 모드로 전환" : "다크 모드로 전환";
    }
  }

  function storedTheme() {
    try { return window.localStorage.getItem("tn-theme"); } catch (e) { return null; }
  }

  function initTheme() {
    applyTheme(storedTheme());
    var btn = document.querySelector("[data-theme-toggle]");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var isDark = btn.getAttribute("aria-pressed") === "true";
      var next = isDark ? "light" : "dark";
      try { window.localStorage.setItem("tn-theme", next); } catch (e) { /* 저장 불가 시 현재 세션만 */ }
      applyTheme(next);
    });
    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      var onChange = function () { if (!storedTheme()) applyTheme(null); };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  /* ---------- 홈 검색·필터 ---------- */
  function initHome() {
    var list = document.getElementById("post-list");
    if (!list) return;
    var cards = Array.prototype.slice.call(list.querySelectorAll("[data-post]"));
    var chips = Array.prototype.slice.call(document.querySelectorAll("[data-filter]"));
    var input = document.getElementById("q");
    var form = document.getElementById("home-search");
    var countEl = document.getElementById("result-count");
    var emptyEl = document.getElementById("empty-state");
    var state = { q: "", cat: "all" };

    function normalize(s) { return (s || "").toLowerCase().replace(/\s+/g, " ").trim(); }

    function render(push) {
      var q = normalize(state.q);
      var shown = 0;
      cards.forEach(function (card) {
        var okCat = state.cat === "all" || card.getAttribute("data-cat") === state.cat;
        var hay = normalize(card.getAttribute("data-search") || card.textContent);
        var okQ = !q || q.split(" ").every(function (tok) { return hay.indexOf(tok) !== -1; });
        var show = okCat && okQ;
        card.hidden = !show;
        if (show) shown++;
      });
      chips.forEach(function (c) {
        c.setAttribute("aria-pressed", c.getAttribute("data-filter") === state.cat ? "true" : "false");
      });
      if (countEl) {
        countEl.textContent = q || state.cat !== "all"
          ? shown + "편"
          : cards.length + "편";
      }
      if (emptyEl) emptyEl.classList.toggle("show", shown === 0);
      if (push && window.history && window.history.replaceState) {
        var params = new URLSearchParams();
        if (q) params.set("q", state.q.trim());
        if (state.cat !== "all") params.set("cat", state.cat);
        var qs = params.toString();
        window.history.replaceState(null, "", qs ? "?" + qs : window.location.pathname);
      }
    }

    var params = new URLSearchParams(window.location.search);
    var q0 = params.get("q") || "";
    var c0 = params.get("cat") || "all";
    state.q = q0;
    state.cat = c0;
    if (input) input.value = q0;

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        state.cat = chip.getAttribute("data-filter");
        render(true);
      });
    });
    if (input) {
      input.addEventListener("input", function () {
        state.q = input.value;
        render(true);
      });
    }
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        state.q = input ? input.value : "";
        render(true);
        list.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
    var quick = document.querySelectorAll("[data-quick]");
    Array.prototype.forEach.call(quick, function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        state.q = a.getAttribute("data-quick");
        state.cat = "all";
        if (input) input.value = state.q;
        render(true);
        list.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
    render(false);
  }

  /* ---------- 헤더 검색 ---------- */
  function initHeaderSearch() {
    var forms = document.querySelectorAll("[data-hsearch]");
    Array.prototype.forEach.call(forms, function (f) {
      f.addEventListener("submit", function (e) {
        var input = f.querySelector("input[name=q]");
        var value = input ? input.value.trim() : "";
        if (!value) { e.preventDefault(); return; }
        e.preventDefault();
        var action = f.getAttribute("action") || "index.html";
        window.location.href = action + (action.indexOf("?") === -1 ? "?" : "&") + "q=" + encodeURIComponent(value);
      });
    });
  }

  /* ---------- 목차 ---------- */
  function initToc() {
    var prose = document.querySelector(".prose");
    if (!prose) return;
    var heads = Array.prototype.slice.call(prose.querySelectorAll("h2, h3"));
    if (!heads.length) return;

    heads.forEach(function (h, i) {
      if (!h.id) h.id = "sec-" + (i + 1);
    });

    function build(target) {
      if (!target) return null;
      var ol = document.createElement("ol");
      heads.forEach(function (h) {
        var li = document.createElement("li");
        if (h.tagName === "H3") li.className = "sub";
        var a = document.createElement("a");
        a.href = "#" + h.id;
        var clone = h.cloneNode(true);
        var badge = clone.querySelector(".h2n");
        if (badge) badge.parentNode.removeChild(badge);
        a.textContent = clone.textContent.replace(/\s+/g, " ").trim().replace(/^\d+\.\s*/, "");
        li.appendChild(a);
        ol.appendChild(li);
      });
      target.appendChild(ol);
      return ol;
    }

    var side = document.querySelector("[data-toc]");
    var mob = document.querySelector("[data-toc-mobile]");
    var sideOl = build(side);
    build(mob);
    if (mob) {
      mob.addEventListener("click", function (e) {
        if (e.target.tagName === "A") mob.removeAttribute("open");
      });
    }

    var links = Array.prototype.slice.call(document.querySelectorAll(".toc a[href^='#']"));
    if (!links.length) return;

    function setActive(id) {
      links.forEach(function (a) {
        a.classList.toggle("active", a.getAttribute("href") === "#" + id);
      });
    }

    if ("IntersectionObserver" in window) {
      var map = {};
      links.forEach(function (a) { map[a.getAttribute("href").slice(1)] = a; });
      var visible = {};
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          visible[en.target.id] = en.isIntersecting;
        });
        for (var i = 0; i < heads.length; i++) {
          if (visible[heads[i].id]) { setActive(heads[i].id); return; }
        }
      }, { rootMargin: "-84px 0px -66% 0px", threshold: 0 });
      heads.forEach(function (h) { io.observe(h); });
    }
    if (sideOl) {
      // 첫 항목을 기본 활성으로
      setActive(heads[0].id);
    }
  }

  /* ---------- 읽기 진행률 ---------- */
  function initProgress() {
    var bar = document.querySelector(".progress span");
    if (!bar) return;
    function update() {
      var doc = document.documentElement;
      var max = doc.scrollHeight - doc.clientHeight;
      var y = window.pageYOffset || doc.scrollTop || 0;
      var pct = max > 0 ? Math.min(100, Math.max(0, (y / max) * 100)) : 0;
      bar.style.width = pct + "%";
    }
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* ---------- 코드 복사 ---------- */
  function initCopy() {
    var pres = document.querySelectorAll(".prose pre");
    Array.prototype.forEach.call(pres, function (pre) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = "복사";
      btn.addEventListener("click", function () {
        var code = pre.querySelector("code");
        var text = code ? code.innerText : pre.innerText;
        var done = function () {
          btn.textContent = "복사됨";
          setTimeout(function () { btn.textContent = "복사"; }, 1600);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(done, function () { fallback(text, done); });
        } else {
          fallback(text, done);
        }
      });
      pre.appendChild(btn);
    });

    function fallback(text, done) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); done(); } catch (e) { /* 무시 */ }
      document.body.removeChild(ta);
    }
  }

  /* ---------- 외부 링크 표시 ---------- */
  function initExternal() {
    var host = window.location.hostname;
    Array.prototype.forEach.call(document.querySelectorAll(".prose a[href^='http']"), function (a) {
      if (a.hostname && a.hostname !== host) {
        a.setAttribute("rel", "noopener noreferrer");
      }
    });
  }

  /* ---------- 그림 크게 보기 ---------- */
  function initZoom() {
    var imgs = Array.prototype.slice.call(document.querySelectorAll(".shot img"));
    if (!imgs.length || !window.HTMLDialogElement) return;
    var dlg = document.createElement("dialog");
    dlg.className = "zoom";
    dlg.setAttribute("aria-label", "그림 크게 보기");
    var close = document.createElement("button");
    close.type = "button";
    close.className = "zoom-close";
    close.textContent = "닫기";
    var pane = document.createElement("div");
    pane.className = "zoom-pane";
    var big = document.createElement("img");
    pane.appendChild(big);
    dlg.appendChild(close);
    dlg.appendChild(pane);
    document.body.appendChild(dlg);
    close.addEventListener("click", function () { dlg.close(); });
    dlg.addEventListener("click", function (e) { if (e.target === dlg || e.target === pane) dlg.close(); });

    imgs.forEach(function (img) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "zoom-btn";
      btn.textContent = "크게 보기";
      btn.hidden = true;
      img.parentNode.insertBefore(btn, img.nextSibling);
      function open() {
        if (btn.hidden) return;
        big.src = img.currentSrc || img.src;
        big.alt = img.alt;
        big.style.width = (img.getAttribute("width") || img.naturalWidth) + "px";
        dlg.showModal();
        pane.scrollTop = 0;
        pane.scrollLeft = 0;
      }
      btn.addEventListener("click", open);
      img.addEventListener("click", open);
      // 원본보다 눈에 띄게 줄어 보일 때만 켠다
      function check() {
        var full = +img.getAttribute("width") || img.naturalWidth;
        var small = img.clientWidth > 0 && img.clientWidth < full * 0.9;
        btn.hidden = !small;
        img.classList.toggle("can-zoom", small);
      }
      check();
      img.addEventListener("load", check);
      window.addEventListener("resize", check);
    });
  }

  /* ---------- 휴대폰 메뉴 ---------- */
  function initMenu() {
    var inner = document.querySelector(".header-inner");
    var nav = inner && inner.querySelector(".nav");
    var tools = inner && inner.querySelector(".header-tools");
    if (!nav || !tools) return;
    if (!nav.id) nav.id = "main-nav";
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "menu-btn";
    btn.setAttribute("aria-controls", nav.id);
    tools.appendChild(btn);
    inner.classList.add("has-menu");
    function set(open) {
      inner.classList.toggle("menu-open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      btn.textContent = open ? "닫기" : "메뉴";
    }
    set(false);
    btn.addEventListener("click", function () { set(btn.getAttribute("aria-expanded") !== "true"); });
    document.addEventListener("click", function (e) { if (!inner.contains(e.target)) set(false); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && inner.classList.contains("menu-open")) { set(false); btn.focus(); }
    });
  }

  function boot() {
    initTheme();
    initMenu();
    initHome();
    initHeaderSearch();
    initToc();
    initProgress();
    initCopy();
    initExternal();
    initZoom();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
