// A VRM character as the narrator: one loaded model shared by every scene, placed in the layout's narrator slot each frame.
// Everything is a function of the reel time, so re-renders and single stills agree:
//   body   - a relaxed base pose, breathing, a slow sway, and gestures blended in and out smoothly from the scene's cues
//   face   - blinks on a fixed pseudo-random schedule, a light smile while talking, eyes on the camera
//   mouth  - visemes from Rhubarb Lip Sync cues (spec.narrator.visemes), else shaped from the word timings
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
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
