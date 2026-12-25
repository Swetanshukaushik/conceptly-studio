// DOM overlay layer drawn over the WebGL canvas: titles, LaTeX formulas, callouts, stats,
// tags that follow 3D objects, word-timed captions and scene dips. Everything is a pure
// function of time so frames are reproducible.
import katex from 'katex';
import 'katex/contrib/mhchem';   // enables \ce{N2 + 3H2 <=> 2NH3} for chemical formulas and equations
import * as THREE from 'three';
import { popTiming } from './kit.js';

// Plain-text cards (title, callout, sticker, tag, stat) cannot typeset LaTeX; models still write it, so the common commands become symbols.
const LATEX_SYMBOLS = { neq: '≠', ne: '≠', approx: '≈', rightarrow: '→', to: '→', Rightarrow: '⇒', leftarrow: '←', times: '×', cdot: '·', div: '÷', pm: '±', leq: '≤', le: '≤', geq: '≥', ge: '≥', Delta: 'Δ', delta: 'δ', theta: 'θ', pi: 'π', mu: 'μ', omega: 'ω', Omega: 'Ω', alpha: 'α', beta: 'β', gamma: 'γ', lambda: 'λ', rho: 'ρ', sigma: 'σ', tau: 'τ', infty: '∞', sqrt: '√', degree: '°', circ: '°' };
export function plainText(t) {
  return String(t ?? '').replace(/\\text\{([^}]*)\}/g, '$1').replace(/\\([A-Za-z]+)/g, (m, c) => LATEX_SYMBOLS[c] ?? '').replace(/[_^]\{([^}]*)\}/g, '$1').replace(/[{}$]/g, '').replace(/\s{2,}/g, ' ').trim();
}

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const ease = (k) => 1 - Math.pow(1 - clamp(k, 0, 1), 3);

export class Overlays {
  constructor(cfg, warn) { this.cfg = cfg; this.warn = warn; this.items = []; this.tmp = new THREE.Vector3(); }

  // Layout: where the 3D window sits, optional headline block, caption position. Window-relative placement of cards and tags.
  setLayout(layout, header) {
    this.layout = layout; this.win = layout.window; this.headerLines = Array.isArray(header) ? header : (header && header.lines) || [];
    this.fade.style.left = `${this.win.x}px`; this.fade.style.top = `${this.win.y}px`; this.fade.style.width = `${this.win.width}px`; this.fade.style.height = `${this.win.height}px`;
    this.headerEl = null;
  }

  mount(root) {
    this.root = root; root.innerHTML = '';
    this.cards = el('div', 'layer cards'); this.tags = el('div', 'layer tags'); this.caps = el('div', 'layer caps'); this.fade = el('div', 'layer fade');
    root.append(this.cards, this.tags, this.caps, this.fade);
  }

  color(c) { return (this.look && this.look.palette[c]) || c || this.look.palette.ink; }

