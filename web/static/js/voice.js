// voice.js: Emolé speaking and listening in the browser (Step 4 group 3, decisions E-155 to E-160).
//
// Two ways, chosen by the server's /api/voice answer (what is installed), never guessed:
//   "kokoro" / "whisper"  local and team modes with the voice models: the server speaks with
//                         Kokoro (WAV clips) and listens with Whisper (a short recording)
//   "browser"             the public demo, and any copy without the models: the browser's own
//                         voices (speechSynthesis) and speech recognition (Chrome, Edge, Safari)
// Her introduction is a recorded clip when it exists, so her name always sounds right (E-158).
// Any other "Emolé" said by a browser voice uses the approved respelling (E-159).
//
// The orb follows the real sound where it can be measured (the microphone, Kokoro's clips, the
// intro clip, through Web Audio). Browser voices give no sound to measure, so a gentle level is
// made from their word events, with a timer when a voice sends none (E-160).
// Text is never written as HTML here.
(function () {
  "use strict";

  // Female English voices, best first (Edge's natural voices, then Chrome's and Apple's).
  const PREFERRED = [
    "Microsoft Ava Online (Natural)", "Microsoft Jenny Online (Natural)", "Microsoft Aria Online (Natural)",
    "Microsoft Emma Online (Natural)", "Microsoft Sonia Online (Natural)", "Microsoft Libby Online (Natural)",
    "Google UK English Female", "Google US English", "Samantha", "Serena", "Karen", "Moira", "Tessa",
    "Microsoft Zira", "Microsoft Hazel", "Microsoft Susan",
  ];
  const NAME = /Emol[eé]/g;
  const HAS_NAME = /Emol[eé]/;
  const RECORD_LIMIT_MS = 30000;

  function Voice(info, hooks) {
    this.info = info || { tts: "browser", stt: "browser" };
    this.hooks = hooks || {};
    this.token = 0;                                // a new token cancels whatever was speaking
    this.audio = null;
    this.ctx = null;
    this.level = 0;
    this.listening = null;
    this.Recognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  }

  // Call from a click or key press: browsers start Web Audio only after the visitor acts.
  Voice.prototype.unlock = function () { this.audioContext(); };

  Voice.prototype.canSpeak = function () {
    return this.info.tts === "kokoro" || "speechSynthesis" in window;
  };
  Voice.prototype.canListen = function () {
    if (!navigator.mediaDevices && !this.Recognition) return false;
    if (this.info.stt === "whisper") return !!(window.MediaRecorder && navigator.mediaDevices);
    return !!this.Recognition;                     // Firefox has none: the microphone is hidden
  };
  Voice.prototype.sendsAudioAway = function () {
    // Browser recognition in Chrome sends the recording to Google to turn it into text.
    return this.info.stt !== "whisper";
  };

  // ---------------------------------------------------------------- sound levels for the orb
  Voice.prototype.audioContext = function () {
    if (!this.ctx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return null;
      this.ctx = new Ctx();
    }
    if (this.ctx.state === "suspended") this.ctx.resume();
    return this.ctx;
  };
  // toSpeakers: true for her voice (a media element sends its sound only into the graph once
  // measured, so it must go on to the speakers); false for the microphone (no echo).
  Voice.prototype.meter = function (node, toSpeakers) {
    const ctx = this.audioContext();
    if (!ctx || !window.levelFromAnalyser) return () => 0;
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    node.connect(analyser);
    if (toSpeakers) node.connect(ctx.destination);
    return window.levelFromAnalyser(analyser);
  };
  Voice.prototype.state = function (name, level) {
    if (this.hooks.onState) this.hooks.onState(name, level || null);
  };

  // ---------------------------------------------------------------- speaking
  Voice.prototype.stop = function () {
    this.token += 1;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (this.audio) { this.audio.pause(); this.audio = null; }
    this.state("idle");
  };

  // chunks: the spoken sentences from the server; options.intro: this answer is her introduction.
  Voice.prototype.speak = async function (chunks, options = {}) {
    this.stop();
    const token = this.token;
    let rest = (chunks || []).slice();
    if (!rest.length) return;
    if (options.intro && this.info.intro_clip) {
      // The recorded introduction, then whatever follows the sentence that holds her name.
      await this.playUrl(this.info.intro_clip, token);
      const at = rest.findIndex((c) => HAS_NAME.test(c));
      rest = at >= 0 ? rest.slice(at + 1) : rest;
    }
    if (this.info.tts === "kokoro") {
      // Each sentence is made on this computer; the next one is made while this one plays.
      this.state("preparing");
      let next = rest.length ? this.fetchClip(rest[0]) : null;
      for (let i = 0; i < rest.length; i++) {
        const blob = await next;
        if (token !== this.token) return;
        next = i + 1 < rest.length ? this.fetchClip(rest[i + 1]) : null;
        if (blob) {
          const url = URL.createObjectURL(blob);
          await this.playUrl(url, token);
          URL.revokeObjectURL(url);
        } else {
          await this.speakBrowser(rest[i], token);       // the local voice failed: the browser's instead
        }
      }
    } else {
      for (const chunk of rest) {
        if (token !== this.token) return;
        await this.speakBrowser(chunk, token);
      }
    }
    if (token === this.token) this.state("idle");
  };

  Voice.prototype.fetchClip = async function (text) {
    try {
      const res = await fetch("/api/voice/speak", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }),
      });
      return res.ok ? await res.blob() : null;
    } catch (e) {
      return null;
    }
  };

  Voice.prototype.playUrl = function (url, token) {
    return new Promise((resolve) => {
      const audio = new Audio(url);
      this.audio = audio;
      // Measure the clip only when Web Audio is already running (it needs a click first);
      // otherwise play it plainly with a steady level, so it is never silent.
      let level = () => 0.4;
      const ctx = this.ctx;
      if (ctx && ctx.state === "running") {
        try { level = this.meter(ctx.createMediaElementSource(audio), true); } catch (e) { level = () => 0.4; }
      }
      audio.onplay = () => { if (token === this.token) this.state("speaking", level); };
      audio.onended = audio.onerror = () => resolve();
      audio.play().catch(() => resolve());
    });
  };

  Voice.prototype.pickVoice = function () {
    const voices = window.speechSynthesis.getVoices();
    let chosen = null;
    try { chosen = window.localStorage.getItem("emole.browserVoice"); } catch (e) { chosen = null; }
    if (chosen) {
      const v = voices.find((x) => x.name === chosen);
      if (v) return v;
    }
    for (const name of PREFERRED) {
      const v = voices.find((x) => x.name === name || x.name.startsWith(name));
      if (v) return v;
    }
    return voices.find((x) => /^en[-_]/i.test(x.lang) && /female|woman/i.test(x.name)) ||
      voices.find((x) => /^en[-_]GB/i.test(x.lang)) || voices.find((x) => /^en/i.test(x.lang)) || null;
  };

  Voice.prototype.speakBrowser = function (text, token) {
    return new Promise((resolve) => {
      if (!("speechSynthesis" in window)) return resolve();
      const said = text.replace(NAME, this.info.name_spelling || "Ee-maw-leh");
      const u = new SpeechSynthesisUtterance(said);
      const v = this.pickVoice();
      if (v) { u.voice = v; u.lang = v.lang; } else u.lang = "en-GB";
      // A made-up level: a lift on every word, easing down, with a soft timer when a voice
      // sends no word events (some do not), so the orb still breathes with her speech.
      let level = 0, lastWord = 0, timer = null;
      const levelFn = () => level;
      const ease = () => {
        level *= 0.86;
        if (performance.now() - lastWord > 350) level = Math.max(level, 0.25 + 0.2 * Math.random());
      };
      u.onboundary = () => { lastWord = performance.now(); level = 0.65 + 0.3 * Math.random(); };
      u.onstart = () => {
        if (token !== this.token) return;
        timer = setInterval(ease, 60);
        this.state("speaking", levelFn);
      };
      u.onend = u.onerror = () => { clearInterval(timer); resolve(); };
      window.speechSynthesis.speak(u);
    });
  };

  // ---------------------------------------------------------------- listening
  // handlers: onText(text, final), onDone(text), onError(message)
  Voice.prototype.listen = async function (handlers) {
    this.stop();
    if (this.listening) return this.stopListening();
    if (this.info.stt === "whisper") return this.listenWhisper(handlers);
    return this.listenBrowser(handlers);
  };

  Voice.prototype.micLevel = async function () {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = this.audioContext();
      const level = ctx ? this.meter(ctx.createMediaStreamSource(stream), false) : () => 0.3;
      return { stream, level };
    } catch (e) {
      return { stream: null, level: () => 0.3 };
    }
  };

  Voice.prototype.listenBrowser = async function (handlers) {
    if (!this.Recognition) { handlers.onError("Speaking a question is not available in this browser."); return; }
    const rec = new this.Recognition();
    rec.lang = "en-GB";
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    const mic = await this.micLevel();                 // the orb follows the real microphone level
    let text = "";
    this.listening = { stop: () => rec.stop(), stream: mic.stream };
    this.state("listening", mic.level);
    rec.onresult = (e) => {
      text = Array.from(e.results).map((r) => r[0].transcript).join(" ").trim();
      handlers.onText(text, e.results[e.results.length - 1].isFinal);
    };
    rec.onerror = (e) => {
      const why = e.error === "not-allowed" ? "The browser was not allowed to use the microphone."
        : e.error === "no-speech" ? "I did not hear anything. Try again a little closer to the microphone."
          : "Listening stopped. Please try again.";
      handlers.onError(why);
    };
    rec.onend = () => { this.endListening(); handlers.onDone(text); };
    rec.start();
  };

  Voice.prototype.listenWhisper = async function (handlers) {
    const mic = await this.micLevel();
    if (!mic.stream) { handlers.onError("The browser was not allowed to use the microphone."); return; }
    const type = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/webm"].find(
      (t) => window.MediaRecorder.isTypeSupported && window.MediaRecorder.isTypeSupported(t)) || "";
    const recorder = new window.MediaRecorder(mic.stream, type ? { mimeType: type } : undefined);
    const parts = [];
    const limit = setTimeout(() => recorder.state === "recording" && recorder.stop(), RECORD_LIMIT_MS);
    this.listening = { stop: () => recorder.state === "recording" && recorder.stop(), stream: mic.stream };
    this.state("listening", mic.level);
    recorder.ondataavailable = (e) => { if (e.data && e.data.size) parts.push(e.data); };
    recorder.onstop = async () => {
      clearTimeout(limit);
      this.endListening();
      const blob = new Blob(parts, { type: (recorder.mimeType || "audio/webm").split(";")[0] });
      handlers.onText("Turning your words into text...", false);
      try {
        const res = await fetch("/api/voice/transcribe", {
          method: "POST", headers: { "Content-Type": blob.type }, body: blob,
        });
        const body = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(body.detail || "I could not hear that clearly. Please try again.");
        handlers.onDone(body.text || "");
      } catch (e) {
        handlers.onError(e.message);
      }
    };
    recorder.start();
  };

  Voice.prototype.stopListening = function () {
    if (this.listening) this.listening.stop();
  };
  Voice.prototype.endListening = function () {
    if (this.listening && this.listening.stream) this.listening.stream.getTracks().forEach((t) => t.stop());
    this.listening = null;
    this.state("idle");
  };

  window.EmoleVoice = Voice;
})();
