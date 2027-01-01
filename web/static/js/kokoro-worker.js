// kokoro-worker.js: her own voice, made inside the visitor's browser (decision E-165).
//
// The public demo has no Kokoro on the server. When a visitor presses "Load her voice", the
// page starts this worker. It downloads Kokoro-82M once from Hugging Face (pinned to one
// exact version, about 92 MB, then kept in the browser's cache) and turns each sentence
// into sound on the visitor's own device, off the page's main thread so the Earth keeps
// turning smoothly. The server is never asked to make audio.
//
// Her name is said from its approved sounds, exactly as the server does it (web/voice.py,
// E-156): the sentence is cut at every "Emolé", the pieces are turned into sounds by eSpeak
// NG (phonemizer.js), and the name's sounds go in between.
//
// Messages in:  {type: "load", model, revision, dtype, voice}
//               {type: "speak", id, text, voice, name}     name = her name's sounds
// Messages out: {type: "progress", loaded, total}  {type: "ready"}
//               {type: "audio", id, samples, rate}  {type: "error", id?, message}
import { AutoTokenizer, StyleTextToSpeech2Model, Tensor, env } from "/static/vendor/transformers.min.js";
import { phonemize } from "/static/vendor/phonemizer.js";

env.allowLocalModels = false;                        // only the pinned copy on Hugging Face
env.useBrowserCache = true;                          // downloaded once, then from the cache
env.backends.onnx.wasm.wasmPaths = "/static/vendor/";  // the engine is served by this site

const STYLE = 256;                                   // numbers per voice style
const NAME = /\b(Emol[eé])('s)?(?![\w])/g;
const PUNCT = /(\s*[;:,.!?¡¿\u2014…"«»“”(){}[\]]+\s*)+/g;
let model = null, tokenizer = null, settings = null;
const voices = new Map();

// ------------------------------------------------------------------ loading
async function load(msg) {
  settings = msg;
  const files = new Map();                           // file -> [loaded, total]
  const progress = (p) => {
    if (p.status !== "progress" || !p.total) return;
    files.set(p.file, [p.loaded, p.total]);
    let loaded = 0, total = 0;
    for (const [l, t] of files.values()) { loaded += l; total += t; }
    self.postMessage({ type: "progress", loaded, total });
  };
  const options = { revision: msg.revision, progress_callback: progress };
  [model, tokenizer] = await Promise.all([
    StyleTextToSpeech2Model.from_pretrained(msg.model, { ...options, dtype: msg.dtype, device: "wasm" }),
    AutoTokenizer.from_pretrained(msg.model, options),
  ]);
  await voice(msg.voice);
  // How fast is this device? One short sentence to warm up (the first is always slow), then one
  // to measure: seconds of work for each second of speech (Step 6, E-190).
  await make("Hello there.", msg.voice, "");
  const began = performance.now();
  const { waveform } = await make("Here is what the figures show for this country.", msg.voice, "");
  const pace = (performance.now() - began) / 1000 / (waveform.data.length / 24000);
  self.postMessage({ type: "ready", pace });
}

// One voice's styles (510 x 256 numbers), from the same pinned version, kept in the cache.
async function voice(name) {
  if (!/^[ab][fm]_[a-z]+$/.test(name)) throw new Error("Unknown voice");
  if (voices.has(name)) return voices.get(name);
  const url = `https://huggingface.co/${settings.model}/resolve/${settings.revision}/voices/${name}.bin`;
  let buffer = null, cache = null;
  try {
    cache = await caches.open("emole-voice");
    const hit = await cache.match(url);
    if (hit) buffer = await hit.arrayBuffer();
  } catch (e) { cache = null; }
  if (!buffer) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Voice download failed (${res.status})`);
    buffer = await res.arrayBuffer();
    if (cache) { try { await cache.put(url, new Response(buffer.slice(0))); } catch (e) { /* no room */ } }
  }
  const styles = new Float32Array(buffer);
  if (styles.length % STYLE !== 0) throw new Error("The voice file is not complete");
  voices.set(name, styles);
  return styles;
}

// ------------------------------------------------------------------ words to sounds
// The same steps kokoro-js takes, without its number rewriting: the page's text is already
// written for speaking (web/speech_text.py), so "2023" is already "twenty twenty-three".
async function toSounds(text, lang) {
  let out = "", last = 0;
  for (const m of text.matchAll(PUNCT)) {
    if (m.index > last) out += (await phonemize(text.slice(last, m.index), lang)).join(" ");
    out += m[0];
    last = m.index + m[0].length;
  }
  if (last < text.length) out += (await phonemize(text.slice(last), lang)).join(" ");
  out = out.replace(/ʲ/g, "j").replace(/r/g, "ɹ").replace(/x/g, "k").replace(/ɬ/g, "l")
    .replace(/(?<=[a-zɹː])(?=hˈʌndɹɪd)/g, " ").replace(/ z(?=[;:,.!?¡¿\u2014…"«»“” ]|$)/g, "z");
  if (lang === "en-us") out = out.replace(/(?<=nˈaɪn)ti(?!ː)/g, "di");
  return out.trim();
}

async function withName(text, lang, name) {
  const parts = [];
  let last = 0;
  for (const m of text.matchAll(NAME)) {
    const before = text.slice(last, m.index).trim();
    if (before) parts.push(await toSounds(before, lang));
    parts.push(name + (m[2] ? "z" : ""));
    last = m.index + m[0].length;
  }
  const rest = text.slice(last).trim();
  if (rest) parts.push(await toSounds(rest, lang));
  return parts.filter((p) => p && p.trim()).join(" ");
}

// ------------------------------------------------------------------ speaking
async function make(text, voiceName, herName) {
  const name = voiceName || settings.voice;
  const lang = name.startsWith("b") ? "en" : "en-us";      // bf_ voices are British
  const sounds = await withName(text, lang, herName || "");
  const { input_ids } = tokenizer(sounds, { truncation: true });
  const styles = await voice(name);
  const length = Math.min(Math.max(input_ids.dims.at(-1) - 2, 0), 509);
  const style = styles.slice(length * STYLE, length * STYLE + STYLE);
  return model({
    input_ids,
    style: new Tensor("float32", style, [1, STYLE]),
    speed: new Tensor("float32", [1], [1]),
  });
}

async function speak(msg) {
  const { waveform } = await make(msg.text, msg.voice, msg.name);
  const samples = new Float32Array(waveform.data);
  self.postMessage({ type: "audio", id: msg.id, samples, rate: 24000 }, [samples.buffer]);
}

let queue = Promise.resolve();                       // one job at a time, in order
self.onmessage = (event) => {
  const msg = event.data || {};
  queue = queue.then(async () => {
    try {
      if (msg.type === "load") await load(msg);
      else if (msg.type === "speak") await speak(msg);
    } catch (e) {
      self.postMessage({ type: "error", id: msg.id, message: String((e && e.message) || e) });
    }
  });
};
