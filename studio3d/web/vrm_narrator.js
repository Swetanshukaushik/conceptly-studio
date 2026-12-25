// A VRM character as the narrator: one loaded model shared by every scene, placed in the layout's narrator slot each frame.
// Everything is a function of the reel time, so re-renders and single stills agree:
//   body   - a relaxed base pose, breathing, a slow sway, and gestures blended in and out smoothly from the scene's cues
//   face   - blinks on a fixed pseudo-random schedule, a light smile while talking, eyes on the camera
//   mouth  - visemes from Rhubarb Lip Sync cues (spec.narrator.visemes), else shaped from the word timings
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

const DEG = Math.PI / 180;
const ease = (x) => { const u = Math.max(0, Math.min(1, x)); return u * u * (3 - 2 * u); };
const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

// Bone rotations in degrees [x, y, z] on the normalised humanoid (T-pose rest, model facing +z).
// "right" is the character's right hand, which is on the viewer's left: the side where the scene is when it stands on the right.
const POSES = {
  rest:     { leftUpperArm: [0, 0, 72], rightUpperArm: [0, 0, -72], leftLowerArm: [0, -12, 0], rightLowerArm: [0, 12, 0], leftHand: [0, 0, 6], rightHand: [0, 0, -6] },
  speak:    { leftUpperArm: [0, -12, 68], rightUpperArm: [0, 12, -68], leftLowerArm: [0, -48, 0], rightLowerArm: [0, 48, 0], leftHand: [0, 0, 10], rightHand: [0, 0, -10] },
  point:    { leftUpperArm: [0, -10, 70], rightUpperArm: [0, 38, -12], leftLowerArm: [0, -30, 0], rightLowerArm: [0, 10, 0], rightHand: [0, 0, 0], head: [0, 14, 0], spine: [0, 5, 0] },
  point_up: { leftUpperArm: [0, -10, 70], rightUpperArm: [0, 20, 38], leftLowerArm: [0, -30, 0], rightLowerArm: [0, 22, 0], head: [-6, 6, 0] },
  cheer:    { leftUpperArm: [0, -8, -50], rightUpperArm: [0, 8, 50], leftLowerArm: [0, -18, 0], rightLowerArm: [0, 18, 0], head: [-6, 0, 0], spine: [-3, 0, 0] },
  think:    { leftUpperArm: [0, -24, 64], rightUpperArm: [0, 40, -62], leftLowerArm: [0, -80, 0], rightLowerArm: [0, 128, 0], rightHand: [0, 0, -20], head: [4, -6, 8] },
  wave:     { leftUpperArm: [0, -10, 70], rightUpperArm: [0, 10, 34], leftLowerArm: [0, -30, 0], rightLowerArm: [0, 40, 0] },
};
POSES.idle = POSES.rest; POSES.hold = POSES.speak; POSES.raise_fist = POSES.point_up; POSES.bow = POSES.rest;
const BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'leftUpperArm', 'rightUpperArm', 'leftLowerArm', 'rightLowerArm', 'leftHand', 'rightHand', 'leftShoulder', 'rightShoulder'];

// Rhubarb mouth shapes -> VRM visemes (aa, ih, ou, ee, oh)
const SHAPES = { A: {}, B: { ih: 0.35, ee: 0.15 }, C: { ee: 0.55, aa: 0.2 }, D: { aa: 0.9 }, E: { oh: 0.75 }, F: { ou: 0.75 }, G: { ih: 0.4 }, H: { aa: 0.45, ih: 0.15 }, X: {} };
const VISEMES = ['aa', 'ih', 'ou', 'ee', 'oh'];

export class VRMNarrator {
  static async load(url) {
    const loader = new GLTFLoader(); loader.register((p) => new VRMLoaderPlugin(p));
    const gltf = await loader.loadAsync(url); const vrm = gltf.userData.vrm;
    VRMUtils.removeUnnecessaryVertices(gltf.scene); VRMUtils.combineSkeletons?.(gltf.scene); VRMUtils.rotateVRM0(vrm);
    vrm.scene.traverse((n) => { n.frustumCulled = false; if (n.isMesh) { n.castShadow = false; n.renderOrder = 10; } });
    return new VRMNarrator(vrm);
  }

  constructor(vrm) {
    this.vrm = vrm; this.node = new THREE.Group(); this.node.add(vrm.scene); this.lastT = null;
    this.bones = {}; for (const b of BONES) this.bones[b] = vrm.humanoid.getNormalizedBoneNode(b);
    this.apply(POSES.rest, 1); vrm.update(0); vrm.scene.updateMatrixWorld(true);
    const hips = this.bones.hips.getWorldPosition(new THREE.Vector3()), top = new THREE.Box3().setFromObject(vrm.scene).max.y;
    this.bust = Math.max(0.3, top - hips.y); this.hipsY = hips.y;   // hips to top of the head, in model units
    this.lookTarget = new THREE.Object3D(); if (vrm.lookAt) { vrm.lookAt.target = this.lookTarget; vrm.lookAt.autoUpdate = true; }
  }

  // Gesture windows for a scene: [{pose, a, b}] in scene seconds (same rules as the rig narrator).
  static windows(nr, spec, isLast) {
    const dur = spec.end - spec.start, base = nr.default_pose || 'speak', wins = [];
    for (const o of spec.overlays || []) {
      const pose = (nr.pose_by_overlay || {})[o.kind], a = typeof o.at === 'number' ? o.at : (o.at === undefined ? 0 : NaN);
      if (pose && pose !== base && Number.isFinite(a)) wins.push({ pose, a, b: typeof o.until === 'number' ? o.until : Math.min(dur, a + 4) });
    }
    if (spec.narrator_pose) wins.push({ pose: spec.narrator_pose, a: 0, b: dur });
    for (const c of spec.narrator_cues || []) {   // timed gestures from the scene (a counting piece points while it counts); times may be spoken words
      const a = +c.at; if (!POSES[c.pose] || !Number.isFinite(a)) continue;
      wins.push({ pose: c.pose, a: Math.max(0, a), b: Math.min(dur, Number.isFinite(+c.until) ? +c.until : a + 2.5) });
    }
    if (isLast && nr.last_scene_pose) wins.push({ pose: nr.last_scene_pose, a: Math.max(0, dur - 3), b: dur });
    return wins;
  }

