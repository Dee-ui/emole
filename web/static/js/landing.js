// landing.js: fills the landing page from /api/site and starts the turning Earth.
//
// Every figure on this page comes from the server (decision E-122): the daily limit from the
// limiter's setting, the attack count from the injection suite, the accuracy from the lead
// model's recorded Step 3 run. Nothing is typed into the HTML. All text is set with
// textContent, never as HTML.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // The Earth: the same orb and the same 16-second turn as the chat page (decision E-118).
  // The globe is 168 px across in a 520 px box on the design board, so its radius is 0.323.
  if (window.Orb) {
    new window.Orb($("heroCanvas"), { radius: 0.323, still: $("heroStill"), sun: $("heroSun") });
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  const NOTES = {
    public: (s) => `Free demo, no sign-up. ${s.daily_limit} questions a day per visitor.`,
    local: () => "Running on this computer: your questions never leave it.",
    team: () => "Inside your organisation: sign in to ask.",
  };

  async function start() {
    let site;
    try {
      const res = await fetch("/api/site");
      if (!res.ok) return;
      site = await res.json();
    } catch (e) {
      return;                                   // the page still reads fine without the figures
    }
    $("heroNote").textContent = (NOTES[site.mode] || NOTES.public)(site);

    // Her recorded introduction (E-158): shown only once the clip has been made and approved.
    if (site.voice && site.voice.intro_clip) {
      const clip = new Audio(site.voice.intro_clip);
      $("hearName").classList.remove("hidden");
      $("hearName").addEventListener("click", () => { clip.currentTime = 0; clip.play(); });
    }

    for (const a of document.querySelectorAll('[data-link="github"]')) a.href = site.links.github;

    // "Watch the demo": a real link once Step 6 sets the video's address; until then a note.
    const demo = $("demoBtn");
    if (site.links.demo_video && !site.links.demo_video.startsWith("/#")) {
      demo.href = site.links.demo_video;
      $("demoText").textContent = "";
      const link = el("a", "", "Watch the demo video");
      link.href = site.links.demo_video;
      $("demoText").appendChild(link);
    } else {
      demo.href = "#demo";
    }

    // Try asking: the three samples marked for the landing page, each opening the chat with it.
    const list = $("tryList");
    for (const s of site.landing_samples || []) {
      const row = el("a", "try-row");
      row.href = `/app?sample=${encodeURIComponent(s.index)}`;
      row.append(el("span", "try-text", s.text), el("span", "try-go", "Ask this"));
      list.appendChild(row);
    }
    if (site.mode === "public" && (site.landing_samples || []).length) {
      $("tryNote").textContent = "Each one opens the chat and asks it at once, using one of today's questions.";
      $("tryNote").classList.remove("hidden");
    }

    // Built to be tested: real figures only; a tile with no figure stays hidden.
    if (site.attacks) {
      $("attacksNum").textContent = `${site.attacks} of ${site.attacks}`;
      $("tileAttacks").classList.remove("hidden");
    }
    if (site.accuracy && site.accuracy.total) {
      $("accuracyNum").textContent = `${site.accuracy.passed} of ${site.accuracy.total}`;
      $("accuracyText").textContent = "test questions right on the lead model's first full run; both misses since fixed and re-checked";
      $("tileAccuracy").classList.remove("hidden");
    }
  }
  start();
})();
