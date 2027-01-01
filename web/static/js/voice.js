// voice.js: Emolé speaking and listening in the browser (Step 4, decisions E-155 to E-160,
// E-165 and E-169).
//
// How she speaks, chosen by the server's /api/voice answer (what is installed), never guessed:
//   "kokoro"   local and team modes with the voice models: the server makes each sentence
//              with Kokoro (a WAV clip) and listens with Whisper (a short recording)
//   "browser"  the public demo, and any copy without the models: the browser's own voices.
//              It listens with Chrome's own recognition on a computer, and with a short
//              recording written down by Groq's Whisper everywhere else (E-185)
//   her own voice in the browser (E-165): on the public demo, "Load her voice" downloads
//              Kokoro into the visitor's browser once (kokoro-worker.js) and she speaks with it
// Her introduction is a recorded clip when it exists, so her name always sounds right (E-158).
// Any other "Emolé" said by a browser voice uses the approved respelling (E-159).
//
// How sound is played (E-169, the Step 4 close-out): one audio element, unlocked by the
// visitor's first click, plays every clip straight to the speakers. Until then her clips
// were routed through the browser's sound graph to measure their level, and Edge played
// them silently that way (the owner, 26 Dec 2026). The level for the Earth now comes from
// each clip's own samples, read before it plays, and follows the clip's playing time.
// Browser voices give no sound to measure, so a gentle level is made from their word events.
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
  const RECORD_LIMIT_MS = 30000;                   // the longest a question may take to say
  const QUIET_MS = 3000;                           // silence that ends a question (the owner, 29 Dec 2026)
  const NOTHING_MS = 10000;                        // no speech at all: stop waiting
  const LEVELS_PER_SECOND = 50;

  // ------------------------------------------------------------------ sound helpers
  // A clip's loudness, 50 times a second, scaled 0 to 1: what the Earth's rings follow.
  function envelope(samples, rate) {
    const step = Math.max(1, Math.floor(rate / LEVELS_PER_SECOND));
    const out = new Float32Array(Math.ceil(samples.length / step));
    let top = 1e-6;
    for (let i = 0; i < out.length; i++) {
      let sum = 0, n = 0;
      for (let j = i * step; j < Math.min(samples.length, (i + 1) * step); j++) { sum += samples[j] * samples[j]; n++; }
      out[i] = n ? Math.sqrt(sum / n) : 0;
      if (out[i] > top) top = out[i];
    }
    for (let i = 0; i < out.length; i++) out[i] = Math.pow(out[i] / top, 0.8);
    return out;
  }

  // The samples inside a WAV file (16-bit or 32-bit float, first channel), or null.
  function readWav(buffer) {
    try {
      const view = new DataView(buffer);
      if (view.getUint32(0, false) !== 0x52494646 || view.getUint32(8, false) !== 0x57415645) return null;
      let pos = 12, format = 1, channels = 1, rate = 24000, bits = 16;
      while (pos + 8 <= view.byteLength) {
        const id = view.getUint32(pos, false), size = view.getUint32(pos + 4, true);
        if (id === 0x666d7420) {                                   // "fmt "
          format = view.getUint16(pos + 8, true);
          channels = view.getUint16(pos + 10, true);
          rate = view.getUint32(pos + 12, true);
          bits = view.getUint16(pos + 22, true);
        } else if (id === 0x64617461) {                            // "data"
          const end = Math.min(view.byteLength, pos + 8 + size);
          const width = bits / 8, frame = width * channels;
          const count = Math.floor((end - pos - 8) / frame);
          const samples = new Float32Array(count);
          for (let i = 0; i < count; i++) {
            const at = pos + 8 + i * frame;
            samples[i] = format === 3 ? view.getFloat32(at, true) : view.getInt16(at, true) / 32768;
          }
          return { samples, rate };
        }
        pos += 8 + size + (size % 2);
      }
    } catch (e) { /* not a WAV we can read: the level stays steady */ }
    return null;
  }

  // The levels of any recorded clip: read directly from a WAV, or decoded by the browser (MP3).
  async function levelsOf(buffer) {
    const wav = readWav(buffer);
    if (wav) return envelope(wav.samples, wav.rate);
    try {
      const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      const sound = await new Offline(1, 1, 24000).decodeAudioData(buffer);
      return envelope(sound.getChannelData(0), sound.sampleRate);
    } catch (e) {
      return null;                                 // it still plays; the waves keep a steady level
    }
  }

  // Samples from her voice in the browser, as a WAV file the audio element can play.
  function toWav(samples, rate) {
    const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
    const text = (at, s) => { for (let i = 0; i < s.length; i++) view.setUint8(at + i, s.charCodeAt(i)); };
    text(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); text(8, "WAVE");
    text(12, "fmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
    view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true);
    view.setUint16(34, 16, true); text(36, "data"); view.setUint32(40, samples.length * 2, true);
    for (let i = 0; i < samples.length; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(44 + i * 2, s < 0 ? s * 32768 : s * 32767, true);
    }
    return new Blob([view.buffer], { type: "audio/wav" });
  }

  function Voice(info, hooks) {
    this.info = info || { tts: "browser", stt: "browser" };
    this.hooks = hooks || {};
    this.token = 0;                                // a new token cancels whatever was speaking
    this.player = null;                            // the one audio element (E-169)
    this.unlocked = false;
    this.finish = null;                            // ends the clip that is playing now
    this.ctx = null;                               // Web Audio: the microphone level only
    this.listening = null;
    this.Recognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    this.own = { state: "off", worker: null, jobs: new Map(), next: 1, use: true };
    this.clips = new Map();                        // recorded clips, once fetched
    this.silent = new Set();                       // voices that did not answer
    this.saying = [];                              // sentences handed to the browser (kept: see below)
  }

  // Call from a click or key press. Browsers let a page play sound only after the visitor
  // acts; playing a moment of silence on the one audio element there unlocks it for every
  // clip after, even one that arrives seconds later (Edge is strict about this).
  Voice.prototype.unlock = function () {
    const player = this.audioElement();
    if (!this.unlocked && !this.finish) {          // never while a clip is playing
      const silence = URL.createObjectURL(toWav(new Float32Array(240), 24000));
      player.src = silence;
      const done = () => URL.revokeObjectURL(silence);
      player.play().then(() => { this.unlocked = true; done(); }).catch(done);
    }
    if (this.ctx && this.ctx.state === "suspended") this.ctx.resume();
  };
  Voice.prototype.audioElement = function () {
    if (!this.player) { this.player = new Audio(); this.player.preload = "auto"; }
    return this.player;
  };

  Voice.prototype.canSpeak = function () {
    return this.info.tts === "kokoro" || "speechSynthesis" in window || !!this.info.browser_kokoro;
  };
  Voice.prototype.canListen = function () {
    if (this.info.stt === "whisper") return !!(window.MediaRecorder && navigator.mediaDevices);
    return this.canRecord() || !!this.Recognition;
  };

  // ---------------------------------------------------------------- her own voice in the browser
  Voice.prototype.canLoadOwnVoice = function () {
    return !!this.info.browser_kokoro && this.info.tts !== "kokoro" && !!window.Worker && !!window.WebAssembly;
  };
  // Seconds of work for one second of her speech, measured on this device when her voice loaded.
  // Above 1 she cannot keep up with herself, and there is a silence between her sentences.
  Voice.prototype.ownVoiceTooSlow = function () { return this.own.pace > 0.95; };
  Voice.prototype.ownVoiceReady = function () { return this.own.state === "ready" && this.own.use; };
  // Downloads Kokoro into this browser (about 115 MB the first time, then from the cache).
  // onProgress(share from 0 to 1). Resolves when she can speak; rejects with a plain message.
  Voice.prototype.loadOwnVoice = function (onProgress) {
    const cfg = this.info.browser_kokoro;
    if (!cfg) return Promise.reject(new Error("Her own voice is not offered here."));
    if (this.own.loading) return this.own.loading;
    this.own.state = "loading";
    this.own.loading = new Promise((resolve, reject) => {
      let worker;
      try {
        worker = new Worker("/static/js/kokoro-worker.js", { type: "module" });
      } catch (e) {
        this.own.state = "failed";
        reject(new Error("This browser cannot run her voice."));
        return;
      }
      this.own.worker = worker;
      const fail = (message) => {
        this.own.state = "failed";
        this.own.loading = null;
        worker.terminate();
        this.own.worker = null;
        for (const job of this.own.jobs.values()) job.resolve(null);
        this.own.jobs.clear();
        reject(new Error(message));
      };
      worker.onmessage = (event) => {
        const msg = event.data || {};
        if (msg.type === "progress" && onProgress && msg.total) onProgress(Math.min(1, msg.loaded / msg.total));
        else if (msg.type === "ready") {
          this.own.pace = msg.pace || 0;
          this.own.state = "ready";
          resolve();
        }
        else if (msg.type === "audio" && this.own.jobs.has(msg.id)) {
          this.own.jobs.get(msg.id).resolve({ samples: msg.samples, rate: msg.rate });
          this.own.jobs.delete(msg.id);
        } else if (msg.type === "error") {
          if (msg.id && this.own.jobs.has(msg.id)) { this.own.jobs.get(msg.id).resolve(null); this.own.jobs.delete(msg.id); }
          else if (this.own.state === "loading") fail("Her voice could not be loaded. " + (msg.message || ""));
        }
      };
      worker.onerror = () => fail("Her voice could not be loaded in this browser.");
      worker.postMessage({ type: "load", model: cfg.model, revision: cfg.revision, dtype: cfg.dtype, voice: cfg.voice });
    });
    return this.own.loading;
  };
  // Whether this browser already holds the model (so loading it again downloads nothing).
  Voice.prototype.ownVoiceCached = async function () {
    const cfg = this.info.browser_kokoro;
    if (!cfg || !window.caches) return false;
    try {
      const cache = await caches.open("transformers-cache");
      const url = `https://huggingface.co/${cfg.model}/resolve/${cfg.revision}/onnx/model_quantized.onnx`;
      return !!(await cache.match(url));
    } catch (e) {
      return false;
    }
  };
  Voice.prototype.useOwnVoice = function (on) { this.own.use = !!on; };

  // ---------------------------------------------------------------- the microphone level
  Voice.prototype.audioContext = function () {
    if (!this.ctx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return null;
      this.ctx = new Ctx();
    }
    if (this.ctx.state === "suspended") this.ctx.resume();
    return this.ctx;
  };
  Voice.prototype.state = function (name, level) {
    if (this.hooks.onState) this.hooks.onState(name, level || null);
  };

  // ---------------------------------------------------------------- speaking
  Voice.prototype.stop = function () {
    this.token += 1;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (this.player) this.player.pause();
    if (this.finish) { const f = this.finish; this.finish = null; f(); }
    this.state("idle");
  };

  // chunks: the spoken sentences from the server; options.intro: this answer is her introduction.
  Voice.prototype.speak = async function (chunks, options = {}) {
    this.stop();
    const token = this.token;
    let rest = (chunks || []).slice();
    if (!rest.length) return;
    if (options.recording) {                       // the whole reply was recorded: one clip, no pauses
      const clip = await this.recorded(options.recording);
      if (token !== this.token) return;
      if (clip) {
        await this.playClip(clip, token);
        if (token === this.token) this.state("idle");
        return;
      }
    }
    const make = this.info.tts === "kokoro" ? (t) => this.serverClip(t)
      : this.ownVoiceReady() ? (t) => this.ownClip(t) : null;
    let next = null;
    if (options.intro && this.info.intro_clip) {
      // The recorded introduction, then whatever follows the sentence that holds her name.
      const at = rest.findIndex((c) => HAS_NAME.test(c));
      rest = at >= 0 ? rest.slice(at + 1) : rest;
      // The next sentence is made WHILE the introduction plays. It used to start only after,
      // which was the pause the owner heard after her first sentence (E-183).
      if (make && rest.length) next = make(rest[0]);
      const intro = await this.recorded(this.info.intro_clip);
      if (token !== this.token) return;
      if (intro) await this.playClip(intro, token);
      if (token !== this.token) return;
    }
    if (make && rest.length) {
      // Each sentence is made while the one before it plays.
      if (!next) next = make(rest[0]);
      let waiting = true;
      next.then(() => { waiting = false; });
      await Promise.resolve();
      if (waiting) this.state("preparing");
      for (let i = 0; i < rest.length; i++) {
        const clip = await next;
        if (token !== this.token) { if (clip) URL.revokeObjectURL(clip.url); return; }
        next = i + 1 < rest.length ? make(rest[i + 1]) : null;
        if (clip) {
          await this.playClip(clip, token);
          URL.revokeObjectURL(clip.url);
        } else {
          await this.speakBrowser(rest[i], token);       // her voice failed: the browser's instead
        }
        if (token !== this.token) return;
      }
    } else if (rest.length) {
      await this.speakBrowserAll(rest, token);
    }
    if (token === this.token) this.state("idle");
  };

  Voice.prototype.serverClip = async function (text) {
    try {
      const res = await fetch("/api/voice/speak", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }),
      });
      if (!res.ok) return null;
      const blob = await res.blob();
      const wav = readWav(await blob.arrayBuffer());
      return { url: URL.createObjectURL(blob), levels: wav ? envelope(wav.samples, wav.rate) : null };
    } catch (e) {
      return null;
    }
  };

  Voice.prototype.ownClip = function (text) {
    const worker = this.own.worker;
    if (!worker) return Promise.resolve(null);
    const id = this.own.next++;
    return new Promise((resolve) => {
      this.own.jobs.set(id, { resolve });
      worker.postMessage({ type: "speak", id, text, voice: this.info.browser_kokoro.voice,
                           name: this.info.browser_kokoro.name });
    }).then((audio) => audio && audio.samples.length
      ? { url: URL.createObjectURL(toWav(audio.samples, audio.rate)), levels: envelope(audio.samples, audio.rate) }
      : null);
  };

  // A recorded clip (her introduction, a fixed reply), fetched once and then kept, so it
  // starts at once the next time. Resolves with null when it cannot be fetched.
  Voice.prototype.recorded = function (url) {
    if (!this.clips.has(url)) {
      this.clips.set(url, fetch(url).then(async (res) => {
        if (!res.ok) throw new Error("no clip");
        const blob = await res.blob();
        return { url: URL.createObjectURL(blob), levels: await levelsOf(await blob.arrayBuffer()) };
      }).catch(() => { this.clips.delete(url); return null; }));
    }
    return this.clips.get(url);
  };

  // Plays one clip on the one audio element; the Earth follows its levels as it plays.
  Voice.prototype.playClip = function (clip, token) {
    return new Promise((resolve) => {
      const player = this.audioElement();
      let settled = false;
      const end = () => { if (!settled) { settled = true; if (this.finish === end) this.finish = null; resolve(); } };
      this.finish = end;
      const levels = clip.levels;
      const level = levels
        ? () => (player.paused ? 0 : levels[Math.min(levels.length - 1, Math.floor(player.currentTime * LEVELS_PER_SECOND))] || 0)
        : () => 0.4;
      player.onplaying = () => { if (token === this.token) this.state("speaking", level); };
      player.onended = end;
      player.onerror = end;
      player.src = clip.url;
      player.play().catch((e) => {
        // The browser refused to play sound (no click yet, or a strict setting): say so once.
        if (e && e.name === "NotAllowedError" && token === this.token) this.state("blocked");
        end();
      });
    });
  };

  Voice.prototype.pickVoice = function () {
    const voices = window.speechSynthesis.getVoices().filter((v) => !this.silent.has(v.name));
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

  Voice.prototype.speakBrowser = function (text, token) { return this.speakBrowserAll([text], token); };

  // The browser's own voices. Four habits of real browsers are handled here (E-183):
  //   - Edge's best voices are made on Microsoft's servers, one request per piece of text, so
  //     short sentences are joined into longer pieces and all pieces are queued at once;
  //     asking for each only when the last one ended left a silence between them.
  //   - Edge and Chrome can lose a sentence that is asked for right after a "stop".
  //   - The list of voices is empty for a moment after the page opens.
  //   - A voice sometimes never starts (its server did not answer). After 5 silent seconds
  //     the same words are said by a voice that lives on the device, if there is one.
  Voice.prototype.speakBrowserAll = async function (texts, token) {
    const synth = window.speechSynthesis;
    if (!synth) return;
    if (synth.speaking || synth.pending) synth.cancel();
    await this.voicesReady();
    await new Promise((r) => setTimeout(r, 60));
    if (token !== this.token) return;
    const pieces = [];
    for (const t of texts) {
      const said = t.replace(NAME, this.info.name_spelling || "imaulleh");
      const last = pieces.length - 1;
      if (last >= 0 && pieces[last].length + said.length < 170) pieces[last] += " " + said;
      else pieces.push(said);                      // under about 15 s each: Chrome cuts longer ones off
    }
    this.state("preparing");
    const best = this.pickVoice();
    const left = await this.sayPieces(pieces, best, token);
    if (left.length && token === this.token) {
      if (best) this.silent.add(best.name);        // not tried again until the page is reloaded
      const local = synth.getVoices().find((v) => v.localService && /^en/i.test(v.lang) && v !== best);
      if (local) await this.sayPieces(left, local, token);
    }
  };

  Voice.prototype.voicesReady = function () {
    const synth = window.speechSynthesis;
    if (synth.getVoices().length) return Promise.resolve();
    return new Promise((resolve) => {
      const done = () => { synth.removeEventListener("voiceschanged", done); resolve(); };
      synth.addEventListener("voiceschanged", done);
      setTimeout(done, 1000);
    });
  };

  // Says the pieces in order. Resolves with the pieces that never started ([] when all is well).
  Voice.prototype.sayPieces = function (pieces, voice, token) {
    return new Promise((resolve) => {
      const synth = window.speechSynthesis;
      // A made-up level: a lift on every word, easing down, with a soft timer when a voice
      // sends no word events (some do not), so the orb still breathes with her speech.
      let level = 0, lastWord = 0, started = 0, ended = 0, settled = false, watch = null;
      const ease = setInterval(() => {
        level *= 0.86;
        if (performance.now() - lastWord > 350) level = Math.max(level, 0.25 + 0.2 * Math.random());
      }, 60);
      const end = (left) => {
        if (settled) return;
        settled = true;
        clearInterval(ease);
        clearTimeout(watch);
        this.saying = [];
        if (this.finish === stop) this.finish = null;
        resolve(left || []);
      };
      const stop = () => end([]);
      const guard = () => {                        // nothing has started for 5 seconds
        clearTimeout(watch);
        watch = setTimeout(() => { const left = pieces.slice(ended); synth.cancel(); end(left); }, 5000);
      };
      this.finish = stop;
      // Kept in this.saying: a browser may forget an utterance nothing points to, and its
      // "ended" event is then never sent.
      this.saying = pieces.map((text) => {
        const u = new SpeechSynthesisUtterance(text);
        if (voice) { u.voice = voice; u.lang = voice.lang; } else u.lang = "en-GB";
        u.onboundary = () => { lastWord = performance.now(); level = 0.65 + 0.3 * Math.random(); };
        u.onstart = () => {
          clearTimeout(watch);
          started += 1;
          if (token === this.token && !settled) this.state("speaking", () => level);
        };
        u.onend = () => { ended += 1; if (ended >= pieces.length) end([]); else guard(); };
        u.onerror = (e) => {
          if (e.error === "interrupted" || e.error === "canceled") return stop();
          if (e.error === "not-allowed" && token === this.token) { this.state("blocked"); return stop(); }
          const left = pieces.slice(ended);
          synth.cancel();
          return end(left);
        };
        return u;
      });
      guard();
      for (const u of this.saying) synth.speak(u);
    });
  };

  // ---------------------------------------------------------------- listening (E-185, E-186)
  // handlers: onHint(text), onText(text, final), onDone(text), onError(message)
  //
  // Two ways of turning speech into text:
  //   recorded   the page records a short clip and the server writes the words down: Whisper on
  //              this computer (local and team), or Groq's Whisper (the public demo)
  //   browser    the browser's own speech recognition: words appear as you speak
  // On the public demo desktop Chrome uses its own, which is good and free. Edge, Firefox and
  // phones use the recording: Edge's service often answers "network error", Firefox has none,
  // and phones stop at the first short pause.
  //
  // Both wait the same way (E-186): she stops after QUIET_MS of silence, or at once when the
  // microphone is pressed again. A short pause to think never ends a question.
  Voice.prototype.canRecord = function () {
    return !!(this.info.stt_server && window.MediaRecorder && navigator.mediaDevices);
  };
  Voice.prototype.recordsFirst = function () {
    if (!this.canRecord()) return false;
    if (this.info.stt === "whisper") return true;
    if (this.serverFull && this.Recognition) return false;
    const ua = navigator.userAgent;
    const phone = /Android|iPhone|iPad|Mobile/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    return this.browserFailed || !this.Recognition || phone || !/Chrome\//.test(ua) || /Edg|OPR\//.test(ua);
  };

  Voice.prototype.listen = async function (handlers) {
    if (this.starting || this.writing) return;               // a second press while it is opening
    this.stop();
    if (this.listening) { this.stopListening(); return; }
    this.starting = true;
    try {
      if (this.recordsFirst()) await this.listenRecorded(handlers);
      else await this.listenBrowser(handlers);
    } finally { this.starting = false; }
  };

  // The microphone, and how loud it is. `problem` says why there is none.
  Voice.prototype.openMic = async function () {
    if (!navigator.mediaDevices) {
      return { problem: window.isSecureContext ? "Speaking a question is not available in this browser."
        : "Browsers allow the microphone only on a secure (https) address. It works on this computer and on the online demo." };
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    } catch (e) {
      return { problem: e && e.name === "NotFoundError" ? "No microphone was found."
        : e && e.name === "NotReadableError" ? "Another program is using the microphone. Close it and try again."
          : "The browser was not allowed to use the microphone." };
    }
    const mic = { stream, level: () => 0.3, loudness: null, close: () => {} };
    try {
      const ctx = this.audioContext();
      if (ctx && ctx.state === "suspended") await Promise.race([ctx.resume(), new Promise((r) => setTimeout(r, 400))]);
      if (ctx && window.levelFromAnalyser) {
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 2048;
        const source = ctx.createMediaStreamSource(stream);
        source.connect(analyser);                            // measured only, never played (no echo)
        mic.level = window.levelFromAnalyser(analyser);
        mic.close = () => source.disconnect();
        const buf = new Float32Array(analyser.fftSize);
        if (ctx.state === "running") {
          mic.loudness = () => {
            analyser.getFloatTimeDomainData(buf);
            let sum = 0;
            for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
            return Math.sqrt(sum / buf.length);
          };
        }
      }
    } catch (e) { /* not measured: the microphone button or the time limit ends it */ }
    return mic;
  };

  // Watches for the end of a question. It learns how loud the room is, so a fan does not count
  // as speech, and calls stop(reason) once: "quiet", "nothing" (no speech at all) or "limit".
  // `words` is true when a recogniser also reports what it hears (me.heard).
  function patience(loudness, stop, words) {
    const began = performance.now();
    let last = 0, floor = null, run = 0, over = false;
    const me = {
      heard: () => { last = performance.now(); },            // the recogniser heard something
      close: () => { over = true; clearInterval(timer); },
    };
    const timer = setInterval(() => {
      const now = performance.now();
      if (loudness) {
        const v = loudness();
        floor = floor === null ? Math.min(v, 0.02) : v < floor ? v : floor + (v - floor) * 0.008;
        run = v > Math.max(0.01, floor * 2.5 + 0.004) ? run + 1 : 0;
        if (run >= 3) last = now;                            // 150 ms: longer than a click or a tap
      }
      const why = now - began > RECORD_LIMIT_MS ? "limit"
        : last && now - last > QUIET_MS ? "quiet"
          : !last && (loudness || words) && now - began > NOTHING_MS ? "nothing" : "";
      if (why && !over) { me.close(); stop(why); }
    }, 50);
    return me;
  }

  const HOW_TO_STOP = "I stop after 3 quiet seconds, or tap the microphone when you finish.";
  const NOT_HEARD = "I did not hear anything. Try again a little closer to the microphone.";

  // The browser's own recognition. It is asked to carry on through pauses; where a browser ends
  // it early all the same, it is started again until the 3 quiet seconds have passed.
  Voice.prototype.listenBrowser = async function (handlers) {
    if (!this.Recognition) { handlers.onError("Speaking a question is not available in this browser."); return; }
    const phone = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent);
    // Phones and Edge cannot share the microphone, so there it is not opened a second time (E-183).
    const shares = !phone && !/Edg/.test(navigator.userAgent);
    let mic = { stream: null, loudness: null, close: () => {} }, lastWord = 0;
    if (shares) {
      const opened = await this.openMic();
      if (!opened.problem) mic = opened;
    }
    const level = mic.level || (() => Math.max(0.2, 0.9 - (performance.now() - lastWord) / 900));
    const joined = (...parts) => parts.join(" ").replace(/\s+/g, " ").trim();
    let kept = "", now = "", done = false, problem = "", rec = null, ear = null, late = null, ends = 0, over = false;

    const finish = () => {
      if (over) return;
      over = true;
      clearTimeout(late);
      ear.close();
      mic.close();
      this.endListening();
      const text = joined(kept, now);
      if (text) handlers.onDone(text);
      else handlers.onError(problem || NOT_HEARD);
    };
    const stop = () => {
      if (done) return;
      done = true;
      ear.close();
      late = setTimeout(finish, 2500);                       // a recogniser that never says it ended
      try { rec.stop(); } catch (e) { finish(); }
    };
    const start = () => {
      const r = rec = new this.Recognition();
      r.lang = "en-GB";
      r.interimResults = true;
      r.maxAlternatives = 1;
      r.continuous = !phone;                                 // on Android it repeats words when on
      r.onspeechstart = () => { lastWord = performance.now(); ear.heard(); };
      r.onresult = (e) => {
        lastWord = performance.now();
        ear.heard();
        now = joined(...Array.from(e.results).map((x) => x[0].transcript));
        handlers.onText(joined(kept, now), e.results[e.results.length - 1].isFinal);
      };
      r.onerror = (e) => {
        if (e.error === "no-speech" || e.error === "aborted") return;      // onend decides
        problem = {
          "not-allowed": window.isSecureContext ? "The browser was not allowed to use the microphone."
            : "Browsers allow the microphone only on a secure (https) address. It works on this computer and on the online demo.",
          "service-not-allowed": "This browser's speech service is switched off. Try Chrome, or type your question.",
          network: "The browser's speech service did not answer. Check the connection and try again, or type your question.",
          "audio-capture": "No microphone was found.",
        }[e.error] || "Listening stopped. Please try again.";
        if (["network", "service-not-allowed", "language-not-supported"].includes(e.error)) this.browserFailed = true;
      };
      r.onend = () => {
        if (r !== rec || over) return;
        kept = joined(kept, now);
        now = "";
        // The browser's service failed before a word was written: carry on with a recording.
        if (this.browserFailed && !kept && !done && this.canRecord() && !this.serverFull) {
          over = true;
          ear.close();
          mic.close();
          this.endListening();
          this.listenRecorded(handlers);
          return;
        }
        if (done || problem || ++ends > 12) { finish(); return; }
        setTimeout(() => { if (done) finish(); else if (!over) { try { start(); } catch (e) { finish(); } } }, 120);
      };
      r.start();
    };
    this.listening = { stop, stream: mic.stream };
    ear = patience(mic.loudness, stop, true);
    handlers.onHint(`Listening... ${HOW_TO_STOP} Your browser turns speech into text; in Chrome the recording goes to Google to do it.`);
    this.state("listening", level);
    try {
      start();
    } catch (e) {
      ear.close();
      mic.close();
      this.endListening();
      handlers.onError("Listening could not start. Please try again.");
    }
  };

  // A recording, written down by the server.
  Voice.prototype.listenRecorded = async function (handlers) {
    const mic = await this.openMic();
    if (mic.problem) { handlers.onError(mic.problem); return; }
    const type = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/mp4", "audio/webm"].find(
      (t) => window.MediaRecorder.isTypeSupported && window.MediaRecorder.isTypeSupported(t)) || "";
    const recorder = new window.MediaRecorder(mic.stream, Object.assign({ audioBitsPerSecond: 32000 },
      type ? { mimeType: type } : {}));
    const parts = [];
    let why = "pressed";
    const stop = (reason) => {
      why = typeof reason === "string" ? reason : "pressed";
      if (recorder.state !== "inactive") recorder.stop();
    };
    const ear = patience(mic.loudness, stop);
    this.listening = { stop, stream: mic.stream };
    handlers.onHint(this.info.stt === "whisper" ? `Listening on this computer... ${HOW_TO_STOP}`
      : `Listening... ${HOW_TO_STOP} The recording goes to Groq to be written down; Emolé keeps no copy.`);
    this.state("listening", mic.level);
    recorder.ondataavailable = (e) => { if (e.data && e.data.size) parts.push(e.data); };
    recorder.onstop = async () => {
      ear.close();
      mic.close();
      this.endListening();
      if (why === "nothing") { handlers.onError(NOT_HEARD); return; }
      const blob = new Blob(parts, { type: (recorder.mimeType || type || "audio/webm").split(";")[0] });
      this.writing = true;
      this.state("writing");
      handlers.onHint("Writing down your words...");
      let text = "", problem = "";
      try {
        const res = await fetch("/api/voice/transcribe", {
          method: "POST", headers: { "Content-Type": blob.type }, body: blob });
        const body = await res.json().catch(() => ({}));
        if (res.ok) text = (body.text || "").trim();
        else {
          problem = body.detail || "I could not hear that clearly. Please try again.";
          if ((res.status === 429 || res.status === 503) && this.info.stt !== "whisper") {
            this.serverFull = true;                          // the browser's own is used from now on
            if (this.Recognition && !this.browserFailed) {
              problem = "Free listening is busy. Press the microphone again: your browser will listen instead.";
            }
          }
        }
      } catch (e) {
        problem = "The recording could not be sent. Check the connection and try again.";
      }
      this.writing = false;
      this.state("idle");
      if (text) handlers.onDone(text);
      else handlers.onError(problem || NOT_HEARD);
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
  window.EmoleVoice.envelope = envelope;           // for the voice test page and the checks
  window.EmoleVoice.readWav = readWav;
})();
