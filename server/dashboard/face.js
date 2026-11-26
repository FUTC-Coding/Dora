"use strict";
// DORA's face as on her screen: the same shapes, sizes and colours as firmware/main/face.c (240x280 screen,
// features in a 200x200 box at 20,50), with its idle motion and blinking. Keep the two in step.
(() => {
  const NS = "http://www.w3.org/2000/svg", INK = "#1C1424";
  const STYLE = [["#7BE0A6", 40], ["#F4D35E", 26], ["#FF8C42", 32], ["#FF3B3B", 28]];   // screen colour, eye height
  const BROW = [null,
    [[40, 50, 80, 50], [120, 50, 160, 50]],
    [[38, 38, 82, 54], [118, 54, 162, 38]],
    [[34, 28, 84, 58], [116, 58, 166, 28]]];
  const EYE_W = 30, EYE_Y = 80, EYE_X = [60, 140], BLINK_CLOSE = 70, BLINK_OPEN = 90;

  const root = document.getElementById("face");
  let mood = -1, bg, box, eyes = [];

  function add(parent, tag, attrs) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    parent.append(e);
    return e;
  }
  const blob = (p, x, y, w, h, fill, r, more) => add(p, "rect", { x, y, width: w, height: h, rx: Math.min(r, w / 2, h / 2), fill, ...more });
  const line = (p, [x1, y1, x2, y2]) => add(p, "line", { x1, y1, x2, y2, stroke: INK, "stroke-width": 8, "stroke-linecap": "round" });
  // like lv_arc: the width goes inwards, angles clockwise from 3 o'clock
  function arc(p, cx, cy, size, from, to, width) {
    const r = size / 2 - width / 2, at = a => [cx + r * Math.cos(a * Math.PI / 180), cy + r * Math.sin(a * Math.PI / 180)];
    add(p, "path", { d: `M${at(from)}A${r} ${r} 0 0 1 ${at(to)}`, fill: "none", stroke: INK, "stroke-width": width, "stroke-linecap": "round" });
  }

  function eyeHeight(h) {
    eyes.forEach(([frame, pill]) => {
      frame.setAttribute("y", EYE_Y - h / 2); frame.setAttribute("height", h);   // the frame cuts off the shine, as on the board
      pill.setAttribute("height", h); pill.setAttribute("rx", Math.min(EYE_W, h) / 2);
    });
  }

  function build(m) {
    const [colour, eyeH] = STYLE[m];
    bg.setAttribute("fill", colour);
    box.replaceChildren();
    const g = add(box, "g", { class: "face-m" + m });
    if (m === 0) for (const x of [36, 164]) blob(g, x - 13, 111, 26, 14, "#FF8FA3", 99, { opacity: 0.6 });
    eyes = EYE_X.map(x => {
      const frame = add(g, "svg", { x: x - EYE_W / 2, y: EYE_Y - eyeH / 2, width: EYE_W, height: eyeH, overflow: "hidden" });
      const pill = blob(frame, 0, 0, EYE_W, eyeH, INK, 99);
      blob(frame, 6, 6, 9, 9, "#fff", 99);
      return [frame, pill];
    });
    if (BROW[m]) BROW[m].forEach(b => line(g, b));
    if (m === 0) arc(g, 100, 105, 70, 30, 150, 8);
    if (m === 1) line(g, [80, 138, 120, 138]);
    if (m === 2) arc(g, 100, 162, 70, 210, 330, 8);
    if (m === 3) {   // the anime mouth, clenched
      blob(g, 14, 108, 172, 36, INK, 12);
      blob(g, 18, 112, 164, 28, "#2A0508", 8);
      for (let i = 0; i < 6; i++) {
        const x = 23.5 + i * 26;
        blob(g, x, 115, 23, 15, "#fff", 3);
        blob(g, x, 125, 23, 12, "#fff", 3);
      }
    }
  }

  function blink() {
    const full = mood < 0 ? 0 : STYLE[mood][1], start = performance.now();
    if (full) requestAnimationFrame(function step(now) {
      const t = now - start, m = STYLE[mood][1];
      const shut = t < BLINK_CLOSE ? Math.max(0, t) / BLINK_CLOSE : Math.max(0, 1 - (t - BLINK_CLOSE) / BLINK_OPEN);
      eyeHeight(m - (m - 4) * shut);
      if (shut > 0 || t < BLINK_CLOSE) requestAnimationFrame(step);
    });
    setTimeout(blink, 2000 + Math.random() * 3000);
  }

  const clip = add(add(root, "defs", {}), "clipPath", { id: "face-screen" });
  blob(clip, 0, 0, 240, 280, "#000", 36);
  const screen = add(root, "g", { "clip-path": "url(#face-screen)" });
  bg = add(screen, "rect", { class: "face-bg", width: 240, height: 280, fill: "#1C1424" });
  box = add(screen, "g", { transform: "translate(20 50)" });
  setTimeout(blink, 3000);

  window.setFace = m => {
    if (m === mood) return;
    mood = m;
    build(m);
    root.setAttribute("aria-label", "DORA's face: " + ["happy", "annoyed", "angry", "furious"][m]);
  };
})();
