// app.js: everything the chat page does in the browser (Step 4, groups 1 and 2).
//
// Safety rule: every piece of text from the visitor, the model or the data is put on the
// page with textContent, never as HTML, so a question like "<script>..." is shown as plain
// text and never runs (injection cases W01 to W03). The only HTML this file writes is its
// own fixed icons below.
//
// Public mode: the counter always shows the SERVER's numbers (remaining, limit,
// resets_in_seconds); this page never counts for itself. Nothing is saved on the server:
// the chat lives in this tab, and the last few questions go with each new one so
// follow-ups like "and Ghana?" work.
//
// Group 2 adds: the turning Earth (orb.js), the sample questions folding away by group, the
// side panel and the Earth panel resized by dragging (or hidden), a welcome with three
// questions to start, and the reset time shown in the visitor's own clock.
// Remembered sizes and folds live in this browser only (localStorage), never on the server.
// Group 3 adds the voices (voice.js): the microphone with a short review before sending, a
// "Speak answers" switch, a Listen button on each answer, her recorded introduction, and the
// orb listening and speaking with the sound.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const els = {
    layout: $("layout"), messages: $("messages"), thread: $("thread"), input: $("input"), composer: $("composer"),
    sendBtn: $("sendBtn"), sidebar: $("sidebar"), chatList: $("chatList"), sampleList: $("sampleList"),
    counter: $("counter"), orbStatus: $("orbStatus"), orbHint: $("orbHint"), usedUp: $("usedUp"),
    usedUpText: $("usedUpText"), welcome: $("welcome"), stage: $("stage"), micBtn: $("micBtn"),
    hint: $("hint"), review: $("review"), reviewText: $("reviewText"), speakSwitch: $("speakSwitch"),
  };
  const HINT = "Enter to send, Shift+Enter for a new line.";
  const REVIEW_SECONDS = 5;          // the owner asked for 5 (Step 4 close-out, E-170)
  const HISTORY_KINDS = ["text", "chart", "no_data"];
  const GROUPS = { M: "Movement", O: "Output", L: "Life", "É": "Energy", "How she behaves": "How she behaves" };

  let me = null;                    // /api/me
  let busy = false;
  let samples = [];
  let history = [];                 // public mode: the last answered questions, oldest first
  let chats = [];                   // local and team modes
  let currentChat = null;
  let usage = null;                 // { remaining, limit, resets_in_seconds, at }
  let countdownTimer = null;
  let orb = null;
  let voice = null;                 // voice.js, once /api/me says how she speaks here
  let speakAnswers = false;
  let reviewTimer = null;

  // ------------------------------------------------------------------ helpers
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;   // never HTML
    return node;
  }
  const ICONS = {
    image: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="m3 16 5-5 4 4 3-3 6 6"/></svg>',
    table: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 4v16"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.5"/></svg>',
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>',
    sound: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>',
    chev: '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  };
  function icon(name) {
    const span = el("span", "icon");
    span.innerHTML = ICONS[name];                 // our own fixed icons only
    return span;
  }
  function iconButton(label, name, onClick, cls) {
    const b = el("button", cls || "tool-btn");
    b.type = "button";
    b.appendChild(icon(name));
    if (!cls) b.appendChild(document.createTextNode(label));
    else b.setAttribute("aria-label", label);
    b.title = label;
    b.addEventListener("click", onClick);
    return b;
  }
  let toastTimer;
  function toast(text) {
    let t = document.querySelector(".toast");
    if (!t) { t = el("div", "toast"); t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = text;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.remove(), 5000);
  }
  function duration(seconds) {
    const minutes = Math.max(1, Math.ceil(seconds / 60));
    const h = Math.floor(minutes / 60), m = minutes % 60;
    return h ? `${h} h ${m} m` : `${m} m`;
  }
  function clockAt(seconds) {
    // The reset moment in the visitor's own time zone, for example "9:00 am".
    // Rounded to the nearest minute: the reset is on the hour, and the count arrives in whole seconds.
    const when = new Date(Math.round((Date.now() + seconds * 1000) / 60000) * 60000);
    try {
      return when.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    } catch (e) {
      return when.toTimeString().slice(0, 5);
    }
  }
  function slug(text) {
    return (text || "data").toLowerCase().replace(/[^a-z0-9]+/g, "_").slice(0, 40).replace(/^_|_$/g, "") || "data";
  }
  const store = {                                 // this browser only; never required to work
    get(key, fallback) {
      try { const v = window.localStorage.getItem("emole." + key); return v === null ? fallback : JSON.parse(v); }
      catch (e) { return fallback; }
    },
    set(key, value) {
      try { window.localStorage.setItem("emole." + key, JSON.stringify(value)); } catch (e) { /* private mode */ }
    },
  };

  async function call(path, options = {}) {
    const opts = { ...options, headers: { ...(options.headers || {}) } };
    if (opts.json !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.json);
      delete opts.json;
    }
    const res = await fetch(path, opts);
    if (res.status === 401 && me && me.login_needed) { window.location.href = "/login"; throw new Error("Not signed in"); }
    const body = await res.json().catch(() => ({}));
    return { status: res.status, ok: res.ok, body };
  }
  async function getJSON(path, options) {
    const r = await call(path, options);
    if (!r.ok) throw new Error(detail(r.body) || `Request failed (${r.status})`);
    return r.body;
  }
  function detail(body) {
    if (!body) return "";
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return "That question could not be sent. Please shorten it and try again.";
    return body.message || "";
  }

  // ------------------------------------------------------------------ the chart library
  // It is the biggest file on the page (about 310 KB packed), and most of it is only needed when
  // an answer has a chart. So the page opens without it: the browser fetches it quietly in the
  // background, and it is started when the first question is sent (Step 6, E-189).
  let charts = null;
  function chartCode() {
    if (window.Plotly) return Promise.resolve(true);
    if (!charts) {
      charts = new Promise((resolve) => {
        const script = el("script");
        script.src = $("chartCode").href;
        script.onload = () => resolve(!!window.Plotly);
        script.onerror = () => { charts = null; resolve(false); };        // the next chart tries again
        document.head.appendChild(script);
      });
    }
    return charts;
  }

  // ------------------------------------------------------------------ the Earth
  function startOrb() {
    if (!window.Orb) return;
    // The globe's radius: 36% of the panel's shorter side, but never more than 170 px, so
    // a wide panel keeps a calm-sized Earth with room for its rings.
    orb = new window.Orb($("orbCanvas"), {
      radius: (w, h) => Math.min(0.36, 170 / Math.max(1, Math.min(w, h))),
      still: $("stageStill"), sun: $("stageSun"),
      onTouch: () => { if (voice) voice.stop(); },        // a touch on the Earth stops her speaking
    });
  }
  function orbState(name, level) { if (orb) orb.setState(name, level || null); }

  // ------------------------------------------------------------------ panels: resize, hide, fold
  const SIDE = { min: 220, max: 440, start: 268 };
  function applySide(width) {
    const w = Math.round(Math.max(SIDE.min, Math.min(SIDE.max, width)));
    document.documentElement.style.setProperty("--side-w", w + "px");
    $("sideResizer").setAttribute("aria-valuenow", String(w));
    return w;
  }
  function stageLimits() {
    const room = $("main").getBoundingClientRect().width;
    return { min: 220, max: Math.max(240, room - 420) };          // the conversation keeps 420 px
  }
  function applyStage(width) {
    const lim = stageLimits();
    const w = Math.round(Math.max(lim.min, Math.min(lim.max, width)));
    document.documentElement.style.setProperty("--stage-w", w + "px");
    $("stageResizer").setAttribute("aria-valuenow", String(w));
    return w;
  }
  function makeResizer(handle, apply, key, edge) {
    // Drag the handle, or focus it and use the arrow keys (Home puts it back to the start).
    let startX = 0, startW = 0;
    const target = key === "sideW" ? els.sidebar : els.stage;
    handle.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      startX = e.clientX;
      startW = target.getBoundingClientRect().width;
      handle.setPointerCapture(e.pointerId);
      handle.classList.add("dragging");
      document.body.classList.add("resizing");
    });
    handle.addEventListener("pointermove", (e) => {
      if (!handle.classList.contains("dragging")) return;
      apply(startW + (e.clientX - startX) * edge);
    });
    const stop = () => {
      if (!handle.classList.contains("dragging")) return;
      handle.classList.remove("dragging");
      document.body.classList.remove("resizing");
      store.set(key, target.getBoundingClientRect().width);
    };
    handle.addEventListener("pointerup", stop);
    handle.addEventListener("pointercancel", stop);
    handle.addEventListener("dblclick", () => { store.set(key, null); reset(); });
    handle.addEventListener("keydown", (e) => {
      const now = target.getBoundingClientRect().width;
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        e.preventDefault();
        store.set(key, apply(now + (e.key === "ArrowRight" ? 24 : -24)));
      } else if (e.key === "Home") {
        e.preventDefault();
        store.set(key, null);
        reset();
      }
    });
    function reset() {
      if (key === "sideW") { applySide(SIDE.start); }
      else { document.documentElement.style.removeProperty("--stage-w"); }
    }
  }
  function setStageHidden(hidden, remember) {
    els.layout.classList.toggle("no-stage", hidden);
    $("stageShow").classList.toggle("hidden", !hidden);
    if (remember) store.set("stageHidden", hidden);
  }
  function setupPanels() {
    applySide(store.get("sideW", SIDE.start));
    const stageW = store.get("stageW", null);
    if (stageW) applyStage(stageW);
    makeResizer($("sideResizer"), applySide, "sideW", 1);
    makeResizer($("stageResizer"), applyStage, "stageW", 1);
    setStageHidden(!!store.get("stageHidden", false), false);
    $("stageHide").addEventListener("click", () => { setStageHidden(true, true); $("stageShow").focus(); });
    $("stageShow").addEventListener("click", () => { setStageHidden(false, true); $("stageHide").focus(); });
    window.addEventListener("resize", () => { const w = store.get("stageW", null); if (w) applyStage(w); });

    const toggle = $("samplesToggle");
    const setSamplesOpen = (open) => {
      toggle.setAttribute("aria-expanded", String(open));
      $("sampleBody").classList.toggle("hidden", !open);
    };
    setSamplesOpen(store.get("samplesOpen", true));
    toggle.addEventListener("click", () => {
      const open = toggle.getAttribute("aria-expanded") !== "true";
      setSamplesOpen(open);
      store.set("samplesOpen", open);
    });
  }

  // ------------------------------------------------------------------ the counter (public mode)
  function setUsage(u) {
    if (!u) return;
    usage = { ...u, at: Date.now() };
    paintUsage();
  }
  function secondsLeft() {
    if (!usage) return 0;
    return Math.max(0, usage.resets_in_seconds - (Date.now() - usage.at) / 1000);
  }
  function paintUsage() {
    if (!usage || !me || me.mode !== "public") return;
    const left = usage.remaining;
    const wait = secondsLeft();
    els.counter.classList.remove("hidden");
    els.counter.classList.toggle("low", left <= 2);
    els.counter.textContent = left > 0
      ? `${left} of ${usage.limit} questions left today`
      : `0 left, back in ${duration(wait)}`;
    // The day ends at midnight Pacific time, when the free model quotas reset (decision E-127),
    // so the visitor also sees that moment in their own clock (decision E-144).
    setUsedUp(left <= 0, `Your ${usage.limit} questions for today are used. They come back in ${duration(wait)}, ` +
      `at ${clockAt(wait)} your time.`);
    clearInterval(countdownTimer);
    if (left <= 0) {
      countdownTimer = setInterval(() => {
        if (secondsLeft() <= 0) { clearInterval(countdownTimer); refreshMe().then(paintUsage); return; }
        paintUsage();
      }, 30000);
    }
  }
  function setUsedUp(on, text) {
    els.usedUp.classList.toggle("hidden", !on);
    els.composer.classList.toggle("hidden", on);
    if (on) els.usedUpText.textContent = text;
    els.input.disabled = on;
    els.sendBtn.disabled = on || busy;
    els.micBtn.disabled = on;
    document.querySelectorAll(".sample, .welcome-sample").forEach((b) => { b.disabled = on; });
  }

  // ------------------------------------------------------------------ the "What she knows" drawer
  let lastFocus = null, coverageData = null;
  async function openDrawer() {
    lastFocus = document.activeElement;
    const body = $("drawerBody");
    if (!coverageData) {
      body.replaceChildren(el("p", "drawer-intro", "Loading..."));
      try { coverageData = await getJSON("/api/coverage"); } catch (e) { body.replaceChildren(el("p", "", e.message)); }
    }
    if (coverageData) renderCoverage(body, coverageData);
    $("drawerBackdrop").classList.remove("hidden");
    $("drawer").classList.remove("hidden");
    $("drawerClose").focus();
  }
  function closeDrawer() {
    $("drawer").classList.add("hidden");
    $("drawerBackdrop").classList.add("hidden");
    if (lastFocus) lastFocus.focus();
  }
  function renderCoverage(body, c) {
    const intro = el("p", "drawer-intro");
    intro.appendChild(el("b", "", `${c.countries} countries and territories, ${c.year_from} to ${c.year_to}.`));
    intro.appendChild(document.createTextNode(" Every group answer says how many countries it used."));
    const parts = [intro];
    let anyStar = false;
    for (const letter of ["M", "O", "L", "E"]) {
      const rows = c.columns.filter((x) => x.letter === letter);
      if (!rows.length) continue;
      const box = el("div", "cover-group");
      const head = el("div", "cover-head");
      head.append(el("span", "letter", letter === "E" ? "É" : letter), el("b", "", rows[0].letter_name),
        el("span", "col-year", "Newest year"), el("span", "col-count", "Countries"));
      box.appendChild(head);
      for (const r of rows) {
        anyStar = anyStar || r.starred;
        const row = el("div", "cover-row");
        const name = el("span", "col-name", r.label);
        name.appendChild(el("small", "", ` (${r.unit})`));
        row.append(name, el("span", "col-year", `${r.latest_year}${r.starred ? " *" : ""}`),
          el("span", "col-count", r.starred ? `${r.countries} (${r.countries_year})` : `${r.countries}`));
        box.appendChild(row);
      }
      parts.push(box);
    }
    if (anyStar) parts.push(el("p", "drawer-foot", "* The newest year has far fewer countries than the year shown in brackets."));
    const foot = el("p", "drawer-foot", "Aviation figures count registered airlines, not airports. ");
    const link = el("a", "", "Data and credits");
    link.href = "/credits";
    foot.appendChild(link);
    parts.push(foot);
    body.replaceChildren(...parts);
  }
  $("knowsBtn").addEventListener("click", openDrawer);
  $("welcomeKnows").addEventListener("click", openDrawer);
  $("drawerClose").addEventListener("click", closeDrawer);
  $("drawerBackdrop").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (e) => {
    if ($("drawer").classList.contains("hidden")) return;
    if (e.key === "Escape") { e.preventDefault(); closeDrawer(); return; }
    if (e.key === "Tab") {                        // keep the focus inside the drawer
      const items = [...$("drawer").querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")];
      if (!items.length) return;
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });

  // ------------------------------------------------------------------ sample questions
  async function loadSamples() {
    samples = (await getJSON("/api/samples")).samples;
    const openGroups = store.get("openGroups", []);
    els.sampleList.replaceChildren();
    for (const group of Object.keys(GROUPS)) {
      const items = samples.filter((s) => s.group === group);
      if (!items.length) continue;
      const box = el("div", "sample-group");
      const id = "group-" + slug(group);
      const head = el("button", "group-head");
      head.type = "button";
      const open = openGroups.includes(group);
      head.setAttribute("aria-expanded", String(open));
      head.setAttribute("aria-controls", id);
      head.append(el("span", group === "How she behaves" ? "letter ring" : "letter", group === "How she behaves" ? "?" : group),
        el("span", "", GROUPS[group]), el("span", "count", String(items.length)));
      head.appendChild(icon("chev").firstChild);
      const list = el("div", "group-items" + (open ? "" : " hidden"));
      list.id = id;
      for (const s of items) {
        const b = el("button", "sample");
        b.type = "button";
        b.append(document.createTextNode(s.text + " "), el("span", "tag", s.kind));
        b.addEventListener("click", () => { closeSidebar(); send(s.text); });
        list.appendChild(b);
      }
      head.addEventListener("click", () => {
        const now = head.getAttribute("aria-expanded") !== "true";
        head.setAttribute("aria-expanded", String(now));
        list.classList.toggle("hidden", !now);
        const kept = new Set(store.get("openGroups", []));
        if (now) kept.add(group); else kept.delete(group);
        store.set("openGroups", [...kept]);
      });
      box.append(head, list);
      els.sampleList.appendChild(box);
    }
    const start = $("welcomeSamples");
    start.replaceChildren();
    for (const s of samples.filter((x) => x.landing)) {
      const b = el("button", "welcome-sample");
      b.type = "button";
      b.append(el("span", "", s.text), el("span", "", "Ask this"));
      b.addEventListener("click", () => send(s.text));
      start.appendChild(b);
    }
    if (usage) paintUsage();
  }

  // ------------------------------------------------------------------ messages
  function scrollDown() { els.thread.scrollTop = els.thread.scrollHeight; }
  function updateWelcome() { els.welcome.classList.toggle("hidden", els.messages.childElementCount > 0); }

  function addUser(text) {
    const row = el("div", "msg user");
    row.appendChild(el("div", "bubble", text));
    els.messages.appendChild(row);
    updateWelcome();
  }

  function sentenceBlock(text) {
    // Lines that start with "- " are shown as a list (E-104), still as plain text. A short
    // line just before a list is its heading ("Movement (M)" in the list of measures).
    const box = el("div", "text");
    const lines = (text || "").split("\n");
    const isItem = (line) => /^\s*-\s+/.test(line || "");
    let list = null;
    lines.forEach((line, i) => {
      if (isItem(line)) {
        if (!list) { list = el("ul", "answer-list"); box.appendChild(list); }
        list.appendChild(el("li", "", line.replace(/^\s*-\s+/, "")));
      } else if (line.trim()) {
        list = null;
        const heading = isItem(lines[i + 1]) && line.trim().length <= 40;
        box.appendChild(el("p", heading ? "list-head" : "", line));
      }
    });
    return box;
  }

  function chartLayout(layout) {
    // The server's figure already uses the garden palette; here it fits the card and Inter.
    return { ...layout, autosize: true, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
      font: { ...(layout.font || {}), family: "Inter, Segoe UI, Arial, sans-serif" } };
  }

  function addAnswer(a) {
    if (a.kind === "busy" && me.mode === "public") { addDemoFull(a.text); return; }
    const row = el("div", "msg bot");
    const card = el("article", "card" + (a.kind === "error" ? " error" : ""));
    const head = el("div", "who-line");
    const mark = el("img", "mark");
    mark.src = "/static/img/earth/earth_mark_96.png";
    mark.alt = "";
    head.append(mark, el("b", "", "Emolé"));
    card.appendChild(head);
    if (a.resolved) card.appendChild(el("p", "understood", "Understood as: " + a.resolved));
    card.appendChild(sentenceBlock(a.sentence || a.text));
    let chartDiv = null;
    if (a.chart) {
      const box = el("div", "chart-box");
      chartDiv = el("div", "chart");
      box.appendChild(chartDiv);
      card.appendChild(box);
    }
    if (a.notes && a.notes.length) {
      const notes = el("div", "notes");
      notes.appendChild(icon("info"));
      const list = el("div", "note-lines");
      for (const n of a.notes) list.appendChild(el("p", "", n));
      notes.appendChild(list);
      card.appendChild(notes);
    }
    const tools = el("div", "tools");
    if (chartDiv) {
      chartCode().then((ready) => {
        if (!ready) { chartDiv.textContent = "The chart could not be loaded. The figures are in the CSV."; return; }
        if (!chartDiv.isConnected) return;
        Plotly.newPlot(chartDiv, a.chart.data, chartLayout(a.chart.layout), {
          responsive: true, displaylogo: false, modeBarButtonsToRemove: ["select2d", "lasso2d", "toImage"],
        });
        // Plotly follows the window's size, not its box's: after a panel is dragged or the Earth
        // is hidden, the chart kept its old width and ran past its card (owner, 25 Dec 2026).
        let pending = 0;
        new ResizeObserver(() => {
          cancelAnimationFrame(pending);
          pending = requestAnimationFrame(() => { if (chartDiv.isConnected) Plotly.Plots.resize(chartDiv); });
        }).observe(chartDiv);
      });
      tools.appendChild(iconButton("Download PNG", "image", () => window.Plotly && Plotly.downloadImage(chartDiv, {
        format: "png", width: 1400, height: 750, filename: "emole_" + slug(a.resolved || a.question),
      })));
    }
    if (a.csv) {
      tools.appendChild(iconButton("Download CSV", "table", () => {
        const url = URL.createObjectURL(new Blob([a.csv], { type: "text/csv" }));
        const link = el("a");
        link.href = url;
        link.download = "emole_" + slug(a.resolved || a.question) + ".csv";
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }));
    }
    if (voice && voice.canSpeak() && a.spoken && a.spoken.length) {
      tools.appendChild(iconButton("Listen", "sound", () => { voice.unlock(); voice.speak(a.spoken, { intro: a.intro }); }));
    }
    if (typeof a.seconds === "number") tools.appendChild(el("span", "meta", `Answered in ${a.seconds} s`));
    if (tools.childNodes.length) card.appendChild(tools);
    if (a.sql) {
      const details = el("details", "sql");
      details.append(el("summary", "", "Show the SQL Emolé ran"), el("pre", "", a.sql));
      card.appendChild(details);
    }
    row.appendChild(card);
    els.messages.appendChild(row);
    updateWelcome();
  }

  function addDemoFull(message) {
    const row = el("div", "msg bot");
    const card = el("div", "card demo-full");
    const inner = el("div", "full-inner");
    const text = (message || "").replace(/^The demo is full today\.\s*/, "") ||
      "Emolé uses free models, and today's free quota is used up. It comes back tomorrow.";
    inner.append(el("b", "full-title", "The demo is full today"), el("p", "", text));
    const actions = el("div", "full-actions");
    const video = el("a", "btn-gold", "Watch the demo video");
    video.href = me.links.demo_video;
    const local = el("a", "btn-line", "Run her on your own laptop");
    local.href = me.links.local_setup;
    actions.append(video, local);
    inner.appendChild(actions);
    card.appendChild(inner);
    row.appendChild(card);
    els.messages.appendChild(row);
    updateWelcome();
  }

  function addNotice(text) {
    const row = el("div", "msg bot");
    row.appendChild(el("div", "card notice", text));
    els.messages.appendChild(row);
    updateWelcome();
  }

  function setBusy(on) {
    busy = on;
    els.sendBtn.disabled = on || els.input.disabled;
    els.orbStatus.textContent = on ? "Thinking" : "Ready";
    orbState(on ? "thinking" : "idle");
  }
  function voiceState(name, level) {
    // From voice.js: listening, speaking or idle. While an answer is on its way, keep "Thinking".
    if (busy && name === "idle") { orbState("thinking"); els.orbStatus.textContent = "Thinking"; return; }
    if (name === "preparing") {                    // Kokoro is making her first sentence
      orbState("thinking");
      els.orbStatus.textContent = "Getting ready to speak";
      return;
    }
    if (name === "writing") {                      // the recording is being turned into text
      orbState("thinking");
      els.orbStatus.textContent = "Writing down your words";
      els.micBtn.setAttribute("aria-pressed", "false");
      return;
    }
    if (name === "blocked") {                      // the browser refused to play sound (E-169)
      toast("Your browser held back the sound. Press Listen on the answer to hear her.");
      name = "idle";
    }
    orbState(name, level);
    els.orbStatus.textContent = { listening: "Listening", speaking: "Speaking" }[name] || (busy ? "Thinking" : "Ready");
    els.micBtn.setAttribute("aria-pressed", String(name === "listening"));
  }

  // ------------------------------------------------------------------ asking
  async function send(question, options = {}) {
    question = (question || "").trim();
    cancelReview();
    if (voice && !els.hint.textContent.startsWith("Enter")) setHint();
    if (!question || busy) return;
    if (voice) voice.stop();
    if (me.mode === "public" && usage && usage.remaining <= 0) { paintUsage(); return; }
    setBusy(true);
    els.input.value = "";
    autoGrow();
    addUser(question);
    const waiting = el("div", "msg bot thinking");
    const card = el("div", "card");
    const dots = el("span", "dots");
    dots.append(el("i"), el("i"), el("i"));
    card.append(dots, document.createTextNode("Emolé is working on it"));
    waiting.appendChild(card);
    els.messages.appendChild(waiting);
    scrollDown();
    let answered = null;
    chartCode();                                  // ready by the time the answer is
    try {
      answered = me.mode === "public" ? await askPublic(question) : await askInChat(question);
    } catch (e) {
      toast(e.message);
    }
    waiting.remove();
    scrollDown();
    setBusy(false);
    // Speak it when the switch is on, or when the question was spoken (a voice conversation).
    if (answered && voice && voice.canSpeak() && (speakAnswers || options.spoken) && answered.spoken) {
      voice.speak(answered.spoken, { intro: answered.intro, recording: answered.recording });
    }
    if (!els.input.disabled && window.matchMedia("(min-width: 861px)").matches) els.input.focus();
  }

  async function askPublic(question) {
    const r = await call("/api/ask", { method: "POST", json: { question, history } });
    if (r.body.usage) setUsage(r.body.usage);
    if (r.status === 429) {
      if (r.body.kind === "demo_full") addDemoFull(r.body.message);
      else addNotice(r.body.message);
      return null;
    }
    if (!r.ok) throw new Error(detail(r.body) || `Request failed (${r.status})`);
    const a = { ...r.body.answer, question };
    addAnswer(a);
    if (HISTORY_KINDS.includes(a.kind)) {
      history.push(a.resolved || question);
      history = history.slice(-3);
    }
    return a;
  }

  async function askInChat(question) {
    if (!currentChat) await newChat(false);           // keep the question already on screen
    const chat = currentChat;
    const res = await getJSON(`/api/chats/${chat.id}/ask`, { method: "POST", json: { question } });
    const a = { ...res.assistant, question };
    if (currentChat && currentChat.id === chat.id) addAnswer(a);
    chat.title = res.title;
    chats = [chat, ...chats.filter((c) => c.id !== chat.id)];
    renderChatList();
    return a;
  }

  // ------------------------------------------------------------------ saved chats (local and team)
  async function loadChats() {
    chats = await getJSON("/api/chats");
    renderChatList();
  }
  function renderChatList() {
    els.chatList.replaceChildren();
    for (const chat of chats) {
      const li = el("li", "chat-item" + (currentChat && chat.id === currentChat.id ? " active" : ""));
      const title = el("button", "title", chat.title);
      title.type = "button";
      title.title = chat.title;
      if (currentChat && chat.id === currentChat.id) title.setAttribute("aria-current", "true");
      title.addEventListener("click", () => openChat(chat.id));
      li.append(title,
        iconButton("Rename chat", "edit", () => startRename(li, chat), "act"),
        iconButton("Delete chat", "trash", () => confirmDelete(li, chat), "act"));
      els.chatList.appendChild(li);
    }
  }
  function startRename(li, chat) {
    const input = el("input");
    input.value = chat.title;
    input.maxLength = 80;
    input.setAttribute("aria-label", "New chat title");
    li.replaceChildren(input);
    input.focus();
    input.select();
    let done = false;
    const finish = async (save) => {
      if (done) return;
      done = true;
      const title = input.value.trim();
      if (save && title && title !== chat.title) {
        try { await getJSON(`/api/chats/${chat.id}`, { method: "PATCH", json: { title } }); chat.title = title; }
        catch (e) { toast(e.message); }
      }
      renderChatList();
    };
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") finish(true);
      if (e.key === "Escape") finish(false);
    });
    input.addEventListener("blur", () => finish(true));
  }
  function confirmDelete(li, chat) {
    const box = el("div", "confirm");
    const yes = el("button", "yes", "Delete");
    const no = el("button", "no", "Cancel");
    yes.type = no.type = "button";
    box.append(el("span", "", "Delete this chat?"), yes, no);
    li.replaceChildren(box);
    no.addEventListener("click", renderChatList);
    yes.addEventListener("click", async () => {
      try {
        await getJSON(`/api/chats/${chat.id}`, { method: "DELETE" });
        chats = chats.filter((c) => c.id !== chat.id);
        if (currentChat && currentChat.id === chat.id) { currentChat = null; els.messages.replaceChildren(); updateWelcome(); }
        renderChatList();
      } catch (e) { toast(e.message); }
    });
  }
  async function openChat(id) {
    currentChat = chats.find((c) => c.id === id) || null;
    renderChatList();
    closeSidebar();
    const list = await getJSON(`/api/chats/${id}/messages`);
    els.messages.replaceChildren();
    list.forEach((m, i) => {
      if (m.role === "user") {
        addUser(m.text);
        // Chats saved before this version could keep a question whose answer never arrived
        // (the server stopped mid-answer). Say so, instead of leaving a silent gap.
        const next = list[i + 1];
        if (!next || next.role === "user") {
          const row = el("div", "msg bot");
          row.appendChild(el("p", "no-answer", "No answer was saved for this question. Ask it again if you still need it."));
          els.messages.appendChild(row);
        }
      } else addAnswer(m);
    });
    updateWelcome();
    scrollDown();
  }
  async function newChat(clear = true) {
    const chat = await getJSON("/api/chats", { method: "POST" });
    chats.unshift(chat);
    currentChat = chat;
    if (clear) { els.messages.replaceChildren(); updateWelcome(); }
    renderChatList();
    return chat;
  }

  // ------------------------------------------------------------------ input box and buttons
  function autoGrow() {
    els.input.style.height = "auto";
    els.input.style.height = Math.min(els.input.scrollHeight, 160) + "px";
  }
  function closeSidebar() {
    els.sidebar.classList.remove("open");
    $("menuBtn").setAttribute("aria-expanded", "false");
  }
  els.input.addEventListener("input", autoGrow);
  els.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(els.input.value); }
  });
  els.composer.addEventListener("submit", (e) => { e.preventDefault(); send(els.input.value); });
  $("newChatBtn").addEventListener("click", () => {
    closeSidebar();
    if (me.mode === "public") history = [];
    else { currentChat = null; renderChatList(); }
    els.messages.replaceChildren();
    updateWelcome();
    els.input.focus();
  });
  $("menuBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    const open = els.sidebar.classList.toggle("open");
    $("menuBtn").setAttribute("aria-expanded", String(open));
  });
  // On a phone the side panel slides over the page: a tap anywhere else, or Esc, closes it.
  document.addEventListener("click", (e) => {
    if (els.sidebar.classList.contains("open") && !els.sidebar.contains(e.target)) closeSidebar();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && els.sidebar.classList.contains("open")) { closeSidebar(); $("menuBtn").focus(); }
  });
  if (window.matchMedia("(max-width: 520px)").matches) els.input.placeholder = "Ask about a country or a trend...";
  $("logoutBtn").addEventListener("click", async () => {
    await call("/api/logout", { method: "POST" }).catch(() => {});
    window.location.href = "/login";
  });

  // ------------------------------------------------------------------ voice (group 3)
  function setHint(text) { els.hint.textContent = text || HINT; }
  function cancelReview() {
    clearInterval(reviewTimer);
    reviewTimer = null;
    els.review.classList.add("hidden");
  }
  function startReview(text) {
    // A spoken question waits a moment in the box, so a misheard word can be fixed (E-160).
    els.input.value = text;
    autoGrow();
    let left = REVIEW_SECONDS;
    const paint = () => { els.reviewText.textContent = `Sending in ${left}...`; };
    paint();
    els.review.classList.remove("hidden");
    reviewTimer = setInterval(() => {
      left -= 1;
      if (left <= 0) { cancelReview(); send(els.input.value, { spoken: true }); } else paint();
    }, 1000);
  }
  function setupVoice() {
    if (!window.EmoleVoice || !me.voice) return;
    voice = new window.EmoleVoice(me.voice, { onState: voiceState });
    const unlock = () => voice.unlock();
    // Every kind of first touch, until one works: a phone counts a finger as "the visitor
    // acted" only when it lifts, so listening for the press alone failed there (E-183).
    for (const kind of ["pointerdown", "pointerup", "click", "keydown"]) document.addEventListener(kind, unlock);
    if (voice.canSpeak()) {
      speakAnswers = !!store.get("speak", false);
      els.speakSwitch.setAttribute("aria-checked", String(speakAnswers));
      els.speakSwitch.classList.remove("hidden");
      els.speakSwitch.addEventListener("click", () => {
        speakAnswers = !speakAnswers;
        els.speakSwitch.setAttribute("aria-checked", String(speakAnswers));
        store.set("speak", speakAnswers);
        if (!speakAnswers) voice.stop();
      });
    }
    if (voice.canLoadOwnVoice()) setupOwnVoice();
    if (me.voice.intro_clip) {
      $("introBtn").classList.remove("hidden");
      $("introBtn").addEventListener("click", () => {
        voice.unlock();
        voice.speak([me.voice.intro_text], { intro: true });
      });
    }
    if (voice.canListen()) {
      els.micBtn.classList.remove("hidden");
      els.micBtn.addEventListener("click", () => {
        voice.unlock();
        if (voice.listening) { voice.stopListening(); return; }
        cancelReview();
        const typed = els.input.value;                       // put back if nothing was heard
        voice.listen({
          onHint: setHint,
          onText: (text) => { els.input.value = text; autoGrow(); },
          onDone: (text) => { setHint(); if (!busy) startReview(text); },
          onError: (message) => { setHint(); els.input.value = typed; autoGrow(); toast(message); },
        });
      });
    }
    // Any of these means "let me edit": a click or tap in the box, moving into it with Tab,
    // or typing. The words stay in the box until Enter or the arrow is pressed (E-182).
    const edit = () => { if (reviewTimer) { cancelReview(); setHint("Edit your question, then press Enter or the arrow to send it."); } };
    for (const kind of ["pointerdown", "focus", "input"]) els.input.addEventListener(kind, edit);
    $("reviewCancel").addEventListener("click", () => { edit(); els.input.focus(); });
  }

  // "Load her voice" (public mode, E-165): Kokoro downloaded once into this browser.
  function setupOwnVoice() {
    const btn = $("ownVoiceBtn"), label = $("ownVoiceLabel");
    const size = me.voice.browser_kokoro.download_mb;
    const paint = (text, pressed, waiting) => {
      label.textContent = text;
      btn.setAttribute("aria-label", text);
      btn.setAttribute("aria-pressed", String(!!pressed));
      btn.disabled = !!waiting;
    };
    const offer = () => {
      paint(`Load her voice (${size} MB)`, false, false);
      btn.title = `Downloads her own voice into this browser once (about ${size} MB, best on Wi-Fi). ` +
        "Then she speaks with it here, on your device; nothing you ask is sent for it.";
    };
    const start = async (quiet) => {
      paint("Loading her voice...", false, true);
      try {
        await voice.loadOwnVoice((share) => paint(`Loading her voice ${Math.round(share * 100)}%`, false, true));
        if (voice.ownVoiceTooSlow() && store.get("ownVoice", false) !== "always") {   // most phones (E-190)
          store.set("ownVoice", false);                     // not loaded again on every visit
          voice.useOwnVoice(false);
          paint("Browser voice", false, false);
          btn.title = "This device makes her own voice more slowly than she speaks. Press to use it anyway.";
          if (!quiet) toast("Her own voice is too slow on this device and would stop between sentences, so your device's voice is used. Press the button to hear hers anyway.");
          return;
        }
        if (!store.get("ownVoice", false)) store.set("ownVoice", true);
        voice.useOwnVoice(true);
        paint("Her own voice", true, false);
        btn.title = "She speaks with her own voice in this browser. Press to use the browser's voice instead.";
        if (!quiet) toast("Her voice is ready. Answers and Listen now use it in this browser.");
      } catch (e) {
        store.set("ownVoice", false);
        offer();
        toast(e.message || "Her voice could not be loaded. The browser's voice is used instead.");
      }
    };
    offer();
    btn.classList.remove("hidden");
    btn.addEventListener("click", () => {
      voice.unlock();
      if (voice.own.state === "ready") {
        const on = btn.getAttribute("aria-pressed") !== "true";
        voice.useOwnVoice(on);
        paint(on ? "Her own voice" : "Browser voice", on, false);
        store.set("ownVoice", on ? "always" : false);        // chosen by hand: never second-guessed
        return;
      }
      if (voice.own.state !== "loading") start(false);
    });
    // Chosen before, and still in this browser's cache: load it again quietly (no download).
    if (store.get("ownVoice", false)) voice.ownVoiceCached().then((held) => { if (held) start(true); });
  }

  // ------------------------------------------------------------------ start
  async function refreshMe() {
    me = await getJSON("/api/me");
    if (me.usage) setUsage(me.usage);
  }
  function sampleFromAddress() {
    // The landing page's "Ask this" opens /app?sample=N. Only a real sample's number is
    // accepted, so a link from elsewhere cannot make a visitor ask (and spend) anything else.
    const params = new URLSearchParams(window.location.search);
    if (!params.has("sample")) return null;
    window.history.replaceState(null, "", "/app");
    const n = Number(params.get("sample"));
    return Number.isInteger(n) && samples[n] ? samples[n].text : null;
  }
  setupPanels();
  startOrb();
  (async function start() {
    try {
      await refreshMe();
      $("modePill").textContent = { public: "Public demo", local: "Local", team: "Team" }[me.mode] || me.mode;
      $("coverage").textContent = me.coverage;
      const isPublic = me.mode === "public";
      $("publicNote").classList.toggle("hidden", !isPublic);
      $("sampleCost").classList.toggle("hidden", !isPublic);
      $("chatsBox").classList.toggle("hidden", isPublic);
      if (me.user && me.login_needed) {
        $("who").textContent = me.name || me.user;
        $("who").classList.remove("hidden");
        $("logoutBtn").classList.remove("hidden");
      }
      setupVoice();
      await loadSamples();
      const asked = sampleFromAddress();
      if (!isPublic) {
        await loadChats();
        if (chats.length && !asked) await openChat(chats[0].id);
      }
      updateWelcome();
      if (asked) send(asked);
    } catch (e) {
      toast(e.message);
    }
  })();
})();