  apply(pose, w, add = {}) {
    for (const b of BONES) {
      const n = this.bones[b]; if (!n) continue;
      const r = (pose[b] || [0, 0, 0]), a = add[b] || [0, 0, 0];
      n.rotation.set((r[0] * w + a[0]) * DEG, (r[1] * w + a[1]) * DEG, (r[2] * w + a[2]) * DEG);
    }
  }

  // Blend of the base pose with any gesture whose window is open; windows ease in and out over 0.45 s.
  pose(base, wins, t) {   // start from the base pose; each open gesture blends over it, the most recent one on top
    const P0 = POSES[base] || POSES.speak, out = {};
    for (const b of BONES) out[b] = (P0[b] || [0, 0, 0]).slice();
    for (const w of wins.slice().sort((x, y) => x.a - y.a)) {
      const k = ease((t - w.a + 0.45) / 0.45) * (1 - ease((t - w.b) / 0.45)), P = POSES[w.pose];
      if (!(k > 0) || !P) continue;
      for (const b of BONES) { const r = P[b] || [0, 0, 0]; for (let i = 0; i < 3; i++) out[b][i] += (r[i] - out[b][i]) * k; }
    }
    return out;
  }

  mouth(T, visemes, voiceFn) {
    const out = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };
    if (visemes && visemes.length) {   // crossfade 70 ms from the previous shape into each new one
      let lo = 0, hi = visemes.length - 1, i = -1;
      while (lo <= hi) { const m = (lo + hi) >> 1; if (T < visemes[m].t0) hi = m - 1; else if (T >= visemes[m].t1) lo = m + 1; else { i = m; break; } }
      if (i < 0) return out;
      const cur = SHAPES[visemes[i].v] || {}, prev = i > 0 ? SHAPES[visemes[i - 1].v] || {} : {}, k = ease((T - visemes[i].t0) / 0.07);
      for (const v of VISEMES) out[v] = (cur[v] || 0) * k + (prev[v] || 0) * (1 - k);
      return out;
    }
    const a = voiceFn ? voiceFn(T) : 0;   // no cues: open and round the mouth with the syllable envelope
    out.aa = 0.75 * a; out.oh = 0.25 * a * (0.5 + 0.5 * Math.sin(T * 9.1)); out.ih = 0.15 * a;
    return out;
  }

  static blink(T) {   // a blink every 2.2-4.8 s, 0.16 s long (sometimes a double blink)
    let t0 = 0.9, n = 0;
    while (t0 < T - 0.4 && n < 4000) { t0 += 2.2 + 2.6 * hash(++n); }
    const d = (x) => Math.max(0, 1 - Math.abs(x) / 0.08);
    return Math.max(d(T - t0), d(T - (t0 - 0)), hash(n + 0.5) > 0.82 ? d(T - t0 - 0.24) : 0);
  }

  frame({ cam, scene, T, t, spec, slot, nr, wins, voiceFn, talking }) {
    if (this.node.parent !== scene) scene.add(this.node);
    const vrm = this.vrm, base = nr.default_pose || 'speak';
    // body: gesture blend + breathing + sway + talking emphasis
    const P = this.pose(base, wins, t);
    const breath = Math.sin(T * 2 * Math.PI / 4.2), sway = Math.sin(T * 0.53) * 0.6 + Math.sin(T * 0.91 + 1.3) * 0.4;
    const amp = voiceFn ? voiceFn(T) : 0, beat = talking ? amp : 0;
    const waving = wins.reduce((m, w) => w.pose === 'wave' ? Math.max(m, ease((t - w.a) / 0.45) * (1 - ease((t - w.b) / 0.45))) : m, 0);
    const add = {
      spine: [breath * 0.8, sway * 1.4, sway * 0.6], chest: [breath * 1.2, 0, 0],
      neck: [Math.sin(T * 1.7) * 1.2 + beat * 2, Math.sin(T * 0.77) * 2.5, 0],
      head: [Math.sin(T * 1.13 + 0.4) * 1.6 + beat * 1.5, Math.sin(T * 0.61 + 2) * 3, Math.sin(T * 0.47) * 1.5],
      rightLowerArm: [0, beat * 8 * Math.sin(T * 5.3), waving * 22 * Math.sin(T * 9)], leftLowerArm: [0, -beat * 6 * Math.sin(T * 4.7 + 1), 0],
      leftShoulder: [0, 0, -breath * 0.8], rightShoulder: [0, 0, breath * 0.8],
    };
    for (const b of BONES) { const n = this.bones[b]; if (!n) continue; const r = P[b], a = add[b] || [0, 0, 0]; n.rotation.set((r[0] + a[0]) * DEG, (r[1] + a[1]) * DEG, (r[2] + a[2]) * DEG); }
    // face
    const em = vrm.expressionManager;
    if (em) {
      const m = this.mouth(T, nr.visemes, voiceFn); for (const v of VISEMES) em.setValue(v, Math.min(1, m[v]));
      em.setValue('blink', VRMNarrator.blink(T));
      const cheering = wins.some((w) => w.pose === 'cheer' && t > w.a && t < w.b);
      em.setValue('happy', cheering ? 0.4 : talking ? 0.18 : 0.1);
    }
    // Springs (hair, cloth) are simulated with the character standing still at the origin at natural size, so camera moves
    // and the slot's scale never fling the hair; the result is then carried into the slot. A time jump resets them.
    this.node.position.set(0, 0, 0); this.node.quaternion.identity(); this.node.scale.setScalar(1); this.node.updateMatrixWorld(true);
    this.lookTarget.position.set(0, this.hipsY + this.bust * 0.85, 4); this.lookTarget.updateMatrixWorld(true);   // eyes to the lens (straight ahead here)
    const dt = this.lastT === null ? null : T - this.lastT; this.lastT = T;
    if (dt === null || dt < 0 || dt > 0.25) { vrm.update(0); vrm.springBoneManager?.reset(); vrm.update(0); } else vrm.update(dt);
    // place in the slot, facing the camera (same geometry as the rig narrator)
    const d = nr.distance ?? 2.4, visH = 2 * d * Math.tan(cam.fov * DEG / 2), visW = visH * cam.aspect;
    const sc = (slot.heightFrac * visH) / this.bust, sign = (nr.side || slot.side) === 'left' ? -1 : 1;
    const halfW = 0.28 * sc, x = sign * (visW / 2 - slot.marginFrac * visW - halfW), hipsY = -visH / 2 + slot.bottomFrac * visH;
    const local = new THREE.Vector3(x, hipsY - this.hipsY * sc, -d).applyQuaternion(cam.quaternion);
    this.node.position.copy(cam.position).add(local);
    this.node.quaternion.copy(cam.quaternion).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (nr.yaw_degrees ?? -14) * DEG * -sign, 0)));
    this.node.scale.setScalar(sc);
  }
}

