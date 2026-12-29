// voice-test.js: the owner compares voices and ways of saying "Emolé" (local mode only, E-159).
// Kokoro candidates are made on this computer by /api/voice/try; browser candidates are spoken by
// the browser itself. Choices are kept by copying the shown lines into .env. Text only, no HTML.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const SENTENCE = "Hello, I'm Emolé, an expert on Movement, Output, Life and Energy.";
  const SOUNDS = [
    ["imˈɔlɛ", "ee-MAW-leh, the owner's choice (26 Dec 2026)"],
    ["ˈiːmɔːlɛ", "EE-maw-leh, strong first part"],
    ["iːmˈɔːlɛ", "ee-MAW-leh, strong middle"],
    ["iːmɔːlˈɛ", "ee-maw-LEH, strong end"],
    ["ˈiːmˌɔːlɛ", "EE-maw-leh, with a lighter second strong part"],
    ["ˈiːmɔːleɪ", "EE-maw-lay"],
    ["ˌiːmɔːlˈeɪ", "ee-maw-LAY"],
  ];
  const SPELLINGS = ["imaulleh", "Ee-maw-leh", "Ee maw leh", "Eemawleh", "Ee-maw-lay", "Eemawlé", "Imole"];
  let audio = null;

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function row(list, label, note, play) {
    const li = el("li");
    const b = el("button", "", "Play");
    b.type = "button";
    b.addEventListener("click", () => play(label));
    li.append(b, el("code", "", label), el("span", "", note || ""));
    list.appendChild(li);
  }

  // ---- 1. Kokoro
  async function playKokoro(phonemes) {
    const voice = $("kVoice").value;
    $("kKeep").textContent = `EMOLE_TTS_VOICE=${voice}\nEMOLE_NAME_PHONEMES=${phonemes}`;
    const res = await fetch("/api/voice/try", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ voice, phonemes, text: SENTENCE }),
    });
    if (!res.ok) { alertText("That candidate could not be played (" + res.status + ")."); return; }
    if (audio) audio.pause();
    audio = new Audio(URL.createObjectURL(await res.blob()));
    audio.play();
  }
  function alertText(t) { $("kNote").textContent = t; }
  fetch("/api/voice/voices").then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((info) => {
    $("kNote").textContent = `Kokoro is ready. Now: voice ${info.current}, name ${info.phonemes}.`;
    for (const v of info.voices) {
      const o = el("option", "", v);
      o.value = v;
      if (v === info.current) o.selected = true;
      $("kVoice").appendChild(o);
    }
    for (const [ph, note] of SOUNDS) row($("kList"), ph, note, playKokoro);
    $("kOwnPlay").addEventListener("click", () => playKokoro($("kOwn").value.trim()));
    $("kKeep").textContent = `EMOLE_TTS_VOICE=${info.current}\nEMOLE_NAME_PHONEMES=${info.phonemes}`;
    $("kBox").classList.remove("hidden");
  }).catch(() => {
    $("kNote").textContent = "Kokoro is not set up on this computer yet: pip install -r requirements-voice.txt, " +
      "then python scripts/download_models.py, then restart the website.";
  });

  // ---- 2. Browser voices
  function englishVoices() {
    return window.speechSynthesis ? window.speechSynthesis.getVoices().filter((v) => /^en/i.test(v.lang)) : [];
  }
  function fillBrowserVoices() {
    const box = $("bVoice");
    box.replaceChildren();
    let saved = null;
    try { saved = window.localStorage.getItem("emole.browserVoice"); } catch (e) { saved = null; }
    for (const v of englishVoices()) {
      const o = el("option", "", `${v.name} (${v.lang})`);
      o.value = v.name;
      if (v.name === saved) o.selected = true;
      box.appendChild(o);
    }
    $("bUsed").textContent = saved ? `This browser now uses: ${saved}` : "This browser uses the site's own choice.";
  }
  function playBrowser(spelling) {
    if (!window.speechSynthesis) return;
    $("bKeep").textContent = `EMOLE_NAME_SPELLING=${spelling}`;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(SENTENCE.replace("Emolé", spelling));
    const v = englishVoices().find((x) => x.name === $("bVoice").value);
    if (v) { u.voice = v; u.lang = v.lang; }
    window.speechSynthesis.speak(u);
  }
  for (const sp of SPELLINGS) row($("bList"), sp, "", playBrowser);
  $("bOwnPlay").addEventListener("click", () => playBrowser($("bOwn").value.trim()));
  $("bUse").addEventListener("click", () => {
    try { window.localStorage.setItem("emole.browserVoice", $("bVoice").value); } catch (e) { /* private mode */ }
    fillBrowserVoices();
  });
  if (window.speechSynthesis) {
    fillBrowserVoices();
    window.speechSynthesis.onvoiceschanged = fillBrowserVoices;
  } else {
    $("bUsed").textContent = "This browser has no voices.";
  }
  fetch("/api/voice").then((r) => r.json())
    .then((v) => { $("bKeep").textContent = "EMOLE_NAME_SPELLING=" + (v.name_spelling || "imaulleh"); })
    .catch(() => { $("bKeep").textContent = "EMOLE_NAME_SPELLING=imaulleh"; });
})();
