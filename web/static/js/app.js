// app.js: everything the chat page does in the browser (Step 4, group 1).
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
// Groups 2 and 3 of Step 4 add the turning Earth, the voices and the final look.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const els = {
    main: $("main"), messages: $("messages"), input: $("input"), composer: $("composer"),
    sendBtn: $("sendBtn"), sidebar: $("sidebar"), chatList: $("chatList"), sampleList: $("sampleList"),
    counter: $("counter"), orbStatus: $("orbStatus"), usedUp: $("usedUp"), usedUpText: $("usedUpText"),
  };
  const HISTORY_KINDS = ["text", "chart", "no_data"];
  const LETTERS = { M: "Movement", O: "Output", L: "Life", "É": "Energy", "How she behaves": "" };

  let me = null;                    // /api/me
  let busy = false;
  let history = [];                 // public mode: the last answered questions, oldest first
  let chats = [];                   // local and team modes
  let currentChat = null;
  let usage = null;                 // { remaining, limit, resets_in_seconds, at }
  let countdownTimer = null;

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
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>',
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>',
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
  function slug(text) {
    return (text || "data").toLowerCase().replace(/[^a-z0-9]+/g, "_").slice(0, 40).replace(/^_|_$/g, "") || "data";
  }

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
    if (!usage || me.mode !== "public") return;
    const left = usage.remaining;
    els.counter.classList.remove("hidden");
    els.counter.classList.toggle("low", left <= 2);
    els.counter.textContent = left > 0
      ? `${left} of ${usage.limit} questions left today`
      : `0 left, back in ${duration(secondsLeft())}`;
    setUsedUp(left <= 0, `Your ${usage.limit} questions for today are used. They come back in ${duration(secondsLeft())}.`);
    clearInterval(countdownTimer);
    if (left <= 0) {
      countdownTimer = setInterval(() => {
        if (secondsLeft() <= 0) { clearInterval(countdownTimer); refreshMe(); return; }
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
    document.querySelectorAll(".sample").forEach((b) => { b.disabled = on; });
  }

  // ------------------------------------------------------------------ the "What she knows" drawer
  let lastFocus = null, coverageData = null;
  async function openDrawer() {
    lastFocus = document.activeElement;
    const body = $("drawerBody");
    if (!coverageData) {
      body.replaceChildren(el("p", "drawer-loading", "Loading..."));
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
    parts.push(el("p", "drawer-foot", "Aviation figures count airlines registered in each country, not traffic at its airports."));
    body.replaceChildren(...parts);
  }
  $("knowsBtn").addEventListener("click", openDrawer);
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
    const { samples } = await getJSON("/api/samples");
    els.sampleList.replaceChildren();
    for (const group of Object.keys(LETTERS)) {
      const items = samples.filter((s) => s.group === group);
      if (!items.length) continue;
      const head = el("div", "sample-group");
      head.append(el("span", "letter", group === "How she behaves" ? "?" : group),
        el("span", "", group === "How she behaves" ? "How she behaves" : LETTERS[group]));
      els.sampleList.appendChild(head);
      for (const s of items) {
        const b = el("button", "sample");
        b.type = "button";
        b.append(el("span", "", s.text), el("span", "tag", s.kind));
        b.addEventListener("click", () => { els.sidebar.classList.remove("open"); send(s.text); });
        els.sampleList.appendChild(b);
      }
    }
    if (usage) paintUsage();
  }

  // ------------------------------------------------------------------ messages
  function scrollDown() { els.messages.scrollTop = els.messages.scrollHeight; }

  function addUser(text) {
    const row = el("div", "msg user");
    row.appendChild(el("div", "bubble", text));
    els.messages.appendChild(row);
  }

  function sentenceBlock(text) {
    // Lines that start with "- " are shown as a list (E-104), still as plain text.
    const box = el("div", "text");
    let list = null;
    for (const line of (text || "").split("\n")) {
      if (/^\s*-\s+/.test(line)) {
        if (!list) { list = el("ul", "answer-list"); box.appendChild(list); }
        list.appendChild(el("li", "", line.replace(/^\s*-\s+/, "")));
      } else if (line.trim()) {
        list = null;
        box.appendChild(el("p", "", line));
      }
    }
    return box;
  }

  function addAnswer(a) {
    if (a.kind === "busy" && me.mode === "public") { addDemoFull(a.text); return; }
    const row = el("div", "msg bot");
    const card = el("div", "card" + (a.kind === "error" ? " error" : ""));
    const head = el("div", "who-line");
    const mark = el("img", "mark");
    mark.src = "/static/img/favicon.svg";
    mark.alt = "";
    head.append(mark, el("b", "", "Emolé"));
    card.appendChild(head);
    if (a.resolved) card.appendChild(el("div", "understood", "Understood as: " + a.resolved));
    card.appendChild(sentenceBlock(a.sentence || a.text));
    if (a.notes && a.notes.length) {
      const box = el("div", "notes");
      box.appendChild(icon("info"));
      const list = el("div", "note-lines");
      for (const n of a.notes) list.appendChild(el("p", "", n));
      box.appendChild(list);
      card.appendChild(box);
    }
    const tools = el("div", "tools");
    if (a.chart && window.Plotly) {
      const chartDiv = el("div", "chart");
      card.insertBefore(chartDiv, card.querySelector(".notes"));
      requestAnimationFrame(() => Plotly.newPlot(chartDiv, a.chart.data, a.chart.layout, {
        responsive: true, displaylogo: false, modeBarButtonsToRemove: ["select2d", "lasso2d", "toImage"],
      }));
      tools.appendChild(iconButton("Download PNG", "image", () => Plotly.downloadImage(chartDiv, {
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
    if (typeof a.seconds === "number") tools.appendChild(el("span", "meta", `Answered in ${a.seconds} s`));
    if (tools.childNodes.length) card.appendChild(tools);
    if (a.sql) {
      const details = el("details", "sql");
      details.append(el("summary", "", "Show the SQL Emolé ran"), el("pre", "", a.sql));
      card.appendChild(details);
    }
    row.appendChild(card);
    els.messages.appendChild(row);
  }

  function addDemoFull(message) {
    const row = el("div", "msg bot");
    const card = el("div", "card demo-full");
    const text = (message || "").replace(/^The demo is full today\.\s*/, "") ||
      "Emolé uses free models, and today's free quota is used up. It comes back tomorrow.";
    card.append(el("b", "full-title", "The demo is full today"), el("p", "", text));
    const actions = el("div", "full-actions");
    const video = el("a", "btn-gold", "Watch the demo video");
    video.href = me.links.demo_video;
    const local = el("a", "btn-line", "Run her on your own laptop");
    local.href = me.links.local_setup;
    actions.append(video, local);
    card.appendChild(actions);
    row.appendChild(card);
    els.messages.appendChild(row);
  }

  function addNotice(text) {
    const row = el("div", "msg bot");
    row.appendChild(el("div", "card notice", text));
    els.messages.appendChild(row);
  }

  function setBusy(on, label) {
    busy = on;
    els.sendBtn.disabled = on;
    els.orbStatus.textContent = on ? (label || "Thinking") : "Ready";
  }

  // ------------------------------------------------------------------ asking
  async function send(question) {
    question = (question || "").trim();
    if (!question || busy) return;
    if (me.mode === "public" && usage && usage.remaining <= 0) { paintUsage(); return; }
    setBusy(true, "Thinking");
    els.input.value = "";
    autoGrow();
    addUser(question);
    const waiting = el("div", "msg bot thinking");
    waiting.appendChild(el("div", "card", "Emolé is working on it"));
    els.messages.appendChild(waiting);
    scrollDown();
    try {
      if (me.mode === "public") await askPublic(question);
      else await askInChat(question);
    } catch (e) {
      toast(e.message);
    }
    waiting.remove();
    scrollDown();
    setBusy(false);
    if (!els.input.disabled) els.input.focus();
  }

  async function askPublic(question) {
    const r = await call("/api/ask", { method: "POST", json: { question, history } });
    if (r.body.usage) setUsage(r.body.usage);
    if (r.status === 429) {
      if (r.body.kind === "demo_full") addDemoFull(r.body.message);
      else if (r.body.kind === "slow_down") { addNotice(r.body.message); }
      else { addNotice(r.body.message); }
      return;
    }
    if (!r.ok) throw new Error(detail(r.body) || `Request failed (${r.status})`);
    const a = { ...r.body.answer, question };
    addAnswer(a);
    if (HISTORY_KINDS.includes(a.kind)) {
      history.push(a.resolved || question);
      history = history.slice(-3);
    }
  }

  async function askInChat(question) {
    if (!currentChat) await newChat();
    const chat = currentChat;
    const res = await getJSON(`/api/chats/${chat.id}/ask`, { method: "POST", json: { question } });
    if (currentChat && currentChat.id === chat.id) addAnswer({ ...res.assistant, question });
    chat.title = res.title;
    chats = [chat, ...chats.filter((c) => c.id !== chat.id)];
    renderChatList();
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
        if (currentChat && currentChat.id === chat.id) { currentChat = null; els.messages.replaceChildren(); }
        renderChatList();
      } catch (e) { toast(e.message); }
    });
  }
  async function openChat(id) {
    currentChat = chats.find((c) => c.id === id) || null;
    renderChatList();
    els.sidebar.classList.remove("open");
    const list = await getJSON(`/api/chats/${id}/messages`);
    els.messages.replaceChildren();
    for (const m of list) {
      if (m.role === "user") addUser(m.text);
      else addAnswer(m);
    }
    scrollDown();
  }
  async function newChat() {
    const chat = await getJSON("/api/chats", { method: "POST" });
    chats.unshift(chat);
    currentChat = chat;
    els.messages.replaceChildren();
    renderChatList();
    return chat;
  }

  // ------------------------------------------------------------------ input box and buttons
  function autoGrow() {
    els.input.style.height = "auto";
    els.input.style.height = Math.min(els.input.scrollHeight, 160) + "px";
  }
  els.input.addEventListener("input", autoGrow);
  els.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(els.input.value); }
  });
  els.composer.addEventListener("submit", (e) => { e.preventDefault(); send(els.input.value); });
  $("newChatBtn").addEventListener("click", () => {
    if (me.mode === "public") { history = []; els.messages.replaceChildren(); els.input.focus(); }
    else { currentChat = null; els.messages.replaceChildren(); renderChatList(); els.input.focus(); }
  });
  $("menuBtn").addEventListener("click", () => {
    const open = els.sidebar.classList.toggle("open");
    $("menuBtn").setAttribute("aria-expanded", String(open));
  });
  $("logoutBtn").addEventListener("click", async () => {
    await call("/api/logout", { method: "POST" }).catch(() => {});
    window.location.href = "/login";
  });

  // ------------------------------------------------------------------ start
  async function refreshMe() {
    me = await getJSON("/api/me");
    if (me.usage) setUsage(me.usage);
  }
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
      await loadSamples();
      if (!isPublic) {
        await loadChats();
        if (chats.length) await openChat(chats[0].id);
      }
    } catch (e) {
      toast(e.message);
    }
  })();
})();
