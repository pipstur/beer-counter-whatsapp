(() => {
  "use strict";

  const D = JSON.parse(document.getElementById("story-data").textContent);
  const P = D.personas;
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "Maj", "Jun", "Jul", "Avg", "Sep", "Okt", "Nov", "Dec"];
  const MONTHS_LOC = ["januaru", "februaru", "martu", "aprilu", "maju", "junu", "julu", "avgustu", "septembru", "oktobru", "novembru", "decembru"];
  const WEEKDAYS = ["Pon", "Uto", "Sre", "Čet", "Pet", "Sub", "Ned"];
  const WEEKDAYS_FULL = ["Ponedeljak", "Utorak", "Sreda", "Četvrtak", "Petak", "Subota", "Nedelja"];
  const FALLBACK_URL = "https://beer-counter-whatsapp.streamlit.app/wrapped";

  // ---------- formatting (Serbian: 38.598 and 3,2) ----------
  const fmt = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const dec = (x, d = 1) => {
    const [int, frac] = Number(x).toFixed(d).split(".");
    return frac ? `${fmt(+int)},${frac}` : fmt(+int);
  };
  const plural = (n, one, few, many) => {
    const n10 = n % 10, n100 = n % 100;
    if (n10 === 1 && n100 !== 11) return one;
    if (n10 >= 2 && n10 <= 4 && (n100 < 12 || n100 > 14)) return few;
    return many;
  };
  const piva = (n) => `${fmt(n)} ${plural(n, "pivo", "piva", "piva")}`;
  const dana = (n) => `${fmt(n)} ${plural(n, "dan", "dana", "dana")}`;
  const persona = (key) => P[key] || P.zen;

  // ---------- DOM helpers (text always goes in as text nodes) ----------
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "style") el.style.cssText = v;
      else if (k === "delay") el.style.setProperty("--d", `${v}s`);
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid == null || kid === false) continue;
      el.append(kid instanceof Node ? kid : String(kid));
    }
    return el;
  }
  const SVGNS = "http://www.w3.org/2000/svg";
  function s(tag, attrs, ...kids) {
    const el = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null) continue;
      if (k === "delay") el.style.setProperty("--d", `${v}s`);
      else if (k === "style") el.style.cssText += `;${v}`;
      else el.setAttribute(k, v);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid == null || kid === false) continue;
      el.append(kid instanceof Node ? kid : String(kid));
    }
    return el;
  }
  const kicker = (text, delay = 0) => h("div", { class: "kicker rise", delay }, text);
  const lead = (text, delay = 0) => h("div", { class: "lead rise", delay }, text);
  const body = (text, delay = 0) => h("div", { class: "body rise", delay }, text);
  const foot = (text, delay = 0) => h("div", { class: "foot rise", delay }, text);
  const title = (text, delay = 0, cls = "rise") => h("div", { class: `title ${cls}`, delay }, text);
  const pill = (text, delay = 0) => h("span", { class: "pill pop", delay }, text);
  // starts with the final value so .fit can size it; the count-up resets it to 0 on its first frame
  const count = (to, d = 0) => h("span", { class: "count", "data-to": to, "data-dec": d }, d ? dec(to, d) : fmt(to));

  function tile(emoji, value, label, sub, delay = 0, cls = "") {
    return h(
      "div",
      { class: `tile pop ${cls}`, delay },
      h("div", { class: "t-emoji" }, emoji),
      h("div", { class: "t-value" }, value),
      label ? h("div", { class: "t-label" }, label) : null,
      sub ? h("div", { class: "t-sub" }, sub) : null,
    );
  }

  // ---------- themes ----------
  const T = {
    stout: { bg: "radial-gradient(130% 85% at 50% 0%, #4A260B 0%, #1A0D04 55%, #0E0702 100%)", ink: "#FFE9B8", a1: "#F2A81D", a2: "#FF6A00" },
    amber: { bg: "linear-gradient(165deg, #FFCF40 0%, #FF9500 55%, #FF6200 100%)", ink: "#1F0F00", a1: "#FFF3C4", a2: "#FF2E7E" },
    pink: { bg: "linear-gradient(160deg, #FF2E7E 0%, #FF4F8B 55%, #FF8FA3 100%)", ink: "#1E0010", a1: "#FFE600", a2: "#5B21FF" },
    lime: { bg: "linear-gradient(160deg, #DBFF4A 0%, #8BE000 100%)", ink: "#0D1A00", a1: "#FF2E7E", a2: "#00B3FF" },
    violet: { bg: "linear-gradient(160deg, #4A14E8 0%, #7B2FFF 55%, #B23DFF 100%)", ink: "#F4EEFF", a1: "#D4FF3A", a2: "#FFB000" },
    cyan: { bg: "linear-gradient(160deg, #00E5FF 0%, #00B3FF 55%, #3D7BFF 100%)", ink: "#001A26", a1: "#FFE600", a2: "#FF2E7E" },
    foam: { bg: "linear-gradient(170deg, #FFFAEB 0%, #FFE6A8 100%)", ink: "#2A1600", a1: "#FF6A00", a2: "#7B2FFF" },
    night: { bg: "radial-gradient(130% 90% at 30% 5%, #33207A 0%, #0D0B2B 62%, #07061A 100%)", ink: "#ECE8FF", a1: "#FFD23F", a2: "#FF2E7E" },
    red: { bg: "linear-gradient(160deg, #FF2D20 0%, #FF5E3A 55%, #FF9F1C 100%)", ink: "#FFF8F0", a1: "#FFE600", a2: "#2B0A00" },
    black: { bg: "radial-gradient(100% 70% at 50% 45%, #2A1A08 0%, #050403 70%)", ink: "#FFFFFF", a1: "#F2A81D", a2: "#FF2E7E" },
  };
  function personaTheme(key) {
    const p = persona(key);
    return { bg: `linear-gradient(160deg, ${p.colors[0]} 0%, ${p.colors[1]} 100%)`, ink: p.ink, a1: "#FFFFFF", a2: p.colors[0] };
  }

  // ---------- slide factory ----------
  function slide(theme, kids, opts = {}) {
    const t = typeof theme === "string" ? T[theme] : theme;
    const el = h(
      "section",
      { class: "slide" },
      h("div", { class: "decor" }, h("div", { class: "blob b1" }), h("div", { class: "blob b2" }), h("div", { class: "blob b3" })),
      h("div", { class: "grain" }),
      h("div", { class: `content ${opts.align || ""}` }, kids),
    );
    el.style.setProperty("--bg", t.bg);
    el.style.setProperty("--ink", t.ink);
    el.style.setProperty("--a1", t.a1);
    el.style.setProperty("--a2", t.a2);
    el.style.setProperty("--btn-ink", t.btnInk || darkest(t));
    return { el, theme: t, dur: opts.dur || 7000, onShow: opts.onShow, final: !!opts.final };
  }
  function darkest(t) {
    // the button text sits on --ink, so use whichever theme color contrasts with it
    return luminance(t.ink) > 0.5 ? "#111111" : "#FFFFFF";
  }
  function luminance(hex) {
    const m = /^#?([0-9a-f]{6})$/i.exec(hex);
    if (!m) return 0.5;
    const n = parseInt(m[1], 16);
    return (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  }

  // ---------- effects ----------
  function animateNumber(el, to, d, delayMs) {
    const show = (v) => (el.textContent = d ? dec(v, d) : fmt(v));
    if (REDUCED) return show(to);
    const t0 = performance.now() + delayMs;
    const dur = 1500;
    const tick = (now) => {
      if (!el.isConnected) return;
      const p = Math.min(1, Math.max(0, (now - t0) / dur));
      show(to * (1 - Math.pow(1 - p, 4)));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  // delayed effects only fire if their slide is still on screen
  function later(el, ms, fn) {
    setTimeout(() => {
      if (el.isConnected && !el.classList.contains("leave")) fn();
    }, ms);
  }
  function runCounts(root) {
    root.querySelectorAll(".count").forEach((el) => {
      const delay = parseFloat(getComputedStyle(el).getPropertyValue("--d")) || 0;
      animateNumber(el, +el.dataset.to, +el.dataset.dec, delay * 1000 + 250);
    });
  }
  function fitText(root) {
    root.querySelectorAll(".fit").forEach((el) => {
      let size = parseFloat(getComputedStyle(el).fontSize);
      for (let i = 0; i < 30 && el.scrollWidth > el.clientWidth + 1 && size > 10; i++) {
        size *= 0.92;
        el.style.fontSize = `${size}px`;
      }
    });
  }
  function rain(el, emojis, n = 34) {
    if (REDUCED) return;
    const layer = h("div", { class: "rain" });
    for (let i = 0; i < n; i++) {
      const e = emojis[i % emojis.length];
      layer.append(
        h(
          "span",
          {
            style: `left:${Math.random() * 96}%;font-size:${5 + Math.random() * 7}cqw;` +
              `animation-delay:${(Math.random() * 2.8).toFixed(2)}s;animation-duration:${(2.6 + Math.random() * 2.6).toFixed(2)}s`,
          },
          e,
        ),
      );
    }
    el.append(layer);
  }
  function pour(el, level = 0.52) {
    const foam = h("div", { class: "foam" });
    for (let x = -4; x < 108; x += 5 + Math.random() * 5) {
      const size = 6 + Math.random() * 7;
      foam.append(
        h("span", {
          style: `left:${x}%;width:${size}cqw;height:${size}cqw;bottom:${Math.random() * 2}cqh;` +
            `animation-delay:${(Math.random() * 2).toFixed(2)}s`,
        }),
      );
    }
    const beer = h("div", { class: "beer" });
    if (!REDUCED) {
      for (let i = 0; i < 26; i++) {
        const size = 4 + Math.random() * 10;
        beer.append(
          h("span", {
            style: `left:${Math.random() * 100}%;width:${size}px;height:${size}px;` +
              `animation-duration:${(3 + Math.random() * 4).toFixed(2)}s;animation-delay:${(Math.random() * 4).toFixed(2)}s`,
          }),
        );
      }
    }
    const liquid = h("div", { class: "liquid", style: `--level:${level * 100}%` }, beer, foam);
    el.querySelector(".grain").after(liquid);
  }

  const fx = document.getElementById("fx");
  const fxc = fx.getContext("2d");
  let particles = [];
  let fxRunning = false;
  function confetti(colors, n = 150) {
    if (REDUCED) return;
    const r = fx.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    fx.width = r.width * dpr;
    fx.height = r.height * dpr;
    fxc.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (let i = 0; i < n; i++) {
      const fromLeft = i % 2 === 0;
      particles.push({
        x: fromLeft ? -10 : r.width + 10,
        y: r.height * (0.55 + Math.random() * 0.25),
        vx: (fromLeft ? 1 : -1) * (4 + Math.random() * 9),
        vy: -(9 + Math.random() * 11),
        w: 5 + Math.random() * 6,
        h: 8 + Math.random() * 9,
        rot: Math.random() * 6,
        vr: (Math.random() - 0.5) * 0.35,
        c: colors[i % colors.length],
        t: 0,
      });
    }
    if (!fxRunning) {
      fxRunning = true;
      requestAnimationFrame(fxLoop);
    }
  }
  function fxLoop() {
    const r = fx.getBoundingClientRect();
    fxc.clearRect(0, 0, r.width, r.height);
    particles = particles.filter((p) => p.y < r.height + 40 && p.t < 420);
    for (const p of particles) {
      if (!state.paused) {
        p.vy += 0.32;
        p.vx *= 0.985;
        p.x += p.vx;
        p.y += p.vy;
        p.rot += p.vr;
        p.t++;
      }
      fxc.save();
      fxc.translate(p.x, p.y);
      fxc.rotate(p.rot);
      fxc.fillStyle = p.c;
      fxc.fillRect(-p.w / 2, -p.h / 2, p.w, p.h * Math.abs(Math.cos(p.t * 0.12)) + 1);
      fxc.restore();
    }
    if (particles.length) requestAnimationFrame(fxLoop);
    else {
      fxRunning = false;
      fxc.clearRect(0, 0, r.width, r.height);
    }
  }
  const PARTY = ["#FFD23F", "#FF2E7E", "#00E5FF", "#D4FF3A", "#FFFFFF", "#7B2FFF", "#FF6A00"];

  // ---------- charts ----------
  function monthBars(values, best) {
    const max = Math.max(...values, 1);
    const W = 360, H = 220, base = 186, top = 26, bw = W / 12;
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart" });
    values.forEach((v, i) => {
      const hgt = Math.max(2, ((base - top) * v) / max);
      const x = i * bw + 4;
      const isBest = i === best;
      svg.append(
        s("rect", {
          x, y: base - hgt, width: bw - 8, height: hgt, rx: 5,
          style: `fill:${isBest ? "var(--a1)" : "currentColor"}`,
          "fill-opacity": isBest ? 1 : 0.78,
          class: "grow-y", delay: i * 0.06,
        }),
        s("text", { x: x + (bw - 8) / 2, y: base + 18, "text-anchor": "middle", "font-size": 11, "font-weight": 700, opacity: isBest ? 1 : 0.75 }, SHORT_MONTHS[i]),
      );
      if (isBest) {
        svg.append(
          s("text", {
            x: x + (bw - 8) / 2, y: base - hgt - 8, "text-anchor": "middle", "font-size": 13, "font-weight": 800,
            class: "fade", delay: 1,
          }, fmt(v)),
        );
      }
    });
    return svg;
  }

  function calendar(values, year) {
    // twelve mini month grids, like a wall calendar
    const nonzero = values.filter((v) => v > 0).sort((a, b) => a - b);
    const q = (p) => nonzero[Math.min(nonzero.length - 1, Math.floor(p * nonzero.length))] || 1;
    const cuts = [q(0.25), q(0.5), q(0.75), q(0.92)];
    const level = (v) => (v <= 0 ? 0 : 1 + cuts.filter((c) => v > c).length);
    const opacity = [0.12, 0.38, 0.58, 0.8, 1, 1];
    const peak = values.indexOf(Math.max(...values));
    const cell = 10, gap = 2.2, mw = 7 * (cell + gap), mh = 6 * (cell + gap) + 16;
    const svg = s("svg", { viewBox: `0 0 ${3 * mw + 2 * 14} ${4 * mh + 3 * 6}`, class: "chart" });
    let dayIndex = 0;
    for (let m = 0; m < 12; m++) {
      const ox = (m % 3) * (mw + 14);
      const oy = Math.floor(m / 3) * (mh + 6);
      const first = new Date(Date.UTC(year, m, 1));
      const offset = (first.getUTCDay() + 6) % 7;
      const days = new Date(Date.UTC(year, m + 1, 0)).getUTCDate();
      const g = s("g", { class: "fade", delay: m * 0.08 });
      g.append(s("text", { x: ox, y: oy + 10, "font-size": 10, "font-weight": 800, opacity: 0.85 }, SHORT_MONTHS[m]));
      for (let d = 0; d < days; d++, dayIndex++) {
        const pos = d + offset;
        const v = values[dayIndex] || 0;
        const lv = level(v);
        g.append(
          s("rect", {
            x: ox + (pos % 7) * (cell + gap),
            y: oy + 16 + Math.floor(pos / 7) * (cell + gap),
            width: cell, height: cell, rx: 2.4,
            style: `fill:${lv === 0 ? "currentColor" : "var(--a1)"}`,
            "fill-opacity": opacity[lv],
            stroke: dayIndex === peak ? "currentColor" : null,
            "stroke-width": dayIndex === peak ? 2 : null,
          }),
        );
      }
      svg.append(g);
    }
    return svg;
  }

  function wedge(c, a0, a1, ri, ro) {
    const p = (r, a) => `${(c + r * Math.cos(a)).toFixed(2)} ${(c + r * Math.sin(a)).toFixed(2)}`;
    return `M${p(ri, a0)}L${p(ro, a0)}A${ro} ${ro} 0 0 1 ${p(ro, a1)}L${p(ri, a1)}A${ri} ${ri} 0 0 0 ${p(ri, a0)}Z`;
  }
  function clock(values, groupValues, peakLabel, peakSub) {
    const c = 150, r0 = 52, r1 = 142;
    const max = Math.max(...values, 1);
    const peak = values.indexOf(Math.max(...values));
    const svg = s("svg", { viewBox: "-16 -16 332 332", class: "chart" });
    svg.append(
      s("circle", { cx: c, cy: c, r: r1, fill: "none", stroke: "currentColor", "stroke-opacity": 0.14 }),
      s("circle", { cx: c, cy: c, r: (r0 + r1) / 2, fill: "none", stroke: "currentColor", "stroke-opacity": 0.08 }),
      s("circle", { cx: c, cy: c, r: r0 - 4, fill: "none", stroke: "currentColor", "stroke-opacity": 0.22 }),
    );
    const step = (2 * Math.PI) / 24;
    values.forEach((v, hr) => {
      const a = hr * step - Math.PI / 2;
      const len = v > 0 ? Math.max(5, ((r1 - r0) * v) / max) : 2;
      svg.append(
        s("path", {
          d: wedge(c, a - step * 0.4, a + step * 0.4, r0, r0 + len),
          style: `fill:${hr === peak ? "var(--a1)" : "currentColor"}`,
          "fill-opacity": hr === peak ? 1 : 0.75,
          class: "grow-c", delay: hr * 0.035,
        }),
      );
    });
    if (groupValues) {
      const gmax = Math.max(...groupValues, 1);
      const pts = groupValues
        .map((v, hr) => {
          const a = hr * step - Math.PI / 2;
          const r = r0 + ((r1 - r0) * v) / gmax;
          return `${(c + r * Math.cos(a)).toFixed(1)},${(c + r * Math.sin(a)).toFixed(1)}`;
        })
        .join(" ");
      svg.append(
        s("polygon", {
          points: pts, fill: "none", style: "stroke:var(--a2)", "stroke-width": 2.2, "stroke-dasharray": "5 4",
          "stroke-linejoin": "round", class: "fade", delay: 1.2,
        }),
      );
    }
    [0, 6, 12, 18].forEach((hr) => {
      const a = hr * step - Math.PI / 2;
      const r = r1 + 9;
      svg.append(
        s("text", {
          x: c + r * Math.cos(a), y: c + r * Math.sin(a) + 3.5, "text-anchor": "middle", "font-size": 10,
          "font-weight": 800, opacity: 0.6,
        }, `${String(hr).padStart(2, "0")}`),
      );
    });
    return h(
      "div",
      { class: "clock-wrap pop", delay: 0.2 },
      svg,
      h("div", { class: "center-label" }, h("b", {}, peakLabel), h("small", {}, peakSub)),
    );
  }

  function radar(values) {
    const labels = Object.keys(values);
    const n = labels.length;
    const c = 150, R = 92;
    const at = (i, r) => {
      const a = (i / n) * 2 * Math.PI - Math.PI / 2;
      return [c + r * Math.cos(a), c + r * Math.sin(a)];
    };
    const svg = s("svg", { viewBox: "-30 0 360 300", class: "chart" });
    [0.25, 0.5, 0.75, 1].forEach((f) => {
      svg.append(
        s("polygon", {
          points: labels.map((_, i) => at(i, R * f).join(",")).join(" "),
          fill: "none", stroke: "currentColor", "stroke-opacity": f === 1 ? 0.35 : 0.15,
        }),
      );
    });
    labels.forEach((label, i) => {
      const [x, y] = at(i, R);
      const [lx, ly] = at(i, R + 20);
      const cos = Math.cos((i / n) * 2 * Math.PI - Math.PI / 2);
      svg.append(
        s("line", { x1: c, y1: c, x2: x, y2: y, stroke: "currentColor", "stroke-opacity": 0.15 }),
        s("text", {
          x: lx, y: ly + 4, "font-size": 12.5, "font-weight": 800,
          "text-anchor": Math.abs(cos) < 0.2 ? "middle" : cos > 0 ? "start" : "end",
        }, label),
      );
    });
    const pts = labels.map((l, i) => at(i, R * Math.max(0.06, values[l])).join(",")).join(" ");
    svg.append(
      s("polygon", {
        points: pts, fill: "currentColor", "fill-opacity": 0.35, stroke: "currentColor", "stroke-width": 3,
        "stroke-linejoin": "round", class: "grow-c", delay: 0.9,
      }),
    );
    return h("div", { class: "radar-wrap pop", delay: 0.7 }, svg);
  }

  function hbars(items, opts = {}) {
    // items: [{label, value, top}]
    const max = Math.max(...items.map((i) => i.value), 1);
    return h(
      "div",
      { class: `rows ${opts.tight ? "tight" : ""}` },
      items.map((item, i) =>
        h(
          "div",
          { class: `hrow ${opts.stack ? "stack" : ""} ${item.top ? "top" : ""} rise`, delay: (opts.delay || 0) + i * 0.07 },
          h("span", { class: "label" }, item.label),
          h("span", { class: "track" }, h("span", { class: "fill", style: `width:${(item.value / max) * 100}%`, delay: (opts.delay || 0) + i * 0.07 })),
          h("span", { class: "val" }, item.display != null ? item.display : fmt(item.value)),
        ),
      ),
    );
  }

  // ---------- sharing ----------
  function shareUrl() {
    let url;
    try {
      url = new URL(window.parent.location.href);
    } catch (e) {
      url = new URL(FALLBACK_URL);
    }
    if (D.mode === "user") url.searchParams.set("ko", D.user);
    else url.searchParams.delete("ko");
    return url.toString();
  }
  function toast(msg) {
    const t = h("div", { class: "toast" }, msg);
    story.append(t);
    setTimeout(() => t.remove(), 2300);
  }
  async function copyLink() {
    const url = shareUrl();
    try {
      await navigator.clipboard.writeText(url);
    } catch (e) {
      const ta = h("textarea", { style: "position:fixed;opacity:0" });
      ta.value = url;
      document.body.append(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    toast("Link kopiran! 🔗");
  }
  function fileName() {
    const who = D.mode === "user" ? D.user : "ekipa";
    const slug = who.normalize("NFKD").replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "").toLowerCase() || "pivopija";
    return `pivski-wrapped-${D.year}-${slug}.png`;
  }
  async function imageBlob() {
    const canvas = await drawShareImage();
    return new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  }
  async function saveImage() {
    toast("Pravim sliku... 🎨");
    const blob = await imageBlob();
    const a = h("a", { href: URL.createObjectURL(blob), download: fileName() });
    document.body.append(a);
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(a.href);
      a.remove();
    }, 1000);
  }
  function parentNavigator() {
    try {
      return window.parent.navigator;
    } catch (e) {
      return navigator;
    }
  }
  async function nativeShare() {
    const nav = parentNavigator();
    const blob = await imageBlob();
    const FileCtor = (() => {
      try {
        return window.parent.File;
      } catch (e) {
        return File;
      }
    })();
    const file = new FileCtor([blob], fileName(), { type: "image/png" });
    const data = { title: `Pivski Wrapped ${D.year}`, text: shareText(), url: shareUrl() };
    try {
      if (nav.canShare && nav.canShare({ files: [file] })) await nav.share({ ...data, files: [file] });
      else await nav.share(data);
    } catch (e) {
      if (e && e.name === "AbortError") return;
      copyLink();
    }
  }
  function shareText() {
    if (D.mode === "user") {
      const p = persona(D.persona.key);
      return `Moj Pivski Wrapped ${D.year}: ${piva(D.total)}, #${D.rank} u ekipi, ličnost: ${p.emoji} ${p.name}`;
    }
    return `Pivski Wrapped ${D.year}: ekipa je popila ${piva(D.total)}! 🍺`;
  }
  const canNativeShare = (() => {
    try {
      return matchMedia("(pointer: coarse)").matches && typeof parentNavigator().share === "function";
    } catch (e) {
      return false;
    }
  })();

  function summary() {
    if (D.mode === "user") {
      const p = persona(D.persona.key);
      return {
        name: D.user,
        emoji: p.emoji,
        type: `${p.name} · ${p.tagline}`,
        colors: p.colors,
        ink: p.ink,
        stats: [
          ["Piva", fmt(D.total)],
          ["Mesto", `#${D.rank} od ${fmt(D.of)}`],
          ["Najjači mesec", D.month_names[D.best_month]],
          ["Omiljeni sat", `${String(D.peak_hour).padStart(2, "0")}h`],
          ["Najduži niz", D.streak ? dana(D.streak.days) : "—"],
          ["Najjači dan", piva(D.peak_day.beers)],
        ],
      };
    }
    const crew = persona(D.crew_type);
    return {
      name: "Cela ekipa",
      emoji: "🍻",
      type: `${fmt(D.people)} pivopija · ekipa tipa ${crew.emoji} ${crew.name}`,
      colors: ["#FFCF40", "#FF6200"],
      ink: "#1F0F00",
      stats: [
        ["Piva", fmt(D.total)],
        ["Litara", fmt(D.perspective.liters)],
        ["Najjači mesec", D.month_names[D.best_month]],
        ["Najluđi dan", D.peak_day.date],
        ["Broj 1", D.top10[0].user],
        ["Pivski termin", `${D.slot.weekday}, ${D.slot.hour}h`],
      ],
    };
  }

  async function drawShareImage() {
    try {
      await Promise.all([
        document.fonts.load("900 120px Unbounded"),
        document.fonts.load("800 60px Unbounded"),
        document.fonts.load("700 44px Onest"),
      ]);
    } catch (e) {
      /* system fonts are fine */
    }
    const sum = summary();
    const W = 1080, H = 1920, PAD = 96;
    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const x = canvas.getContext("2d");
    const grad = x.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, sum.colors[0]);
    grad.addColorStop(1, sum.colors[1]);
    x.fillStyle = grad;
    x.fillRect(0, 0, W, H);
    const ink = sum.ink;
    const alpha = (a) => {
      x.globalAlpha = a;
    };

    x.fillStyle = ink;
    alpha(0.12);
    x.beginPath();
    x.arc(W - 60, 260, 330, 0, Math.PI * 2);
    x.fill();
    x.beginPath();
    x.arc(40, H - 420, 420, 0, Math.PI * 2);
    x.fill();
    alpha(1);

    x.textBaseline = "alphabetic";
    x.font = "800 40px Onest, sans-serif";
    if ("letterSpacing" in x) x.letterSpacing = "8px";
    x.fillText(`PIVSKI WRAPPED ${D.year}.`, PAD, 190);
    if ("letterSpacing" in x) x.letterSpacing = "0px";

    // name, shrunk to fit
    let size = 130;
    x.font = `900 ${size}px Unbounded, sans-serif`;
    while (x.measureText(sum.name).width > W - 2 * PAD && size > 54) {
      size -= 4;
      x.font = `900 ${size}px Unbounded, sans-serif`;
    }
    x.fillText(sum.name, PAD, 190 + 40 + size);

    let y = 190 + 40 + size + 90;
    x.font = "220px sans-serif";
    x.fillText(sum.emoji, PAD - 10, y + 200);
    x.font = "700 42px Onest, sans-serif";
    wrapText(x, sum.type, PAD + 270, y + 90, W - PAD * 2 - 270, 54, 3);

    y += 300;
    const cols = 2, gw = (W - 2 * PAD - 36) / cols, gh = 190, gap = 28;
    sum.stats.forEach(([label, value], i) => {
      const gx = PAD + (i % cols) * (gw + 36);
      const gy = y + Math.floor(i / cols) * (gh + gap);
      alpha(0.14);
      roundRect(x, gx, gy, gw, gh, 40);
      x.fill();
      alpha(0.75);
      x.font = "800 30px Onest, sans-serif";
      if ("letterSpacing" in x) x.letterSpacing = "4px";
      x.fillText(label.toUpperCase(), gx + 40, gy + 62);
      if ("letterSpacing" in x) x.letterSpacing = "0px";
      alpha(1);
      let vs = 64;
      x.font = `800 ${vs}px Unbounded, sans-serif`;
      while (x.measureText(value).width > gw - 80 && vs > 28) {
        vs -= 3;
        x.font = `800 ${vs}px Unbounded, sans-serif`;
      }
      x.fillText(value, gx + 40, gy + 146);
    });

    // the year as twelve bars in whatever room is left above the footer
    const chartTop = y + 3 * (gh + gap) + 40;
    const chartBottom = H - 230;
    if (chartBottom - chartTop > 150) {
      const months = D.months;
      const max = Math.max(...months, 1);
      const slot = (W - 2 * PAD) / 12;
      alpha(0.75);
      x.font = "800 30px Onest, sans-serif";
      if ("letterSpacing" in x) x.letterSpacing = "4px";
      x.fillText(D.mode === "user" ? "TVOJA GODINA" : "GODINA EKIPE", PAD, chartTop + 30);
      if ("letterSpacing" in x) x.letterSpacing = "0px";
      const barTop = chartTop + 60, barBottom = chartBottom - 40;
      months.forEach((v, i) => {
        const bh = Math.max(6, ((barBottom - barTop) * v) / max);
        alpha(i === D.best_month ? 1 : 0.45);
        roundRect(x, PAD + i * slot + 8, barBottom - bh, slot - 16, bh, Math.min(12, bh / 2));
        x.fill();
        alpha(0.7);
        x.font = "700 24px Onest, sans-serif";
        x.textAlign = "center";
        x.fillText(SHORT_MONTHS[i][0], PAD + i * slot + slot / 2, barBottom + 34);
        x.textAlign = "left";
      });
      alpha(1);
    }

    x.font = "700 38px Onest, sans-serif";
    alpha(0.85);
    x.fillText("🍺 Brojač Piva", PAD, H - 120);
    x.textAlign = "right";
    alpha(0.6);
    x.font = "600 30px Onest, sans-serif";
    x.fillText("vidimo se 2027. 🍻", W - PAD, H - 120);
    alpha(1);
    return canvas;
  }
  function roundRect(x, rx, ry, w, hh, r) {
    x.beginPath();
    x.moveTo(rx + r, ry);
    x.arcTo(rx + w, ry, rx + w, ry + hh, r);
    x.arcTo(rx + w, ry + hh, rx, ry + hh, r);
    x.arcTo(rx, ry + hh, rx, ry, r);
    x.arcTo(rx, ry, rx + w, ry, r);
    x.closePath();
  }
  function wrapText(x, text, tx, ty, maxW, lineH, maxLines) {
    const words = text.split(" ");
    let line = "";
    let lines = 0;
    for (const word of words) {
      const test = line ? `${line} ${word}` : word;
      if (x.measureText(test).width > maxW && line) {
        x.fillText(line, tx, ty + lines * lineH);
        lines++;
        line = word;
        if (lines >= maxLines) return;
      } else line = test;
    }
    if (line) x.fillText(line, tx, ty + lines * lineH);
  }

  function shareSlide(theme, heading) {
    const sum = summary();
    const card = h(
      "div",
      { class: "share-card pop", delay: 0.2 },
      h(
        "div",
        { class: "s-head" },
        h("div", { class: "s-emoji wobble" }, sum.emoji),
        h("div", { style: "min-width:0" }, h("div", { class: "s-name" }, sum.name), h("div", { class: "s-type" }, sum.type)),
      ),
      h(
        "div",
        { class: "s-grid" },
        sum.stats.map(([label, value]) =>
          h("div", {}, h("div", { class: "s-label" }, label), h("div", { class: "s-value" }, value)),
        ),
      ),
    );
    const actions = h(
      "div",
      { class: "actions rise", delay: 0.8 },
      h("button", { type: "button", onclick: saveImage }, "📥 Sačuvaj sliku"),
      h("button", { type: "button", onclick: copyLink }, "🔗 Kopiraj link"),
      canNativeShare ? h("button", { type: "button", class: "wide", onclick: nativeShare }, "📤 Podeli") : null,
      h("button", { type: "button", class: "ghost wide", onclick: () => show(0) }, "↺ Pogledaj ponovo"),
    );
    return slide(theme, [kicker(heading), card, actions], {
      final: true,
      onShow: () => confetti(PARTY, 120),
    });
  }

  // ---------- the group story ----------
  function groupSlides() {
    const g = D;
    const p = g.perspective;
    const r = g.rhythm;
    const out = [];

    out.push(() =>
      slide("stout", [
        kicker("Pivski Wrapped", 1.0),
        h("div", { class: "mega slam", delay: 1.3 }, `${g.year}.`),
        lead(`Godina u pivu. ${fmt(g.people)} pivopija, jedna grupa, nula kajanja.`, 1.9),
        h("div", { style: "flex:1" }),
        h("div", { class: "hint on-beer rise", delay: 2.6 }, "Dodirni desno za dalje →"),
      ], { align: "start", dur: 7000, onShow: (el) => pour(el, 0.46) }),
    );

    out.push(() =>
      slide("amber", [
        kicker("Ove godine ekipa je popila"),
        h("div", { class: "mega pop fit", delay: 0.2 }, count(g.total)),
        title(plural(g.total, "pivo", "piva", "piva"), 0.5),
        lead(`To je ${fmt(p.liters)} litara piva. 🍺`, 1.6),
        g.initial ? foot(`Uključujući ${piva(g.initial)} pre nego što je bot počeo da broji.`, 2.2) : null,
      ], { dur: 8000, onShow: (el) => rain(el, ["🍺", "🍻", "🍺"], 40) }),
    );

    out.push(() => {
      const tubs = Math.round(p.bathtubs);
      return slide("cyan", [
        kicker("Da stavimo to u perspektivu"),
        title(`${fmt(p.liters)} litara je otprilike...`, 0.15),
        h(
          "div",
          { class: "tiles" },
          tile("🛁", fmt(tubs), plural(tubs, "puna kada", "pune kade", "punih kada"), null, 0.5),
          tile("🥫", `${dec(p.cans_km)} km`, "naslaganih limenki", `${dec(p.kopaonik_x)}× viši od Kopaonika`, 0.75),
          tile("🥧", fmt(p.bureks), plural(p.bureks, "burek", "bureka", "bureka"), "u kalorijama", 1.0),
          tile("💸", `${fmt(p.eur)} €`, `${fmt(p.rsd)} dinara`, "plaćeno sa ljubavlju", 1.25),
        ),
        foot("Pivo = 0,5 l, ~200 din, ~215 kcal. Plus-minus jedna gajba.", 1.8),
      ], { dur: 9500 });
    });

    out.push(() => {
      const mins = Math.round(r.minutes_per_beer);
      return slide("pink", [
        kicker("Ritam ekipe"),
        lead("Svakih", 0.1),
        h("div", { class: "mega pop", delay: 0.3 }, count(mins)),
        title(`${plural(mins, "minut", "minuta", "minuta")} neko iz ekipe otvori pivo.`, 0.6),
        h(
          "div",
          { class: "tiles" },
          tile("📆", fmt(r.active_days), `od ${r.days_in_year} dana sa bar jednim pivom`, null, 1.1),
          tile("🏜️", `${r.gap_hours} h`, "najduža suša", `${r.gap_from} → ${r.gap_to}`, 1.35),
        ),
        foot(`Prosečan dan: ${piva(r.per_day)}. Ekipa je suša izdržala. Jedva.`, 1.9),
      ], { dur: 8500 });
    });

    out.push(() => {
      const best = g.best_month, worst = g.worst_month;
      return slide("violet", [
        kicker("Mesec po mesec"),
        title(`${g.month_names[best]} je bio najjači.`, 0.1),
        h("div", { class: "rise", delay: 0.3 }, monthBars(g.months, best)),
        lead(`${piva(g.months[best])} u jednom mesecu.`, 1.3),
        foot(`${g.month_names[worst]}? ${piva(g.months[worst])}. Da ga ne pominjemo.`, 1.8),
      ], { dur: 8500 });
    });

    out.push(() =>
      slide("night", [
        kicker("Cela godina, dan po dan"),
        h("div", { class: "rise", delay: 0.2 }, calendar(g.calendar, g.year)),
        lead(`Pivo je zabeleženo u ${r.active_days} od ${r.days_in_year} dana.`, 1.2),
        foot("Svaki kvadratić je jedan dan. Što svetlije, to veselije. Uokviren je najluđi.", 1.6),
      ], { dur: 9000 }),
    );

    out.push(() => {
      const pd = g.peak_day;
      return slide("red", [
        kicker("Najluđi dan godine"),
        h("div", { class: "huge slam fit", delay: 0.2 }, pd.date),
        h("div", { class: "pills" }, pill(pd.weekday, 0.6)),
        h("div", { class: "mega pop", delay: 0.9 }, count(pd.beers)),
        title(`${plural(pd.beers, "pivo", "piva", "piva")} za jedan dan`, 1.1),
        lead("Glavni krivci:", 1.5),
        h(
          "div",
          { class: "rows tight" },
          pd.top.map((t, i) =>
            h("div", { class: "rank-row rise", delay: 1.7 + i * 0.2 },
              h("span", { class: "no" }, `${i + 1}.`), h("span", { class: "who" }, t.user), h("span", { class: "num" }, fmt(t.beers))),
          ),
        ),
      ], { dur: 9000, onShow: (el) => later(el, 1100, () => confetti(["#FFE600", "#FFFFFF", "#2B0A00"], 80)) });
    });

    out.push(() => {
      const peak = g.hours.indexOf(Math.max(...g.hours));
      return slide("night", [
        kicker("Kad ekipa pije?"),
        clock(g.hours, null, `${peak}h`, "vrhunac"),
        lead(`Najviše piva padne između ${peak} i ${(peak + 1) % 24}h.`, 1.3),
        tile("🕙", `${g.slot.weekday}, ${g.slot.hour}h`, "zvanični pivski termin ekipe", `${piva(g.slot.beers)} tokom godine, samo u tom satu`, 1.7, "wide"),
      ], { dur: 9000 });
    });

    out.push(() => {
      const max = Math.max(...g.weekdays), min = Math.min(...g.weekdays);
      const best = g.weekdays.indexOf(max), worst = g.weekdays.indexOf(min);
      return slide("lime", [
        kicker("Dani u nedelji"),
        title(`${WEEKDAYS_FULL[best]} je kralj nedelje.`, 0.1),
        hbars(g.weekdays.map((v, i) => ({ label: WEEKDAYS[i], value: v, top: i === best })), { delay: 0.4 }),
        lead(`${WEEKDAYS_FULL[worst]}: ${piva(min)}. Neko mora i da radi.`, 1.4),
        foot(`Vikend (petak–nedelja) nosi ${Math.round(((g.weekdays[4] + g.weekdays[5] + g.weekdays[6]) / g.weekdays.reduce((a, b) => a + b, 0)) * 100)}% svih piva.`, 1.8),
      ], { dur: 8500 });
    });

    out.push(() => {
      const c = g.crew;
      const newMax = Math.max(...c.new_by_month);
      return slide("foam", [
        kicker("Ekipa"),
        h("div", { class: "mega pop", delay: 0.1 }, count(g.people)),
        title("pivopija u grupi", 0.4),
        h(
          "div",
          { class: "rise", delay: 0.7 },
          h("div", { class: "foot", style: "margin-bottom:1cqh" }, "Novi ljudi po mesecima"),
          monthBars(c.new_by_month, c.new_by_month.indexOf(newMax)),
        ),
        h(
          "div",
          { class: "tiles" },
          tile("🔝", `${c.top10_share}%`, "svih piva popila je prva desetka", null, 1.3),
          tile("⚖️", fmt(c.median), "piva ima pola ekipe ili manje", null, 1.5),
          tile("1️⃣", fmt(c.single), `${plural(c.single, "osoba ima", "osobe imaju", "osoba ima")} tačno jedno pivo`, null, 1.7),
          tile("💯", fmt(c.hundred_club), "u Klubu 100", null, 1.9),
        ),
      ], { dur: 10000 });
    });

    out.push(() =>
      slide("amber", [
        kicker("Kralj svakog meseca 👑"),
        h(
          "div",
          { class: "rows tight" },
          g.kings.map((k, i) =>
            h("div", { class: "rank-row rise", delay: 0.2 + i * 0.12 },
              h("span", { class: "no", style: "font-size:3.2cqw" }, SHORT_MONTHS[k.month - 1]),
              h("span", { class: "who" }, k.user),
              h("span", { class: "num" }, fmt(k.beers))),
          ),
        ),
        foot(`${g.unique_kings} različitih vladara za ${g.kings.length} meseci. Najviše kruna: ${g.crowns.user} (${g.crowns.count}).`, 1.9),
      ], { dur: 9500, align: "start" }),
    );

    out.push(() => {
      const max = g.top10[0].beers;
      const rows = g.top10.map((t, i) => {
        const delay = 0.5 + (g.top10.length - 1 - i) * 0.55;
        const pe = persona(t.persona).emoji;
        return h(
          "div",
          { class: `rank-row ${i === 0 ? "first slam" : "rise"}`, delay },
          i === 0 ? null : h("span", { class: "meter", style: `width:${(t.beers / max) * 100}%`, delay }),
          h("span", { class: "no" }, i === 0 ? "👑" : `${i + 1}`),
          h("span", { class: "who" }, `${t.user} ${pe}`),
          h("span", { class: "num" }, fmt(t.beers)),
        );
      });
      const crownAt = 0.5 + (g.top10.length - 1) * 0.55;
      return slide("stout", [
        kicker("Top 10 godine"),
        h("div", { class: "rows tight" }, rows),
        foot("Emodži pored imena je pivska ličnost. Svoju vidi u „Moj Wrapped”.", crownAt + 0.6),
      ], {
        dur: 12000,
        align: "start",
        onShow: (el) => later(el, (crownAt + 0.35) * 1000, () => confetti(PARTY, 170)),
      });
    });

    out.push(() => {
      const rec = g.records;
      return slide("violet", [
        kicker("Rekordi"),
        title("Brojke koje (verovatno) neće biti oborene", 0.1),
        h(
          "div",
          { class: "tiles" },
          tile("📸", `+${rec.photo.beers}`, "najveća slika", `${rec.photo.user} · ${rec.photo.date}`, 0.5),
          rec.session ? tile("⚡", fmt(rec.session.beers), "piva u jednoj sesiji", `${rec.session.user} · ${rec.session.duration}`, 0.75) : null,
          tile("🔥", dana(rec.streak.days), "zaredom sa pivom", rec.streak.user, 1.0),
          tile("📅", fmt(rec.day.beers), "piva jedne osobe za jedan dan", `${rec.day.user} · ${rec.day.date}`, 1.25),
        ),
        foot("Sesija = piva u razmaku od najviše 3 sata, bez slika sa 10+ piva.", 1.8),
      ], { dur: 9500 });
    });

    const awardSlide = (theme, heading, awards) => () =>
      slide(theme, [
        kicker(heading),
        h(
          "div",
          { class: "cards" },
          awards.map((a, i) =>
            h(
              "div",
              { class: "card pop", delay: 0.2 + i * 0.16 },
              h("div", { class: "c-top" }, h("div", { class: "c-title" }, a.title), h("div", { class: "c-emoji" }, a.emoji)),
              h("div", { class: "c-user" }, a.user || "—"),
              h("div", { class: "c-value" }, a.user ? `${fmt(a.value)} ${a.unit}` : "nema podataka"),
              h("div", { class: "c-desc" }, a.desc),
            ),
          ),
        ),
      ], { dur: 10500, align: "start" });
    out.push(awardSlide("cyan", "Nagrade godine 🏆", g.awards.slice(0, 6)));
    out.push(awardSlide("pink", "Još nagrada 🎖️", g.awards.slice(6, 12)));

    if (g.holidays.length) {
      out.push(() => {
        const best = Math.max(...g.holidays.map((x) => x.beers));
        return slide("lime", [
          kicker("Praznici 🎉"),
          title("Kako ekipa slavi?", 0.1),
          hbars(
            g.holidays.map((x) => ({ label: x.name, value: x.beers, top: x.beers === best })),
            { delay: 0.4, stack: true, tight: true },
          ),
          lead(`Prosečan dan ima ${piva(g.avg_day)}.`, 1.6),
          foot(`Najjači praznik: ${g.holidays.find((x) => x.beers === best).name}, predvodi ${g.holidays.find((x) => x.beers === best).top}.`, 2.0),
        ], { dur: 9000 });
      });
    }

    if (g.duos.length) {
      out.push(() =>
        slide("red", [
          kicker("Nerazdvojni 🤝"),
          title("Pivo u istom satu, iznova i iznova.", 0.1),
          h(
            "div",
            { class: "rows" },
            g.duos.map((d, i) =>
              h(
                "div",
                { class: "tile pop", delay: 0.5 + i * 0.3 },
                h("div", { class: "t-value", style: "margin-top:0;font-size:5.4cqw" }, `${d.a} & ${d.b}`),
                h("div", { class: "t-label" }, `${d.shared} ${plural(d.shared, "zajednički sat", "zajednička sata", "zajedničkih sati")} sa pivom`),
              ),
            ),
          ),
          foot("Slučajnost? Teško.", 1.6),
        ], { dur: 8500 }),
      );
    }

    out.push(() => {
      const crew = persona(g.crew_type);
      return slide("foam", [
        kicker("Kakva smo ekipa?"),
        h("div", { style: "display:flex;align-items:center;gap:4cqw" },
          h("div", { class: "pop", style: "font-size:17cqw;line-height:1", delay: 0.2 }, crew.emoji),
          h("div", {}, h("div", { class: "foot rise", delay: 0.3 }, "Najčešća ličnost u ekipi:"), title(crew.name, 0.4))),
        hbars(
          g.persona_counts.map((c) => ({ label: `${persona(c.key).emoji} ${persona(c.key).name}`, value: c.count, top: c.key === g.crew_type })),
          { delay: 0.6, stack: true, tight: true },
        ),
        foot("Svako ima pivsku ličnost. Tvoju otkriva „Moj Wrapped”.", 2.0),
      ], { dur: 10500, align: "start" });
    });

    out.push(() =>
      slide("violet", [
        kicker("Prognoza za 2027. 🔮"),
        h("div", { class: "mega pop fit", delay: 0.2 }, count(g.forecast)),
        title(plural(g.forecast, "pivo", "piva", "piva"), 0.5),
        lead("ako ekipa zadrži tempo poslednja tri meseca.", 1.0),
        foot("Jetre, spremite se. 🫡", 1.6),
      ], { dur: 7000, align: "center" }),
    );

    out.push(() => shareSlide("amber", `Vidimo se ${g.year + 1}. 🍻`));
    return out;
  }

  // ---------- the personal story ----------
  function userSlides() {
    const u = D;
    const p = u.perspective;
    const me = persona(u.persona.key);
    const out = [];

    out.push(() =>
      slide("stout", [
        kicker(`Pivski Wrapped ${u.year}.`, 1.0),
        h("div", { class: "huge slam fit", style: "white-space:nowrap", delay: 1.3 }, "Ćao,"),
        h("div", { class: "big slam", style: "overflow-wrap:anywhere", delay: 1.5 }, `${u.user}! 👋`),
        lead("Spremi se. Sledi tvoja godina u pivu.", 2.0),
        h("div", { style: "flex:1" }),
        h("div", { class: "hint on-beer rise", delay: 2.7 }, "Dodirni desno za dalje →"),
      ], { align: "start", dur: 6500, onShow: (el) => pour(el, 0.42) }),
    );

    out.push(() => {
      const quip =
        u.rank === 1 ? "Broj jedan. Kruna je tvoja. 👑"
          : u.rank <= 3 ? "Podijum! Zlato, srebro ili bronza — pivo je pivo. 🥇"
            : u.rank <= 10 ? "Top 10. Elitno društvo. 😎"
              : u.beat_pct >= 90 ? "Top 10% ekipe. Ozbiljan rad. 💪"
                : u.beat_pct >= 50 ? "Iznad proseka ekipe. Solidno! 👏"
                  : "Svako pivo se računa. Pa i ovo. 🍺";
      return slide("amber", [
        kicker(`Tvoj skor za ${u.year}.`),
        h("div", { class: "mega pop fit", delay: 0.2 }, count(u.total)),
        title(plural(u.total, "pivo", "piva", "piva"), 0.5),
        h("div", { class: "pills" }, pill(`#${u.rank} od ${fmt(u.of)}`, 1.0), pill(`${dec(u.share_pct, 2)}% svih piva`, 1.15)),
        lead(quip, 1.5),
        u.rank === 1 ? foot("Više od bilo koga drugog u ekipi.", 1.9)
          : u.beat_pct > 0 ? foot(`Više od ${u.beat_pct}% ostatka ekipe.`, 1.9) : null,
      ], { dur: 8000, onShow: (el) => (u.rank <= 10 ? (rain(el, ["🍺", "👑", "🍻"], 40), confetti(PARTY, 90)) : rain(el, ["🍺"], u.total >= 50 ? 30 : 12)) });
    });

    out.push(() =>
      slide("cyan", [
        kicker("Sve je počelo..."),
        h("div", { class: "huge slam fit", delay: 0.2 }, u.first.date),
        lead(`${u.first.weekday} u ${u.first.time}. Prvo pivo godine.`, 0.6),
        u.milestones.length > 1
          ? h(
            "div",
            { class: "rows tight" },
            u.milestones.slice(-6).map((m, i) =>
              h("div", { class: "rank-row rise", delay: 1.0 + i * 0.15 },
                h("span", { class: "no", style: "font-size:3.4cqw" }, "🍺"),
                h("span", { class: "who" }, `${fmt(m.n)}. pivo`),
                h("span", { class: "num", style: "font-size:3.4cqw" }, m.date)),
            ),
          )
          : null,
        foot(`Poslednje (za sada): ${u.last.date} u ${u.last.time}.`, 2.0),
      ], { dur: 9000 }),
    );

    out.push(() => {
      const months = u.active_months;
      const line =
        months === 1 ? "Cela godina u jednom mesecu. Efikasno."
          : months >= 10 ? `Pivo u ${months} od 12 meseci. To je posvećenost.`
            : `Aktivni meseci: ${months} od 12.`;
      return slide("violet", [
        kicker("Tvoja godina, mesec po mesec"),
        title(`${u.month_names[u.best_month]} je tvoj mesec.`, 0.1),
        h("div", { class: "rise", delay: 0.3 }, monthBars(u.months, u.best_month)),
        lead(`${piva(u.months[u.best_month])} u ${MONTHS_LOC[u.best_month]}.`, 1.3),
        foot(line, 1.7),
      ], { dur: 8500 });
    });

    out.push(() => {
      const share = Math.round((u.active_days / u.calendar.length) * 100);
      const quip = share >= 50 ? "Više dana sa pivom nego bez. Respekt. 🫡" : share >= 20 ? "Redovno, ali sa merom." : "Kvalitet, ne kvantitet.";
      return slide("night", [
        kicker("Tvoja godina, dan po dan"),
        h("div", { class: "rise", delay: 0.2 }, calendar(u.calendar, u.year)),
        lead(`${u.active_days} ${plural(u.active_days, "pivski dan", "pivska dana", "pivskih dana")} — ${share}% godine.`, 1.2),
        foot(quip, 1.6),
      ], { dur: 8500 });
    });

    if (u.peak_day.beers >= 2) {
      out.push(() =>
        slide("red", [
          kicker("Tvoj najjači dan"),
          h("div", { class: "huge slam fit", delay: 0.2 }, u.peak_day.date),
          h("div", { class: "pills" }, pill(u.peak_day.weekday, 0.6)),
          h("div", { class: "mega pop", delay: 0.9 }, count(u.peak_day.beers)),
          title(plural(u.peak_day.beers, "pivo", "piva", "piva"), 1.1),
          lead(`To je ${u.peak_day.group_share}% svega što je ekipa popila tog dana.`, 1.5),
          foot("Šta se desilo tog dana? Ne moraš da odgovaraš. 👀", 2.0),
        ], { dur: 8500 }),
      );
    }

    out.push(() => {
      const diff = u.night_pct - u.group_night_pct;
      const quip = diff >= 10 ? "Ekipa ide kući, ti tek počinješ. 🦉" : diff <= -10 ? "Rano piće, rano spavanje. ☀️" : "Tempo kao i ostatak ekipe.";
      return slide("night", [
        kicker("Tvoj pivski sat"),
        clock(u.hours, u.group_hours, `${u.peak_hour}h`, "tvoj sat"),
        h("div", { class: "legend rise", delay: 1.2 },
          h("span", {}, h("i", { style: "background:currentColor" }), "ti"),
          h("span", { style: "color:var(--a2)" }, h("i", { class: "dash" }), "ekipa")),
        lead(`Omiljeni dan: ${u.fav_weekday}.`, 1.4),
        foot(`${u.night_pct}% tvojih piva je posle 23h (ekipa: ${u.group_night_pct}%). ${quip}`, 1.8),
      ], { dur: 9000 });
    });

    if (u.active_days >= 2 && u.streak) {
      out.push(() => {
        const st = u.streak, pa = u.pause;
        const quip =
          st.days >= 30 ? "Mesec dana bez prekida. Jetra je podnela žalbu."
            : st.days >= 7 ? "Cela nedelja u komadu. Disciplina! 🔥"
              : st.days >= 3 ? "Lep mali niz." : "Kratko, ali slatko.";
        return slide("lime", [
          kicker("Nizovi i pauze"),
          h(
            "div",
            { class: "tiles one" },
            tile("🔥", dana(st.days), "zaredom sa pivom", `${st.from} – ${st.to}`, 0.3, "wide"),
            pa ? tile("🧊", dana(pa.days), "najduža pauza", `${pa.from} – ${pa.to}`, 0.7, "wide") : null,
          ),
          lead(quip, 1.2),
          pa && pa.days >= 60 ? foot("Ta pauza... sve u redu kod kuće? 😅", 1.6) : null,
        ], { dur: 8000 });
      });
    }

    if (u.entries >= 2) {
      out.push(() =>
        slide("pink", [
          kicker("Tvoji rekordi"),
          h(
            "div",
            { class: "tiles one" },
            u.session && u.session.beers >= 2
              ? tile("⚡", piva(u.session.beers), "u jednoj sesiji", `${u.session.date} · trajalo ${u.session.duration}`, 0.3, "wide")
              : null,
            tile("📸", `+${u.photo.beers}`, "najveća slika", u.photo.date, 0.7, "wide"),
          ),
          lead(u.photo.beers >= 10 ? "To nije slika piva. To je inventar. 📦" : u.photo.beers >= 4 ? "Lepa tura na jednoj slici. 📸" : "Jedno po jedno. Klasika.", 1.2),
          foot("Sesija = piva u razmaku od najviše 3 sata.", 1.6),
        ], { dur: 8000 }),
      );
    }

    out.push(() => {
      const lm = p.landmark;
      return slide("cyan", [
        kicker("Tvoja godina u brojkama"),
        h(
          "div",
          { class: "tiles" },
          tile("🍺", `${fmt(p.liters)} l`, "piva, u litrama", null, 0.3),
          tile("💸", `${fmt(p.rsd)} din`, `oko ${fmt(p.eur)} €`, null, 0.55),
          tile("🥧", fmt(p.bureks), plural(p.bureks, "burek", "bureka", "bureka"), "u kalorijama", 0.8),
          tile("🥫", `${dec(p.cans_m)} m`, "naslaganih limenki", lm ? `${dec(lm.times)}× ${lm.name}` : "još nije ni do koša", 1.05),
        ),
        foot("Otprilike. Pivo = 0,5 l, ~200 din, ~215 kcal.", 1.6),
      ], { dur: 8500 });
    });

    out.push(() => {
      const { above, below } = u.rival;
      const cards = [];
      if (above) {
        cards.push(
          above.gap === 0
            ? tile("🎯", "Nerešeno!", "isti broj piva", `ispred tebe po abecedi: ${above.user} (#${above.rank})`, 0.4, "wide")
            : tile("🎯", piva(above.gap + 1), "fali ti do sledećeg mesta", `ispred tebe: ${above.user} (#${above.rank})`, 0.4, "wide"),
        );
      } else {
        cards.push(tile("👑", "Niko", "nije ispred tebe", "kruna je tvoja", 0.4, "wide"));
      }
      if (below) {
        cards.push(
          below.gap === 0
            ? tile("👀", "Nerešeno!", "isti broj piva", `iza tebe: ${below.user} (#${below.rank})`, 0.8, "wide")
            : tile("👀", piva(below.gap), "tvoja prednost", `iza tebe: ${below.user} (#${below.rank})`, 0.8, "wide"),
        );
      }
      const close = above && above.gap + 1 <= 10;
      return slide("red", [
        kicker("Trka"),
        title(close ? "Toliko blizu..." : above ? "Lov je otvoren." : "Pogled sa vrha.", 0.1),
        h("div", { class: "tiles one" }, cards),
        lead(close ? "Jedno veče i to je rešeno. 🍻" : below && below.gap <= 5 ? "Diše ti za vratom. Ne opuštaj se." : "Sledeća godina je nova trka.", 1.3),
      ], { dur: 8000 });
    });

    if (u.buddy || u.twin) {
      out.push(() =>
        slide("foam", [
          kicker("Tvoji ljudi"),
          title("Pivo je bolje u društvu.", 0.1),
          h(
            "div",
            { class: "tiles one" },
            u.buddy
              ? tile("🤝", u.buddy.user, "drug za šankom",
                `${u.buddy.shared} ${plural(u.buddy.shared, "sat", "sata", "sati")} sa pivom u isto vreme`, 0.4, "wide")
              : null,
            u.twin ? tile("👯", u.twin.user, "pivski blizanac", `poklapanje navika: ${u.twin.match}%`, 0.8, "wide") : null,
          ),
          foot("Blizanac = najsličniji raspored po satima i danima. Razdvojeni na rođenju?", 1.4),
        ], { dur: 8500 }),
      );
    }

    if (u.leagues.length) {
      out.push(() =>
        slide("violet", [
          kicker("Tvoji rangovi"),
          title("Gde si najjači?", 0.1),
          h(
            "div",
            { class: "rows" },
            u.leagues.map((l, i) =>
              h("div", { class: `rank-row rise ${i === 0 ? "first" : ""}`, delay: 0.4 + i * 0.25 },
                h("span", { class: "no" }, l.emoji),
                h("span", { class: "who" }, l.label),
                h("span", { class: "num" }, `#${l.rank}`)),
            ),
          ),
          foot(`Rang u celoj ekipi, po broju piva, dana ili dužini niza.`, 1.6),
        ], { dur: 8000 }),
      );
    }

    out.push(() => {
      const on = u.badges.filter((b) => b.unlocked).length;
      return slide("stout", [
        kicker("Bedževi"),
        title(`${on} od ${u.badges.length} otključano`, 0.1),
        h(
          "div",
          { class: "badges" },
          u.badges.map((b, i) =>
            h("div", { class: `badge pop ${b.unlocked ? "on" : "off"}`, delay: 0.3 + i * 0.06 },
              h("div", { class: "b-emoji" }, b.unlocked ? b.emoji : "🔒"),
              h("div", { class: "b-name" }, b.name),
              h("div", { class: "b-desc" }, b.desc)),
          ),
        ),
      ], { dur: 10000, align: "start" });
    });

    // drumroll before the personality reveal
    out.push(() => {
      const slot = h("div", { class: "slot" }, "🍺");
      const emojis = Object.values(P).map((x) => x.emoji);
      let i = 0, delay = 70, timer;
      const spin = () => {
        if (!slot.isConnected) return;
        if (!state.paused) slot.textContent = emojis[i++ % emojis.length];
        delay *= 1.06;
        timer = setTimeout(spin, delay);
      };
      return slide("black", [
        kicker("A sada..."),
        title("tvoja pivska ličnost", 0.2),
        slot,
        foot("Računamo sate, dane, ture i slike...", 0.6),
      ], { dur: 4200, align: "center", onShow: () => (timer = setTimeout(spin, 300)) });
    });

    out.push(() => {
      const runner = u.persona.runner_up ? persona(u.persona.runner_up) : null;
      const others = u.persona.same_count - u.persona.same.length;
      const same = u.persona.same.length
        ? `Isti tip: ${u.persona.same.join(", ")}${others > 0 ? ` i još ${others}` : ""}.`
        : "Jedinstven primerak u ekipi. 🦄";
      return slide(personaTheme(u.persona.key), [
        kicker("Tvoja pivska ličnost"),
        h("div", { style: "display:flex;align-items:center;gap:3cqw" },
          h("div", { class: "persona-emoji slam", style: "font-size:24cqw", delay: 0.1 }, me.emoji),
          h("div", { style: "min-width:0" },
            h("div", { class: "big pop fit", delay: 0.4 }, me.name),
            h("div", { class: "lead rise", delay: 0.7, style: "margin-top:1cqh" }, me.tagline))),
        u.persona.radar ? radar(u.persona.radar) : null,
        body(me.desc, 1.2),
        runner ? h("div", { class: "pills" }, pill(`Takođe pomalo: ${runner.emoji} ${runner.name}`, 1.6)) : null,
        foot(same, 1.9),
      ], { dur: 13000, align: "start", onShow: (el) => later(el, 250, () => confetti([...me.colors, "#FFFFFF", me.ink], 170)) });
    });

    out.push(() =>
      slide("amber", [
        kicker("Prognoza za 2027. 🔮"),
        u.forecast > 0 ? h("div", { class: "mega pop fit", delay: 0.2 }, count(u.forecast)) : h("div", { class: "mega pop", delay: 0.2 }, "?"),
        title(u.forecast > 0 ? plural(u.forecast, "pivo", "piva", "piva") : "piva", 0.5),
        lead(u.forecast > 0 ? "ako zadržiš tempo poslednja tri meseca." : "Poslednja tri meseca bez piva. Ekipa čeka povratak.", 1.0),
        h("div", { class: "tile rise", delay: 1.6 }, h("div", { class: "t-label", style: "margin:0;font-size:3.8cqw" }, `${me.emoji} ${me.prophecy}`)),
      ], { dur: 8000 }),
    );

    out.push(() => shareSlide(personaTheme(u.persona.key), `Tvoj ${u.year}. na jednoj slici`));
    return out;
  }

  // ---------- player ----------
  const story = document.getElementById("story");
  const stage = document.getElementById("slides");
  const barsEl = document.getElementById("bars");
  const pauseBtn = document.getElementById("pause");
  document.getElementById("brand").textContent =
    D.mode === "user" ? `🍺 Wrapped ${D.year} · ${D.user}` : `🍺 Pivski Wrapped ${D.year}`;

  const factories = D.mode === "user" ? userSlides() : groupSlides();
  const fills = factories.map(() => {
    const fill = h("i");
    barsEl.append(h("div", { class: "bar" }, fill));
    return fill;
  });
  const state = { idx: -1, cur: null, elapsed: 0, paused: false, holding: false };

  function show(i) {
    i = Math.max(0, Math.min(factories.length - 1, i));
    let made;
    try {
      made = factories[i]();
    } catch (err) {
      console.error("slide", i, err);
      if (i < factories.length - 1 && i !== state.idx) return show(i > state.idx ? i + 1 : i - 1);
      return;
    }
    const prev = state.cur;
    stage.append(made.el);
    made.el.classList.add("enter");
    story.style.setProperty("--chrome", made.theme.ink);
    if (prev) {
      prev.el.classList.remove("enter");
      prev.el.classList.add("leave");
      setTimeout(() => prev.el.remove(), 460);
    }
    state.cur = made;
    state.idx = i;
    state.elapsed = 0;
    fills.forEach((f, j) => (f.style.width = j < i ? "100%" : "0%"));
    fitText(made.el);
    runCounts(made.el);
    if (made.onShow) made.onShow(made.el);
  }
  const next = () => state.idx < factories.length - 1 && show(state.idx + 1);
  const prev = () => show(state.idx - 1);
  function setPaused(p) {
    state.paused = p;
    story.classList.toggle("paused", p || state.holding);
    pauseBtn.textContent = p ? "▶" : "❚❚";
  }

  let last = performance.now();
  function frame(now) {
    const dt = Math.min(100, now - last);
    last = now;
    const cur = state.cur;
    if (cur) {
      if (!state.paused && !state.holding && !cur.final && !document.hidden) {
        state.elapsed += dt;
        if (state.elapsed >= cur.dur) next();
      }
      const f = fills[state.idx];
      if (f) f.style.width = cur.final ? "100%" : `${Math.min(100, (state.elapsed / cur.dur) * 100)}%`;
    }
    requestAnimationFrame(frame);
  }

  let downX = 0, downY = 0, holdTimer = null, pointerDown = false;
  const interactive = (e) => e.target.closest("button, a, .controls");
  story.addEventListener("pointerdown", (e) => {
    if (interactive(e)) return;
    pointerDown = true;
    downX = e.clientX;
    downY = e.clientY;
    holdTimer = setTimeout(() => {
      state.holding = true;
      story.classList.add("paused");
    }, 240);
  });
  const endPress = (e, cancelled) => {
    if (!pointerDown) return;
    pointerDown = false;
    clearTimeout(holdTimer);
    const wasHolding = state.holding;
    state.holding = false;
    story.classList.toggle("paused", state.paused);
    if (cancelled || wasHolding) return;
    const dx = e.clientX - downX, dy = e.clientY - downY;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) return dx < 0 ? next() : prev();
    if (Math.abs(dy) > 30) return;
    const r = story.getBoundingClientRect();
    if (e.clientX - r.left < r.width * 0.3) prev();
    else next();
  };
  story.addEventListener("pointerup", (e) => endPress(e, false));
  story.addEventListener("pointercancel", (e) => endPress(e, true));
  story.addEventListener("pointerleave", (e) => pointerDown && endPress(e, true));
  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === " ") {
      e.preventDefault();
      next();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      prev();
    } else if (e.key === "p" || e.key === "P") setPaused(!state.paused);
  });
  pauseBtn.addEventListener("click", () => setPaused(!state.paused));
  document.getElementById("restart").addEventListener("click", () => {
    setPaused(false);
    show(0);
  });

  show(0);
  requestAnimationFrame(frame);
  // web fonts change text widths, so re-fit once they arrive
  if (document.fonts) document.fonts.ready.then(() => state.cur && fitText(state.cur.el));
})();