// ---------- A MakeHuman character (GLB, game-engine rig, Oculus visemes + ARKit face units) ----------
// Arms are posed by aiming each bone at a direction in the character's own space (+x its left, +y up, +z towards the
// viewer), so the poses work on any rig; the trunk and head turn by small angles about the character's axes.
const AIM = {   // [upper arm dir, forearm dir] for the LEFT arm; the right arm mirrors x unless it has its own entry
  rest:     { l: [[0.2, -1, 0.04], [0.12, -1, 0.22]] },
  speak:    { l: [[0.26, -1, 0.2], [0.18, -0.35, 1]] },
  point:    { l: [[0.22, -1, 0.08], [0.15, -1, 0.3]], r: [[-1, -0.2, 0.5], [-1, 0.02, 0.55]] },
  point_up: { l: [[0.22, -1, 0.08], [0.15, -1, 0.3]], r: [[-0.45, 0.85, 0.25], [-0.2, 1, 0.15]] },
  cheer:    { l: [[0.6, 0.8, 0.12], [0.3, 1, 0.05]] },
  think:    { l: [[0.25, -1, 0.25], [-0.2, -0.1, 1]], r: [[-0.12, -1, 0.42], [0.35, 0.85, 0.55]] },
  wave:     { l: [[0.22, -1, 0.08], [0.15, -1, 0.3]], r: [[-0.75, 0.55, 0.2], [-0.15, 1, 0.12]] },
};
AIM.idle = AIM.rest; AIM.hold = AIM.speak; AIM.raise_fist = AIM.point_up; AIM.bow = AIM.rest;
const TURN = { point: { head: [0, -12, 0], spine: [0, -5, 0] }, point_up: { head: [-6, -6, 0] }, cheer: { head: [-6, 0, 0] }, think: { head: [5, 6, 7] } };
const RHUBARB_TO_OCULUS = { A: { viseme_PP: 1 }, B: { viseme_kk: 0.7, viseme_DD: 0.3 }, C: { viseme_E: 0.85 }, D: { viseme_aa: 1 }, E: { viseme_O: 0.95 },
  F: { viseme_U: 0.95 }, G: { viseme_FF: 1 }, H: { viseme_nn: 0.8 }, X: { viseme_sil: 1 } };
const MAP = { hips: 'pelvis', spine: 'spine_01', chest: 'spine_02', upperChest: 'spine_03', neck: 'neck_01', head: 'head',
  lu: 'upperarm_l', ll: 'lowerarm_l', lh: 'hand_l', ru: 'upperarm_r', rl: 'lowerarm_r', rh: 'hand_r',
  lt: 'thigh_l', lc: 'calf_l', lf: 'foot_l', rt: 'thigh_r', rc: 'calf_r', rf: 'foot_r', el: 'eye_l', er: 'eye_r' };

// Stress in the narration: a soft bump just after each content word starts (longer words weigh more), for nods, brows and hand beats.
function accent(words, T) {
  let a = 0;
  for (const w of words || []) {
    if (w.t0 > T + 0.4) break;
    if (w.t0 < T - 0.6) continue;
    const n = String(w.w || '').replace(/[^\p{L}\p{N}]/gu, '').length; if (n < 4) continue;
    a += Math.min(1, n / 7) * Math.exp(-(((T - w.t0 - 0.08) / 0.14) ** 2));
  }
  return Math.min(1, a);
}