  setScene(spec, look) {
    this.look = look; this.cards.innerHTML = ''; this.tags.innerHTML = ''; this.items = [];
    const hdr = this.layout.header;
    if (this.headerEl) this.headerEl.remove();
    if (hdr && this.headerLines.length) {
      // Per-line overrides (sizes, weights, uppercaseLines, tracking) let a layout style a tag, a headline and a subtitle differently.
      const sz = (i) => (hdr.sizes && hdr.sizes[i]) || hdr.size, up = (i) => (hdr.uppercaseLines ? !!hdr.uppercaseLines[i] : hdr.uppercase);
      const gap = (i) => (Array.isArray(hdr.lineGaps) ? hdr.lineGaps[i - 1] ?? hdr.lineGap : hdr.lineGap);
      const el0 = el('div', 'header'); el0.style.fontWeight = hdr.weight; let h = 0;
      this.headerLines.forEach((txt, i) => {
        const l = el('span', 'hl'); l.textContent = up(i) ? String(txt).toUpperCase() : txt; l.style.color = this.color(hdr.colors[Math.min(i, hdr.colors.length - 1)]);
        l.style.fontSize = `${sz(i)}px`; if (hdr.weights && hdr.weights[i]) l.style.fontWeight = hdr.weights[i];
        if (hdr.tracking && hdr.tracking[i]) l.style.letterSpacing = `${hdr.tracking[i]}em`;
        l.style.marginTop = i ? `${gap(i)}px` : '0'; el0.append(l); h += sz(i) + (i ? gap(i) : 0);
      });
      this.root.append(el0); this.headerEl = el0; el0.style.top = `${hdr.centerY - h / 2}px`;
      if (hdr.fit) {   // keep each line on one row: shrink the font until it fits the width (never below 60%)
        const avail = this.cfg.canvas.width - 2 * this.cfg.safeZone.side;
        [...el0.children].forEach((l, i) => { l.style.whiteSpace = 'nowrap'; l.style.display = 'inline-block'; let fs = sz(i); while (l.scrollWidth > avail && fs > sz(i) * 0.6) { fs -= 2; l.style.fontSize = `${fs}px`; } });
        [...el0.children].forEach((l) => { l.style.display = 'block'; });
      }
    }
    if (this.noteEl) { this.noteEl.remove(); this.noteEl = null; }
    if (this.notToScale) {   // honest diagrams: sizes here are not to scale
      const n = el('div', 'scalenote'); n.textContent = this.cfg.overlays.notToScaleText || 'Not to scale';
      Object.assign(n.style, { left: `${this.win.x + this.cfg.safeZone.side}px`, top: `${this.win.y + this.win.height * (this.cfg.overlays.notToScaleY ?? 0.9)}px` });
      this.root.append(n); this.noteEl = n;
    }
    const p = look.palette, st = this.root.style;
    for (const [k, v] of Object.entries(p)) st.setProperty(`--${k}`, v);
    const dark = parseInt(p.surface.slice(1, 3), 16) < 128; st.setProperty('--card-bg', dark ? 'rgba(10,16,32,0.62)' : 'rgba(255,255,255,0.72)');
    st.setProperty('--card-border', `${p.primary}66`); st.setProperty('--shadow', dark ? '0 18px 60px rgba(0,0,0,.45)' : '0 18px 50px rgba(30,50,90,.18)');
    st.setProperty('--cap-stroke', dark ? 'rgba(0,0,0,.85)' : 'rgba(255,255,255,.9)');
    const o = this.cfg.overlays;
    for (const it0 of spec.overlays || []) {
      let it = it0;
      if (it0.kind === 'pop') {   // time the big word to the moment the narrator says it
        const word = it0.word ?? it0.text, hit = popTiming(this.words, word, spec.start, spec.end, o.popHold ?? 0.9, it0.occurrence ?? 1);
        if (!hit) { this.warn(`pop word "${word}" is not spoken in this scene's narration, so it is not shown`); continue; }   // decorative: dropped, never fails the reel
        it = { ...it0, text: it0.text ?? it0.word, ...(hit || {}) };
      }
      const node = el('div', `card ${it.kind}`);
      const col = this.color(it.color);
      node.style.setProperty('--c', col);
      if (it.kind === 'title') { node.textContent = plainText(it.text); node.style.fontSize = `${o.titleSize}px`; }
      else if (it.kind === 'formula') {
        try { node.innerHTML = katex.renderToString(it.latex || it.text || '', { throwOnError: true, displayMode: true }); }
        catch (e) { this.warn(`LaTeX error: ${e.message}`); node.textContent = it.latex || it.text || ''; }
        node.style.fontSize = `${it.size || o.formulaSize}px`;
        if (it.caption) { const cap = el('div', 'sub'); cap.textContent = it.caption; node.append(cap); }
      } else if (it.kind === 'derivation') {
        node.style.fontSize = `${it.size || o.formulaSize * 0.8}px`; node.style.textAlign = 'left'; node.lines = [];
        (it.lines || []).forEach((ln) => { const row = el('div', 'dline'); try { row.innerHTML = katex.renderToString(ln, { throwOnError: true, displayMode: false }); } catch (e) { this.warn(`LaTeX error: ${e.message}`); row.textContent = ln; } row.style.opacity = 0; node.append(row); node.lines.push(row); });
        if (it.caption) { const cap = el('div', 'sub'); cap.textContent = it.caption; node.append(cap); }
      } else if (it.kind === 'callout') { node.textContent = plainText(it.text); node.style.fontSize = `${o.calloutSize}px`; }
      else if (it.kind === 'stat') {
        const v = el('div', 'val'); v.textContent = it.value; v.style.fontSize = `${o.statSize}px`;
        const m = it.count === true && /^([^\d-]*)(-?[\d,]*\.?\d+)(.*)$/.exec(String(it.value ?? ''));   // count: true -> "1,500 km" counts up from `from` (default 0)
        if (m) { const num = parseFloat(m[2].replace(/,/g, '')), dec = (m[2].split('.')[1] || '').length; node.count = { el: v, pre: m[1], suf: m[3], to: num, from: Number(it.from ?? 0), dec, commas: m[2].includes(',') || Math.abs(num) >= 10000, secs: it.countSeconds ?? o.countSeconds ?? 1.2 }; }
        const l = el('div', 'sub'); l.textContent = plainText(it.label || ''); l.style.fontSize = `${Math.round(o.statSize * 0.42)}px`; node.append(v, l);   // the card has no font size of its own, so a relative label came out ~7 px
      } else if (it.kind === 'pop') {
        const txt = String(it.text ?? '').toUpperCase(); node.textContent = txt;
        const W = this.cfg.canvas.width, usable = W - 2 * this.cfg.safeZone.side;
        node.style.fontSize = `${Math.min(it.size || o.popSize, usable / Math.max(3, txt.length * 0.66))}px`;
      } else if (it.kind === 'sticker') { const hex = (col.startsWith('#') ? col : '#888888').slice(1), lum = (0.2126 * parseInt(hex.slice(0, 2), 16) + 0.7152 * parseInt(hex.slice(2, 4), 16) + 0.0722 * parseInt(hex.slice(4, 6), 16)) / 255; node.style.color = lum > 0.55 ? '#0b1020' : '#ffffff'; node.textContent = plainText(it.text); node.style.fontSize = `${it.size || o.stickerSize}px`; node.style.transform = `rotate(${it.tilt ?? -3}deg)`; }
      else if (it.kind === 'tag') {
        node.textContent = plainText(it.text); node.style.fontSize = `${o.tagSize}px`;
        if (it.style === 'pin') {   // pinned label: dot on the part, a leader line to the label
          node.classList.add('pin'); const line = el('i', 'pinline'), dot = el('i', 'pindot'); node.append(line, dot); node.pin = { line, dot };
        }
        this.tags.append(node); this.items.push({ it, node, tag: true }); continue;
      }
      else if (it.kind === 'spotlight') {   // dims the picture around one object while the narrator talks about it
        const sp = el('div', 'spot'); this.cards.prepend(sp); this.items.push({ it, node: sp, spot: true }); continue;   // under every card and tag
      }
      else if (it.kind === 'quiz') {   // "pause and think": question, options, a countdown ring, then the answer lights up
        node.style.fontSize = `${it.size || o.quizSize}px`; node.style.setProperty('--c', this.color(it.color || 'primary'));   // the ring and letter badges need a colour, not the ink default
        const head = el('div', 'qhead'), q = el('div', 'qtext'); q.textContent = plainText(it.question ?? it.text);
        const R = 34, ring = el('div', 'qring'), NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
        svg.setAttribute('width', 2 * R + 12); svg.setAttribute('height', 2 * R + 12);
        const mk = (stroke, op) => { const c = document.createElementNS(NS, 'circle'); c.setAttribute('cx', R + 6); c.setAttribute('cy', R + 6); c.setAttribute('r', R); c.setAttribute('fill', 'none'); c.setAttribute('stroke', stroke); c.setAttribute('stroke-width', 8); c.setAttribute('stroke-linecap', 'round'); c.setAttribute('opacity', op); svg.append(c); return c; };
        mk('currentColor', 0.18); const arc = mk(col, 1); arc.setAttribute('stroke-dasharray', String(2 * Math.PI * R));
        const num = el('b'); num.style.fontSize = `${R * 0.9}px`; ring.append(svg, num); head.append(q, ring); node.append(head);
        const opts = (it.options || []).map((txt, i) => { const r = el('div', 'qopt'), b = el('i'); b.textContent = 'ABCD'[i] || String(i + 1); r.append(b, document.createTextNode(plainText(txt))); node.append(r); return r; });
        if (!(Number.isInteger(it.answer) && it.answer >= 0 && it.answer < opts.length)) this.warn(`quiz "${String(it.question).slice(0, 30)}": answer must be the index of one of its ${opts.length} options`);
        node.quiz = { arc, num, opts, C: 2 * Math.PI * R };
      }
      else { this.warn(`Unknown overlay kind "${it.kind}"`); continue; }
      this.cards.append(node); this.items.push({ it, node });
    }
  }

