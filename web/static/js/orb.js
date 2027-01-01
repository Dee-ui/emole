// orb.js: Emolé's orb, the Earth seen from space in green and gold (decisions E-114 to E-118).
//
// WHAT IT DRAWS
// A small program on the graphics chip (a WebGL "shader") paints every pixel of a canvas.
// For a pixel inside the globe it works out which point of the Earth is there, looks up
// that point's colour in two flat maps made by scripts/make_earth_textures.py, and lights
// it: gold sunlight from the top left that stays fixed while the Earth turns, a soft night
// side, a sun glint on the seas, a faint clear-coat gloss, a thin mint rim and Africa's
// gold coastline glow. Outside the globe it paints the atmosphere glow and the state rings.
// The soft sun flare on the top-left edge is a page element over the canvas (options.sun),
// as on the design boards, so it also sits on the still picture.
// With the spin at zero it gives exactly the picture in earth_still.webp (same formulas).
//
// HOW IT MOVES
//   spin       west to east, one full turn every TURN_SECONDS, continuously, the same on
//              every page, together with the breathing (decision E-118)
//   idle       slow, natural breathing (3.9 to 4.9 seconds a breath, as in the earlier build)
//   listening  sage ripples follow the live microphone level (Step 4 group 3 feeds the level)
//   thinking   a gold arc races round the rim
//   speaking   pulses with her voice, with gold rings spreading out
//   touch      orb.poke(x, y): a gold ripple spreads from where it was touched
// Every state keeps the Earth turning. Changes melt across instead of jumping.
//
// WHEN THE FULL ORB CANNOT RUN
//   - Before the maps have loaded, the still picture (an <img> under the canvas) shows the
//     resting view, so nothing pops in.
//   - Reduced motion: the Earth stops on the Africa view; no breathing, no moving rings.
//     The states still show, as a steady glow in their colour.
//   - No WebGL: the still picture stays, and a plain 2D canvas draws the state rings round it.
//   - A slow computer: if frames take too long, fewer pixels are drawn. A hidden tab draws nothing.
(function () {
  "use strict";

  // THE one setting for the spin (decision E-118). The owner tried 6, 10, 12, 14 and 15 seconds
  // on the design canvas and set 16 for the build on 24 December 2026.
  const TURN_SECONDS = 16;

  const STATES = {
    // breath: how much the globe grows on an in-breath; energy: halo strength;
    // ripple: sage listening waves; think: the gold arc; speak: the gold rings; react: level follow
    idle:      { breath: 0.022, energy: 0.35, ripple: 0.0, think: 0.0, speak: 0.0, react: 0.0, arc: 1.0 },
    listening: { breath: 0.012, energy: 0.55, ripple: 1.0, think: 0.0, speak: 0.0, react: 0.9, arc: 1.0 },
    thinking:  { breath: 0.014, energy: 0.70, ripple: 0.0, think: 1.0, speak: 0.0, react: 0.0, arc: 1.9 },
    speaking:  { breath: 0.012, energy: 0.65, ripple: 0.0, think: 0.0, speak: 1.0, react: 1.0, arc: 1.0 },
  };
  const MAX_TAPS = 4;            // touch ripples that can travel at once
  const TAP_LIFE = 2.2;          // seconds a ripple lasts
  const TAP_SPEED = 0.62;        // how fast a ripple spreads (share of the canvas per second)
  const STILL_SHARE = 0.40;      // the globe's radius in the still pictures (make_earth_textures.py)
  // A phone gets half-size maps and fewer pixels: on its small screen they look the same, and
  // the page opens sooner (Step 6, E-189).
  const PHONE = window.matchMedia("(pointer: coarse) and (max-width: 820px)").matches;
  const SIZE = PHONE ? "?size=1024" : "";
  const MAPS = { albedo: "/static/img/earth/earth_albedo.png" + SIZE, masks: "/static/img/earth/earth_masks.png" + SIZE };

  const VERT = "attribute vec2 aPos; void main() { gl_Position = vec4(aPos, 0.0, 1.0); }";

  function fragment(lodExt) {
    return `${lodExt ? "#extension GL_EXT_shader_texture_lod : enable\n" : ""}
    precision highp float;
    uniform vec2  uRes;
    uniform float uTime, uRadius, uBreath, uSpin, uArcPos, uEnergy, uLevel, uRipple, uThink, uSpeak, uReduced;
    uniform vec4  uTaps[${MAX_TAPS}];
    uniform sampler2D uAlbedo, uMasks;

    const float PI = 3.14159265;
    const float TILT = 0.15707963;          // camera tilted 9 degrees north (E-115)
    const float REST = 0.24434609;          // resting view centred on 14 degrees east (E-115)
    const vec3 SUN = vec3(-0.62, 0.48, 0.62);
    const vec3 NIGHT = vec3(0.0235, 0.0902, 0.0588);   // #06170F
    const vec3 CLOUD = vec3(0.953, 0.976, 0.945);      // #F3F9F1
    const vec3 GLINT = vec3(1.0, 0.914, 0.690);        // #FFE9B0
    const vec3 GLOSS = vec3(1.0, 0.965, 0.863);        // #FFF6DC
    const vec3 AFRICA = vec3(0.957, 0.824, 0.486);     // #F4D27C
    const vec3 RIM = vec3(0.749, 0.941, 0.812);        // #BFF0CF
    const vec3 MINT = vec3(0.498, 0.839, 0.627);       // #7FD6A0
    const vec3 WARM = vec3(0.949, 0.824, 0.478);       // #F2D27A
    const vec3 GOLD = vec3(0.953, 0.839, 0.494);       // #F3D67E
    const vec3 SAGE = vec3(0.663, 0.780, 0.698);       // #A9C7B2

    // Sampling a map. The globe is small on screen and the maps are 2048 pixels wide, so far
    // more map pixels fall on each screen pixel near the edge than in the middle; without
    // care the coastlines shimmer as the Earth turns. With the texture-detail extension the
    // shader picks the right blur level from the globe's own shape (lod). The usual way, from
    // neighbouring pixels, would draw a thin seam where the map's left and right edges meet.
    vec4 tex(sampler2D map, vec2 uv, float lod) {
      ${lodExt ? "return texture2DLodEXT(map, uv, lod);" : "return texture2D(map, uv);"}
    }

    // ---- water ripples (the Step 4 close-out, decision E-171). A ring drawn as a perfect thin
    // circle looked plain; these waves behave like water instead: a sharp front with softer
    // crests trailing behind it, a front that wobbles a little as it travels, and a
    // brightness that shimmers unevenly round its edge.
    // Whole-number arithmetic, which every graphics card works out exactly. The usual
    // fract(sin(...)) trick is rounded differently on some cards, and the waves then showed
    // small hard-edged breaks (the owner's screenshot, 29 Dec 2026; E-181).
    float mix289(float x) { return mod((x * 34.0 + 1.0) * x, 289.0); }
    float hash(vec2 q) { q = mod(q, 289.0); return mix289(mix289(q.x) + q.y) / 289.0; }
    float noise(vec2 q) {                     // smooth value noise, 0 to 1
      vec2 i = floor(q), f = fract(q);
      vec2 w = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), w.x),
                 mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), w.x), w.y);
    }
    // d: how far behind the wave's front a point is (negative: the wave has not reached it).
    // k: crests per unit; decay: how fast the trailing crests fade.
    float wake(float d, float k, float decay) {
      if (d < 0.0) return exp(-pow(d * k * 3.2, 2.0));                 // the soft leading edge
      float crests = pow(0.5 + 0.5 * cos(d * k * 6.2831853), 2.0);     // ripples behind it
      return (0.72 * crests + 0.28) * exp(-d * decay);                 // on a gentle swell
    }
    // One soft swell: a gentle leading edge and a longer tail, with nothing behind it.
    float swell(float d, float width) {
      return d < 0.0 ? exp(-pow(d / width, 2.0)) : exp(-pow(d / (width * 1.9), 2.0));
    }
    float wavy(vec2 q) { return 0.65 * noise(q) + 0.35 * noise(q * 2.3 + 11.0); }   // two scales

    void main() {
      float S = min(uRes.x, uRes.y);
      vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / S;

      // Touch ripples: a gold wave spreads from each touch, like a drop on still water.
      float tapRing = 0.0;
      for (int i = 0; i < ${MAX_TAPS}; i++) {
        vec4 t = uTaps[i];
        if (t.w <= 0.0) continue;
        vec2 away = p - t.xy;
        float dist = length(away);
        vec2 dir = away / max(dist, 1e-4);
        float front = t.z * ${TAP_SPEED.toFixed(2)} + 0.012 * (noise(dir * 2.6 + t.z * 1.7) - 0.5);
        float fade = t.w * exp(-t.z * 1.4) * smoothstep(0.0, 0.06, t.z);
        tapRing += wake(front - dist, 24.0, 22.0) * (0.6 + 0.8 * noise(dir * 4.0 - t.z)) * fade;
      }

      float R = uRadius * (1.0 + uBreath + uLevel * 0.06);
      float pxR = R * S;
      vec2 s = p / R;
      float r2 = dot(s, s);
      float rr = sqrt(r2);
      vec3 L = normalize(SUN);

      // ---- the globe (the same formulas as render_still in make_earth_textures.py)
      vec3 col = vec3(0.0);
      float alpha = clamp((1.0 - rr) * pxR * 1.2, 0.0, 1.0);
      if (alpha > 0.0) {
        float z = sqrt(max(1.0 - r2, 0.0));
        float lat = asin(clamp(z * sin(TILT) + s.y * cos(TILT), -1.0, 1.0));
        // West to east: the longitude facing us falls as time passes, so the continents move right.
        float lon = REST - uSpin + atan(s.x, z * cos(TILT) - s.y * sin(TILT));
        vec2 uv = vec2(fract(lon / (2.0 * PI) + 0.5), 0.5 - lat / PI);
        // Map pixels per screen pixel: 326 map pixels per radian (2048 / 2 pi), squeezed
        // towards the edge (z) and towards the poles (cos lat).
        float lod = log2(326.0 / (pxR * sqrt(max(z, 0.05) * max(cos(lat), 0.05)))) - 0.25;
        vec3 A = tex(uAlbedo, uv, lod).rgb;
        vec3 M = tex(uMasks, uv, lod).rgb;     // r = clouds, g = Africa glow, b = open sea
        float C = M.r, E = M.g, O = M.b;
        float day = pow(clamp((s.x * L.x + s.y * L.y + z * L.z + 0.12) / 0.6, 0.0, 1.0), 1.3);
        col = A * (0.07 + 1.08 * day) + NIGHT * (1.0 - day) * 0.6;
        col = mix(col, CLOUD * (0.18 + 0.95 * day), C);
        vec3 H = normalize(L + vec3(0.0, 0.0, 1.0));
        float nh = clamp(s.x * H.x + s.y * H.y + z * H.z, 0.0, 1.0);
        col += GLINT * (pow(nh, 70.0) * O * (1.0 - C) * day * 0.9);                 // sun glint on the sea
        col += GLOSS * ((pow(nh, 22.0) * 0.16 + pow(nh, 240.0) * 0.55) * day);      // a tint of gloss (E-117)
        col += AFRICA * (E * (0.35 + 0.65 * day) * (1.0 - 0.6 * C));                // Africa's glow (E-116)
        col = mix(col, RIM * (0.35 + 0.9 * day), clamp(pow(1.0 - z, 3.2), 0.0, 1.0));
        col = clamp(col, 0.0, 1.0) * (1.0 + 0.10 * uLevel);
      }

      // ---- the atmosphere glow: mint, warming to gold on the sun side
      float sunside = clamp((s.x * L.x + s.y * L.y) / max(rr, 1e-3) * 0.5 + 0.5, 0.0, 1.0);
      float halo = exp(-max(rr - 1.0, 0.0) * 22.0) * (0.25 + 0.75 * sunside) * step(0.995, rr);
      halo *= 0.85 + 0.45 * uEnergy;
      vec3 hcol = mix(MINT, WARM, sunside * sunside);
      vec3 rgb = col * alpha + hcol * halo * (1.0 - alpha);
      float a = clamp(alpha + halo * 0.85 * (1.0 - alpha), 0.0, 1.0);

      // ---- the state rings, outside the globe
      float o = max(rr - 1.0, 0.0);
      float out1 = step(1.0, rr);
      float near = exp(-o * 1.6);
      vec2 dir = s / max(rr, 1e-4);           // which way round the globe this point lies
      // listening: sage waves drawn in, their fronts bending with the microphone level
      // (a steady glow with reduced motion)
      float bend = 0.09 * (wavy(dir * 1.7 + vec2(uTime * 0.27, 0.0)) - 0.5) * (0.6 + 1.2 * uLevel);
      float train = pow(0.5 + 0.5 * sin((rr + bend - uTime * 0.42) * 12.0), 3.0);
      float sheen = 0.15 + 1.25 * pow(wavy(dir * 2.8 + vec2(-uTime * 0.35, 5.0)), 1.6);
      float wave = mix(train * sheen, 0.55, uReduced);
      float border = 1.0 - smoothstep(0.43, 0.5, length(p));      // gone before the box's edge
      float rip = border * out1 * uRipple * wave * exp(-o * 3.0) * (0.25 + 1.2 * uLevel);
      // thinking: a gold arc racing round the rim (a whole faint ring with reduced motion)
      float ang = atan(s.y, s.x);
      float arcA = mod(ang - uArcPos, 6.2831853);
      float arcShape = mix(smoothstep(0.9, 0.0, arcA), 0.45, uReduced);
      float arc = arcShape * exp(-pow((rr - 1.035) * pxR / 2.6, 2.0)) * uThink;
      // speaking: gold waves spreading out with her voice, two at a time and far apart (about
      // half the globe's radius), each ONE soft swell that bends and shimmers as it goes. The
      // first version had three waves with small crests behind each, which looked like a
      // stack of rings (the owner, 29 Dec 2026; E-181). A steady glow with reduced motion.
      float waves = 0.0;
      for (int i = 0; i < 2; i++) {
        float age = fract(uTime / 4.4 + float(i) / 2.0);
        float wobble = (wavy(dir * 1.6 + vec2(uTime * 0.3, float(i) * 7.3)) - 0.5) * (0.04 + 0.12 * age);
        float front = 1.02 + age * 1.05 + wobble * (0.7 + uLevel);
        float glint = 0.15 + 1.3 * pow(wavy(dir * 3.0 + vec2(-uTime * 0.45, float(i) * 3.1)), 1.5);
        float life = pow(1.0 - age, 1.4) * smoothstep(0.0, 0.08, age);
        waves += swell(front - rr, 0.05 + 0.05 * age) * glint * life;
      }
      float steady = exp(-pow((rr - 1.10) * pxR / 3.0, 2.0)) * 0.6;
      float rings = mix(waves * out1 * border, steady, uReduced) * uSpeak * (0.55 + 0.8 * uLevel);
      float touch = tapRing * near;

      rgb += SAGE * rip * 0.85 + GOLD * arc * 1.5 + GOLD * rings * 0.9 + AFRICA * touch * 1.1;
      a = clamp(a + rip * 0.55 + arc * 0.9 + rings * 0.6 + touch * 0.6, 0.0, 1.0);
      gl_FragColor = vec4(min(rgb, vec3(1.0)), a);
    }`;
  }

  // ---------------------------------------------------------------- breathing
  // In 40%, hold 8%, out 52%; each breath lasts 3.9 to 4.9 seconds, like a calm resting rate.
  class Breath {
    constructor() { this.phase = 0; this.period = 4.4; }
    step(dt) {
      this.phase += dt / this.period;
      if (this.phase >= 1) { this.phase -= 1; this.period = 3.9 + Math.random() * 1.0; }
      const x = this.phase;
      if (x < 0.40) return 0.5 - 0.5 * Math.cos(Math.PI * x / 0.40);
      if (x < 0.48) return 1;
      return 0.5 + 0.5 * Math.cos(Math.PI * (x - 0.48) / 0.52);
    }
  }

  function loadImage(src) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.decoding = "async";
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error("Could not load " + src));
      img.src = src;
    });
  }

  // Runs something heavy once the page is on the screen and the browser has a quiet moment.
  function whenQuiet(start) {
    const soon = () => (window.requestIdleCallback ? window.requestIdleCallback(start, { timeout: 1200 })
      : setTimeout(start, 200));
    if (document.readyState === "complete") soon();
    else window.addEventListener("load", soon, { once: true });
  }

  class Orb {
    // canvas: where to draw. options.radius: the globe's radius as a share of the canvas's
    // shorter side (a number, or a function (width, height) => share). options.still: the
    // still <img> under the canvas, kept the same size as the globe; options.sun: the flare
    // element, sized the same way. options.onTouch: called
    // after a touch (the chat page stops her voice with it in group 3).
    constructor(canvas, options = {}) {
      this.canvas = canvas;
      this.options = options;
      this.radiusOption = options.radius || 0.33;
      this.still = options.still || null;
      this.state = "idle";
      this.cur = { ...STATES.idle };
      this.level = 0;
      this.levelSource = null;
      this.breath = new Breath();
      this.t = 0;
      this.spin = 0;                                  // starts on the Africa view, like the still
      this.arcPos = 0;
      this.taps = [];
      this.tapData = new Float32Array(MAX_TAPS * 4);
      this.last = performance.now();
      this.quality = 1;
      this.slow = 0;
      this.kick = 0;
      this.ready = false;
      const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
      this.reduced = motion.matches;
      if (motion.addEventListener) motion.addEventListener("change", (e) => { this.reduced = e.matches; });
      this.gl = null;
      this.mode = "still";                            // until wake(): the still picture only
      this.resize();
      new ResizeObserver(() => this.resize()).observe(canvas);
      canvas.addEventListener("pointerdown", (e) => {
        this.poke(e.clientX, e.clientY);
        if (this.options.onTouch) this.options.onTouch();
      });
      // Building the shader and the maps can hold a phone up for a second or more, so there the
      // words and buttons come first. The still Earth is on the screen from the first instant.
      if (PHONE) whenQuiet(() => this.wake()); else this.wake();
      requestAnimationFrame((now) => this.frame(now));
    }

    wake() {
      this.gl = this.initGL();
      if (!this.gl) {
        this.ctx = this.canvas.getContext("2d");
        this.mode = "2d";
        this.resize();
        return;
      }
      this.mode = "webgl";
      Promise.all([loadImage(MAPS.albedo), loadImage(MAPS.masks)])
        .then(([albedo, masks]) => { this.upload(albedo, masks); })
        .catch(() => this.fallTo2D());
    }

    setState(name, levelSource = null) {
      if (!STATES[name]) return;
      this.state = name;
      this.levelSource = levelSource;
    }

    poke(clientX, clientY) {
      if (this.reduced) return;                       // a spreading ripple is motion
      const rect = this.canvas.getBoundingClientRect();
      const size = Math.min(rect.width, rect.height) || 1;
      let x = 0, y = 0;
      if (clientX !== undefined && clientY !== undefined) {
        x = (clientX - rect.left - rect.width / 2) / size;
        y = (rect.height / 2 - (clientY - rect.top)) / size;     // the shader counts y upwards
      }
      this.taps.push({ x, y, age: 0 });
      if (this.taps.length > MAX_TAPS) this.taps.shift();
    }

    initGL() {
      let gl = null;
      try {
        gl = this.canvas.getContext("webgl", { premultipliedAlpha: true, alpha: true, antialias: false });
      } catch (e) { gl = null; }
      if (!gl) return null;
      const lodExt = !!gl.getExtension("EXT_shader_texture_lod");
      const make = (type, src) => {
        const sh = gl.createShader(type);
        gl.shaderSource(sh, src);
        gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) { console.warn(gl.getShaderInfoLog(sh)); return null; }
        return sh;
      };
      const vs = make(gl.VERTEX_SHADER, VERT), fs = make(gl.FRAGMENT_SHADER, fragment(lodExt));
      if (!vs || !fs) return null;
      const prog = gl.createProgram();
      gl.attachShader(prog, vs);
      gl.attachShader(prog, fs);
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
      gl.useProgram(prog);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(prog, "aPos");
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      this.u = {};
      for (const name of ["uRes", "uTime", "uRadius", "uBreath", "uSpin", "uArcPos", "uEnergy", "uLevel",
        "uRipple", "uThink", "uSpeak", "uReduced", "uTaps", "uAlbedo", "uMasks"]) {
        this.u[name] = gl.getUniformLocation(prog, name);
      }
      this.mipmaps = lodExt;                           // blur levels only when the shader chooses them
      return gl;
    }

    upload(albedo, masks) {
      const gl = this.gl;
      const put = (img, unit) => {
        const t = gl.createTexture();
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
        gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);   // the maps' numbers, untouched
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);         // 2048 wide: a power of two
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        if (this.mipmaps) {
          gl.generateMipmap(gl.TEXTURE_2D);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        } else {
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        }
      };
      put(albedo, 0);
      put(masks, 1);
      gl.uniform1i(this.u.uAlbedo, 0);
      gl.uniform1i(this.u.uMasks, 1);
      this.ready = true;
      this.canvas.classList.add("orb-live");
      if (this.still) this.still.classList.add("orb-still-hidden");
    }

    fallTo2D() {
      // The maps could not load: keep the still picture and draw the rings in 2D on a new canvas.
      const fresh = this.canvas.cloneNode(false);
      this.canvas.replaceWith(fresh);
      this.canvas = fresh;
      this.gl = null;
      this.ctx = fresh.getContext("2d");
      this.mode = "2d";
      new ResizeObserver(() => this.resize()).observe(fresh);
      fresh.addEventListener("pointerdown", (e) => { this.poke(e.clientX, e.clientY); if (this.options.onTouch) this.options.onTouch(); });
      this.resize();
    }

    radiusShare() {
      const r = this.radiusOption;
      return typeof r === "function" ? r(this.cssW, this.cssH) : r;
    }

    resize() {
      const rect = this.canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, PHONE ? 1.5 : 2) * this.quality;
      this.cssW = Math.max(40, rect.width);
      this.cssH = Math.max(40, rect.height);
      this.canvas.width = Math.round(this.cssW * dpr);
      this.canvas.height = Math.round(this.cssH * dpr);
      if (this.ctx) this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      // The still globe exactly under the live one, and the sun flare (a page element, so it
      // shows on the still picture too) in the same box.
      const size = Math.min(this.cssW, this.cssH) * this.radiusShare() / STILL_SHARE;
      for (const node of [this.still, this.options.sun]) {
        if (node) node.style.width = node.style.height = size + "px";
      }
    }

    frame(now) {
      requestAnimationFrame((n) => this.frame(n));
      if (document.hidden) { this.last = now; return; }      // no work in a hidden tab
      let dt = Math.min((now - this.last) / 1000, 0.1);
      this.last = now;
      if (dt > 0.024) {                                      // keep the laptop cool
        if (++this.slow > 40 && this.quality > 0.5) { this.quality -= 0.25; this.slow = 0; this.resize(); }
      } else this.slow = Math.max(0, this.slow - 1);
      const still = this.reduced;
      this.t += still ? 0 : dt;

      const target = STATES[this.state];
      const ease = 1 - Math.pow(0.03, dt);
      for (const k in target) this.cur[k] += (target[k] - this.cur[k]) * ease;
      const raw = this.levelSource ? Math.max(0, Math.min(1, this.levelSource())) : 0;
      this.level += (raw - this.level) * (raw > this.level ? 0.45 : 0.1);   // rise fast, fall slowly
      const b = still ? 0 : this.breath.step(dt);
      // Spin added a little each frame: one full turn (2 pi) every TURN_SECONDS.
      if (!still) this.spin = (this.spin + (2 * Math.PI / TURN_SECONDS) * dt) % (2 * Math.PI);
      else this.spin = 0;                                      // reduced motion: rest on Africa
      if (!still) this.arcPos += 2.2 * this.cur.arc * dt;

      let kick = 0;
      for (const t of this.taps) { t.age += dt; kick += Math.exp(-t.age * 3.0); }
      this.taps = this.taps.filter((t) => t.age < TAP_LIFE);
      this.kick = Math.min(kick, 1.5);

      // A slow phone that already draws the fewest pixels draws every other frame.
      this.odd = !this.odd;
      if (PHONE && this.quality <= 0.5 && this.odd) return;
      if (this.gl) { if (this.ready) this.drawGL(b); }
      else if (this.ctx) this.draw2D(b);
    }

    drawGL(b) {
      const { gl, u, cur } = this;
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform2f(u.uRes, this.canvas.width, this.canvas.height);
      gl.uniform1f(u.uTime, this.t);
      gl.uniform1f(u.uRadius, this.radiusShare());
      gl.uniform1f(u.uBreath, cur.breath * b + 0.015 * this.kick);
      gl.uniform1f(u.uSpin, this.spin);
      gl.uniform1f(u.uArcPos, this.arcPos);
      gl.uniform1f(u.uEnergy, cur.energy + 0.25 * b + 0.45 * this.kick);
      gl.uniform1f(u.uLevel, this.level * cur.react);
      gl.uniform1f(u.uRipple, cur.ripple);
      gl.uniform1f(u.uThink, cur.think);
      gl.uniform1f(u.uSpeak, cur.speak);
      gl.uniform1f(u.uReduced, this.reduced ? 1 : 0);
      this.tapData.fill(0);
      this.taps.forEach((t, i) => this.tapData.set([t.x, t.y, t.age, 1.0], i * 4));
      gl.uniform4fv(u.uTaps, this.tapData);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }

    draw2D(b) {
      // No WebGL: the still picture sits under this canvas; draw only the state rings round it.
      const { ctx, cur } = this;
      const w = this.cssW, h = this.cssH, c = Math.min(w, h);
      const R = c * this.radiusShare() * (1 + cur.breath * b);
      ctx.clearRect(0, 0, w, h);
      const t = this.reduced ? 0 : this.t;
      const ring = (radius, colour, width) => {     // a gently wavy outline, like the WebGL waves
        ctx.strokeStyle = colour;
        ctx.lineWidth = width;
        ctx.beginPath();
        for (let i = 0; i <= 96; i++) {
          const a = (i / 96) * Math.PI * 2;
          const r = radius * (1 + 0.012 * Math.sin(5 * a + t * 1.3) + 0.008 * Math.sin(9 * a - t * 0.9));
          const x = w / 2 + r * Math.cos(a), y = h / 2 + r * Math.sin(a);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
      };
      if (cur.ripple > 0.05) ring(R * 1.08, `rgba(169,199,178,${0.6 * cur.ripple})`, 3);
      if (cur.speak > 0.05) {
        const k = this.reduced ? 0.2 : (this.t / 2.2) % 1;
        ring(R * (1.05 + k * 0.5), `rgba(243,214,126,${0.7 * cur.speak * (1 - k)})`, 2);
      }
      if (cur.think > 0.05) {
        ctx.strokeStyle = `rgba(243,214,126,${0.9 * cur.think})`;
        ctx.lineWidth = 3;
        ctx.beginPath();
        const start = this.reduced ? 0 : -this.arcPos;
        ctx.arc(w / 2, h / 2, R * 1.04, start, start + (this.reduced ? Math.PI * 2 : 1.1));
        ctx.stroke();
      }
      for (const t of this.taps) {
        ctx.strokeStyle = `rgba(244,210,124,${Math.max(0, 0.8 * Math.exp(-t.age * 1.4))})`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(w / 2 + t.x * c, h / 2 - t.y * c, t.age * TAP_SPEED * c, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }

  // Volume (0 to 1) of whatever flows through a Web Audio analyser (her voice, the microphone).
  window.levelFromAnalyser = function (analyser) {
    const buf = new Uint8Array(analyser.fftSize);
    return function () {
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
      return Math.min(1, Math.sqrt(sum / buf.length) * 4.5);
    };
  };

  Orb.TURN_SECONDS = TURN_SECONDS;
  window.Orb = Orb;
})();