// Talking gestures, as a real explainer moves: each stressed word picks one gesture (right hand opens to the side, left hand
// opens, both palms turn up, a forward beat), eased in, held while the word is said and let go; a question ends in a small
// palms-out shrug; every sentence gets its own slight head tilt. Pure functions of time, so every render agrees.
const ghash = (k) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const GEST = [
  { r: [[-0.1, 0.1, 0.06], [-0.38, 0.5, 0.12]] },                                   // right hand opens out to the side
  { l: [[0.1, 0.1, 0.06], [0.38, 0.5, 0.12]] },                                     // left hand opens out
  { l: [[0.06, 0.06, 0.1], [0.26, 0.34, 0.2]], r: [[-0.06, 0.06, 0.1], [-0.26, 0.34, 0.2]] },   // both palms up: "you see?"
  { r: [[0, 0.12, 0.16], [0.04, 0.3, 0.4]] },                                       // a beat forward, towards the viewer
];
function talkGesture(words, T) {
  const out = { l: [[0, 0, 0], [0, 0, 0]], r: [[0, 0, 0], [0, 0, 0]], shrug: 0, tilt: [0, 0], lean: 0 };
  if (!words || !words.length) return out;
  let si = 0, sStart = words[0].t0, lastEnd = -1;
  for (let i = 0; i < words.length; i++) {
    const w = words[i], txt = String(w.w || ''), n = txt.replace(/[^\p{L}\p{N}]/gu, '').length, t1 = w.t1 ?? w.t0 + 0.35;
    if (w.t0 > T + 0.5) break;
    if (n >= 4 && i % 2 === 0 || n >= 7) {   // not every word: every other stressed word, and every long one
      const k = ease((T - w.t0 + 0.18) / 0.22) * (1 - ease((T - t1 - 0.25) / 0.4)) * Math.min(1, n / 6);
      if (k > 0) { const g = GEST[Math.floor(ghash(i) * GEST.length)]; for (const sd of ['l', 'r']) if (g[sd]) for (const j of [0, 1]) for (const c of [0, 1, 2]) out[sd][j][c] += g[sd][j][c] * k; }
    }
    if (/[?]$/.test(txt)) out.shrug = Math.max(out.shrug, ease((T - t1 + 0.1) / 0.25) * (1 - ease((T - t1 - 0.6) / 0.45)));
    if (/[.!?]$/.test(txt)) { if (T >= t1) { si++; sStart = t1; } }
    lastEnd = t1;
  }
  const a = (ghash(si * 7.3) - 0.5) * 8, b = (ghash(si * 3.1 + 2) - 0.5) * 8, prev = [(ghash((si - 1) * 7.3) - 0.5) * 8, (ghash((si - 1) * 3.1 + 2) - 0.5) * 8], k = ease((T - sStart) / 0.6);
  out.tilt = [prev[0] + (a - prev[0]) * k, prev[1] + (b - prev[1]) * k];
  out.lean = T < lastEnd + 0.6 ? ease((T - words[0].t0 + 0.3) / 0.6) : 1 - ease((T - lastEnd - 0.6) / 0.8);
  return out;
}

// ---------------------------------------------------------------------------------------------------------------
// A presenter inside the scene (scene key `presenter`), as a pure function of the scene time t:
//   { "at": [x, z], "face": "camera" | "<object id>" | degrees, "speed": 0.9, "y": 0, "scale": 1,
//     "moves": [ {"at": 1.0, "walk_to": [x, z] | "<object id>"}, {"at": 3, "point_at": "<id>", "until": 5}, {"at": 6, "face": "camera"},
//                {"at": 2, "pick_up": "<id>", "hand": "right"}, {"at": 5, "put_down": "<id>", "on": [x, y, z] | "<object id>"},
//                {"at": 7, "sit_on": "<object id>" | [x, z], "height": 0.46, "until": 10} ] }
// `at`/`until` may be spoken words ({"word": "..."}), resolved by the engine before this runs.
const angLerp = (a, b, k) => { let d = ((b - a + Math.PI) % (2 * Math.PI)); if (d < 0) d += 2 * Math.PI; return a + (d - Math.PI) * k; };
export function presenterTrack(P, t, find, camPos) {
  const V = (x, z) => new THREE.Vector3(x, P.y ?? 0, z), speed = P.speed ?? 0.9, STRIDE = 1.25;
  const start = Array.isArray(P.at) ? V(P.at[0], P.at[1]) : V(1.2, 0);
  const yawTo = (from, spec) => {
    if (typeof spec === 'number') return spec * DEG;
    const tgt = spec === 'camera' || spec == null ? camPos : find(spec);
    if (!tgt) return 0;   // facing +z, towards the default camera
    return Math.atan2(tgt.x - from.x, tgt.z - from.z);
  };
  const moves = (P.moves || []).slice().sort((a, b) => (a.at ?? 0) - (b.at ?? 0));
  let pos = start.clone(), dist = 0, walk = null, free = -1e9, face = P.face ?? 'camera', faceAt = -1e9, prevFace = face, point = null;
  for (const m of moves) {
    const at = m.at ?? 0;
    if (m.walk_to !== undefined) {
      const t0 = Math.max(at, free);
      let to;
      if (Array.isArray(m.walk_to)) to = V(m.walk_to[0], m.walk_to[1]);
      else { const o = find(m.walk_to); if (!o) continue; const away = pos.clone().sub(V(o.x, o.z)); away.y = 0; if (away.lengthSq() < 1e-6) away.set(1, 0, 0);
        away.normalize(); const sz = find(m.walk_to, 'size'), hx = sz ? sz.x / 2 : 0, hz = sz ? sz.z / 2 : 0;   // from the object's edge, not its centre
        const edge = Math.min(Math.abs(away.x) > 1e-6 ? hx / Math.abs(away.x) : Infinity, Math.abs(away.z) > 1e-6 ? hz / Math.abs(away.z) : Infinity);
        to = V(o.x, o.z).add(away.multiplyScalar((Number.isFinite(edge) ? edge : 0) + (m.gap ?? 0.35))); }   // stop beside it, on the side they come from
      const L = pos.distanceTo(to), dur = L / speed + 0.4;
      if (t < t0) break;
      if (t < t0 + dur) { const u = (t - t0) / dur, k = ease(u); const s = L * k; walk = { from: pos.clone(), to, u, dur, s: dist + s, dir: to.clone().sub(pos).normalize() }; pos = pos.clone().lerp(to, k); dist += s; free = t0 + dur; break; }
      pos = to; dist += L; free = t0 + dur; walk = null;
    } else if (m.face !== undefined) { if (t >= at) { prevFace = face; face = m.face; faceAt = at; } }
    if (m.point_at !== undefined) { const until = m.until ?? at + 2.5; if (t > at - 0.45 && t < until + 0.45) point = { id: m.point_at, w: ease((t - at + 0.45) / 0.45) * (1 - ease((t - until) / 0.45)) }; }
  }
  // props: reach for it, hold it up for the camera, reach to where it goes and let go
  const holds = [];
  for (const m of moves) {
    if (m.pick_up === undefined) continue;
    const pick = m.at ?? 0, drop = moves.find((d) => d.put_down === m.pick_up && (d.at ?? 0) > pick), dt = drop ? drop.at ?? 0 : Infinity;
    const side = (m.hand || 'right') === 'left' ? 'l' : 'r', R = 0.55;
    let reach = null, reachW = 0, holdW = 0, state = t < pick ? 'free' : t < dt ? 'held' : 'placed';
    let on = null;
    if (drop) { const o = drop.on; on = Array.isArray(o) ? new THREE.Vector3(o[0], o[1], o[2]) : o ? find(o, 'top') : null; }
    if (t > pick - R && t < pick + 0.35) { reach = find(m.pick_up); reachW = t < pick ? ease((t - pick + R) / R) : 1 - ease((t - pick) / 0.35); }
    if (state === 'held') holdW = Math.min(ease((t - pick) / 0.5), dt === Infinity ? 1 : 1 - ease((t - dt + R) / R));
    if (drop && on && t > dt - R && t < dt + 0.45) { reach = on.clone().add(new THREE.Vector3(0, 0.08, 0)); reachW = t < dt ? ease((t - dt + R) / R) : 1 - ease((t - dt) / 0.45); }
    holds.push({ id: m.pick_up, side, state, reach, reachW, holdW, on });
  }
  // sitting: lower onto a seat and get up again
  let sit = null;
  for (const m of moves) {
    if (m.sit_on === undefined) continue;
    const a = m.at ?? 0, u = m.until ?? Infinity, w = ease((t - a) / 0.9) * (u === Infinity ? 1 : 1 - ease((t - u) / 0.9));
    if (w <= 0) continue;
    const seat = Array.isArray(m.sit_on) ? V(m.sit_on[0], m.sit_on[1]) : (() => { const o = find(m.sit_on); return o ? V(o.x, o.z) : pos.clone(); })();
    sit = { w, height: m.height ?? 0.46 }; pos = pos.clone().lerp(seat, w);
  }
  const tgt = point && find(point.id);
  let stand = yawTo(pos, face);
  if (faceAt > -1e9) stand = angLerp(yawTo(pos, prevFace), stand, ease((t - faceAt) / 0.6));
  if (tgt && (face === 'camera' || face == null)) stand = angLerp(stand, yawTo(pos, point.id), 0.4 * point.w);   // open up towards what he shows
  let yaw = stand, walkW = 0, phase = 0;
  if (walk) {
    walkW = Math.min(ease(walk.u * walk.dur / 0.35), ease((1 - walk.u) * walk.dur / 0.35));
    yaw = angLerp(stand, Math.atan2(walk.dir.x, walk.dir.z), Math.min(1, walkW * 1.6));
    phase = (walk.s / STRIDE) * 2 * Math.PI;
  }
  const shown = holds.find((h) => h.reachW > 0.3 && h.reach);
  return { pos, yaw, walkW, phase, point: tgt ? { target: tgt, w: point.w } : null, holds, sit,
    look: tgt && point.w > 0.3 ? tgt : shown ? shown.reach : camPos };
}