  update({ T, t, dur, S, camera, captions, scenes, idx }) {
    const { W, H } = { W: this.cfg.canvas.width, H: this.cfg.canvas.height };
    const z = this.cfg.safeZone, o = this.cfg.overlays; const usable = H - z.top - z.bottom;
    const inS = o.inSeconds, outS = o.outSeconds;
    for (const { it, node, tag, spot } of this.items) {
      const t0 = it.at ?? 0, t1 = it.until ?? dur;
      const vis = t >= t0 && t <= t1;
      if (!vis) { node.style.opacity = 0; continue; }
      const a = ease((t - t0) / inS) * ease((t1 - t) / outS); node.style.opacity = a;
      if (spot) { this.placeSpot(it, node, S, camera, a); continue; }
      if (node.count) {
        const C = node.count, k = 1 - Math.pow(1 - clamp((t - t0) / C.secs, 0, 1), 3), x = C.from + (C.to - C.from) * k;
        const txt = C.commas ? x.toLocaleString('en-IN', { minimumFractionDigits: C.dec, maximumFractionDigits: C.dec }) : x.toFixed(C.dec);
        C.el.textContent = `${C.pre}${txt}${C.suf}`;
      }
      if (node.quiz) {
        const Q = node.quiz, rv = it.reveal ?? t0 + (o.quizThinkSeconds ?? 3), left = Math.max(0, rv - t), k = clamp((t - t0) / Math.max(0.1, rv - t0), 0, 1);
        Q.arc.setAttribute('stroke-dashoffset', String(Q.C * k)); Q.num.textContent = left > 0 ? String(Math.ceil(left)) : '✓';
        const shown = t >= rv, pulse = shown ? 1 + 0.06 * Math.sin(clamp((t - rv) / 0.35, 0, 1) * Math.PI) : 1;
        Q.opts.forEach((r, i) => { const right = shown && i === it.answer; r.classList.toggle('right', right); r.style.opacity = shown && !right ? 0.4 : 1; r.style.transform = right ? `scale(${pulse})` : ''; });
      }
      if (node.lines) node.lines.forEach((row, i) => { row.style.opacity = ease((t - (t0 + 0.2 + i * (it.step ?? 1.2))) / 0.4); });
      if (tag) {
        const target = S.objIndex[it.target]; if (!target) { this.warn(`Tag target "${it.target}" not found`); node.style.opacity = 0; continue; }
        { const tx = String(it.text || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(); let self = false;   // one caption per thing: no tag repeating a label, none on a piece that labels itself
          if (target.userData.kind === 'group') target.traverse((m) => { if (m !== target && m.userData.kind === 'label' && m.visible) self = true; });
          if (self || (tx && S.shownLabelTexts && [...S.shownLabelTexts].some((l) => l === tx || (tx.length > 3 && l.length > 3 && (l.includes(tx) || tx.includes(l)))))) { node.style.opacity = 0; continue; } }
        target.updateWorldMatrix(true, true); this.tmp.setFromMatrixPosition(target.matrixWorld);
        if (it.offset) this.tmp.add(new THREE.Vector3(...it.offset));
        else {   // a group's origin can sit in empty air (a kit piece, a model standing on its feet far from the part): point at the shape
          const bb = this.tagBox || (this.tagBox = new THREE.Box3()), m = this.tagBox2 || (this.tagBox2 = new THREE.Box3()); bb.makeEmpty();
          target.traverse((q) => { if ((q.isMesh || q.isPoints) && q.geometry && !q.userData.helper && q.visible) { m.setFromObject(q); if (!m.isEmpty()) bb.union(m); } });
          if (!bb.isEmpty() && !bb.clone().expandByScalar(0.02 * bb.getSize(new THREE.Vector3()).length()).containsPoint(this.tmp)) bb.getCenter(this.tmp);
        }
        this.tmp.project(camera); this.lensNdc(this.tmp);
        const x = this.win.x + (this.tmp.x * 0.5 + 0.5) * this.win.width, y = this.win.y + (-this.tmp.y * 0.5 + 0.5) * this.win.height;
        if (node.pin) {
          const dist = it.distance ?? o.pinDistance, dirs = { right: [1, 0], left: [-1, 0], up: [0, -1], down: [0, 1] };
          const [ux, uy] = it.dx !== undefined || it.dy !== undefined ? [0, 0] : (dirs[it.side || 'right'] || dirs.right);
          const dx = it.dx ?? ux * dist, dy = it.dy ?? uy * dist, len = Math.hypot(dx, dy);
          node._tp = { x, y, dx, dy, a };
          node.style.transform = `translate(${x + dx}px, ${y + dy}px) translate(-50%, -50%) scale(${0.85 + 0.15 * a})`;
          node.pin.dot.style.transform = `translate(${-dx - 8}px, ${-dy - 8}px)`;
          node.pin.line.style.width = `${len}px`; node.pin.line.style.transform = `rotate(${Math.atan2(-dy, -dx)}rad)`;
        } else { node.style.transform = `translate(${x}px, ${y}px) translate(-50%, -140%) scale(${0.85 + 0.15 * a})`; node._tp = { x, y, a }; }
      } else {
        const anchors = this.layout.overlayAnchors || o.anchors;
        const anchor = anchors[it.anchor || 'upper'] ?? anchors.upper;
        const full = this.win.height === H;
        const y = full ? z.top + usable * anchor : this.win.y + this.win.height * anchor;
        node.style.left = `${this.win.x + z.side}px`; node.style.right = `${W - this.win.x - this.win.width + z.side}px`; node.style.top = `${y}px`;
        if (it.kind === 'pop' || it.kind === 'sticker') {   // overshoot pop-in, quick fade-out
          const k = clamp((t - t0) / 0.28, 0, 1), c1 = 1.70158, back = 1 + (c1 + 1) * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2);
          node.style.transform = `scale(${Math.max(0.01, back)}) rotate(${it.tilt ?? (it.kind === 'sticker' ? -3 : 0)}deg)`;
        } else node.style.transform = `translateY(${(1 - a) * 28}px) scale(${0.96 + 0.04 * a})`;
      }
    }
    this.declutter(S, camera);
    this.updateCaptions(T);
    this.updateFade(T, t, dur, scenes, idx);
  }