export class HumanNarrator {
  clone(nr = {}) { return new HumanNarrator(SkeletonUtils.clone(this.root), nr); }   // another actor of the same kind

  static async load(url, nr = {}) {
    const gltf = await new GLTFLoader().loadAsync(url);
    gltf.scene.traverse((n) => {
      if (!n.isMesh) return; n.frustumCulled = false; n.castShadow = false; n.renderOrder = 10;
      for (const m of [].concat(n.material)) {   // MakeHuman exports everything as see-through: only hair, brows and lashes need cut-outs
        const name = m.name || n.name;
        if (/high-poly|low-poly|eye(?!brow|lash)/i.test(name)) { m.transparent = true; m.depthWrite = false; n.renderOrder = 11; continue; }   // eyes: the cornea is see-through
        const cut = /hair|eyebrow|eyelash|lash|brow/i.test(name);
        m.transparent = false; m.depthWrite = true; if (!cut) m.opacity = 1;
        if (cut) { m.alphaTest = 0.35; m.alphaToCoverage = true; m.side = THREE.DoubleSide; m.roughness = 0.55; }   // soft hair edges with MSAA
        if (/body|skin/i.test(name)) {   // skin: soft sheen instead of plastic, optional tone
          m.roughness = 0.62; m.metalness = 0; if (nr.skin_tint) m.color.multiply(new THREE.Color(...nr.skin_tint));
        }
        if (cut && nr.hair_tint && /hair/i.test(name)) m.color.multiply(new THREE.Color(...nr.hair_tint));
        if (/teeth|tongue/i.test(name)) m.roughness = 0.4;
        m.needsUpdate = true;
      }
    });
    return new HumanNarrator(gltf.scene, nr);
  }

  constructor(root, nr = {}) {
    this.root = root; this.node = new THREE.Group(); this.node.add(root); this.lastT = null;
    // Portrait lighting for the presenter alone: short-reach lights hug the character and fade before the scene behind it
    const L = nr.lights || {};
    this.key = new THREE.PointLight(L.key ?? '#fff1e0', L.keyI ?? 1.6, 0, 2); this.fill = new THREE.PointLight(L.fill ?? '#dfe8ff', L.fillI ?? 0.6, 0, 2);
    this.rim = new THREE.PointLight(L.rim ?? '#ffffff', L.rimI ?? 2.4, 0, 2);
    if (!nr.noLights) for (const l of [this.key, this.fill, this.rim]) this.node.add(l);   // scene actors share the scene's light
    const byName = {}; root.traverse((n) => { if (n.isBone) byName[n.name] = n; });
    this.b = {}; for (const [k, v] of Object.entries(MAP)) this.b[k] = byName[v];
    this.rest = new Map(); for (const n of Object.values(this.b)) if (n) this.rest.set(n, n.quaternion.clone());
    this.face = []; root.traverse((n) => { if (n.isMesh && n.morphTargetDictionary && 'viseme_aa' in n.morphTargetDictionary) this.face.push(n); });
    root.updateMatrixWorld(true);
    const hips = this.b.hips.getWorldPosition(new THREE.Vector3()), top = new THREE.Box3().setFromObject(root).max.y;
    this.bust = Math.max(0.3, top - hips.y); this.hipsY = hips.y;
    const headY = top - this.bust * 0.12, r = this.bust;   // lights in the character's own space (it faces +z)
    this.key.position.set(0.55 * r, headY + 0.35 * r, 0.9 * r); this.fill.position.set(-0.8 * r, headY - 0.1 * r, 0.7 * r); this.rim.position.set(-0.35 * r, headY + 0.45 * r, -0.7 * r);
    for (const l of [this.key, this.fill, this.rim]) l.userData.base = l.intensity;
    this.supportsWorld = !!(this.b.lt && this.b.rt);   // legs to walk on
    this.axis = {};   // each arm bone's direction towards its child, in its own rest space
    for (const [k, c] of [['lu', 'll'], ['ll', 'lh'], ['ru', 'rl'], ['rl', 'rh']]) this.axis[k] = this.b[c].position.clone().normalize();
    for (const k of ['el', 'er']) if (this.b[k]) this.axis[k] = new THREE.Vector3(0, 0, 1).applyQuaternion(this.b[k].getWorldQuaternion(new THREE.Quaternion()).invert());   // eyes look along +z at rest
  }

  morph(name, v) { for (const m of this.face) { const i = m.morphTargetDictionary[name]; if (i !== undefined) m.morphTargetInfluences[i] = v; } }

  aim(key, dir) {   // turn the bone (from its rest) so its axis points along `dir` (character space)
    const n = this.b[key], restQ = this.rest.get(n); n.quaternion.copy(restQ); n.parent.updateMatrixWorld(true);
    const rootQ = this.root.getWorldQuaternion(new THREE.Quaternion());
    const want = new THREE.Vector3(...dir).normalize().applyQuaternion(rootQ);   // world
    const pq = n.parent.getWorldQuaternion(new THREE.Quaternion()).invert(); want.applyQuaternion(pq);   // parent space
    const now = this.axis[key].clone().applyQuaternion(restQ);
    n.quaternion.premultiply(new THREE.Quaternion().setFromUnitVectors(now.normalize(), want.normalize())); n.updateMatrixWorld(true);
  }

  turn(key, deg) {   // small rotation about the character's own axes, on top of the rest pose
    const n = this.b[key]; if (!n) return; n.quaternion.copy(this.rest.get(n));
    const rootQ = this.root.getWorldQuaternion(new THREE.Quaternion()), pq = n.parent.getWorldQuaternion(new THREE.Quaternion());
    const d = new THREE.Quaternion().setFromEuler(new THREE.Euler(deg[0] * DEG, deg[1] * DEG, deg[2] * DEG, 'YXZ'));
    const local = pq.clone().invert().multiply(rootQ).multiply(d).multiply(rootQ.clone().invert()).multiply(pq);
    n.quaternion.premultiply(local); n.updateMatrixWorld(true);
  }

  gaze(target, T) {   // both eyes on the target, with small quick darts every second or so, within what eyes can turn
    if (!this.b.el || !target) return;
    const inv = this.node.quaternion.clone().invert(), k = Math.floor(T * 1.15 + 0.3 * Math.sin(T * 0.7)), dart = [(hash(k) - 0.5) * 0.07, (hash(k + 41) - 0.5) * 0.05];
    for (const e of ['el', 'er']) {
      const p = this.b[e].getWorldPosition(new THREE.Vector3()), d = target.clone().sub(p).applyQuaternion(inv).normalize();
      let yaw = Math.atan2(d.x, d.z) + dart[0], pit = Math.asin(Math.max(-1, Math.min(1, d.y))) + dart[1];
      yaw = Math.max(-1.0, Math.min(1.0, yaw)); pit = Math.max(-0.5, Math.min(0.5, pit));
      this.aim(e, [Math.sin(yaw) * Math.cos(pit), Math.sin(pit), Math.cos(yaw) * Math.cos(pit)]);
    }
  }