  // Tags never sit on each other or on a card: cards stay where the layout puts them, tags are placed in the order they appear,
  // and a tag that would collide moves to the nearest free spot (above, below, then beside); a pin's leader line follows it.
  declutter(S, camera) {
    if (this.cfg.overlays.declutter === false) return;
    const R = (r, p = 6) => ({ l: r.left - p, r: r.right + p, t: r.top - p, b: r.bottom + p });
    const hit = (A, B) => A.l < B.r && B.l < A.r && A.t < B.b && B.t < A.b;
    const placed = [], W = this.cfg.canvas.width, H = this.cfg.canvas.height;
    for (const { node, tag, spot } of this.items) if (!tag && !spot && +node.style.opacity > 0.05 && node.offsetWidth) placed.push(R(node.getBoundingClientRect(), 4));
    if (S && S.root && camera) {   // the scene's own 3D labels are obstacles too
      const b = new THREE.Box3(), v = new THREE.Vector3();
      S.root.traverse((n) => {
        if (n.userData.kind !== 'label' || !n.visible) return;
        for (let q = n; q; q = q.parent) if (q.visible === false) return;
        b.setFromObject(n); if (b.isEmpty()) return; let l = 1e9, r = -1e9, t = 1e9, bt = -1e9;
        for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(camera); if (v.z > 1) return;
          const x = this.win.x + (v.x * 0.5 + 0.5) * this.win.width, y = this.win.y + (-v.y * 0.5 + 0.5) * this.win.height; l = Math.min(l, x); r = Math.max(r, x); t = Math.min(t, y); bt = Math.max(bt, y); }
        if (r - l < 0.6 * W) placed.push({ l: l - 4, r: r + 4, t: t - 4, b: bt + 4 });
      });
    }
    const tags = this.items.filter((q) => q.tag && q.node._tp && +q.node.style.opacity > 0.05).sort((p, q) => (p.it.at ?? 0) - (q.it.at ?? 0));
    for (const q of tags) {
      const n = q.node, P = n._tp, w = n.offsetWidth, h = n.offsetHeight; if (!w || !h) continue;
      const cx0 = n.pin ? P.x + P.dx : P.x, cy0 = n.pin ? P.y + P.dy : P.y - 0.9 * h, st = h + 10;
      const box = (ox, oy) => ({ l: cx0 + ox - w / 2 - 6, r: cx0 + ox + w / 2 + 6, t: cy0 + oy - h / 2 - 4, b: cy0 + oy + h / 2 + 4 });
      const inside = (B) => B.l > 0 && B.r < W && B.t > 0 && B.b < H;
      let best = [0, 0];
      for (const [ox, oy] of [[0, 0], [0, -st], [0, st], [0, -2 * st], [0, 2 * st], [0.6 * w + 12, 0], [-0.6 * w - 12, 0], [0, -3 * st], [0, 3 * st]]) {
        const B = box(ox, oy); if (inside(B) && !placed.some((A) => hit(A, B))) { best = [ox, oy]; break; }
      }
      const [ox, oy] = best; placed.push(box(ox, oy));
      if (!ox && !oy) continue;
      const k = 0.85 + 0.15 * P.a;
      if (n.pin) {
        const dx = P.dx + ox, dy = P.dy + oy, len = Math.hypot(dx, dy);
        n.style.transform = `translate(${P.x + dx}px, ${P.y + dy}px) translate(-50%, -50%) scale(${k})`;
        n.pin.dot.style.transform = `translate(${-dx - 8}px, ${-dy - 8}px)`; n.pin.line.style.width = `${len}px`; n.pin.line.style.transform = `rotate(${Math.atan2(-dy, -dx)}rad)`;
      } else n.style.transform = `translate(${P.x + ox}px, ${P.y + oy}px) translate(-50%, -140%) scale(${k})`;
    }
  }

  // Where a projected point (NDC) actually appears after the lens's barrel distortion (the finish pass samples the picture at
  // q = p (1 + k|p|^2) / (1 + k/2) in uv units around the centre; solved for p), so labels stay on what they point at.
  lensNdc(v) {
    const k = this.lensK || 0; if (!k) return v;
    const qx = v.x * 0.5, qy = v.y * 0.5; let px = qx, py = qy;
    for (let i = 0; i < 3; i++) { const sc = (1 + k / 2) / (1 + k * (px * px + py * py)); px = qx * sc; py = qy * sc; }
    v.x = px * 2; v.y = py * 2; return v;
  }

  // Spotlight: a dark veil over the 3D window with a soft clear hole around the target's projected bounds.
  placeSpot(it, node, S, camera, a) {
    const target = S.objIndex[it.target];
    if (!target) { this.warn(`Spotlight target "${it.target}" not found`); node.style.opacity = 0; return; }
    const box = new THREE.Box3().setFromObject(target);
    if (box.isEmpty()) { node.style.opacity = 0; return; }
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < 8; i++) {
      this.tmp.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(camera); this.lensNdc(this.tmp);
      const x = (this.tmp.x * 0.5 + 0.5) * this.win.width, y = (-this.tmp.y * 0.5 + 0.5) * this.win.height;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, r = 0.5 * Math.hypot(x1 - x0, y1 - y0) * (it.pad ?? 0.85) + 20;
    const dim = it.dim ?? this.cfg.overlays.spotlightDim ?? 0.6;
    Object.assign(node.style, { left: `${this.win.x}px`, top: `${this.win.y}px`, width: `${this.win.width}px`, height: `${this.win.height}px`, opacity: a,
      background: `radial-gradient(circle at ${cx}px ${cy}px, rgba(0,0,0,0) ${r}px, rgba(0,0,0,${dim}) ${r * 1.45}px)` });
  }

  // A caption word is a keyword when it matches one of the reel's `keywords` (case and punctuation ignored; plurals and
  // simple endings count: "roots" matches "root"). Multi-word keywords colour each of their words.
  isKeyword(word) {
    if (!this.keywords || !this.keywords.length) return false;
    if (!this.keySet) { const n = (w) => String(w).toLowerCase().replace(/[^a-z0-9]/g, ''); this.keyNorm = n; this.keySet = new Set(this.keywords.flatMap((k) => String(k).split(/\s+/)).map(n).filter((w) => w.length >= 3)); }
    const w = this.keyNorm(word); if (w.length < 3) return false;
    return this.keySet.has(w) || [...this.keySet].some((k) => (w.startsWith(k) && w.length - k.length <= 3) || (k.startsWith(w) && k.length - w.length <= 3 && w.length >= 4));
  }

  updateCaptions(T) { this._renderCaptions(T, this.cfg.captions); }

  setCaptions(words) {
    this.words = words;
    const n = this.cfg.captions.wordsPerChunk; this.chunks = [];
    let cur = [];
    words.forEach((w, i) => {
      cur.push(w);
      const endsSentence = /[.!?,;:]$/.test(w.w);
      if (cur.length >= n || (endsSentence && cur.length >= 2) || i === words.length - 1) { this.chunks.push(cur); cur = []; }
    });
  }

  _renderCaptions(T, c) {
    if (!this.chunks) return;
    const H = this.cfg.canvas.height, z = this.cfg.safeZone;
    let chunk = null;
    for (let i = 0; i < this.chunks.length; i++) {
      const ch = this.chunks[i]; const next = this.chunks[i + 1];
      const start = ch[0].t0, end = next ? Math.min(ch[ch.length - 1].t1 + 0.35, next[0].t0) : ch[ch.length - 1].t1 + 0.4;
      if (T >= start - 0.02 && T < end) { chunk = ch; break; }
    }
    if (!chunk) { this.caps.innerHTML = ''; this.lastChunk = null; return; }
    if (chunk !== this.lastChunk) {
      this.caps.innerHTML = ''; const box = el('div', 'capbox'); this.spans = chunk.map((w) => { const s = el('span', 'w'); s.textContent = w.w; box.append(s); return s; });
      this.caps.append(box); this.lastChunk = chunk; box.style.fontSize = `${c.fontSize}px`; box.style.fontWeight = c.weight;
      const lc = this.layout.captions || {};
      if (lc.strokeColor) box.style.setProperty('--cap-stroke', lc.strokeColor); // captions sit on the layout's own background, not on the look
      box.style.bottom = `${lc.bottom ?? z.bottom + c.bottomOffsetFromSafe}px`; if (lc.fontSize) box.style.fontSize = `${lc.fontSize}px`;
    }
    chunk.forEach((w, i) => {
      const s = this.spans[i]; const active = T >= w.t0 && T < w.t1; const done = T >= w.t1;
      const k = active ? clamp((T - w.t0) / c.popSeconds, 0, 1) : 1;
      const scale = active ? 1 + (c.activeScale - 1) * Math.sin(k * Math.PI * 0.5) : 1;
      s.style.transform = `scale(${scale})`;
      const lcap = this.layout.captions || {};
      const key = this.isKeyword(w.w);
      s.style.color = active ? this.color(lcap.activeColor ?? c.activeColor) : key ? this.color(lcap.keywordColor ?? c.keywordColor ?? 'primary') : this.color(lcap.idleColor ?? c.idleColor);
      s.style.opacity = active || done ? 1 : 0.55;
    });
  }

  updateFade(T, t, dur, scenes, idx) {
    const def = (this.cfg.transitions && this.cfg.transitions.default) || { type: 'none' }; let a = 0;   // only 'dip' fades through colour; 'crossfade' is blended by the engine
    const own = scenes[idx].transition || def; const next = scenes[idx + 1]; const nxt = next ? (next.transition || def) : null;
    if (own.type === 'dip' && own.duration > 0 && idx > 0) a = Math.max(a, 1 - t / (own.duration / 2));
    if (nxt && nxt.type === 'dip' && nxt.duration > 0) a = Math.max(a, 1 - (dur - t) / (nxt.duration / 2));
    this.fade.style.opacity = clamp(a, 0, 1); this.fade.style.background = this.look.background.bottom;
  }
}

function el(tag, cls) { const e = document.createElement(tag); e.className = cls; return e; }