  frame({ cam, scene, T, t, slot, nr, wins, voiceFn, talking, world, words }) {
    if (this.node.parent !== scene) scene.add(this.node);
    const W = world && this.supportsWorld ? presenterTrack(world.P, t, world.find, cam.position) : null, wsc = W ? (world.P.scale ?? 1) * (world.units ?? 1) : 1;
    if (W) {   // in the scene: stand where the track says, at real size
      this.node.position.copy(W.pos); this.node.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), W.yaw); this.node.scale.setScalar(wsc);
    } else { this.node.position.set(0, 0, 0); this.node.quaternion.identity(); this.node.scale.setScalar(1); }
    this.node.updateMatrixWorld(true);
    const toChar = (v) => v.clone().sub(this.node.position).applyQuaternion(this.node.quaternion.clone().invert());   // world point -> character space (faces +z)
    const busy = W ? Math.max(W.walkW, W.point ? W.point.w : 0) : 0;   // walking or pointing: no other gesture
    const base = nr.default_pose || 'speak', open = wins.slice().sort((x, y) => x.a - y.a)
      .map((w) => [w, ease((t - w.a + 0.45) / 0.45) * (1 - ease((t - w.b) / 0.45)) * (1 - busy)]).filter(([w, k]) => k > 0 && AIM[w.pose]);
    const acc = talking ? accent(words, T) : 0;
    const amp = voiceFn ? voiceFn(T) : 0, beat = talking ? amp : 0, breath = Math.sin(T * 2 * Math.PI / 4.2);
    const sway = Math.sin(T * 0.53) * 0.6 + Math.sin(T * 0.91 + 1.3) * 0.4;
    const mix = (pose) => { const P = AIM[pose] || AIM.speak, mir = (v) => [-v[0], v[1], v[2]]; return { l: P.l, r: P.r || P.l.map(mir) }; };
    let arms = mix(base); const lerp3 = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
    let turns = { head: [0, 0, 0], spine: [0, 0, 0] };
    for (const [w, k] of open) {
      const P = mix(w.pose); arms = { l: arms.l.map((v, i) => lerp3(v, P.l[i], k)), r: arms.r.map((v, i) => lerp3(v, P.r[i], k)) };
      const tr = TURN[w.pose] || {}; for (const b of ['head', 'spine']) turns[b] = lerp3(turns[b], tr[b] || [0, 0, 0], k);
    }
    const waving = open.reduce((m, [w, k]) => (w.pose === 'wave' ? Math.max(m, k) : m), 0);
    let look = [0, 0];   // head yaw and pitch towards what he looks at, degrees
    if (W) {
      if (W.walkW > 0) {   // arms swing against the legs
        const sw = Math.sin(W.phase), A = (sd, k) => [[0.16 * sd, -1, -0.38 * k], [0.1 * sd, -1, -0.38 * k + 0.3]];
        const wa = { l: A(1, sw), r: A(-1, -sw) };
        arms = { l: arms.l.map((v, i) => lerp3(v, wa.l[i], W.walkW)), r: arms.r.map((v, i) => lerp3(v, wa.r[i], W.walkW)) };
      }
      if (W.sit) {   // hands rest on the lap
        const L = (sd) => [[0.12 * sd, -0.9, 0.45], [-0.12 * sd, -0.35, 1]];
        arms = { l: arms.l.map((v, i) => lerp3(v, L(1)[i], W.sit.w)), r: arms.r.map((v, i) => lerp3(v, L(-1)[i], W.sit.w)) };
      }
      for (const h of W.holds) {   // a held prop is shown at chest height, in front; reaching goes straight for the object or the spot
        const sd = h.side === 'l' ? 1 : -1, H = [[0.2 * sd, -0.72, 0.55], [-0.08 * sd, 0.6, 1]];
        if (h.holdW > 0) arms[h.side] = arms[h.side].map((v, i) => lerp3(v, H[i], h.holdW));
        if (h.reach && h.reachW > 0) {
          const sh = new THREE.Vector3(0.18 * sd * wsc, 1.4 * wsc, 0).applyQuaternion(this.node.quaternion).add(this.node.position);
          const d = h.reach.clone().sub(sh).applyQuaternion(this.node.quaternion.clone().invert()).normalize(), dir = [d.x, d.y, d.z];
          arms[h.side] = arms[h.side].map((v) => lerp3(v, dir, h.reachW));
        }
      }
      if (W.point && W.point.w > 0) {   // the arm on the object's side reaches for it
        const sh = new THREE.Vector3(0, 1.4 * wsc, 0).applyQuaternion(this.node.quaternion).add(this.node.position);
        const d = W.point.target.clone().sub(sh).applyQuaternion(this.node.quaternion.clone().invert()).normalize(), dir = [d.x, d.y, d.z];
        const side = d.x >= 0 ? 'l' : 'r'; arms[side] = arms[side].map((v) => lerp3(v, dir, W.point.w));
      }
      if (W.look) { const q = toChar(W.look).sub(new THREE.Vector3(0, 1.55 * wsc, 0));
        look = [Math.max(-25, Math.min(25, -Math.atan2(q.y, Math.hypot(q.x, q.z)) / DEG)), Math.max(-55, Math.min(55, Math.atan2(q.x, q.z) / DEG))]; }
      if (this.b.lt) {   // the walk cycle: thighs swing, knees fold on the swing, feet stay flat
        this.turn('hips', [0, 5 * Math.sin(W.phase) * W.walkW, 0]);
        for (const [sd, ph] of [['l', W.phase], ['r', W.phase + Math.PI]]) {
          const sw = W.sit ? W.sit.w : 0;
          const th = -24 * Math.sin(ph) * W.walkW - 86 * sw, kn = (6 + 44 * Math.max(0, Math.cos(ph)) ** 1.4) * W.walkW + 86 * sw;
          this.turn(sd + 't', [th, 0, 0]); this.turn(sd + 'c', [kn, 0, 0]); this.turn(sd + 'f', [-(th + kn) * 0.55, 0, 0]);
        }
        this.node.position.y += -0.022 * wsc * W.walkW * Math.abs(Math.sin(W.phase));   // the body dips between steps
        if (W.sit) this.node.position.y += (W.sit.height + 0.09 - this.hipsY) * wsc * W.sit.w;   // hips down onto the seat
        this.node.updateMatrixWorld(true);
      }
    }
    const free0 = (1 - busy) * (W ? 1 - Math.max(W.walkW, W.sit ? W.sit.w : 0, ...W.holds.map((h) => h.holdW || 0)) : 1);
    const TG = talking && free0 > 0 ? talkGesture(words, T) : { l: [[0, 0, 0], [0, 0, 0]], r: [[0, 0, 0], [0, 0, 0]], shrug: 0, tilt: [0, 0], lean: 0 };
    if (free0 > 0) {   // talking hands and a shrug at questions, on top of the pose
      const add = (v, d, k) => v.map((x, i) => x + d[i] * k), sh = TG.shrug * free0;
      arms = { l: [add(arms.l[0], TG.l[0], free0), add(add(arms.l[1], TG.l[1], free0), [0.3, 0.25, 0.1], sh)],
               r: [add(arms.r[0], TG.r[0], free0), add(add(arms.r[1], TG.r[1], free0), [-0.3, 0.25, 0.1], sh)] };
    }
    // trunk and head first (the arms hang from them), then the arms
    const ws = Math.sin(T * 2 * Math.PI / 7.3 + 0.8) * (W ? 1 - Math.max(W.walkW, W.sit ? W.sit.w : 0) : 1);   // weight from hip to hip
    if (!W || (!W.walkW && !W.sit)) this.turn('hips', [0, 0, 2.2 * ws]);
    this.turn('spine', [breath * 0.6 + turns.spine[0] + acc * 1.2 + 2.0 * TG.lean * free0, sway * 1.2 + turns.spine[1], sway * 0.5 + turns.spine[2] - 3.0 * ws]);
    this.turn('chest', [breath * 1.0, 0, 0]);
    this.turn('neck', [Math.sin(T * 1.7) * 1.0 + beat * 2 + look[0] * 0.4, Math.sin(T * 0.77) * 2.2 + look[1] * 0.4, 0]);
    this.turn('head', [Math.sin(T * 1.13 + 0.4) * 1.5 + beat * 2 + acc * 4.5 + turns.head[0] + look[0] * 0.6 - TG.shrug * 3, Math.sin(T * 0.61 + 2) * 3 + turns.head[1] + look[1] * 0.6 + TG.tilt[1], Math.sin(T * 0.47) * 1.4 + turns.head[2] + TG.tilt[0] + TG.shrug * 4]);
    const free = 1 - busy, gest = (v, s) => [v[0] + s * beat * 0.1 * Math.sin(T * 5.3 + s), v[1] + beat * 0.06 * Math.sin(T * 4.1 + s) + acc * free * (s < 0 ? 0.32 : 0.14), v[2] + acc * free * 0.12];   // hand beats on stressed words
    this.aim('lu', arms.l[0]); this.aim('ll', gest(arms.l[1], 1));
    this.aim('ru', arms.r[0]); this.aim('rl', [arms.r[1][0] + waving * 0.35 * Math.sin(T * 9), ...gest(arms.r[1], -1).slice(1)]);
    // face
    const vis = nr.visemes; let shapes = {};
    if (vis && vis.length) {
      let lo = 0, hi = vis.length - 1, i = -1;
      while (lo <= hi) { const m = (lo + hi) >> 1; if (T < vis[m].t0) hi = m - 1; else if (T >= vis[m].t1) lo = m + 1; else { i = m; break; } }
      if (i >= 0) {
        const cur = RHUBARB_TO_OCULUS[vis[i].v] || {}, prev = i > 0 ? RHUBARB_TO_OCULUS[vis[i - 1].v] || {} : {}, k = ease((T - vis[i].t0) / 0.07);
        for (const n of new Set([...Object.keys(cur), ...Object.keys(prev)])) shapes[n] = (cur[n] || 0) * k + (prev[n] || 0) * (1 - k);
      }
    } else if (amp > 0) shapes = { viseme_aa: 0.7 * amp, viseme_O: 0.25 * amp * (0.5 + 0.5 * Math.sin(T * 9.1)) };
    for (const v of ['viseme_sil', 'viseme_PP', 'viseme_FF', 'viseme_TH', 'viseme_DD', 'viseme_kk', 'viseme_CH', 'viseme_SS', 'viseme_nn', 'viseme_RR', 'viseme_aa', 'viseme_E', 'viseme_I', 'viseme_O', 'viseme_U']) this.morph(v, shapes[v] || 0);
    const bl = VRMNarrator.blink(T); this.morph('eyeBlinkLeft', bl); this.morph('eyeBlinkRight', bl);
    const cheering = open.some(([w]) => w.pose === 'cheer'), smile = cheering ? 0.7 : talking ? 0.28 : 0.15;
    this.morph('mouthSmileLeft', smile); this.morph('mouthSmileRight', smile);
    this.morph('browInnerUp', 0.12 + beat * 0.2 + acc * 0.55); this.morph('browOuterUpLeft', beat * 0.1 + acc * 0.35); this.morph('browOuterUpRight', beat * 0.1 + acc * 0.35);
    if (W) {
      for (const l of [this.key, this.fill, this.rim]) { l.distance = 2.2 * this.bust * wsc; l.intensity = l.userData.base * wsc * wsc; }
      this.held = W.holds.map((h) => {   // where each prop goes this frame: in the palm, or where it was put down
        const hb = this.b[h.side + 'h'], fa = this.b[h.side + 'l'], palm = hb.getWorldPosition(new THREE.Vector3());
        palm.add(palm.clone().sub(fa.getWorldPosition(new THREE.Vector3())).normalize().multiplyScalar(0.085 * wsc));
        return { id: h.id, state: h.state, palm, on: h.on };
      });
      this.gaze(W.look || cam.position, T);
      return;
    }
    this.held = [];
    // place in the slot facing the camera
    const d = nr.distance ?? 2.4, visH = 2 * d * Math.tan(cam.fov * DEG / 2), visW = visH * cam.aspect;
    const sc = (slot.heightFrac * visH) / this.bust, sign = (nr.side || slot.side) === 'left' ? -1 : 1;
    const halfW = 0.28 * sc, x = sign * (visW / 2 - slot.marginFrac * visW - halfW), hipsY = -visH / 2 + slot.bottomFrac * visH;
    this.node.position.copy(cam.position).add(new THREE.Vector3(x, hipsY - this.hipsY * sc, -d).applyQuaternion(cam.quaternion));
    this.node.quaternion.copy(cam.quaternion).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (nr.yaw_degrees ?? -14) * DEG * -sign, 0)));
    this.node.scale.setScalar(sc);
    for (const l of [this.key, this.fill, this.rim]) { l.distance = 2.2 * this.bust * sc; l.intensity = l.userData.base * sc * sc; }   // world-unit falloff
    this.node.updateMatrixWorld(true); this.gaze(cam.position, T);
  }
}

export async function loadNarrator(url, nr = {}) { return /\.vrm$/i.test(url) ? VRMNarrator.load(url) : HumanNarrator.load(url, nr); }
