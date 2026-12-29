// Declarative 3D scene interpreter. A spec (JSON) describes objects, materials, camera and overlays;
// every numeric field may be a number or an expression of time (see expr.js), so motion, physics
// curves and reveals are data, not code. Rendering is a pure function of time: renderAt(T).
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';
import { Water } from 'three/addons/objects/Water.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { LightProbeGridWebGL } from 'three/addons/lighting/LightProbeGridWebGL.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { GroundedSkybox } from 'three/addons/objects/GroundedSkybox.js';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Line2 } from 'three/addons/lines/Line2.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { numeric, compile, setSimProvider, setVoiceProvider } from './expr.js';
import { Sim, expandSim, simValue } from './physics.js';
import { Overlays } from './overlay.js';
import { makeTour, makeVoice, shutterTimes, smooth01 } from './kit.js';
import { PhotoNarrator } from './photo_narrator.js';
import { VRMNarrator, HumanNarrator, loadNarrator, presenterTrack } from './vrm_narrator.js';
import { parsePDB, parseSDF, buildMolecule } from './molecule.js';

const DEG = Math.PI / 180;

const SanitizeShader = {
  uniforms: { tDiffuse: { value: null } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  // A single NaN pixel would spread through the bloom blur and blank the whole frame; clamp hot pixels too.
  fragmentShader: 'uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ vec4 c = texture2D(tDiffuse, vUv); if (any(isnan(c)) || any(isinf(c))) c = vec4(0.0, 0.0, 0.0, 1.0); gl_FragColor = vec4(min(c.rgb, vec3(24.0)), 1.0); }',
};

const ShaftsShader = {
  uniforms: { tDiffuse: { value: null }, sun: { value: new THREE.Vector2(0.5, 0.9) }, strength: { value: 0.5 }, decay: { value: 0.965 }, density: { value: 0.85 },
    threshold: { value: 0.8 }, fade: { value: 1 }, tint: { value: new THREE.Color('#fff1d6') } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 sun; uniform float strength, decay, density, threshold, fade; uniform vec3 tint; varying vec2 vUv;
    void main() {
      vec3 base = texture2D(tDiffuse, vUv).rgb;
      if (fade <= 0.0) { gl_FragColor = vec4(base, 1.0); return; }
      const int N = 64; vec2 d = (vUv - sun) * density / float(N), uv = vUv; float w = 1.0; vec3 acc = vec3(0.0);
      for (int i = 0; i < N; i++) {
        uv -= d; if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) break;
        vec3 s = texture2D(tDiffuse, uv).rgb; float l = dot(s, vec3(0.2126, 0.7152, 0.0722));
        acc += s * (max(l - threshold, 0.0) / max(l, 1e-3)) * w; w *= decay;
      }
      gl_FragColor = vec4(base + acc * tint * strength * fade * 4.0 / float(N), 1.0);
    }`,
};

const FinishShader = {
  uniforms: {
    tDiffuse: { value: null }, vignette: { value: 0.3 }, grain: { value: 0.02 }, chroma: { value: 0.0005 },
    contrast: { value: 1.05 }, saturation: { value: 1.05 }, time: { value: 0 },
    lift: { value: new THREE.Vector3(0, 0, 0) }, gammaV: { value: new THREE.Vector3(1, 1, 1) }, gain: { value: new THREE.Vector3(1, 1, 1) },
    shadowTint: { value: new THREE.Vector3(0, 0, 0) }, highTint: { value: new THREE.Vector3(0, 0, 0) },
    distortion: { value: 0 }, softness: { value: 0 },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float vignette, grain, chroma, contrast, saturation, time; uniform vec3 lift, gammaV, gain, shadowTint, highTint; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
    uniform float distortion, softness;
    vec3 lensTap(vec2 uv, vec2 off){ return vec3(texture2D(tDiffuse, uv + off).r, texture2D(tDiffuse, uv).g, texture2D(tDiffuse, uv - off).b); }
    void main(){
      vec2 d0 = vUv - 0.5; float r0 = dot(d0, d0);
      // lens character: slight barrel distortion (scaled so the corners stay inside the picture) and softness towards the edges
      vec2 uv = 0.5 + d0 * (1.0 + distortion * r0) / (1.0 + distortion * 0.5);
      vec2 d = uv - 0.5; float r = dot(d,d);
      vec2 off = d * chroma * (1.0 + r * 6.0);
      vec3 c = lensTap(uv, off);
      float soft = softness * 0.0016 * smoothstep(0.08, 0.5, r);
      if (soft > 0.00005) {
        vec3 acc = c;
        for (int k = 0; k < 6; k++) { float a = float(k) * 1.0472; acc += lensTap(uv + vec2(cos(a), sin(a) * 0.5625) * soft, off); }
        c = acc / 7.0;
      }
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, saturation);
      c = (c - 0.5) * contrast + 0.5;
      // colour grade: lift (shadows), gamma (mid-tones), gain (highlights), then split-toning by luminance
      c = pow(max(c * gain + lift * (1.0 - c), 0.0), 1.0 / gammaV);
      float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c += shadowTint * (1.0 - smoothstep(0.0, 0.5, lum)) + highTint * smoothstep(0.5, 1.0, lum);
      c *= 1.0 - vignette * smoothstep(0.12, 0.62, r * 1.6);
      c += (h(vUv * 1000.0 + time) - 0.5) * grain;
      gl_FragColor = vec4(c, 1.0);
    }`,
};

export class Engine {
  constructor(spec, renderCfg, looks, layouts = {}, assetBase = '/assets/') {
    this.spec = spec; this.cfg = renderCfg; this.looks = looks; this.layouts = layouts; this.assetBase = assetBase;
    this.warnings = new Set();
    this.warn = (m) => this.warnings.add(m);
    this.current = null; this.currentIdx = -1;
  }

  async init(canvas) {
    this.layout = this.layouts[this.spec.layout || 'full'] || this.layouts.full || { window: { x: 0, y: 0, width: this.cfg.canvas.width, height: this.cfg.canvas.height } };
    if (this.spec.layout && !this.layouts[this.spec.layout]) this.warn(`Unknown layout "${this.spec.layout}", using full`);
    const win = this.win = this.layout.window;
    const W = win.width, H = win.height;
    this.W = W; this.H = H;
    if (canvas.parentElement && this.layout.background) canvas.parentElement.style.background = this.layout.background;   // the area around the 3D window
    canvas.width = W; canvas.height = H; canvas.style.left = `${win.x}px`; canvas.style.top = `${win.y}px`; canvas.style.width = `${W}px`; canvas.style.height = `${H}px`;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    r.setPixelRatio(this.cfg.renderer.pixelRatio * ((this.cfg.output && this.cfg.output.scale) || 1));
    r.setSize(W, H, false);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    this.pmrem = new THREE.PMREMGenerator(r);
    this.envTex = this.pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    // Photographed light (HDRI) for the looks this reel uses: real reflections and soft shadows instead of a generic room.
    this.envMaps = {};
    try { this.assets = await (await fetch('/api/assets')).json(); } catch { this.assets = {}; }   // needed now: HDRI file names come from the manifest
    const lookNames = [this.spec.look, ...(this.spec.scenes || []).map((s) => s.look)].filter(Boolean);
    const hdris = new Set(lookNames.map((n) => this.looks[n]).filter(Boolean).map((l) => l.environment && l.environment.hdri).filter(Boolean));
    for (const id of hdris) {
      try {
        const file = ((this.assets.hdri || {})[id] || {}).file || `hdri/${id}_2k.hdr`;
        const raw = await new HDRLoader().loadAsync(`/library/${file}`); raw.mapping = THREE.EquirectangularReflectionMapping;
        raw.generateMipmaps = true; raw.minFilter = THREE.LinearMipmapLinearFilter; raw.anisotropy = 8;   // the photo projected far away on the ground must not sparkle
        this.envMaps[id] = { env: this.pmrem.fromEquirectangular(raw).texture, raw };
      } catch (e) { this.warn(`HDRI "${id}" is not installed (run scripts/fetch_assets.py); using the default studio light`); }
    }

    const fam = this.cfg.typography.family;
    await Promise.all(this.cfg.typography.fonts.map((f) => document.fonts.load(`${f.weight} 40px "${fam}"`)));

    this.camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 200);
    const props = await (await fetch('/api/props')).json(); this.prefabs = props.prefabs; this.poses = props.poses;
    try { this.assets = await (await fetch('/api/assets')).json(); } catch { this.assets = { models: {}, textures: {}, bodies: {} }; }
    this.texCache = {};   // free model library (config/assets/library.json)
    this.gltfCache = {};
    this.overlays = new Overlays(this.cfg, this.warn);
    this.overlays.mount(document.getElementById('overlay-root'));
    this.overlays.setLayout(this.layout, this.spec.header);
    this.captions = (this.spec.captions || []).slice().sort((a, b) => a.t0 - b.t0);
    this.overlays.keywords = this.spec.keywords || [];   // key terms of the lesson: coloured in the captions every time they are said
    this.overlays.setCaptions(this.captions);
    this.narrator = this.spec.narrator && this.layout.narrator ? this.spec.narrator : null;   // character layer: needs a layout with a narrator slot
    this.voiceFn = makeVoice(this.captions, (this.spec.narrator && this.spec.narrator.voice) || {}); setVoiceProvider(this.voiceFn);
    if (this.narrator && this.narrator.kind === 'vrm') this.vrmNarrator = await loadNarrator(`/library/${this.narrator.file}`, this.narrator);   // a VRM character (vrm_narrator.js)
    this.actorKinds = {}; this.actorPool = {};   // scene actors (students...): one loaded model per kind, cloned for more of the same kind
    for (const kind of new Set((this.spec.scenes || []).flatMap((sc) => (sc.actors || []).map((a) => a.who || 'student_boy')))) {
      try { this.actorKinds[kind] = await HumanNarrator.load(`/library/avatars/${kind}.glb`, { noLights: true }); } catch (e) { this.warn(`actors: no character "${kind}" in the avatar library (${e.message})`); }
    }
    if (this.narrator && this.narrator.kind === 'photo') {   // a real photograph animated as a puppet (photo_narrator.js)
      const tex = await new THREE.TextureLoader().loadAsync(this.narrator.photo.image); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; this.photoTexture = tex;
    }
    this.scenes = this.spec.scenes.slice().sort((a, b) => a.start - b.start);
    for (const sc of this.scenes) for (const it of sc.overlays || []) {   // a big pop word in the middle of the picture covers what the beat shows: it goes to the upper band, which the framing keeps free
      if (it && it.kind === 'pop' && (!it.anchor || ['center', 'middle'].includes(it.anchor))) it.anchor = 'upper';
    }
    for (const sc of this.scenes) this.resolveWordTimes(sc);   // {"word": "tadpole"} anywhere a time is expected -> the moment it is spoken
    this.lookCache = {};
  }

  // Any time field written as {"word": "...", "occurrence": n, "offset": s, "edge": "start"|"end"} becomes the scene-local time at which
  // the narrator says that word (from the word timings of the recorded voice). Searches this scene first, then the whole reel.
  resolveWordTimes(sc) {
    const NUM = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty'];
    const norm = (w) => { const x = String(w || '').toLowerCase().replace(/[^a-z0-9]/g, ''); return /^\d+$/.test(x) && +x <= 20 ? NUM[+x] : x; };   // "3" and "three" are the same word
    const words = this.captions || [], chains = {};
    const find = (spec) => {
      const want = norm(spec.word), n = Math.max(1, spec.occurrence || 1);
      const inScene = words.filter((w) => w.t0 >= sc.start - 0.3 && w.t0 < sc.end);
      const after = spec.chain ? (chains[spec.chain] ?? -1e9) : -1e9;   // counting along: each number only after the one before it
      for (const pool of spec.fallback !== undefined ? [inScene] : [inScene, words]) {
        const hits = pool.filter((w) => w.t0 > after && (norm(w.w) === want || (want.length >= 4 && norm(w.w).startsWith(want))));
        if (hits.length) { const w = hits[Math.min(n, hits.length) - 1]; if (spec.chain) chains[spec.chain] = w.t0; return (spec.edge === 'end' ? w.t1 : w.t0) - sc.start + (spec.offset ?? -0.05); }
      }
      if (spec.fallback !== undefined) return Math.max(0, +spec.fallback);   // not said aloud in this beat: the piece's own timing, quietly
      this.warn(`Word "${spec.word}" is not in the narration of beat ${sc.beat ?? '?'}; using the start of the beat`);
      return 0;
    };
    const walk = (o) => {
      if (Array.isArray(o)) { o.forEach(walk); return; }
      if (!o || typeof o !== 'object') return;
      for (const [k, v] of Object.entries(o)) {
        if (v && typeof v === 'object' && !Array.isArray(v) && typeof v.word === 'string' && ['at', 'until', 'from', 'start', 'end', 'reveal'].includes(k)) o[k] = Math.max(0, +find(v).toFixed(3));
        else walk(v);
      }
    };
    walk(sc.objects); walk(sc.overlays); walk(sc.camera); walk(sc.dof); walk(sc.presenter); walk(sc.actors); walk(sc.narrator_cues);   // also camera tours/follow, rack-focus lists and the people's moves (point at the thing as it is named)
  }

  look(name) {
    const n = name || this.spec.look;
    const l = this.looks[n] || this.looks[Object.keys(this.looks)[0]];
    if (!this.looks[n]) this.warn(`Unknown look "${n}", using "${l.name}"`);
    return l;
  }

  color(c, look) {
    if (typeof c === 'string' && look.palette[c]) return new THREE.Color(look.palette[c]);
    try { return new THREE.Color(c); } catch { this.warn(`Bad colour "${c}"`); return new THREE.Color('#ffffff'); }
  }

  // ---------- scene building ----------
  buildScene(spec) {
    const look = this.look(spec.look);
    const scene = new THREE.Scene();
    const ctxScope = { dyn: [], mats: [], lineMats: [], pending: [], timeHooks: [], ctxExtra: spec.params || {}, unitsPerMetre: spec.units_per_metre ?? this.spec.units_per_metre ?? (spec.presenter || (spec.actors || []).length ? 1 : undefined),   /* people walking in the scene make it a real-size (metre) world */ kmPerUnit: spec.km_per_unit ?? this.spec.km_per_unit };

    // Background gradient via a big canvas texture
    const g = document.createElement('canvas'); g.width = 4; g.height = 512;
    const gc = g.getContext('2d'); const grad = gc.createLinearGradient(0, 0, 0, 512);
    const bg = { ...look.background, ...(spec.background || {}) };
    grad.addColorStop(0, bg.top); grad.addColorStop(1, bg.bottom); gc.fillStyle = grad; gc.fillRect(0, 0, 4, 512);
    const bgTex = new THREE.CanvasTexture(g); bgTex.colorSpace = THREE.SRGBColorSpace;
    scene.background = bgTex;
    const E = look.environment.hdri && this.envMaps[look.environment.hdri];
    scene.environment = E ? E.env : this.envTex; scene.environmentIntensity = look.environment.intensity;
    if (E && look.environment.rotation) scene.environmentRotation.set(0, look.environment.rotation * DEG, 0);
    const sun = E && look.environment.sun === 'sky' ? this.skySun(E, look.environment.rotation || 0) : null;   // key light read from the photographed sky
    const gcfg = E && (spec.photoGround ?? look.environment.ground);
    if (gcfg) {   // a real photographed place around the scene: the HDRI is projected onto a ground at y = 0, so objects stand in it
      const upm = ctxScope.unitsPerMetre || 1, h = (gcfg.height_m ?? 1.6) * (gcfg.unitScale ?? upm), rad = (gcfg.radius_m ?? 60) * (gcfg.unitScale ?? upm);
      const sky = new GroundedSkybox(E.raw, h, rad); sky.position.y = h - 0.002; sky.userData.background = true; sky.userData.helper = true;
      if (look.environment.rotation) sky.rotation.y = look.environment.rotation * DEG;
      ctxScope.far = rad * 1.15;   // the dome must sit inside the camera's far plane, or looking up shows black
      scene.add(sky); scene.background = E.raw; scene.backgroundBlurriness = 0; scene.backgroundIntensity = gcfg.intensity ?? 1;
      {   // the earth itself: invisible, but it hides whatever lies below the ground (roots, buried parts), as real soil does
        const occ = new THREE.Mesh(new THREE.CircleGeometry(rad * 0.98, 64), new THREE.MeshBasicMaterial({ colorWrite: false }));
        occ.rotation.x = -Math.PI / 2; occ.position.y = -0.012; occ.renderOrder = -1; occ.userData.background = true; occ.userData.helper = true; scene.add(occ);
      }
      if (gcfg.near) {   // near the camera the projected photo runs out of pixels: lay a real high-resolution surface there that fades into the photo
        const nr = (gcfg.near.radius_m ?? 6) * (gcfg.unitScale ?? upm);
        const nm = this.makeMaterial({ texture: gcfg.near.texture || 'grass', tile: gcfg.near.tile ?? 2.2, color: gcfg.near.color, _size: [2 * nr, 0.1, 2 * nr] }, look, ctxScope);
        nm.transparent = true; nm.depthWrite = false;
        nm.onBeforeCompile = (sh) => {
          sh.vertexShader = 'varying vec2 vGroundUv;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vGroundUv = uv;');
          sh.fragmentShader = 'varying vec2 vGroundUv;\n' + sh.fragmentShader.replace('#include <dithering_fragment>',
            '#include <dithering_fragment>\n gl_FragColor.a *= 1.0 - smoothstep(0.45, 1.0, length(vGroundUv - 0.5) * 2.0);');
        };
        nm.customProgramCacheKey = () => 'nearground';
        const near = new THREE.Mesh(new THREE.CircleGeometry(nr, 96), nm); near.rotation.x = -Math.PI / 2; near.position.y = 0.002; near.receiveShadow = true;
        near.renderOrder = 1; near.userData.background = true; near.userData.helper = true; scene.add(near);
      }
      if (gcfg.shadows !== false) {   // invisible ground that only receives shadows, so objects sit on the photographed ground
        const catcher = new THREE.Mesh(new THREE.PlaneGeometry(rad, rad), new THREE.ShadowMaterial({ opacity: (gcfg.shadowOpacity ?? 0.45) * (sun ? 0.55 + 0.45 * sun.sunny : 1) }));
        catcher.rotation.x = -Math.PI / 2; catcher.position.y = 0.004; catcher.receiveShadow = true; catcher.renderOrder = 2; catcher.material.depthWrite = false;   // just above the projected ground, drawn after it
        catcher.userData.background = true; catcher.userData.helper = true; scene.add(catcher);
      }
    } else if (E && look.environment.background) {   // show the photographed room itself, softly blurred, instead of a flat gradient
      scene.background = E.raw; scene.backgroundBlurriness = look.environment.background.blur ?? 0.6; scene.backgroundIntensity = look.environment.background.intensity ?? 0.35;
      if (look.environment.rotation) scene.backgroundRotation.set(0, look.environment.rotation * DEG, 0);
    }
    const skyId = spec.sky === false ? null : spec.sky || look.sky;
    if (skyId) {   // a real sky photograph (e.g. the NASA Tycho star map) behind everything; a look may make it its default
      const sky = this.libraryTexture(skyId, ctxScope);
      if (sky) { sky.mapping = THREE.EquirectangularReflectionMapping; scene.background = sky; scene.backgroundIntensity = spec.skyIntensity ?? look.skyIntensity ?? 0.55; scene.backgroundBlurriness = 0; }
    }
    const fogCfg = { ...look.fog, ...(spec.fog || {}) };
    if (fogCfg && fogCfg.density) scene.fog = new THREE.FogExp2(new THREE.Color(fogCfg.color), fogCfg.density);   // physical haze: light thins exponentially with distance
    else if (fogCfg && fogCfg.far) scene.fog = new THREE.Fog(new THREE.Color(fogCfg.color), fogCfg.near, fogCfg.far);

    for (const l of look.lights) scene.add(this.makeLight(l, look, sun));
    if (look.floor && look.floor.enabled && spec.floor !== false && !(spec.sim && spec.floor === undefined)) { const ff = { ...look.floor, ...(typeof spec.floor === 'object' ? spec.floor : {}) }; scene.add(this.makeFloor(ff, look, ctxScope)); ctxScope.groundY = ff.y ?? 0; }
    else if (gcfg) ctxScope.groundY = 0;   // the photographed ground
    ctxScope.realLook = !!(E && look.environment.hdri);

    const root = new THREE.Group(); scene.add(root);
    const objIndex = {};
    let objects = this.expandProps(spec.objects || []);
    {   // a real room around the action (config/props/*_room.json): the look's own set, or the scene's `set` (a name, or false for none)
      const setName = spec.set === false ? null : typeof spec.set === 'string' ? spec.set : look.set;
      if (setName && this.prefabs[setName] && (ctxScope.unitsPerMetre ?? 1) === 1 && !(spec.objects || []).some((o) => o.prefab === setName))
        objects = objects.concat(this.expandProps([{ type: 'prop', prefab: setName, id: '__set', background: true }]));
      else if (setName && !this.prefabs[setName]) this.warn(`Unknown set "${setName}"`);
    }
    let photo = null, nods = [];
    if (this.narrator && this.narrator.kind === 'photo') {
      photo = new PhotoNarrator(THREE, this.narrator.photo, this.photoTexture); root.add(photo.group);
      nods = (spec.overlays || []).filter((o) => (this.narrator.pose_by_overlay || {})[o.kind] && typeof o.at === 'number').map((o) => spec.start + o.at);
    } else if (this.narrator && this.narrator.kind === 'vrm') {
      nods = VRMNarrator.windows(this.narrator, spec, this.scenes[this.scenes.length - 1] === spec);   // gesture windows, used every frame
    } else if (this.narrator) {   // the narrator is part of every scene: same place, same size; it gestures while the scene shows something to point at
      const nr = this.narrator, dur = spec.end - spec.start, base = nr.default_pose || 'speak';
      const isLast = this.scenes[this.scenes.length - 1] === spec;
      const wins = [];
      for (const o of spec.overlays || []) {
        const pose = (nr.pose_by_overlay || {})[o.kind], a = typeof o.at === 'number' ? o.at : (o.at === undefined ? 0 : NaN);
        if (pose && pose !== base && Number.isFinite(a)) wins.push({ pose, a, b: typeof o.until === 'number' ? o.until : Math.min(dur, a + 4) });
      }
      if (isLast && nr.last_scene_pose) wins.push({ pose: nr.last_scene_pose, a: Math.max(0, dur - 3), b: dur });
      const gesture = spec.narrator_pose || (wins[0] && wins[0].pose);
      const params = { ...(nr.params || {}), pose: base };
      const P0 = this.poses[base] || {}, P1 = this.poses[gesture] || {};
      if (gesture && gesture !== base) {   // blend joint angles between the speaking pose and the gesture pose with a gate that is open during the windows
        const gate = (spec.narrator_pose ? [{ a: 0, b: dur }] : wins.filter((w) => w.pose === gesture)).map((w) => `smooth(${w.a - 0.3},${w.a},t)*(1-smooth(${w.b},${w.b + 0.3},t))`);
        const G = gate.length > 1 ? `max(${gate.join(',')})` : gate[0];
        for (const k of new Set([...Object.keys(P0), ...Object.keys(P1)])) params[k] = `mix(${P0[k] ?? 0},${P1[k] ?? 0},${G})`;
      }
      objects = objects.concat(this.expandProps([{ type: 'prop', prefab: 'narrator', id: '__narrator', params }]));
    }
    let sim = null;
    if (spec.sim) {
      // Bodies need something to land on: with gravity and no surfaces declared, add the ground at y = 0 (sim.ground:false opts out)
      const g = spec.sim.gravity ?? [0, -9.8];
      if (!(spec.sim.surfaces || []).length && spec.sim.ground !== false && (g[0] || g[1])) spec.sim = { ...spec.sim, surfaces: [{ p1: [-60, 0], p2: [60, 0], mu: 0.5, e: 0.4, bounds: false }] };
      sim = new Sim(spec.sim, this.warn); const rate = spec.sim.timeScale ?? 1;
      const runFor = ((spec.end - spec.start) - (spec.sim.start ?? 0)) * rate + 0.25;
      sim.run(runFor);
      // A floor that is too short for the motion is almost always a mistake: bodies would fall off its end forever.
      // Extend the lowest horizontal surface to cover the bodies' horizontal reach and run again (sim.autoGround:false opts out).
      const flat = (spec.sim.surfaces || []).filter((sf) => Math.abs(sf.p1[1] - sf.p2[1]) < 1e-6);
      if (flat.length && spec.sim.autoGround !== false) {
        const floor = flat.reduce((a, b) => (b.p1[1] < a.p1[1] ? b : a));
        const bb0 = sim.bounds();
        if (bb0 && bb0.y0 < floor.p1[1] - 3) {
          const lo = Math.min(floor.p1[0], floor.p2[0], bb0.x0 - 1), hi = Math.max(floor.p1[0], floor.p2[0], bb0.x1 + 1);
          spec.sim = { ...spec.sim, surfaces: spec.sim.surfaces.map((sf) => (sf === floor ? { ...sf, p1: [lo, floor.p1[1]], p2: [hi, floor.p2[1]] } : sf)) };
          sim = new Sim(spec.sim, this.warn); sim.run(runFor);
        }
      }
      const bb = sim.bounds(); if (bb && (bb.y0 < -40 || bb.y1 > 400 || bb.x1 - bb.x0 > 400)) this.warn(`sim: bodies travel far out of the picture (extent ${Math.round(bb.x1 - bb.x0)} x ${Math.round(bb.y1 - bb.y0)} units; lowest point ${Math.round(bb.y0)}): add floors or walls as sim surfaces (scene objects do not stop bodies), or shorten the run`);
      objects = objects.concat(expandSim(spec.sim, objects, this.warn));
    }
    ctxScope.sim = sim;
    for (const o of objects) this.buildObject(o, root, look, ctxScope, objIndex);
    // People in the scene: the presenter (`presenter`) and actors (`actors`, e.g. students) stand, walk, point and hold things
    // (vrm_narrator.js presenterTrack). Each gets a stand-in box so camera.fit, labels and pins can name it like any object.
    const units = ctxScope.unitsPerMetre ?? 1;
    const finder = (self) => (oid, where) => { const n = objIndex[oid]; if (!n || oid === self) return null; const bb = new THREE.Box3().setFromObject(n);
      if (bb.isEmpty()) return n.getWorldPosition(new THREE.Vector3());
      if (where === 'size') return bb.getSize(new THREE.Vector3());
      const c = bb.getCenter(new THREE.Vector3()); if (where === 'top') c.y = bb.max.y; return c; };   // 'top': where something can be put down
    const standIn = (id, P, height, kind, find) => {
      const proxy = new THREE.Group(); proxy.name = id; proxy.userData.kind = kind;
      const h = height * (P.scale ?? 1) * units, box = new THREE.Mesh(new THREE.BoxGeometry(0.55 * h / 1.72, h, 0.4 * h / 1.72), new THREE.MeshBasicMaterial({ visible: false }));
      box.position.y = h / 2; proxy.add(box); root.add(proxy); objIndex[id] = proxy;
      // someone who only stands and talks is framed by head and shoulders: the body may leave the frame, the subject keeps it
      proxy.userData.acting = (P.moves || []).length > 0 || (P.gestures || []).length > 0;
      const head = new THREE.Group(); head.name = `${id}__head`; head.userData.kind = 'person_head';
      const hb = new THREE.Mesh(new THREE.BoxGeometry(0.55 * h / 1.72, h * 0.3, 0.4 * h / 1.72), new THREE.MeshBasicMaterial({ visible: false }));
      hb.position.y = h * 0.85; head.add(hb); proxy.add(head);
      ctxScope.dyn.push({ node: proxy, materials: [], update: (c) => { const tr = presenterTrack(P, c.t, find, this.camera ? this.camera.position : null); proxy.position.copy(tr.pos); proxy.rotation.y = tr.yaw; } });
    };
    if (spec.presenter) {
      if (this.vrmNarrator && this.vrmNarrator.supportsWorld) {
        const id = spec.presenter.id || 'presenter', P = spec.presenter, find = finder(id);
        standIn(id, P, 1.72, 'presenter', find);
        ctxScope.presenter = { P, find, units };
      } else this.warn('presenter: this narrator cannot walk in the scene (it needs a character with legs, such as presenter_albie); it stays in its corner');
    }
    ctxScope.actors = []; const used = {};
    for (const [k, P] of (spec.actors || []).entries()) {
      const kind = P.who || 'student_boy', proto = this.actorKinds[kind]; if (!proto) continue;
      const n = used[kind] = (used[kind] ?? -1) + 1, key = `${kind}#${n}`;
      const inst = this.actorPool[key] || (this.actorPool[key] = n === 0 ? proto : proto.clone({ noLights: true }));
      const id = P.id || `actor${k}`, find = finder(id);
      standIn(id, P, kind.startsWith('student') ? 1.32 : 1.72, 'actor', find);
      const wins = (P.gestures || []).map((g) => ({ pose: ({ raise_hand: 'point_up', clap: 'cheer' })[g.pose] || g.pose, a: typeof g.at === 'number' ? g.at : 0, b: typeof g.until === 'number' ? g.until : (typeof g.at === 'number' ? g.at : 0) + 2 }));
      ctxScope.actors.push({ inst, world: { P, find, units }, wins, nr: { default_pose: P.pose || 'rest' } });
    }
    {   // bodies drawn at sizes that do not match each other (a typical solar-system diagram): the picture says "Not to scale"
      const rel = []; root.traverse((n) => { if (n.userData.kind === 'planet' && n.userData.body && !n.userData.notToScale) rel.push(n.userData.radius * (n.scale.x || 1) / n.userData.body.radius_km); });
      ctxScope.notToScale = spec.notToScaleNote !== false && rel.length > 1 && Math.max(...rel) / Math.min(...rel) > 2;
    }
    { const gr = spec.grass === false ? null : (spec.grass && typeof spec.grass === 'object' ? { ...(gcfg && gcfg.grass || {}), ...spec.grass } : gcfg && gcfg.grass);
      if (gr && gcfg && E) ctxScope.grass = { cfg: gr, E, h: (gcfg.height_m ?? 1.6) * (gcfg.unitScale ?? ctxScope.unitsPerMetre ?? 1), rot: (look.environment.rotation || 0) * DEG, intensity: gcfg.intensity ?? 1 }; }
    if (gcfg && (gcfg.contactShadow ?? 0.5) > 0) ctxScope.contact = { strength: (gcfg.contactShadow ?? 0.5) * (sun ? 1 - 0.4 * sun.sunny : 1), list: [] };   // soft darkening where subjects touch the photographed ground

    // Camera expressions
    const cam = spec.camera || { position: [0, 2.5, 7], target: [0, 1, 0], fov: 40 };
    let fit = null;   // scenes with a `sim` frame the whole simulated motion automatically unless camera.fit is false
    if (sim && cam.fit !== false) {
      const b = sim.bounds();
      if (b) {
        const m = cam.margin ?? 0.18, w = (b.x1 - b.x0) * (1 + 2 * m) + 0.6, h = (b.y1 - b.y0) * (1 + 2 * m) + 0.6, t = Math.tan((cam.fov ?? 40) * DEG / 2);
        const d = Math.max(h / (2 * t), w / (2 * t * (this.W / this.H))); const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2;
        fit = { pos: [() => cx, () => cy, () => d], tgt: [() => cx, () => cy, () => 0] };
      }
    }
    { let fo = spec.focus; if (typeof fo === 'string') { try { fo = JSON.parse(fo.replace(/'/g, '"')); } catch { fo = [fo]; } } ctxScope.focus = [].concat(fo || []).filter((x) => typeof x === 'string'); }
    ctxScope.hasKit = (spec.objects || []).some((o) => o && o.kit);   // a teaching piece is on screen
    if (this.layout.narrator && (spec.objects || []).some((o) => o && o.kit) && spec.narrator_size !== 'full') {   // a teaching piece on screen: Albie steps back (smaller in his corner) so the things being taught get the frame
      const k = this.cfg.renderer.narratorTeachScale ?? 0.72, L = this.layout.narrator; ctxScope.narrSlot = { ...L, heightFrac: L.heightFrac * k };
    }
    if (!fit && cam.fit && cam.fit !== false && !sim) fit = this.subjectFit(cam, objIndex, ctxScope, root, spec.end - spec.start, spec.overlays || []);
    const tour = cam.tour ? makeTour(cam.tour, this.warn) : null;   // explainer kit: waypoints flown with eased spline motion
    const cexp = {
      pos: tour ? tour.pos : fit ? fit.pos : (cam.position || [0, 2.5, 7]).map((v) => numeric(v, this.warn)),
      tgt: tour ? tour.tgt : fit ? fit.tgt : (cam.target || [0, 1, 0]).map((v) => numeric(v, this.warn)),
      fov: tour ? tour.fov : (fit && fit.fov) ? () => fit.fov : numeric(cam.fov ?? 40, this.warn), roll: numeric(cam.roll ?? 0, this.warn),
    };
    const dispose = () => { if (this.vrmNarrator && this.vrmNarrator.node.parent === scene) scene.remove(this.vrmNarrator.node);   // the shared VRM outlives the scene
      for (const a of ctxScope.actors || []) if (a.inst.node.parent === scene) scene.remove(a.inst.node);   // so do the actors
      scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) [].concat(o.material).forEach((m) => { Object.values(m).forEach((v) => v && v.isTexture && v.dispose()); m.dispose(); }); }); bgTex.dispose(); };
    return { spec, look, scene, root, objIndex, ctxScope, cexp, dispose, photo, nods, sun };
  }

  // ---------- prefabs (data-driven props: config/props/*.json) ----------
  subst(value, params) {
    if (typeof value === 'string') {
      const out = value.replace(/\$\{([^}]+)\}/g, (_, expr) => {
        if (expr.startsWith('pick:')) {
          const [, name, list] = expr.split(':'); if (params[name] === undefined) return `\${${expr}}`;
          const opts = list.split('|'); const k = Math.floor(Number(params[name])); return opts[((k % opts.length) + opts.length) % opts.length];
        }
        const v = params[expr.trim()];
        if (v === undefined) return `\${${expr}}`; // resolved later by an enclosing repeat, else reported after expansion
        return String(v);
      });
      return /^-?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(out) ? Number(out) : out;
    }
    if (Array.isArray(value)) return value.map((v) => this.subst(v, params));
    if (value && typeof value === 'object') { const o = {}; for (const [k, v] of Object.entries(value)) if (v !== undefined) o[k] = this.subst(v, params); return o; }
    return value;
  }

  expandProps(list, depth = 0) {
    const out = [];
    if (depth > 8) { this.warn('Props nested too deeply'); return out; }
    for (const o of list) {
      const reps = o.repeat ? Math.min(300, Math.max(1, Math.floor(Number(o.repeat)))) : 1;
      for (let i = 0; i < reps; i++) {
        const obj = o.repeat ? { ...this.subst({ ...o, repeat: undefined }, { i, n: reps }), _series: reps > 1 } : o;   // one of a series (the numbers along a line): laid out together
        out.push(...this.expandOne(obj, depth));
      }
    }
    if (depth === 0) { const left = JSON.stringify(out).match(/\$\{[^}]*\}/g); if (left) this.warn(`Unresolved prop parameters: ${[...new Set(left)].slice(0, 5).join(', ')}`); }
    return out;
  }

  expandOne(o, depth) {
    if (o.type !== 'prop') { const c = { ...o }; if (c.children) c.children = this.expandProps(c.children, depth + 1); return [c]; }
    const pf = this.prefabs[o.prefab];
    if (!pf) { this.warn(`Unknown prefab "${o.prefab}"`); return []; }
    const poseName = o.pose || o.params?.pose || pf.params?.pose;
    const pose = pf.poseable && poseName ? this.poses[poseName] : null;
    if (pf.poseable && poseName && !pose) this.warn(`Unknown pose "${poseName}" (available: ${Object.keys(this.poses).join(', ')})`);
    const merged = { ...pf.params, ...(pose || {}), ...(o.params || {}), ...(poseName ? { pose: poseName } : {}) };
    let params = {}; // expression-valued parameters are parenthesised so they compose safely inside larger expressions
    for (const [k, v] of Object.entries(merged)) params[k] = typeof v === 'string' && !v.startsWith('#') && /[-+*/^(),<>!&|%]/.test(v) ? `(${v})` : v;
    for (let pass = 0; pass < 6; pass++) params = this.subst(params, params); // parameters may reference one another (poses use ${speed})
    const tree = this.subst(JSON.parse(JSON.stringify(pf.objects)), params);
    { let k = 0; const tag = (xs) => { for (const c of xs) { if (!c.id && c.type !== 'label') c.id = `_${o.id || o.prefab}_${c.type}${k++}`; if (c.children) tag(c.children); } }; tag(tree); }   // unnamed parts must never answer to a scene id such as "box"
    return [{ type: 'group', id: o.id || o.prefab, silhouette: o.silhouette, place: o.place, background: pf.background || o.background, helper: pf.helper || o.helper, position: o.position, rotation: o.rotation, scale: o.scale, appear: o.appear, vanish: o.vanish, visible: o.visible, parent: o.parent, do: o.do, path: o.path, vars: o.vars, noGrass: o.noGrass, prefab: o.prefab, settle: o.settle, children: this.expandProps(tree, depth + 1) }];   // motions travel with the prop
  }

  // Reads the sun from a photographed sky (equirectangular HDR): the brightest patch of the upper half gives its direction and
  // colour; how much it outshines the rest of the sky says how sunny it is (0 = overcast, 1 = clear sun), which sets the
  // strength and softness of the shadows. Computed once per sky.
  skySun(E, rotationDeg) {
    E.sunCache = E.sunCache || {};
    if (E.sunCache[rotationDeg]) return E.sunCache[rotationDeg];
    const img = E.raw.image, W = img.width, H = img.height, data = img.data, half = data instanceof Uint16Array;
    const px = (i) => (half ? THREE.DataUtils.fromHalfFloat(data[i]) : data[i]);
    const ch = data.length / (W * H), GW = 128, GH = 32, cell = new Float32Array(GW * GH * 3), cnt = new Float32Array(GW * GH);
    const stepX = Math.max(1, Math.floor(W / 512)), stepY = Math.max(1, Math.floor(H / 256));
    for (let y = 0; y < H / 2; y += stepY) for (let x = 0; x < W; x += stepX) {   // upper half of the image = the sky
      const i = (y * W + x) * ch, gx = Math.floor(x / W * GW), gy = Math.floor(y / (H / 2) * GH), k = gy * GW + gx;
      cell[k * 3] += px(i); cell[k * 3 + 1] += px(i + 1); cell[k * 3 + 2] += px(i + 2); cnt[k]++;
    }
    let best = -1, peak = 0, sum = 0, n = 0;
    for (let k = 0; k < GW * GH; k++) { if (!cnt[k]) continue; for (let c = 0; c < 3; c++) cell[k * 3 + c] /= cnt[k];
      const lum = 0.2126 * cell[k * 3] + 0.7152 * cell[k * 3 + 1] + 0.0722 * cell[k * 3 + 2]; sum += lum; n++; if (lum > peak) { peak = lum; best = k; } }
    const mean = sum / Math.max(1, n), sunny = Math.min(1, Math.max(0, (Math.log2(peak / Math.max(1e-6, mean)) - 1.5) / 4));
    const gx = best % GW, gy = Math.floor(best / GW);
    const u = (gx + 0.5) / GW, lat = Math.max(12 * DEG, (1 - (gy + 0.5) / GH) * Math.PI / 2), lon = (u - 0.5) * 2 * Math.PI - rotationDeg * DEG;   // the dome turned by +rotation about y moves every direction to longitude - rotation
    const dir = new THREE.Vector3(Math.cos(lat) * Math.cos(lon), Math.sin(lat), Math.cos(lat) * Math.sin(lon)).normalize();
    const r = cell[best * 3], g = cell[best * 3 + 1], b = cell[best * 3 + 2], mx = Math.max(r, g, b, 1e-6);
    const color = new THREE.Color(r / mx, g / mx, b / mx);   // linear, normalised: the hue of the sunlight
    const lums = []; for (let k = 0; k < GW * GH; k++) if (cnt[k]) lums.push(0.2126 * cell[k * 3] + 0.7152 * cell[k * 3 + 1] + 0.0722 * cell[k * 3 + 2]);
    lums.sort((x, y) => x - y); const median = lums[Math.floor(lums.length / 2)] || mean;   // typical sky, not pulled up by the sun
    const meter = (v) => {   // relative brightness of the sky around world direction v (1 = average sky), for auto exposure
      const d = v.clone().normalize(), lonw = Math.atan2(d.z, d.x) + rotationDeg * DEG, latw = Math.asin(Math.max(-1, Math.min(1, d.y)));
      if (latw < 0) return 1;
      let acc = 0, w = 0;
      for (let k = 0; k < GW * GH; k++) { if (!cnt[k]) continue; const cx = k % GW, cy = Math.floor(k / GW), lo = ((cx + 0.5) / GW - 0.5) * 2 * Math.PI, la = (1 - (cy + 0.5) / GH) * Math.PI / 2;
        const dot = Math.cos(la) * Math.cos(latw) * Math.cos(lo - lonw) + Math.sin(la) * Math.sin(latw); if (dot < 0.8) continue;
        const ww = (dot - 0.8) * Math.cos(la); acc += ww * Math.min(0.2126 * cell[k * 3] + 0.7152 * cell[k * 3 + 1] + 0.0722 * cell[k * 3 + 2], 60 * median); w += ww; }
      return w ? acc / w / Math.max(1e-6, median) : 1;
    };
    return (E.sunCache[rotationDeg] = { dir, color, sunny, meter });
  }

  makeLight(l, look, sun = null) {
    const col = this.color(l.color, look);
    let L;
    if (l.type === 'ambient') L = new THREE.AmbientLight(col, l.intensity);
    else if (l.type === 'point') { L = new THREE.PointLight(col, l.intensity, l.distance || 0, 2); L.position.fromArray(l.position); }
    else if (l.type === 'spot') { L = new THREE.SpotLight(col, l.intensity, l.distance || 0, (l.angle || 30) * DEG, 0.5, 2); L.position.fromArray(l.position); if (l.target) L.target.position.fromArray(l.target); }
    else {
      L = new THREE.DirectionalLight(col, l.intensity); L.position.fromArray(l.position);
      if (l.castShadow) {
        L.castShadow = true; L.shadow.mapSize.set(this.cfg.renderer.shadowMapSize, this.cfg.renderer.shadowMapSize);
        const s = 10; Object.assign(L.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.5, far: 50 });
        L.shadow.bias = -0.0004; L.shadow.normalBias = 0.03; L.shadow.radius = 4;
      }
      if (sun && l.castShadow) {   // the sun as the photo shows it: its direction (same distance), colour and strength; softer shadows under cloud
        L.position.copy(sun.dir).multiplyScalar(new THREE.Vector3(...l.position).length());
        L.color.copy(col).lerp(sun.color, 0.8); L.intensity = l.intensity * (0.5 + 0.7 * sun.sunny);
        L.shadow.radius = 3 + 12 * (1 - sun.sunny); L.shadow.blurSamples = 16;
      }
    }
    return L;
  }

  makeFloor(f, look, scope) {
    const size = f.size || f.grid?.size || 60; const spacing = f.grid?.spacing || 1;
    const grid = document.createElement('canvas'); grid.width = grid.height = 512; const gx = grid.getContext('2d');
    gx.fillStyle = '#000'; gx.fillRect(0, 0, 512, 512);
    if (f.grid) { gx.strokeStyle = f.grid.color; gx.lineWidth = 3; gx.strokeRect(0, 0, 512, 512); }
    const gridTex = new THREE.CanvasTexture(grid); gridTex.wrapS = gridTex.wrapT = THREE.RepeatWrapping; gridTex.repeat.set(size / spacing, size / spacing);
    gridTex.anisotropy = 16; gridTex.colorSpace = THREE.SRGBColorSpace;
    const fade = document.createElement('canvas'); fade.width = fade.height = 256; const fx = fade.getContext('2d');
    const rg = fx.createRadialGradient(128, 128, 20, 128, 128, 128); rg.addColorStop(0, '#fff'); rg.addColorStop(0.55, '#aaa'); rg.addColorStop(1, '#000');
    fx.fillStyle = rg; fx.fillRect(0, 0, 256, 256);
    const mat = new THREE.MeshStandardMaterial({
      color: this.color(f.color, look), roughness: f.roughness, metalness: f.metalness, envMapIntensity: f.reflectMix ?? 0.6,
      emissive: new THREE.Color('#ffffff'), emissiveMap: gridTex, emissiveIntensity: (f.grid?.opacity ?? 0.1) * 5,
      alphaMap: new THREE.CanvasTexture(fade), transparent: true, depthWrite: true,
      polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 8,   // a scene's own ground laid at floor height wins instead of flickering through it
    });
    if (f.surface && scope) { mat.emissiveIntensity = f.grid ? mat.emissiveIntensity : 0; this.applySurface(mat, { texture: f.surface, tile: f.tile, color: f.color, _size: [size, 0, size] }, scope); }   // a real floor (stone, wood, tiles) that fades out at the edge
    const geo = new THREE.PlaneGeometry(size, size); geo.rotateX(-Math.PI / 2);
    const floor = new THREE.Mesh(geo, mat); floor.position.y = f.y ?? 0; floor.receiveShadow = true;
    return floor;
  }

  // Closest preset by word: configured aliases first (steel -> metal), then shared letters, then the first preset of the look.
  resolveMaterialName(name, look) {
    const names = Object.keys(look.materials), aliases = this.cfg.materialAliases || {}, words = String(name).toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
    for (const w of words) { const a = aliases[w]; if (a && look.materials[a]) return a; if (look.materials[w]) return w; }
    const grams = (t) => { const g = new Set(); for (let i = 0; i < t.length - 1; i++) g.add(t.slice(i, i + 2)); return g; };
    let best = null, bestScore = 0; const mine = grams(String(name).toLowerCase());
    for (const n of names) { const o = grams(n.toLowerCase()); let hit = 0; for (const g of mine) if (o.has(g)) hit++; const sc = hit / Math.max(1, Math.max(mine.size, o.size)); if (sc > bestScore) { bestScore = sc; best = n; } }
    return best && bestScore >= 0.25 ? best : (names.includes('matte') ? 'matte' : names[0]);
  }

  makeMaterial(m, look, scope) {
    let spec = typeof m === 'string' ? { preset: m } : { ...(m || {}) };
    if (!spec.preset && !spec.color && !spec.texture) spec.preset = Object.keys(look.materials).includes('plastic') ? 'plastic' : Object.keys(look.materials)[0];   // a textured surface keeps its own look
    let base = {};
    const said = typeof m === 'string' ? m : (m && (m.surface || m.preset)) || '';   // the words the designer actually wrote (not the default preset)
    const auto = !spec.texture && said ? this.surfaceFor(said, look) : null;
    if (spec.preset) {
      if (look.materials[spec.preset]) base = look.materials[spec.preset];
      else {   // a preset the model invented ("dark_steel"): use the closest real one instead of failing the reel
        const alias = this.resolveMaterialName(spec.preset, look);
        base = look.materials[alias]; this.warn(`Unknown material preset "${spec.preset}", using "${alias}"`);
      }
    }
    const p = { ...base, ...spec }; delete p.preset; delete p.surface;
    if (auto) {   // "wooden table", "steel rod", "cardboard box": the real photographed surface; a colour the designer chose stays, with only the relief and shine
      const S = this.assets.surfaces[auto];
      Object.assign(p, { texture: auto, _auto: true, _detail: !!S.detail, _tint: !!(m && typeof m === 'object' && m.color) });   // a chosen colour tints the photo: a brown bench keeps its brown, with real grain
      if (S.metal && !p._detail) { p.metalness = 1; delete p.clearcoat; }
    }
    const dyn = {};
    for (const k of ['opacity', 'emissiveIntensity']) if (typeof p[k] === 'string') { dyn[k] = numeric(p[k], this.warn); p[k] = 1; }
    const params = { color: this.color(p.color ?? '#ffffff', look), metalness: p.metalness ?? 0, roughness: p.roughness ?? 0.5 };
    if (p.emissive) { params.emissive = this.color(p.emissive, look); params.emissiveIntensity = p.emissiveIntensity ?? 1; }
    for (const k of ['transmission', 'thickness', 'ior', 'clearcoat', 'clearcoatRoughness', 'sheen', 'sheenRoughness', 'iridescence', 'iridescenceIOR', 'dispersion', 'specularIntensity', 'anisotropy', 'envMapIntensity']) if (p[k] !== undefined) params[k] = p[k];
    if (p.sheenColor) params.sheenColor = this.color(p.sheenColor, look);
    if ((p.opacity ?? 1) < 1 || dyn.opacity) { params.transparent = true; params.opacity = p.opacity ?? 1; if (!dyn.opacity && params.opacity < 0.5) params.depthWrite = false; }   // see-through glass must not hide what is inside it
    if (p.wireframe) params.wireframe = true;
    if (p.pattern) params.map = this.patternTexture(p.pattern, params.color, look);
    params.side = p.doubleSided ? THREE.DoubleSide : THREE.FrontSide;
    if (!p.emissive && !p.unlit) capAlbedo(params.color, this.cfg.renderer.maxAlbedo ?? 0.82);
    const mat = new THREE.MeshPhysicalMaterial(params);
    if (p.texture) this.applySurface(mat, p, scope);    if (p.transmission) { mat.attenuationColor = this.color(p.attenuationColor ?? p.color ?? '#ffffff', look); mat.attenuationDistance = p.attenuationDistance ?? 2; }
    {   // real things are never perfectly clean: uneven colour, smudged shine and fine bumps, by kind of material
      const kind = p.texture && !p._detail ? 'textured' : this.resolveMaterialName(typeof m === 'string' ? m : (m && m.preset) || (p.texture ? 'textured' : 'matte'), look) || 'matte';
      const W = { metal: [0.05, 0.28, 0.12], brushed_metal: [0.04, 0.2, 0.1], copper: [0.08, 0.25, 0.12], gold: [0.05, 0.2, 0.1], plastic: [0.04, 0.14, 0.05], rubber: [0.06, 0.1, 0.25],
        ceramic: [0.03, 0.1, 0.03], organic: [0.12, 0.15, 0.3], matte: [0.1, 0.15, 0.22], textured: [0, 0.12, 0.08] }[kind] || [0.08, 0.14, 0.15];
      if (!p.clean && !p.transmission && !p.wireframe && (params.opacity ?? 1) >= 0.6 && !(p.emissive && (params.emissiveIntensity ?? 1) > 0.5) && kind !== 'glow' && kind !== 'atom')
        this.decorate(mat, { wear: W.map((x) => x * (this.cfg.renderer.wear ?? 1)), upm: scope.unitsPerMetre || 1 });
    }
    const entry = { mat, dyn, baseOpacity: params.opacity ?? 1, baseEmissive: params.emissiveIntensity ?? 1 };
    scope.mats.push(entry);
    return mat;
  }

  // Procedural surface textures: lines (text-like), grid, checker, stripes, dots, bricks, planks, noise.
  patternTexture(pat, baseColor, look) {
    const kind = typeof pat === 'string' ? pat : pat.kind; const o = typeof pat === 'string' ? {} : pat;
    const size = 512, c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d');
    const base = '#' + baseColor.getHexString(); const ink = o.color2 ? this.color(o.color2, look).getStyle() : 'rgba(30,25,20,0.55)';
    x.fillStyle = base; x.fillRect(0, 0, size, size); x.strokeStyle = ink; x.fillStyle = ink; x.lineWidth = 3;
    const n = Math.max(2, Math.round(o.count ?? 12));
    if (kind === 'lines') { for (let i = 0; i < n; i++) { const y = size * (0.12 + 0.76 * i / (n - 1)); const w = size * (0.55 + 0.4 * Math.abs(Math.sin(i * 12.9898))); x.globalAlpha = 0.5; x.fillRect(size * 0.1, y, w, 4); x.globalAlpha = 1; } }
    else if (kind === 'grid') { for (let i = 0; i <= n; i++) { const p = size * i / n; x.beginPath(); x.moveTo(p, 0); x.lineTo(p, size); x.moveTo(0, p); x.lineTo(size, p); x.stroke(); } }
    else if (kind === 'checker') { for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if ((i + j) % 2) x.fillRect(i * size / n, j * size / n, size / n, size / n); }
    else if (kind === 'stripes') { for (let i = 0; i < n; i += 2) x.fillRect(i * size / n, 0, size / n, size); }
    else if (kind === 'dots') { for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { x.beginPath(); x.arc((i + 0.5) * size / n, (j + 0.5) * size / n, size / n / 4, 0, 7); x.fill(); } }
    else if (kind === 'bricks') { const h = size / n; for (let j = 0; j < n; j++) { x.fillRect(0, j * h, size, 3); const off = (j % 2) * h; for (let i = 0; i < n / 2 + 1; i++) x.fillRect(off + i * h * 2, j * h, 3, h); } }
    else if (kind === 'planks') { const h = size / n; for (let j = 0; j < n; j++) { x.fillRect(0, j * h, size, 3); x.fillRect((j * 97) % size, j * h, 3, h); } }
    else if (kind === 'noise') { const d = x.getImageData(0, 0, size, size); for (let i = 0; i < d.data.length; i += 4) { const v = (Math.sin(i * 0.0137) * 43758.5453 % 1) * 28 - 14; d.data[i] += v; d.data[i + 1] += v; d.data[i + 2] += v; } x.putImageData(d, 0, 0); }
    else this.warn(`Unknown material pattern "${kind}"`);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.anisotropy = 8;
    tex.repeat.set(o.repeat?.[0] ?? 1, o.repeat?.[1] ?? 1);
    return tex;
  }

  // A real 3D model from the asset library: loaded once per asset, cloned per use (skeleton-safe), normalised so its base
  // sits on y = 0 at the origin and its size matches `height` (y extent) or `size` (largest extent), and its animation
  // clip, if it has one, is set from the scene time on every frame (deterministic, so blur and re-renders agree).
  makeModel(o, scope, castShadow, receiveShadow, index = {}, look = this.current?.look) {
    const node = new THREE.Group(), meta = (this.assets.models || {})[o.asset];
    if (!meta) {
      this.warn(`Unknown model asset "${o.asset}". Known: ${Object.keys(this.assets.models || {}).slice(0, 40).join(', ')}`);
      return node;
    }
    node.userData.frontYaw = { '+x': Math.PI / 2, '-x': -Math.PI / 2, '-z': Math.PI }[meta.forward] || 0;   // which way the model faces in its file (default +z)
    const url = `/library/${meta.entry}`;
    const isFbx = (meta.format || '').toLowerCase() === 'fbx' || url.toLowerCase().endsWith('.fbx');
    this.gltfCache[url] = this.gltfCache[url] || (isFbx
      ? new FBXLoader().loadAsync(url).then((g) => ({ scene: g, animations: g.animations || [], fbx: true }))
      : new GLTFLoader().loadAsync(url));
    scope.pending.push(this.gltfCache[url].then((gltf) => {
      const inner = SkeletonUtils.clone(gltf.scene); const wrap = new THREE.Group(); wrap.add(inner);
      const box = new THREE.Box3().setFromObject(inner), size = box.getSize(new THREE.Vector3()), ctr = box.getCenter(new THREE.Vector3());
      const biggest = Math.max(size.x, size.y, size.z) || 1;
      const upm = o.real_scale ?? scope.unitsPerMetre;   // true scale: model files are in metres, so every model of the scene keeps its real proportions
      // FBX files carry no reliable real units, so true scale uses the manifest's typical real height instead
      const trueK = upm ? (meta.real_height_m ? upm * meta.real_height_m / (size.y || 1) : upm) : null;
      const k = o.height ? o.height / (size.y || 1) : o.size ? o.size / biggest : trueK ?? 1 / biggest;
      inner.position.set(-ctr.x, -box.min.y, -ctr.z); wrap.scale.setScalar(k); node.add(wrap);
      node.userData.model = { asset: o.asset, meta, size: size.clone().multiplyScalar(k), own: o.real_height_m, free: !!(o.stylised || o.notToScale) };   // for the accuracy checks
      if (!meta.see_through && o.surfaces !== false) {   // flat-coloured models whose parts are named for a material ("wood", "woodDark", "metal") get that real photographed surface
        inner.traverse((m) => {
          if (!m.isMesh || !m.geometry) return;
          const mats = [].concat(m.material); let any = false;
          const out = mats.map((mt) => {
            if (!mt || !mt.isMeshStandardMaterial || mt.map || mt.transparent) return mt;
            const words = String(mt.name || '').replace(/([a-z])([A-Z])/g, '$1 $2'), sid = this.surfaceFor(words, look);
            if (!sid || this.assets.surfaces[sid].detail) return mt;
            const nm = this.makeMaterial({ preset: this.assets.surfaces[sid].metal ? 'metal' : 'matte', surface: sid, color: '#' + mt.color.clone().multiplyScalar(Math.min(1, (this.assets.surfaces[sid].metal ? 0.75 : 0.42) / Math.max(1e-3, mt.color.r, mt.color.g, mt.color.b))).getHexString() }, look, scope);   // keeps the model's own shade (wood vs woodDark)
            const T = nm.userData.surfTile; if (T) { const tm = this.assets.surfaces[sid].tile_m || 1; for (const t of T.texs) t.repeat.set(1 / tm, 1 / tm); delete nm.userData.surfTile; }
            any = true; return nm;
          });
          if (!any || out.some((mt, i) => mt === mats[i] && mt && mt.map)) return;   // a part still painted from the model's own texture keeps the model's UVs
          if (!m.geometry.userData.boxUV) {   // box projection in the file's metres: each face takes the texture from the side it faces
            const g = m.geometry, P = g.attributes.position; if (!g.attributes.normal) g.computeVertexNormals(); const Nn = g.attributes.normal, uv = new Float32Array(P.count * 2);
            for (let i = 0; i < P.count; i++) { const ax = Math.abs(Nn.getX(i)), ay = Math.abs(Nn.getY(i)), az = Math.abs(Nn.getZ(i));
              const [u, v] = ay >= ax && ay >= az ? [P.getX(i), P.getZ(i)] : ax >= az ? [P.getZ(i), P.getY(i)] : [P.getX(i), P.getY(i)]; uv[2 * i] = u; uv[2 * i + 1] = v; }
            g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.userData.boxUV = true;
          }
          m.material = Array.isArray(m.material) ? out : out[0];
        });
      }
      if (!meta.see_through && o.clean !== true && (this.cfg.renderer.wear ?? 1) > 0) {   // untextured (flat-coloured) models get the same imperfections as primitives
        const upmW = scope.unitsPerMetre || (k / (trueK || k)) || 1;
        inner.traverse((m) => { if (!m.isMesh) return; for (const mt of [].concat(m.material)) if (mt && mt.isMeshStandardMaterial && !mt.map && !mt.userData.decorated && !mt.transparent) (capAlbedo(mt.color, this.cfg.renderer.maxAlbedo ?? 0.82), this.decorate(mt, { wear: [0.07, 0.15, 0.12].map((x) => x * (this.cfg.renderer.wear ?? 1)), upm: upmW })); });
      }
      if (meta.see_through && o.see_through !== false) {   // glassware drawn as an opaque low-poly cup hid the liquid put inside it: make it real clear glass
        inner.traverse((m) => {
          if (!m.isMesh) return;
          m.material = new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#eef6ff'), transparent: true, opacity: 0.2, roughness: 0.04, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.05, envMapIntensity: 1.4, side: THREE.DoubleSide, depthWrite: false });
          m.renderOrder = 3; m.castShadow = false;   // drawn after the liquid inside it, so the liquid shows through
        });
      }
      if (o.id) {   // named parts become tag targets: "<id>/<part name>" (e.g. "heart/aortic valve"), anchored at the part's centre
        inner.updateMatrixWorld(true); const inv = new THREE.Matrix4().copy(inner.matrixWorld).invert();
        inner.traverse((n) => {
          if (!n.isMesh || !n.name) return;
          const c = new THREE.Box3().setFromObject(n).getCenter(new THREE.Vector3()).applyMatrix4(inv);
          const a = new THREE.Object3D(); a.position.copy(c); a.name = `${o.id}/${n.name}`; inner.add(a);
          index[`${o.id}/${n.name}`] = a; index[`${o.id}/${n.name.replace(/_/g, ' ')}`] = a;
        });
      }
      const coat = gltf.fbx && o.coat !== false ? this.coatConfig(meta.coat, o.coat) : null;   // species coat: back/belly shading, patches, mottling
      inner.traverse((n) => {
        if (!n.isMesh) return;
        if (n.geometry && !n.geometry.attributes.normal) n.geometry.computeVertexNormals();   // a file without normals would light as black
        n.castShadow = castShadow; n.receiveShadow = receiveShadow;
        if (gltf.fbx && o.smooth !== false && !n.geometry.userData.smoothed) {   // low-poly scans: weld shared corners and average normals so facets read as curved surfaces
          n.geometry = smoothNormalsByPosition(n.geometry.clone());
        }
        if (gltf.fbx) {   // FBX exports use legacy Phong/Lambert colours: rebuild them as physically based so they sit in the same light as everything else
          n.material = [].concat(n.material).map((m) => Object.assign(new THREE.MeshStandardMaterial({ color: (meta.material_colors && meta.material_colors[m.name]) ? new THREE.Color(meta.material_colors[m.name]) : m.color ? m.color.clone() : new THREE.Color('#bbbbbb'), map: m.map || null, roughness: o.roughness ?? 0.72, metalness: 0, flatShading: false, vertexColors: !!(m.vertexColors || (n.geometry && n.geometry.attributes.color)) }), { name: m.name }));
          if (n.material.length === 1) n.material = n.material[0];
        }
        if (coat) { n.geometry.computeBoundingBox(); const bb = n.geometry.boundingBox; coat.invH = 1 / Math.max(1e-6, bb.max.y - bb.min.y); [].concat(n.material).forEach((nm) => this.applyCoat(nm, coat)); }
        for (const m of [].concat(n.material)) { if (m.map) m.map.anisotropy = 8; if (o.envMapIntensity !== undefined) m.envMapIntensity = o.envMapIntensity; }
      });
      if (o.tissue !== false && (o.tissue || (meta.tags || []).includes('anatomy'))) this.applyTissue(inner, o.tissue && typeof o.tissue === 'object' ? o.tissue : {});
      const furOn = o.fur ?? (scope.realLook && !!meta.coat && !/bird|fish|frog|snake|eagle|duck|chicken|shark|whale|dolphin/i.test(o.asset));   // furry animals in a real place have fur unless told otherwise
      if (furOn) this.addFur(inner, furOn === true ? {} : furOn, size);
      if (o.sway) this.addSway(inner, o.sway === true ? {} : o.sway, scope);
      const clips = gltf.animations || [];
      if (clips.length && o.clip !== false) {
        const bare = (n) => String(n).split('|').pop().toLowerCase();   // 'Armature|Walk' answers to 'walk'
        // 'walk' also finds 'Walking'; an unknown name falls back to the first clip with a warning
        const find = (want) => {
          if (!want) return clips[0];
          const w = bare(want), hit = THREE.AnimationClip.findByName(clips, want) || clips.find((c) => bare(c.name) === w) || clips.find((c) => bare(c.name).startsWith(w) || w.startsWith(bare(c.name)));
          if (!hit) this.warn(`Model "${o.asset}" has no clip "${want}"; playing "${clips[0].name}" (has: ${clips.map((c) => bare(c.name)).join(', ')})`);
          return hit || clips[0];
        };
        // One clip, or a sequence (`actions`: "walk to the pond, then stand"): each starts at `at` (scene seconds), runs on its own
        // clock from there, and crossfades with its neighbours over `blend` seconds. Weights are set by hand from the scene time,
        // so every frame is reproducible (no mixer clock). A walking or running clip on an object that follows a `path` is
        // driven by the distance travelled instead of time: one cycle per stride (measured from the clip's own feet), so the
        // feet stay planted whatever the path's speed or easing. `stride: false` turns that off; a number sets the stride.
        const seqSrc = Array.isArray(o.actions) && o.actions.length ? o.actions : [{ clip: typeof o.clip === 'string' ? o.clip : null, at: 0 }];
        const blend = o.blend ?? 0.35, mixer = new THREE.AnimationMixer(inner);
        const seq = seqSrc.map((a) => ({ clip: find(typeof a === 'string' ? a : a.clip), at: Number(a.at ?? 0), speed: a.speed ?? o.clipSpeed ?? 1, once: a.loop === false }))
          .sort((a, b) => a.at - b.at);
        for (const s of seq) {
          s.gait = o.stride !== false && /walk|run|trot|gallop/i.test(bare(s.clip.name));
          if (s.gait) s.strideW = typeof o.stride === 'number' ? o.stride : this.clipStride(inner, s.clip, meta.forward) * wrap.scale.x;
        }
        const rt = node.userData.route;
        if (rt && rt.peakSpeed) for (const s of seq) if (s.gait && s.strideW > 1e-6) {   // legs cycling far faster than the clip was made for look frantic (clips are often slower than life, so up to 4x reads as natural)
          const rate = rt.peakSpeed / (s.strideW / (s.clip.duration || 1));
          if (rate > 4) this.warn(`"${o.id || o.asset}" moves ${rate.toFixed(1)}x faster than its "${bare(s.clip.name)}" clip walks: slow the path (later end, or lower speed)${clips.some((c) => /run/i.test(c.name)) && !/run/i.test(s.clip.name) ? ' or use the run clip' : ''}`);
        }
        seq.forEach((s) => { s.action = mixer.clipAction(s.clip.clone()); s.action.play(); });
        node.userData.prepareFrame = (c) => {
          const route = node.userData.route;
          const ws = seq.map((s, i) => {
            const next = seq[i + 1], fin = c.t < s.at ? (i === 0 ? 1 : 0) : 1;   // the first clip also covers the time before it starts
            const fadeIn = i === 0 ? 1 : smooth01((c.t - s.at) / blend + 0.5), fadeOut = next ? 1 - smooth01((c.t - next.at) / blend + 0.5) : 1;
            return fin * fadeIn * fadeOut;
          });
          const sum = ws.reduce((a, b) => a + b, 0) || 1;
          seq.forEach((s, i) => {
            const d = s.clip.duration || 1;
            const lt = s.gait && route && s.strideW > 1e-6 ? Math.max(0, route.dist(c.t) - route.dist(s.at)) / s.strideW * d : Math.max(0, c.t - s.at) * s.speed;
            s.action.time = s.once ? Math.min(lt, d - 1e-3) : lt % d;
            s.action.setEffectiveWeight(ws[i] / sum);
          });
          mixer.update(0);
        };
      } else if (o.actions && !clips.length) this.warn(`Model "${o.asset}" has no animation clips; "actions" ignored`);
    }).catch((e) => this.warn(`Model "${o.asset}" failed to load (${e.message}); run scripts/fetch_assets.py`)));
    return node;
  }

  // Stride of a walking/running clip, in the model's own units: the clip is sampled over one cycle and, for the lowest bones
  // (the feet), the distance each travels along the model's forward axis is measured. A foot sweeps back one stride while it
  // is planted and the body moves one stride per cycle, so travelling `stride` per cycle keeps the feet from sliding.
  clipStride(inner, clip, forward) {
    this.strideCache = this.strideCache || new Map();
    const key = `${clip.uuid}`; if (this.strideCache.has(key)) return this.strideCache.get(key);
    const bones = []; inner.traverse((n) => { if (n.isBone) bones.push(n); });
    if (!bones.length) { this.strideCache.set(key, 0); return 0; }
    const mixer = new THREE.AnimationMixer(inner), act = mixer.clipAction(clip); act.play();
    const axis = /x/.test(forward || '') ? 'x' : 'z', N = 32, tracks = bones.map(() => ({ y: 0, lo: Infinity, hi: -Infinity }));
    const v = new THREE.Vector3();
    for (let i = 0; i < N; i++) {
      mixer.setTime((i / N) * clip.duration); inner.updateMatrixWorld(true);
      const inv = new THREE.Matrix4().copy(inner.matrixWorld).invert();
      bones.forEach((b, j) => { v.setFromMatrixPosition(b.matrixWorld).applyMatrix4(inv); const tr = tracks[j]; tr.y += v.y / N; tr.lo = Math.min(tr.lo, v[axis]); tr.hi = Math.max(tr.hi, v[axis]); });
    }
    act.stop(); mixer.uncacheRoot(inner);
    const ys = tracks.map((t) => t.y), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const feet = tracks.filter((t) => t.y <= y0 + 0.12 * (y1 - y0)).map((t) => t.hi - t.lo).sort((a, b) => a - b);
    const stride = feet.length ? feet[Math.floor(feet.length / 2)] : 0;
    this.strideCache.set(key, stride);
    return stride;
  }

  // Route along waypoints: `path` = {points: [[x,y,z],...], start, end | speed, ease: 'inout'|'linear'|'in'|'out', face}. Returns
  // t -> {p, yaw}: the offset added to the object's position and, when facing is on, the heading (radians about y) of travel,
  // added to its own rotation (so `rotation[1]` corrects a model whose front is not +z). Motion is measured along the curve's
  // length, so the speed is even however the waypoints are spaced; it holds the first point before `start` and the last after.
  makeRoute(cfg) {
    const pts = (cfg.points || []).map((p) => new THREE.Vector3(p[0] ?? 0, p[1] ?? 0, p[2] ?? 0));
    if (pts.length < 2) { this.warn('path: needs at least two points'); return () => ({ p: pts[0] || new THREE.Vector3(), yaw: null }); }
    const curve = pts.length === 2 ? new THREE.LineCurve3(pts[0], pts[1]) : new THREE.CatmullRomCurve3(pts, !!cfg.closed, 'centripetal');
    const len = curve.getLength(), t0 = Number(cfg.start ?? 0);
    const t1 = cfg.end !== undefined ? Number(cfg.end) : t0 + len / Math.max(1e-3, cfg.speed ?? 1);
    const easeFn = { linear: (x) => x, in: (x) => x * x, out: (x) => 1 - (1 - x) * (1 - x) }[cfg.ease] || smooth01;
    const face = cfg.face !== false, tan = new THREE.Vector3();
    const at = (t) => {
      const raw = Math.min(1, Math.max(0, (t - t0) / Math.max(1e-3, t1 - t0)));
      const u = cfg.closed ? ((t - t0) / Math.max(1e-3, t1 - t0)) % 1 : easeFn(raw);
      const p = curve.getPointAt(Math.max(0, Math.min(1, u)));
      if (!face) return { p, yaw: null };
      curve.getTangentAt(Math.max(1e-4, Math.min(1 - 1e-4, u)), tan);
      return { p, yaw: Math.hypot(tan.x, tan.z) < 1e-6 ? 0 : Math.atan2(tan.x, tan.z) };
    };
    // distance travelled along the path by time t (keeps growing on a closed loop): drives walk cycles by stride
    at.peakSpeed = (len / Math.max(1e-3, t1 - t0)) * (cfg.closed || cfg.ease === 'linear' ? 1 : 1.5);   // eased motion peaks at about 1.5x its average speed
    at.dist = (t) => { const raw = (t - t0) / Math.max(1e-3, t1 - t0); return len * (cfg.closed ? Math.max(0, raw) : easeFn(Math.min(1, Math.max(0, raw)))); };
    return at;
  }

  // Ready-made teaching motions (`do`: a list, each with `at` and `dur` in scene seconds, eased in and out):
  //   {move: [x,y,z]}            slide to that place (absolute, the object's own parent space) and stay
  //   {onto: "<id>", offset}     land on top of that object (follows it if it moves), e.g. notes into a pile, lemons into a group
  //   {hop: 0.3}                 a small jump to draw the eye      {pulse: 0.25}  swell and settle (scale +25%)
  //   {spin: 360}                turn about the vertical axis      {shake: 0.06}  a quick 'no' wobble (wrong answer)
  //   {scaleTo: 0.5}             grow or shrink and stay
  // Numbers may be expressions (so `repeat` copies can stagger with ${i}).
  makeActions(list, pos, index, warn, name) {
    const N = (v, d) => numeric(v ?? d, warn);
    const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
    const acts = [].concat(list || []).filter((a) => a && typeof a === 'object').map((a) => ({
      a, at: N(a.at, 0), dur: N(a.dur, a.shake || a.pulse || a.hop ? 0.5 : 0.8),
      to: Array.isArray(a.move) ? a.move.map((v) => N(v, 0)) : null, off: (a.offset || [0, 0, 0]).map((v) => N(v, 0)),
      amt: N(a.hop ?? a.pulse ?? a.spin ?? a.shake ?? a.scaleTo ?? 0, 0),
    }));
    for (const x of acts) if (!['move', 'onto', 'hop', 'pulse', 'spin', 'shake', 'scaleTo'].some((k) => k in x.a)) warn(`"${name}": unknown action in do: ${JSON.stringify(x.a).slice(0, 60)}`);
    const b = new THREE.Box3(), v = new THREE.Vector3(); let warned = false;
    return (node, c) => {
      let kS = 1, prevTo = null;   // chained moves: each slide starts where the one before it ended
      for (const x of acts) {
        const at = x.at(c), dur = Math.max(0.05, x.dur(c)), u = (c.t - at) / dur;
        if (u <= 0) { if (x.to) prevTo = null; continue; }
        const k = ease(u), bell = u < 1 ? Math.sin(Math.PI * u) : 0, a = x.a;
        if (x.to) {
          const c0 = { ...c, t: at, p: c.dur ? at / c.dur : 0 }, from = prevTo || [pos[0](c0), pos[1](c0), pos[2](c0)], to = [x.to[0](c), x.to[1](c), x.to[2](c)];
          node.position.x += (to[0] - from[0]) * k; node.position.y += (to[1] - from[1]) * k; node.position.z += (to[2] - from[2]) * k;
          prevTo = to;
        } else if (a.onto) {
          const t = index[a.onto];
          if (!t) { if (!warned) { warned = true; warn(`"${name}": do.onto "${a.onto}" is not an object id`); } continue; }
          t.updateMatrixWorld(true); b.setFromObject(t); if (b.isEmpty()) continue;
          v.set((b.min.x + b.max.x) / 2 + x.off[0](c), b.max.y + x.off[1](c), (b.min.z + b.max.z) / 2 + x.off[2](c));
          if (node.parent) { node.parent.updateMatrixWorld(true); node.parent.worldToLocal(v); }
          node.position.lerp(v, k);
        } else if ('hop' in a) node.position.y += (x.amt(c) || 0.3) * bell;
        else if ('pulse' in a) kS *= 1 + (x.amt(c) || 0.25) * bell;
        else if ('spin' in a) node.rotation.y += (x.amt(c) || 360) * DEG * k;
        else if ('shake' in a) node.position.x += (x.amt(c) || 0.06) * Math.sin(u * 6 * Math.PI) * (1 - Math.min(1, u)) * (u < 1 ? 1 : 0);
        else if ('scaleTo' in a) kS *= 1 + ((x.amt(c) || 1) - 1) * k;
      }
      return kS;
    };
  }

  // Wind sway: vertices move sideways in proportion to the square of their height in the mesh, so the base stays planted and
  // the top moves most, like a plant or tree in a breeze. Amount is a fraction of the mesh height.
  addSway(inner, f, scope) {
    const amount = f.amount ?? 0.035, speed = f.speed ?? 1.6, uT = { value: 0 };
    scope.timeHooks.push((t) => { uT.value = t; });
    inner.traverse((m) => {
      if (!m.isMesh) return;
      m.geometry.computeBoundingBox(); const bb = m.geometry.boundingBox, y0 = bb.min.y, hgt = Math.max(1e-6, bb.max.y - bb.min.y);
      const swayMat = (base) => {
        const mat = base.clone();
        mat.onBeforeCompile = (sh) => {
          Object.assign(sh.uniforms, { swayT: uT, swayY0: { value: y0 }, swayH: { value: hgt }, swayA: { value: amount * hgt }, swayS: { value: speed } });
          sh.vertexShader = 'uniform float swayT, swayY0, swayH, swayA, swayS;\n' + sh.vertexShader.replace('#include <begin_vertex>',
            '#include <begin_vertex>\n float sh_ = clamp((position.y - swayY0) / swayH, 0.0, 1.0); sh_ *= sh_;\n' +
            ' float ph_ = swayT * swayS + position.x * 3.0 / swayH;\n' +
            ' transformed.x += swayA * sh_ * (sin(ph_) + 0.35 * sin(2.7 * ph_ + 1.3));\n transformed.z += swayA * 0.6 * sh_ * sin(1.3 * ph_ + 0.7);');
        };
        mat.customProgramCacheKey = () => `sway${amount}${speed}`;
        return mat;
      };
      m.material = Array.isArray(m.material) ? m.material.map(swayMat) : swayMat(m.material);
    });
  }

  // A realistic water surface (three.js Water): moving ripples, sky and scene reflections, sun glints. The ripple normal map is
  // generated here (sums of tileable waves), so no texture file or licence is involved.
  makeWater(o, look, scope) {
    const size = (o.size || [10, 10]).map((v) => (typeof v === 'number' ? v : 10));
    if (!this.waterNormals) {
      const N = 512, c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d'), img = x.createImageData(N, N);
      // many waves in random directions, amplitude falling with frequency (a water-like spectrum); integer wave vectors keep it seamlessly tileable
      const waves = []; let sd = 91; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
      for (let i = 0; i < 48; i++) { const f = 2 + Math.pow(rnd(), 1.6) * 22, ang = rnd() * Math.PI * 2, a = Math.round(f * Math.cos(ang)), b = Math.round(f * Math.sin(ang)); if (!a && !b) continue; waves.push([a, b, 1.4 / Math.pow(Math.hypot(a, b), 1.35), rnd() * 6.283]); }
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
        let dx = 0, dy = 0; const u = (i / N) * 2 * Math.PI, v = (j / N) * 2 * Math.PI;
        for (const [a, b, w, p0] of waves) { const ph = a * u + b * v + p0; dx += w * a * Math.cos(ph); dy += w * b * Math.cos(ph); }
        const nx = -dx * 0.12, ny = -dy * 0.12, nz = 1, L = Math.hypot(nx, ny, nz), k = 4 * (j * N + i);
        img.data[k] = (nx / L * 0.5 + 0.5) * 255; img.data[k + 1] = (ny / L * 0.5 + 0.5) * 255; img.data[k + 2] = (nz / L * 0.5 + 0.5) * 255; img.data[k + 3] = 255;
      }
      x.putImageData(img, 0, 0); this.waterNormals = new THREE.CanvasTexture(c); this.waterNormals.wrapS = this.waterNormals.wrapT = THREE.RepeatWrapping;
    }
    const sun = new THREE.Vector3(...(o.sun || [-0.4, 0.8, -0.5])).normalize();
    const oval = o.shape === 'ellipse' || (!o.shape && scope.realLook);   // in a real place a pond is round with a stony edge; shape "rect" for a tank or pool
    if (oval && o.edge === undefined && scope.realLook) o = { ...o, edge: true };
    const geo = oval ? new THREE.CircleGeometry(0.5, 96).scale(size[0], size[1], 1) : new THREE.PlaneGeometry(size[0], size[1]);   // ponds are round
    const water = new Water(geo, {
      textureWidth: 512, textureHeight: 512, waterNormals: this.waterNormals, sunDirection: sun,
      sunColor: this.color(o.sunColor ?? '#fff6e0', look).getHex(), waterColor: this.color(o.color ?? '#1d4e6b', look).getHex(),
      distortionScale: o.distortion ?? 2.5, alpha: 1, fog: false });
    water.rotation.x = -Math.PI / 2;
    water.material.uniforms.size.value = o.rippleScale ?? 40;
    // reflectivity: how strongly the sky is mirrored (1 = three's default mirror). Real ponds are darker than a mirror of the sky.
    water.material.uniforms.uRefl = { value: o.reflectivity ?? 0.6 };
    water.material.fragmentShader = 'uniform float uRefl;\n' + water.material.fragmentShader.replace('reflectionSample + specularLight, reflectance', 'reflectionSample * uRefl + specularLight, reflectance * mix(0.6, 1.0, uRefl)');   // three's Water samples ripples at ocean scale; 40 gives pond-sized ripples at our scale
    const speed = o.speed ?? 0.6; scope.timeHooks.push((t) => { water.material.uniforms.time.value = t * speed; });
    const g = new THREE.Group(); g.add(water); water.receiveShadow = false; water.position.y = 0.012 * (scope.unitsPerMetre || 1);   // just above a room's floor (laid at 4 mm), or the floor hides the water and only its rocks show
    if (o.edge) this.addPondEdge(g, o.edge === true ? {} : o.edge, size, oval, scope);
    return g;
  }

  // A natural bank for a pond: a band of dark wet soil fading out from the waterline, and real scanned rocks (CC0 library)
  // set around the rim at random sizes and turns, half sunk into the ground. edge: {rocks: true, wet: true, rock: asset id,
  // rockSize_m: [min, max], spacing (1 = touching), seed}. Sizes are in metres (scene units via units_per_metre).
  addPondEdge(g, e, size, ellipse, scope) {
    const upm = scope.unitsPerMetre || 1, ax = size[0] / 2, az = size[1] / 2;
    let seed = e.seed ?? 7; const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    if (e.wet !== false) {   // wet soil: a darker ring from the waterline outward (alpha ring texture on a slightly larger disc)
      if (!this.wetTex) { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), gr = x.createRadialGradient(128, 128, 0, 128, 128, 128);
        gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(0.62, 'rgba(0,0,0,0)'); gr.addColorStop(0.7, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 256, 256); this.wetTex = new THREE.CanvasTexture(c); }
      const k = 1 / 0.7, band = new THREE.Mesh(new THREE.CircleGeometry(0.5, 96).scale(size[0] * k * (ellipse ? 1 : 1.1), size[1] * k * (ellipse ? 1 : 1.1), 1),
        new THREE.MeshBasicMaterial({ color: e.wetColor || '#1c140c', alphaMap: this.wetTex, transparent: true, opacity: e.wetOpacity ?? 0.55, depthWrite: false }));
      band.rotation.x = -Math.PI / 2; band.position.y = 0.014 * upm; band.renderOrder = 1; band.userData.background = true; g.add(band);
    }
    if (e.rocks !== false) {
      const [r0, r1] = (e.rockSize_m || [0.18, 0.42]).map((v) => v * upm), asset = e.rock || 'rock_07';
      const per = Math.PI * (3 * (ax + az) - Math.sqrt((3 * ax + az) * (ax + 3 * az)));   // ellipse perimeter (Ramanujan)
      const n = Math.max(6, Math.min(90, Math.round(per / (((r0 + r1) / 2) * (e.spacing ?? 0.95)))));
      for (let i = 0; i < n; i++) {
        const a = (i + rand() * 0.6) / n * Math.PI * 2, sz = r0 + (r1 - r0) * Math.pow(rand(), 1.6), out = 1 + (rand() - 0.3) * 0.08;
        const rock = this.makeModel({ asset, size: sz }, scope, true, true);
        rock.position.set(Math.cos(a) * ax * out, -0.18 * sz, Math.sin(a) * az * out); rock.rotation.set((rand() - 0.5) * 0.5, rand() * Math.PI * 2, (rand() - 0.5) * 0.5);
        g.add(rock);
      }
    }
  }

  // Atmosphere: soft sprite particles with physical motion presets, computed from time each frame (deterministic, so every
  // render and every motion-blur sub-frame agrees). `area` = [w, h, d] volume centred on `position`; sizes are scene units.
  makeAtmosphere(o, look, scope) {
    const P = { rain: { count: 1400, size: 0.035, color: '#cfe3ff', opacity: 0.45, streak: 7 }, snow: { count: 900, size: 0.07, color: '#ffffff', opacity: 0.85, streak: 1 },
      steam: { count: 360, size: 0.42, color: '#f4f8ff', opacity: 0.075, streak: 1 }, smoke: { count: 300, size: 0.5, color: '#6f6c68', opacity: 0.09, streak: 1, speedK: 0.6, spread: 0.22 }, dust: { count: 500, size: 0.025, color: '#fff3d6', opacity: 0.55, streak: 1 },
      pollen: { count: 260, size: 0.035, color: '#ffe27a', opacity: 0.8, streak: 1 }, bubbles: { count: 90, size: 0.06, color: '#dff4ff', opacity: 0.55, streak: 1, ring: true } };
    const kind = P[o.preset] ? o.preset : 'dust', d = { ...P[kind], ...o };
    const n = Math.min(d.count, 5000), A = d.area || [8, 6, 6], src = d.source || [0, 0, 0], H = A[1], speed = d.speed ?? 1;
    if ((kind === 'steam' || kind === 'smoke') && o.size === undefined && d.area) d.size = Math.min(d.size, 0.3 * A[0]);   // a candle's wisp is not a cloud: puffs scale with the volume they rise through
    const hash = (k) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
    const seed = Array.from({ length: n }, (_, i) => [hash(i), hash(i + 101), hash(i + 202), hash(i + 303)]);
    const geo = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), alpha = new Float32Array(n), scale = new Float32Array(n);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aAlpha', new THREE.BufferAttribute(alpha, 1)); geo.setAttribute('aScale', new THREE.BufferAttribute(scale, 1));
    const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: kind === 'rain' || kind === 'steam' || kind === 'smoke' ? THREE.NormalBlending : THREE.AdditiveBlending,
      uniforms: { uColor: { value: this.color(d.color, look) }, uOpacity: { value: d.opacity }, uSize: { value: d.size }, uScale: { value: 800 }, uStreak: { value: d.streak }, uRing: { value: d.ring ? 1 : 0 } },
      vertexShader: 'attribute float aAlpha; attribute float aScale; uniform float uSize, uScale; varying float vA; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vA = aAlpha; gl_PointSize = max(1.0, uSize * aScale * uScale / -mv.z); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 uColor; uniform float uOpacity, uStreak, uRing; varying float vA; void main(){ vec2 q = gl_PointCoord - 0.5; q.x *= uStreak; float r = length(q) * 2.0; if (r > 1.0) discard; float a = exp(-r * r * 3.0); if (uRing > 0.5) a = smoothstep(0.55, 0.85, r) * (1.0 - smoothstep(0.85, 1.0, r)) + 0.12; gl_FragColor = vec4(uColor, a * vA * uOpacity); }' });
    const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.renderOrder = 5;   // after glass and water, so bubbles in a jar show
    const self = this;
    scope.timeHooks.push((t) => {
      mat.uniforms.uScale.value = self.H * self.renderer.getPixelRatio() * 0.5 / Math.tan(self.camera.fov * DEG / 2);
      for (let i = 0; i < n; i++) {
        const [a, b, c, e] = seed[i]; let x = (a - 0.5) * A[0], y = (b - 0.5) * H, z = (c - 0.5) * A[2], al = 1, sc = 1;
        if (kind === 'rain') { y = H / 2 - (((b + t * speed * 2.4) % 1) + 1) % 1 * H; x += 0.08 * H * ((b + t * speed * 2.4) % 1); }
        else if (kind === 'snow') { y = H / 2 - (((b + t * speed * 0.09) % 1) + 1) % 1 * H; x += 0.25 * Math.sin(t * 0.7 * speed + 9 * e); z += 0.2 * Math.cos(t * 0.5 * speed + 7 * a); sc = 0.6 + 0.8 * e; }
        else if (kind === 'steam' || kind === 'smoke') { const age = ((b + t * speed * 0.35 * (d.speedK ?? 1)) % 1 + 1) % 1; const ang = 6.283 * a + age * 2.5;
          const rr = (d.spread ?? 0.3) * (0.25 + 1.6 * age) * Math.sqrt(c), sw = 0.35 * age * age;   // curls: drift sideways more as it rises
          x = src[0] + Math.cos(ang) * rr + sw * Math.sin(1.7 * t * speed + 4 * age + 6 * e); z = src[2] + Math.sin(ang) * rr + sw * 0.6 * Math.cos(1.3 * t * speed + 3 * age); y = src[1] + age * H;
          sc = 0.4 + 2.2 * age; al = Math.min(1, age * 6) * (1 - age) ** 1.4; }
        else if (kind === 'bubbles') { const age = ((b + t * speed * 0.3) % 1 + 1) % 1; y = src[1] - H / 2 + age * H; x = src[0] + x * 0.4 + 0.06 * Math.sin(t * 5 + 20 * e); z = src[2] + z * 0.4; sc = 0.6 + 0.8 * e + 0.4 * age; al = Math.min(1, age * 8) * (1 - age * 0.3); }
        else { x += 0.15 * Math.sin(t * 0.3 * speed + 10 * e); y += 0.1 * Math.sin(t * 0.23 * speed + 7 * c); z += 0.12 * Math.cos(t * 0.27 * speed + 5 * a); al = 0.5 + 0.5 * Math.sin(t * 2.0 + 30 * e); sc = 0.6 + 0.8 * e; }
        pos[3 * i] = x; pos[3 * i + 1] = y; pos[3 * i + 2] = z; alpha[i] = Math.max(0, al); scale[i] = sc;
      }
      geo.attributes.position.needsUpdate = true; geo.attributes.aAlpha.needsUpdate = true; geo.attributes.aScale.needsUpdate = true;
    });
    return pts;
  }

  // Shell fur: each mesh is drawn `shells` more times, pushed out along its normals; each shell keeps only scattered strand cells
  // (3D hash noise in the model's own space, so no UVs are needed), fewer towards the tips, darker at the roots. Skinned meshes
  // share the skeleton, so the fur moves with the animation. `length` and `density` are relative to the model's height.
  // Real 3D grass on a photographed ground: instanced blades in a disc around what the camera looks at, each coloured from the
  // photo at its own root (so a dry patch grows dry blades), swaying in the wind, thinning out towards the rim so it melts
  // into the photo. Config (look environment.ground.grass, or scene `grass`): radius_m (3), density per m^2 (1800),
  // height_m [min, max] ([0.04, 0.11]), wind (1). Unlit: the photo already carries the light.
  buildGrass(S) {
    const G = S.ctxScope.grass, cfg = G.cfg; G.built = true;
    const upm = S.ctxScope.unitsPerMetre || 1, pose = this.cameraPoseAt(S, 0), pose1 = this.cameraPoseAt(S, S.spec.end - S.spec.start);
    const cx = (pose.tgt.x + pose1.tgt.x) / 2, cz = (pose.tgt.z + pose1.tgt.z) / 2;
    const R = (cfg.radius_m ?? 3) * upm, count = Math.min(cfg.maxTufts ?? 50000, Math.round(Math.PI * (cfg.radius_m ?? 3) ** 2 * (cfg.density ?? 1800)));
    const [h0, h1] = (cfg.height_m || [0.04, 0.11]).map((v) => v * upm);
    let seed = 1337; const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    // One tuft (instanced, scaled by its height): a few curved blades fanning out from one root, each tapering to a point.
    // Real turf grows in tufts, which is what makes it read as dense grass rather than scattered straws.
    const blades = cfg.blades ?? 7, segs = 4, bw = (cfg.width_m ?? 0.003) / (((h0 + h1) / 2) / upm);   // blade width relative to the tuft height
    const pos = [], aT = [], aS = [], aN = [], aB = [], idx = [];
    for (let j = 0; j < blades; j++) {
      const ph = (j / blades) * Math.PI * 2 + rand() * 0.9, lean = 0.12 + 0.5 * rand(), hj = 0.55 + 0.45 * rand(), off = 0.03 * rand(), dry = rand();
      const dx = Math.cos(ph), dz = Math.sin(ph), sx = -dz, sz = dx, base = pos.length / 3;
      for (let i = 0; i <= segs; i++) {
        const y = i / segs, w = bw * (1 - 0.92 * y) * (0.8 + 0.4 * hj), f = lean * y * y * hj;   // bends over more towards the tip
        const px = dx * (off + f), pz = dz * (off + f), py = y * hj * (1 - 0.25 * lean * y);
        pos.push(px - sx * w / 2, py, pz - sz * w / 2, px + sx * w / 2, py, pz + sz * w / 2);
        const nx = dx * (1 - y * lean) , ny = 0.35 + y * lean, nz = dz * (1 - y * lean);   // the face turns up as the blade bends
        for (let k = 0; k < 2; k++) { aT.push(y); aS.push(k ? 1 : -1); aN.push(nx, ny, nz); aB.push(dry); }
      }
      for (let i = 0; i < segs; i++) { const a = base + 2 * i; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    const geo = new THREE.InstancedBufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx);
    geo.setAttribute('aT', new THREE.Float32BufferAttribute(aT, 1)); geo.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
    geo.setAttribute('aN', new THREE.Float32BufferAttribute(aN, 3)); geo.setAttribute('aB', new THREE.Float32BufferAttribute(aB, 1));
    const root = new Float32Array(count * 3), rnd = new Float32Array(count), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), sc = new THREE.Vector3();
    const mesh = new THREE.InstancedMesh(geo, null, count);
    const holes = [];   // no grass in water (elliptical footprint of each water object) or under objects marked noGrass
    S.root.traverse((o) => { if (o.userData.kind === 'water' || o.userData.noGrass) { const b = new THREE.Box3().setFromObject(o); if (!b.isEmpty()) holes.push(b); } });
    const inHole = (x, z) => holes.some((b) => { const hx = (b.max.x - b.min.x) / 2, hz = (b.max.z - b.min.z) / 2, dx = (x - (b.min.x + hx)) / hx, dz = (z - (b.min.z + hz)) / hz; return dx * dx + dz * dz < 1.08; });
    // Grass never buries what the scene is about: around each object standing on the ground it is cut short (at most a tenth
    // of the object's height), growing back to full height a little way out, like a mown patch.
    const mown = [], skipK = new Set(['water', 'atmosphere', 'particles', 'flow', 'glow', 'label', 'light', 'plane', 'curve', 'vectorfield', 'image', 'surface']);
    for (const o of S.root.children) {
      if (o.userData.background || o.userData.helper || skipK.has(o.userData.kind) || o.isLight || !o.userData.kind) continue;
      const b = new THREE.Box3().setFromObject(o); if (b.isEmpty() || b.min.y > 0.3 * upm) continue;
      const c = b.getCenter(new THREE.Vector3()), rr = Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2;
      mown.push({ x: c.x, z: c.z, r: rr, cap: Math.max(0.01 * upm, 0.1 * (b.max.y - Math.max(0, b.min.y))) });
    }
    const capAt = (x, z) => { let cap = Infinity; for (const m of mown) { const d = Math.hypot(x - m.x, z - m.z), k = Math.min(1, Math.max(0, (d - m.r * 1.1) / (m.r * 1.5 + 0.15 * upm))); cap = Math.min(cap, m.cap + (h1 * 1.3 - m.cap) * k * k); } return cap; };
    // tufts gather in patches (lusher and taller in some places, thinner in others), like a real lawn
    const patch = (x, z) => 0.5 + 0.25 * Math.sin(x / upm * 2.3 + 1.7) * Math.sin(z / upm * 1.9 + 0.4) + 0.25 * Math.sin(x / upm * 5.1 - z / upm * 4.3);
    let n = 0;
    for (let i = 0; i < count; i++) {
      const r = R * Math.pow(rand(), 0.7), a = rand() * Math.PI * 2, x = cx + r * Math.cos(a), z = cz + r * Math.sin(a);   // densest around the subject, where the camera looks
      if (rand() > 1 - Math.pow(r / R, 3)) continue;   // thin out towards the rim
      const pk = patch(x, z); if (rand() > 0.45 + 0.7 * pk) continue;
      if (inHole(x, z)) continue;
      const hgt = Math.min((h0 + (h1 - h0) * rand()) * (0.75 + 0.5 * pk), capAt(x, z));
      q.setFromEuler(new THREE.Euler((rand() - 0.5) * 0.25, rand() * Math.PI * 2, (rand() - 0.5) * 0.25, 'YXZ'));
      sc.setScalar(hgt);
      m4.compose(v.set(x, 0, z), q, sc); mesh.setMatrixAt(n, m4); root.set([x, 0, z], n * 3); rnd[n] = rand(); n++;
    }
    mesh.count = n;
    geo.setAttribute('aRoot', new THREE.InstancedBufferAttribute(root, 3)); geo.setAttribute('aRand', new THREE.InstancedBufferAttribute(rnd, 1));
    let sunDir = new THREE.Vector3(0.4, 0.8, 0.3);
    S.scene.traverse((L) => { if (L.isDirectionalLight && L.castShadow) sunDir = L.position.clone().sub(L.target.position); }); sunDir.normalize();
    const uT = { value: 0 }, mat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, fog: true }); G.uFocus = { value: 0 };
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, { uPhoto: { value: G.E.raw }, uProj: { value: new THREE.Vector3(0, G.h, 0) }, uRot: { value: G.rot }, uInt: { value: G.intensity }, uTime: uT,
        uWind: { value: (cfg.wind ?? 1) * 0.22 }, uSun: { value: sunDir }, uUpm: { value: upm }, uDry: { value: cfg.dry ?? 0.1 }, uHalfH: { value: this.H / 2 }, uFocus: G.uFocus, uBw: { value: bw } });
      sh.vertexShader = 'uniform float uBw; uniform sampler2D uPhoto; uniform vec3 uProj; uniform float uRot; uniform float uInt; uniform float uTime; uniform float uWind; uniform vec3 uSun; uniform float uUpm; uniform float uDry; uniform float uHalfH; uniform float uFocus;\n' +
        'attribute vec3 aRoot; attribute float aRand; attribute float aT; attribute float aS; attribute vec3 aN; attribute float aB; varying vec3 vGrass; varying float vH; varying float vSide; varying float vLit; varying float vDry; varying float vRand; varying float vNear;\n' +
        sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
 vH = aT; vSide = aS; vRand = aRand; vDry = step(aB, uDry);
 // how tall the tuft is on screen: a tuft only a few pixels tall cannot show its dark root and bright tip without
 // glittering (salt-and-pepper aliasing), so its shading calms down, and below ~2 px it sinks into the photographed ground
 float tuftH = length(instanceMatrix[1].xyz), dist = max(1e-3, -(modelViewMatrix * vec4(aRoot, 1.0)).z);
 float px = tuftH * projectionMatrix[1][1] / dist * uHalfH;
 // and with the lens's depth of field on, grass far from the focus is blurred anyway: the lens's sparse blur turns small
 // bright and dark specks into ringed discs, so out-of-focus tufts calm down and sink into the photo (which shows it blurred)
 float coc = uFocus > 0.0 ? abs(1.0 - uFocus / dist) : 0.0;
 vNear = smoothstep(5.0, 22.0, px) * smoothstep(1.2, 4.0, px * uBw) * (1.0 - smoothstep(0.06, 0.22, coc));   // blades thinner than a few pixels alias into speckle: they take the ground's even tone transformed *= smoothstep(7.0, 16.0, px) * (1.0 - smoothstep(0.2, 0.4, coc));   // a tuft only a few pixels tall is speckle, not grass: the photo shows that distance better
 // wind: gusts roll across the field as a travelling wave, and each tuft also flutters on its own
 vec2 wp = aRoot.xz / uUpm; float gust = 0.55 + 0.45 * sin(dot(wp, vec2(0.83, 0.56)) * 1.4 - uTime * 1.9) * sin(dot(wp, vec2(-0.3, 0.95)) * 0.7 - uTime * 0.8);
 float sway = uWind * aT * aT * (gust * (0.8 + 0.4 * sin(uTime * 2.3 + aRand * 6.28)) + 0.25 * sin(uTime * 5.7 + aRand * 31.0 + aT * 2.0));
 transformed.x += sway; transformed.z += 0.35 * sway;
 vec3 nW = normalize((instanceMatrix * vec4(aN, 0.0)).xyz);
 vLit = 0.78 + 0.26 * abs(dot(nW, uSun));   // two-sided: a blade facing the sun (either face) is brighter
 vec3 d = normalize(aRoot - uProj); float c = cos(-uRot), s = sin(-uRot); d = vec3(c * d.x + s * d.z, d.y, -s * d.x + c * d.z);
 vec2 puv = vec2(atan(d.z, d.x) * 0.15915494 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * 0.31830989 + 0.5);
 vec3 gp = textureLod(uPhoto, puv, clamp(log2(max(1.0, length(aRoot - cameraPosition) / uUpm * 1.5)), 0.0, 6.0)).rgb; gp *= min(1.0, 0.7 / max(dot(gp, vec3(0.2126, 0.7152, 0.0722)), 1e-4));   // glints in the photo (wet leaves, sun on dew) must not light single blades
 vGrass = gp * uInt;`);
      sh.fragmentShader = 'varying vec3 vGrass; varying float vH; varying float vSide; varying float vLit; varying float vDry; varying float vRand; varying float vNear;\n' + sh.fragmentShader.replace('vec4 diffuseColor = vec4( diffuse, opacity );', `
 vec3 g = vGrass;
 float L = dot(g, vec3(0.2126, 0.7152, 0.0722));
 g = max(vec3(0.0), mix(vec3(L), g, 1.35));                                  // living blades are more saturated than the trampled ground the photo shows
 g = mix(g, g * vec3(0.86, 1.05, 0.78), (0.2 + 0.3 * vRand * smoothstep(0.1, 0.6, vH)) * vNear);   // greener up the blade, varying from tuft to tuft
 g = mix(g, g * vec3(1.15, 0.95, 0.55), vDry * 0.7 * vNear);   // a few dry blades: the lawn's own colour turned to straw, never a pale speck
 float ao = mix(0.5, 1.0, smoothstep(0.0, 0.7, vH));                         // deep and dark between the blades at the root
 float rib = 1.0 - 0.14 * vSide * vSide;                                       // the blade's edges catch less light than its midrib
 vec3 col = g * mix(0.82, ao * rib * vLit * (0.9 + 0.25 * vH), vNear);
 col += vec3(0.02, 0.03, 0.0) * smoothstep(0.6, 1.0, vH) * vLit * vNear;              // sunlight through the thin tips
 vec4 diffuseColor = vec4( col, opacity );`);
    };
    mat.customProgramCacheKey = () => 'photograss12';
    S.ctxScope.timeHooks.push((t) => { uT.value = t; });
    mesh.frustumCulled = false; mesh.userData.background = true; mesh.userData.helper = true; mesh.userData.grass = true; mesh.renderOrder = 2; mesh.material = mat;
    S.scene.add(mesh);
  }

  // Contact shadows: a soft dark patch under each grounded subject, following it as it moves and fading as it lifts off. On a
  // photographed ground this replaces ambient occlusion (which cannot read the far photo dome) as the main cue that things
  // touch the ground, and it matters most under overcast skies, where sun shadows are faint.
  updateContactShadows(S) {
    const C = S.ctxScope.contact, skip = new Set(['water', 'atmosphere', 'particles', 'flow', 'glow', 'label', 'light', 'plane', 'curve', 'vectorfield', 'image', 'surface']);
    if (!C.built) {
      C.built = true;
      if (!this.contactTex) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
        gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(0.45, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); this.contactTex = new THREE.CanvasTexture(c); }
      for (const n of S.root.children) {
        if (n.userData.background || n.userData.helper || skip.has(n.userData.kind) || n.isLight) continue;
        const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x000000, alphaMap: this.contactTex, transparent: true, depthWrite: false, opacity: 0 }));
        m.renderOrder = 1; m.userData.background = true; m.userData.helper = true; S.scene.add(m); C.list.push({ n, m });
      }
    }
    const box = new THREE.Box3(), sz = new THREE.Vector3(), c = new THREE.Vector3();
    for (const { n, m } of C.list) {
      if (!n.visible) { m.visible = false; continue; }
      box.setFromObject(n); if (box.isEmpty()) { m.visible = false; continue; }
      box.getSize(sz); box.getCenter(c);
      const lift = Math.max(0, box.min.y) / Math.max(1e-3, 0.3 * sz.y), k = Math.max(0, 1 - lift);
      m.visible = k > 0.01 && box.min.y < 0.5 * sz.y + 0.05;
      m.position.set(c.x, 0.006, c.z); m.scale.set(sz.x * 1.15 + 0.05, 1, sz.z * 1.15 + 0.05);
      m.material.opacity = C.strength * k * (n.userData.alpha ?? 1);
    }
  }

  // Living tissue for anatomy models: soft organs become moist and glossy (clearcoat), with a soft sheen, a faint glow of light
  // scattered inside the tissue, and natural colour mottling; pale, unsaturated parts (bone, cartilage) stay matte and dry.
  // Options: {wet (0..1, default 0.5), glow (0..0.2, default 0.05), mottle (default 0.1)}.
  applyTissue(inner, t) {
    const wet = t.wet ?? 0.5, glow = t.glow ?? 0.05, hsl = {};
    inner.traverse((n) => {
      if (!n.isMesh) return;
      n.material = [].concat(n.material).map((m) => {
        const col = (m.color || new THREE.Color('#c84a3c')).clone(); col.getHSL(hsl);
        const bone = hsl.l > 0.62 && hsl.s < 0.35;
        if (!bone) col.offsetHSL(0, 0.04, -0.06);   // living muscle reads deeper than a textbook flat colour
        const mat = new THREE.MeshPhysicalMaterial({ color: col, map: m.map || null, vertexColors: !!m.vertexColors, name: m.name,
          roughness: bone ? 0.62 : 0.42, metalness: 0, clearcoat: bone ? 0.05 : wet, clearcoatRoughness: 0.28,
          sheen: bone ? 0 : 0.18, sheenRoughness: 0.55, sheenColor: col.clone().lerp(new THREE.Color('#ffd9cf'), 0.3),
          emissive: bone ? new THREE.Color(0) : col.clone().multiplyScalar(glow) });
        this.applyCoat(mat, { on: null, back: new THREE.Color(0), backAmount: 0, belly: new THREE.Color(1, 1, 1), bellyAmount: 0, patch: new THREE.Color(1, 1, 1), patchAmount: 0, patchScale: 1, mottle: t.mottle ?? 0.1, invH: 1 / 0.05, key: 'tissue' });
        return mat;
      });
      if (n.material.length === 1) n.material = n.material[0];
    });
  }

  // Coat of an animal model: the library's species preset (`coat` in config/assets/library.json) merged with the object's own
  // `coat`. Fields: on (material names it applies to; default all), back / backAmount (darker along the spine), belly /
  // bellyAmount (lighter underneath: countershading), patches {color, scale, amount} (irregular patches, e.g. a pied dog),
  // mottle (subtle natural unevenness of the coat colour, 0..0.3).
  coatConfig(preset, own) {
    if (!preset && !(own && typeof own === 'object')) return null;
    const c = { ...(preset || {}), ...(own && typeof own === 'object' ? own : {}) }, P = c.patches || null;
    const col = (h, d) => new THREE.Color(h || d);
    return { on: c.on || null, back: col(c.back, '#000000'), backAmount: c.back ? (c.backAmount ?? 0.45) : 0, belly: col(c.belly, '#ffffff'), bellyAmount: c.belly ? (c.bellyAmount ?? 0.7) : 0,
      patch: col(P && P.color, '#ffffff'), patchAmount: P ? (P.amount ?? 0.35) : 0, patchScale: P ? (P.scale ?? 2.2) : 1, mottle: c.mottle ?? 0.1, invH: 1, key: `coat${P ? 'p' : ''}` };
  }

  applyCoat(mat, coat) {
    if (coat.on && !coat.on.includes(mat.name)) return;
    this.coatOf = this.coatOf || new WeakMap();
    const own = { ...coat }; this.coatOf.set(mat, own);   // fur shells cloned from this material read the same coat
    mat.onBeforeCompile = (sh) => this.injectCoat(sh, own);
    mat.customProgramCacheKey = () => own.key;
  }

  // Shader chunk: patches follow the model's rest-pose position (they stay on the body while it moves); back and belly shading
  // use the world up direction (files differ in which axis is up).
  injectCoat(sh, c) {
    const U = sh.uniforms;
    U.coatBack = { value: c.back }; U.coatBackAmt = { value: c.backAmount }; U.coatBelly = { value: c.belly }; U.coatBellyAmt = { value: c.bellyAmount };
    U.coatPatch = { value: c.patch }; U.coatPatchAmt = { value: c.patchAmount }; U.coatPatchScale = { value: c.patchScale }; U.coatMottle = { value: c.mottle }; U.coatInvH = { value: c.invH };
    sh.vertexShader = 'uniform float coatInvH; varying vec3 vCoatP; varying vec3 vCoatN;\n' + sh.vertexShader
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n vCoatN = mat3(modelMatrix) * objectNormal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vCoatP = position * coatInvH;');
    sh.fragmentShader = `uniform vec3 coatBack; uniform float coatBackAmt; uniform vec3 coatBelly; uniform float coatBellyAmt; uniform vec3 coatPatch; uniform float coatPatchAmt; uniform float coatPatchScale; uniform float coatMottle;
varying vec3 vCoatP; varying vec3 vCoatN;
float cHash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float cNoise(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(cHash(i), cHash(i + vec3(1,0,0)), f.x), mix(cHash(i + vec3(0,1,0)), cHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(cHash(i + vec3(0,0,1)), cHash(i + vec3(1,0,1)), f.x), mix(cHash(i + vec3(0,1,1)), cHash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float cFbm(vec3 p){ return 0.55 * cNoise(p) + 0.3 * cNoise(p * 2.03 + 3.1) + 0.15 * cNoise(p * 4.1 + 7.7); }
` + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
 { vec3 cn = normalize(vCoatN); vec3 col = diffuseColor.rgb;
   col = mix(col, coatBack, coatBackAmt * smoothstep(0.25, 0.95, cn.y));
   col = mix(col, coatBelly, coatBellyAmt * smoothstep(-0.05, -0.75, cn.y));
   if (coatPatchAmt > 0.0) { float pn = cFbm(vCoatP * coatPatchScale); col = mix(col, coatPatch, smoothstep(1.0 - coatPatchAmt - 0.03, 1.0 - coatPatchAmt + 0.03, pn)); }
   col *= 1.0 + coatMottle * (cFbm(vCoatP * 9.0) - 0.5) * 2.0;
   diffuseColor.rgb = col; }`);
  }

  addFur(inner, f, size) {
    const shells = f.shells ?? 16;
    const targets = []; inner.traverse((n) => { if (n.isMesh && !n.userData.furShell) targets.push(n); });
    for (const m of targets) {
      // lengths in this mesh's own geometry units (meshes inside a file can carry their own scale)
      m.geometry.computeBoundingBox(); const gs = m.geometry.boundingBox.getSize(new THREE.Vector3()); const gh = Math.max(gs.x, gs.y, gs.z) || 1;
      const len = (f.length ?? 0.009) * gh, dens = (f.density ?? 460) / gh;
      for (let k = 1; k <= shells; k++) {
        const h = k / shells;
        const mats = [].concat(m.material).map((base) => {
          const mat = base.clone(); mat.transparent = false; mat.alphaTest = 0; mat.side = THREE.FrontSide;
          const coat = this.coatOf && this.coatOf.get(base), tip = f.tip ?? 0.3;
          mat.onBeforeCompile = (sh) => {
            if (coat) this.injectCoat(sh, coat);
            sh.uniforms.furTip = { value: tip };
            sh.uniforms.furH = { value: h }; sh.uniforms.furLen = { value: len }; sh.uniforms.furDens = { value: dens };
            sh.vertexShader = 'uniform float furH; uniform float furLen; varying vec3 vFurP;\n' + sh.vertexShader.replace('#include <begin_vertex>',
              '#include <begin_vertex>\n vFurP = position; transformed += normalize(objectNormal) * furH * furLen;');
            sh.fragmentShader = 'uniform float furH; uniform float furDens; uniform float furTip; varying vec3 vFurP;\nfloat furHash(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7))) * 43758.5453); }\n' +
              sh.fragmentShader.replace('#include <dithering_fragment>',
              '#include <dithering_fragment>\n vec3 cell = floor(vFurP * furDens); float strand = furHash(cell); if (strand < pow(furH, 0.7)) discard; gl_FragColor.rgb *= mix(0.55, 1.08, furH) * (0.86 + 0.28 * furHash(cell + 7.31)); gl_FragColor.rgb = mix(gl_FragColor.rgb, gl_FragColor.rgb * 1.35 + 0.02, furH * furH * furTip);');
          };
          mat.customProgramCacheKey = () => `fur${k}${coat ? coat.key : ''}`;
          return mat;
        });
        const shell = m.isSkinnedMesh ? new THREE.SkinnedMesh(m.geometry, mats.length === 1 ? mats[0] : mats) : new THREE.Mesh(m.geometry, mats.length === 1 ? mats[0] : mats);
        if (m.isSkinnedMesh) shell.bind(m.skeleton, m.bindMatrix);
        shell.position.copy(m.position); shell.quaternion.copy(m.quaternion); shell.scale.copy(m.scale);
        shell.castShadow = false; shell.receiveShadow = true; shell.userData.furShell = true; shell.frustumCulled = false;
        m.parent.add(shell);
      }
    }
  }

  // Shadows fitted to the subjects: each shadow-casting sun keeps its direction but aims at the scene's casters, and its
  // shadow box is sized to them, so a seed and a farmyard both get crisp, dense shadows (was a fixed 20 x 20 square).
  // Light shafts start at the sun's position on screen. The sun is the scene's main shadow-casting light (or `shafts.sun`, a direction).
  // They fade as the sun moves behind the camera, where real shafts would not be visible.
  placeShafts(S) {
    const cfg = S.spec.shafts ?? S.look.post.shafts, su = this.post.shafts.uniforms; let dir = cfg.sun ? new THREE.Vector3(...cfg.sun) : null;
    if (!dir) S.scene.traverse((L) => { if (!dir && L.isDirectionalLight && L.castShadow) dir = L.position.clone().sub(L.target.position); });
    if (!dir) { su.fade.value = 0; return; }
    dir.normalize(); const cam = this.camera; cam.updateMatrixWorld();
    const fwd = cam.getWorldDirection(new THREE.Vector3()), facing = fwd.dot(dir);
    const p = cam.position.clone().addScaledVector(dir, 1000).project(cam);
    su.sun.value.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5); su.fade.value = THREE.MathUtils.smoothstep(facing, -0.1, 0.45);
  }

  // Bounce light in a room: a grid of light probes around the subjects is baked once per scene (one bounce), so a wall's colour
  // tints what stands near it and corners and undersides fall darker, as in a real room. The photographed environment light is
  // lowered by the same share (renderer.probeEnvScale) so the room is not brighter overall. Only in scenes with a room set.
  bakeProbes(S) {
    if (this.cfg.renderer.probeGI === false || !S.aoBox || !S.root.children.some((n) => n.name === '__set')) return;
    try {
      const b = S.aoBox.clone(), size = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
      size.x = Math.max(size.x * 1.4, 2); size.y = Math.max(size.y * 1.3, 1.6); size.z = Math.max(size.z * 1.4, 2);
      const grid = new LightProbeGridWebGL(size.x, size.y, size.z, 6, 4, 6); grid.position.copy(c); S.scene.add(grid); grid.updateMatrixWorld(true);
      grid.bake(this.renderer, S.scene, { cubemapSize: 16, near: 0.05, far: Math.max(30, size.length() * 4), bounces: 1 });
      S.probeGrid = grid;
      S.scene.environmentIntensity *= this.cfg.renderer.probeEnvScale ?? 0.6;
    } catch (e) { this.warn(`light probes skipped: ${e.message}`); }
  }

  fitShadows(S) {
    S.shadowFitted = true;
    const box = new THREE.Box3(), b = new THREE.Box3();
    S.root.traverse((n) => {
      if (!n.isMesh || !n.castShadow) return;
      for (let q = n; q && q !== S.root; q = q.parent) if (q.userData.background) return;   // the room set (walls, shelves) is not what the shadow map should cover sharply
      b.setFromObject(n); if (!b.isEmpty() && b.getSize(new THREE.Vector3()).length() < 150) box.union(b);
    });
    if (box.isEmpty()) return;
    const c = box.getCenter(new THREE.Vector3()), R = Math.max(0.5, box.getSize(new THREE.Vector3()).length() / 2);
    S.aoBox = box.clone().expandByScalar(R * 0.25);   // ambient occlusion only around the subjects: the photographed sky and far ground stay untouched
    S.scene.traverse((L) => {
      if (!L.isDirectionalLight || !L.castShadow) return;
      const dir = L.position.clone().normalize();
      L.position.copy(c).addScaledVector(dir, R * 4); L.target.position.copy(c); S.scene.add(L.target);
      const sc = L.shadow.camera, k = R * 1.2;
      Object.assign(sc, { left: -k, right: k, top: k, bottom: -k, near: R * 1.5, far: R * 7 }); sc.updateProjectionMatrix();
      L.shadow.bias = -0.0002 * Math.max(1, R / 4); L.shadow.normalBias = 0.02 * Math.max(0.3, R / 4);
      L.shadow.needsUpdate = true;
    });
  }

  // Pinned labels: a `label` with `pin: "<object id>"` sits just above that object's real bounds (centred, at its front face) every
  // frame, so it stays on what it names whatever the camera or the object does. Several labels on one object stack upwards.
  // `pinOffset` [x, y, z] nudges it; `pinGap` is the space between the object's top and the label.
  applyPins(scope) {
    const P = scope.pins; if (!P) return;
    const b = new THREE.Box3(), v = new THREE.Vector3(), stack = new Map();
    for (const p of P) {
      const t = p.index[p.o.pin];
      if (!t) { if (!p.warned) { p.warned = true; this.warn(`label "${p.o.id || p.o.text}": pin target "${p.o.pin}" is not an object id`); } continue; }
      t.updateMatrixWorld(true); b.setFromObject(t); if (b.isEmpty()) continue;
      const h = (p.node.geometry?.parameters?.height ?? 0.3) * Math.abs(p.node.scale.y || 1), n = stack.get(t) || 0; stack.set(t, n + 1);
      v.set((b.min.x + b.max.x) / 2 + p.off[0], b.max.y + p.gap + h / 2 + n * h * 1.15 + p.off[1], b.max.z + p.off[2]);
      if (p.node.parent) { p.node.parent.updateMatrixWorld(true); p.node.parent.worldToLocal(v); }
      p.node.position.copy(v);
    }
  }

  // Auto-framing: `camera.fit` = list of object ids (or "all"). The subjects' real bounds are measured over the beat (start, middle,
  // end, after models load), then the distance is solved so every corner lands inside the portrait frame with `margin`, between the
  // card band at the top (`topSafe`) and the caption band at the bottom (`captionSafe`). `azimuth`/`elevation` set the view direction,
  // `push` dollies in over the beat and `orbit` swings the view, so a fitted shot still moves. Solved lazily on the first frame.
  subjectFit(cam, objIndex, scope, root, dur, overlays = []) {
    const st = { solved: null }, self = this; scope.fitSettles = true;   // this fit settles and separates the objects itself, once their sizes are known
    const ids = cam.fit === 'all' || cam.fit === true ? null : [].concat(cam.fit);
    const skipKinds = new Set(['particles', 'light', 'glow', 'curve', 'flow', 'vectorfield', 'label']);
    const az0 = (cam.azimuth ?? 0) * DEG; let el = (cam.elevation ?? 14) * DEG; const orbit = (cam.orbit ?? 0) * DEG, push = cam.push ?? 0.06;
    // Free band: in a window layout (captions and header outside the window) only the scene's own cards take room: a card's top
    // sits at its anchor and it hangs about 0.14 of the window below that. The full-screen layout keeps its fixed UI bands.
    let topDef = 0.2, capDef = this.cfg.renderer.fitCaptionFree ?? 0.29;   // two subtitle lines reach about 28% up the frame (safe zone 360 px + 40 px + 2 x 66 px)
    const A = this.layout.overlayAnchors;
    if (!(A && this.win.height < this.cfg.canvas.height)) {   // full screen: the top band is kept only while this beat shows a card up there
      const anchors = this.cfg.overlays?.anchors || {}, topCard = overlays.some((it) => it && !['tag', 'spotlight', 'pop'].includes(it.kind) && (anchors[it.anchor || 'upper'] ?? 0.15) < 0.3);
      if (!topCard) topDef = this.cfg.renderer.fitTopFree ?? 0.08;
    }
    if (A && this.win.height < this.cfg.canvas.height) {
      topDef = 0.04; capDef = 0.04;
      for (const it of overlays) {
        if (!it || ['tag', 'spotlight'].includes(it.kind)) continue;
        const a = A[it.anchor || 'upper'] ?? A.upper;
        if (a < 0.3) topDef = Math.max(topDef, a + 0.14); else if (a > 0.55) capDef = Math.max(capDef, 1 - a + 0.02);
      }
    }
    const margin = cam.margin ?? 1.12, topSafe = cam.topSafe ?? topDef, capSafe = cam.captionSafe ?? capDef, fov = cam.fov ?? 34;
    const dirAt = (az) => new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
    const solve = () => {   // a first framing shows where the camera will stand; objects hiding behind others there are spread apart, then the real framing
      if (!st.settled) {
        st.settled = true;
        const room = root.children.find((n) => n.name === '__set' && /_room$/.test(n.userData.prefab || ''));   // rooms grow; outdoor plants keep their real size
        if (room) {   // big abstract subjects (a 3 m cell, a lens diagram) would look over the room's walls into the dark: the room grows around them
          const b = new THREE.Box3(), tb = new THREE.Box3(); root.updateMatrixWorld(true);
          for (const n of root.children) if (n !== room && n.userData.kind && !n.userData.background && !n.userData.helper && !['label', 'particles', 'atmosphere', 'light', 'glow', 'presenter', 'actor', 'person_head'].includes(n.userData.kind)) n.traverse((m) => { if (m.isMesh && m.geometry) { tb.setFromObject(m); if (!tb.isEmpty()) b.union(tb); } });
          const D = b.isEmpty() ? 0 : Math.max(b.max.x - b.min.x, b.max.y - Math.max(0, b.min.y), b.max.z - b.min.z), k = Math.min(6, D / 1.6);
          if (k > 1) { room.userData.baseScale = [k, k, k]; room.scale.setScalar(k); room.updateMatrixWorld(true); }
        }
        self.placeRelations(scope, root);   // `place` relations first: on, in, beside, from the real sizes
        if (cam.settle !== false && self.cfg.renderer.settle !== false) self.settle(scope, root, dur);
        if (cam.separate !== false && self.cfg.renderer.separate !== false) self.separate(scope, root, dur);
        const flatMin = self.cfg.renderer.flatPieceElevation ?? 35;   // a teaching piece lying flat (a board of tiles, a picture graph on a mat) is read from above, not edge-on
        if (el < flatMin * DEG) for (const id of [].concat(cam.fit || [])) {
          const n = objIndex[id]; if (!n || !n.userData.kit) continue;
          const b = new THREE.Box3(), t = new THREE.Box3(); n.updateMatrixWorld(true);
          n.traverse((m) => { if (m.isMesh && m.geometry && !m.userData.sharp && !m.userData.helper) { t.setFromObject(m); if (!t.isEmpty()) b.union(t); } });
          if (!b.isEmpty()) { const z = b.getSize(new THREE.Vector3()); if (z.y < 0.3 * Math.max(z.x, z.z)) { el = flatMin * DEG; break; } }
        }
      }
      if (ids && !st.focused && cam.focusFit !== false && (scope.focus || []).length) {   // the lesson's own object must not end up small because a stove or counter is in the fit list
        st.focused = true; const want = new Set(scope.focus), box = (pick) => { const b = new THREE.Box3(), t = new THREE.Box3(); root.updateMatrixWorld(true);
          for (const n of root.children) if (pick(n.name) && n.userData.kind !== 'label') n.traverse((m) => { if (m.isMesh && m.geometry && !m.userData.helper) { t.setFromObject(m); if (!t.isEmpty()) b.union(t); } }); return b; };
        const fb = box((nm) => want.has(nm)), ab = box((nm) => ids.includes(nm));
        if (!fb.isEmpty() && !ab.isEmpty() && fb.getSize(new THREE.Vector3()).length() < 0.4 * ab.getSize(new THREE.Vector3()).length()) {
          const keep = [...want].filter((x) => root.children.some((n) => n.name === x)).concat(ids.filter((x) => x.endsWith('__head'))); if (keep.some((x) => !x.endsWith('__head'))) ids.splice(0, ids.length, ...keep);
        }
      }
      if (cam.spread !== false && !st.spread) { st.spread = true; const s0 = solveOnce(); self.spreadApart(scope, root, dur, s0.c.clone().add(dirAt(az0).multiplyScalar(s0.d * (1 - push))), dirAt(az0).negate(), fov); }
      return solveOnce();
    };
    const solveOnce = () => {
      let nodes;
      if (ids) {   // every node with a listed id (copies made by `repeat` share their id); people in the scene are always framed
        const want = new Set(ids), seen = new Set(); nodes = [];
        for (const n of root.children) if (cam.people !== false && !(scope.hasKit && cam.people !== true) && ['actor', 'presenter'].includes(n.userData.kind) && !want.has(n.name)) { const k = n.userData.acting ? n.name : `${n.name}__head`; want.add(k); ids.push(k); }
        const inSet = (n) => { for (let q = n.parent; q && q !== root; q = q.parent) if (q.userData.background) return true; return false; };
        root.traverse((n) => { if (!want.has(n.name) || inSet(n)) return; const under = nodes.some((m) => { for (let q = n.parent; q; q = q.parent) if (q === m) return true; return false; }); if (under) seen.add(n.name); else if (n.userData.kind) { nodes.push(n); seen.add(n.name); } });   // a part inside an object already framed is framed with it
        const missing = ids.filter((id) => !seen.has(id)); if (missing.length) self.warn(`camera.fit: unknown object id ${JSON.stringify(missing)}`);
      } else nodes = root.children.filter((n) => n.userData.kind && !skipKinds.has(n.userData.kind) && !n.userData.background);
      if (nodes.length && nodes.every((n) => n.userData.kind === 'label')) {   // a word alone: the camera would zoom onto it and one object would fill the screen, so frame what it names
        const things = root.children.filter((n) => n.userData.kind && !['label', 'presenter', 'actor', 'light', 'atmosphere', 'glow'].includes(n.userData.kind) && !n.userData.background && !n.userData.helper);
        const wp = new THREE.Vector3(), tp = new THREE.Vector3();
        for (const L of [...nodes]) {
          let t = L.userData.pinTarget ? things.find((n) => n.name === L.userData.pinTarget) : null;
          if (!t) { L.getWorldPosition(wp); let best = Infinity; for (const n of things) { const d = n.getWorldPosition(tp).distanceTo(wp); if (d < best) { best = d; t = n; } } }
          if (!t) continue;
          const stem = t.name.replace(/[_-]?\d+$/, '');   // its whole set (orange0..orange6), not just the nearest copy
          for (const n of things) if (n === t || (stem !== t.name && n.name.replace(/[_-]?\d+$/, '') === stem)) if (!nodes.includes(n)) nodes.push(n);
        }
      }
      const fitted = new Set(nodes);
      const pinned = (scope.pins || []).filter((p) => fitted.has(p.index[p.o.pin])).map((p) => [p.node, p.index[p.o.pin]]);   // labels on the subjects are framed with them
      const box = new THREE.Box3(), b = new THREE.Box3(), pts = [];
      const addBox = (bb) => { box.union(bb); for (const x of [bb.min.x, bb.max.x]) for (const y of [bb.min.y, bb.max.y]) for (const z of [bb.min.z, bb.max.z]) pts.push(new THREE.Vector3(x, y, z)); };
      const addNode = (n) => {   // the corners of each mesh's own box hug the real shape far better than one box around everything
        const before = pts.length;
        const inLabel = (m) => { if (n.userData.kind === 'label') return false; for (let q = m; q && q !== n; q = q.parent) if (q.userData.kind === 'label') return true; return false; };   // a piece's own labels are kept in frame by the label pass: framing them too shrinks the object they name
        n.traverse((m) => {
          if (!(m.isMesh || m.isPoints) || !m.geometry || m.userData.helper || !shown(m) || inLabel(m)) return;
          if (m.isInstancedMesh) { if (!m.count) return; m.computeBoundingBox(); b.copy(m.boundingBox).applyMatrix4(m.matrixWorld); }   // where the copies are, not the template at the origin
          else { if (!m.geometry.boundingBox || m.isPoints) m.geometry.computeBoundingBox(); b.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld); }   // particles move: measure them now
          if (!b.isEmpty() && b.getSize(new THREE.Vector3()).length() < 200 && pts.length < 24000) addBox(b); });
        if (pts.length === before) { b.setFromObject(n); if (!b.isEmpty() && b.getSize(new THREE.Vector3()).length() < 200) addBox(b); }
      };
      const shown = (n) => { for (let q = n; q && q !== root; q = q.parent) if (!q.visible) return false; return true; };   // hidden (not yet appeared, vanished) parts are not framed
      for (const p of [0, 0.25, 0.5, 0.75, 1]) {   // sample the subjects' motion over the beat
        const ctx = { ...scope.ctxExtra, t: p * dur, p, T: 0, dur, ts: 0 };
        for (const r of scope.dyn) { try { r.update(ctx); } catch { /* the frame loop reports expression errors */ } }
        self.applyPins(scope); root.updateMatrixWorld(true);
        for (const [n, tg] of pinned) { if (!shown(tg)) continue; const s = n.scale.clone(); n.scale.set(1, 1, 1); n.updateMatrixWorld(true); b.setFromObject(n); n.scale.copy(s); if (!b.isEmpty()) addBox(b); }   // at full size, even before it pops in
        for (const n of nodes) if (shown(n)) addNode(n);
      }
      if (box.isEmpty()) addBox(new THREE.Box3(new THREE.Vector3(-1, 0, -1), new THREE.Vector3(1, 2, 1)));
      const c = box.getCenter(new THREE.Vector3()), corners = pts.map((q) => q.sub(c));
      const tanV = Math.tan(fov * DEG / 2), tanH = tanV * (self.W / self.H);
      const top = 1 - 2 * topSafe, bottom = -1 + 2 * capSafe, band = (top - bottom) / margin;
      const basis = (az) => { const f = dirAt(az).negate(); const r = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(); const u = new THREE.Vector3().crossVectors(r, f); return { f, r, u }; };
      // Free rectangles (NDC) the subjects may use. A 3D narrator standing in the picture blocks its corner: the subjects go
      // either above its head (full width) or beside it (full height), whichever lets them be bigger.
      const rects = [{ x0: -1, x1: 1, y0: bottom, y1: top }];
      const slot = scope.narrSlot || self.layout.narrator, nr = self.narrator;
      if (nr && nr.kind !== 'photo' && slot && !scope.presenter) {   // (a presenter inside the scene leaves the corner free)
        const headNdc = -1 + 2 * (slot.bottomFrac + slot.heightFrac) + 0.04;   // top of the head plus a little air
        const bodyW = 1.1 * slot.heightFrac / 1.25 * 2 * (self.win.height / self.win.width);   // NDC width of the body and arms
        const inner = 1 - 2 * slot.marginFrac - bodyW - 0.04;
        const right = (nr.side || slot.side) !== 'left';
        if (headNdc < top - 0.2) rects[0] = { x0: -1, x1: 1, y0: Math.max(bottom, headNdc), y1: top };
        if (inner > -0.6) rects.push(right ? { x0: -1, x1: inner, y0: bottom, y1: top } : { x0: -inner, x1: 1, y0: bottom, y1: top });
      }
      const spans = (d, az) => {
        const { f, r, u } = basis(az); let xmin = 1e9, xmax = -1e9, ymin = 1e9, ymax = -1e9;
        for (const p of corners) { const z = d + p.dot(f); if (z <= 0.05) return null; const x = p.dot(r) / (z * tanH), y = p.dot(u) / (z * tanV); xmin = Math.min(xmin, x); xmax = Math.max(xmax, x); ymin = Math.min(ymin, y); ymax = Math.max(ymax, y); }
        return { xmin, xmax, ymin, ymax };
      };
      const fitsIn = (R) => (d) => {
        for (const az of [az0 - orbit / 2, az0, az0 + orbit / 2]) {   // the frame must hold for the whole orbit
          const q = spans(d, az); if (!q) return false;
          if (q.xmax - q.xmin > (R.x1 - R.x0) / margin || q.ymax - q.ymin > (R.y1 - R.y0) / margin) return false;
        }
        return true;
      };
      let best = null;
      for (const R of rects) {
        const fits = fitsIn(R);
        let lo = 0.05, hi = 1; while (!fits(hi) && hi < 2000) hi *= 2;
        for (let k = 0; k < 40; k++) { const mid = (lo + hi) / 2; if (fits(mid)) hi = mid; else lo = mid; }
        if (!best || hi < best.hi * 0.97) best = { hi, R };   // the first (centred) rectangle wins near-ties
      }
      const { hi, R } = best;
      const d = hi / (1 - push);   // the push-in ends exactly at the fitted distance
      // place the subjects' centre in the middle of the free rectangle
      const q = spans(hi, az0);
      const shiftNdc = (R.y0 + R.y1) / 2 - (q.ymin + q.ymax) / 2, shiftX = (R.x0 + R.x1) / 2 - (q.xmin + q.xmax) / 2;
      st.solved = { c, d, aimDrop: shiftNdc * tanV * hi, aimSide: shiftX * tanH * hi };
      return st.solved;
    };
    const at = (ctx) => {
      let s = st.solved;
      if (!s) {   // solving samples the motion over the beat; put this frame's own state back before it is drawn
        s = solve();
        const back = scope.lastCtx || ctx;   // (grass and shadows ask for the camera at t=0 on a scene's first frame)
        for (const r of scope.dyn) { try { r.update(back); } catch { /* reported by the frame loop */ } }
        self.applyPins(scope); root.updateMatrixWorld(true);
      }
      const p = Math.min(1, Math.max(0, ctx.p ?? 0)); const e = p * p * (3 - 2 * p);
      const az = az0 + orbit * (e - 0.5), dist = s.d * (1 - push * e);
      const pos = s.c.clone().add(dirAt(az).multiplyScalar(dist));
      const kd = dist / (s.d * (1 - push)), side = new THREE.Vector3().crossVectors(dirAt(az).negate(), new THREE.Vector3(0, 1, 0)).normalize();
      const tgt = s.c.clone().add(new THREE.Vector3(0, -s.aimDrop * kd, 0)).addScaledVector(side, -(s.aimSide || 0) * kd);
      return { pos, tgt };
    };
    return { pos: [0, 1, 2].map((k) => (ctx) => at(ctx).pos.getComponent(k)), tgt: [0, 1, 2].map((k) => (ctx) => at(ctx).tgt.getComponent(k)), fov };
  }

  // Objects that stand apart in 3D but line up along the camera's view hide one behind the other on a phone screen (the
  // reviewer's most common layout complaint after "too small"). Before framing, each still object that the one in front of it
  // covers by more than 30% slides sideways, just far enough to come clear. Things that touch or stack (a ball on a table, a
  // beaker on a stand), anything that moves during the beat, people and what they hold keep their place. `camera.spread: false`
  // turns this off (an eclipse seen from Earth wants the overlap).
  // Things rest on something: a still object whose bottom is a little above what is under it (a table top, the floor, the inside of
  // a bowl), or sunk a little into it, is set down on it. Rays go down from the object's middle, so a fruit in a bowl lands on the
  // bowl's floor and a cup at a table's edge stays on the table. Big gaps are left alone (those float on purpose), and so is
  // anything that moves during the beat. Diagram looks only settle library models and props; `settle: false` opts an object out.
  // Which objects stay put over the beat: each one's world position at several moments (not just the start and the end, so
  // an orbit, a swing or a bounce that comes back to where it began still counts as moving). Map: node -> position, or null.
  stillOver(scope, root, dur, cand) {
    const still = new Map();
    for (const p of [0, 0.25, 0.5, 0.75, 1]) {
      const ctx = { ...scope.ctxExtra, t: p * dur, p, T: 0, dur, ts: 0 };
      for (const rec of scope.dyn) { try { rec.update(ctx); } catch { /* reported by the frame loop */ } }
      root.updateMatrixWorld(true);
      for (const n of cand) { const w = n.getWorldPosition(new THREE.Vector3()); if (!still.has(n)) still.set(n, w); else if (still.get(n) && w.distanceTo(still.get(n)) > 1e-4) still.set(n, null); }
    }
    return still;
  }

  settle(scope, root, dur) {
    const upm = scope.unitsPerMetre || 1;
    const real = new Set(['model', 'prop', 'group', 'box', 'cylinder', 'sphere', 'capsule', 'cone', 'torus', 'lathe', 'extrude']);
    const ok = (n) => n.userData.kind && (n.userData.kit || scope.realLook ? real.has(n.userData.kind) : n.userData.kind === 'model' || n.userData.prefab) && !n.userData.background && !n.userData.helper && n.userData.settle !== false && !['narrator', 'humanoid', 'crowd', 'mascot_m'].includes(n.userData.prefab);
    const cand = root.children.filter(ok); if (!cand.length) return;
    const pos = this.stillOver(scope, root, dur, cand);
    const solid = (m) => m.isMesh && !m.isLineSegments2 && !m.isLine2 && !m.isInstancedMesh && m.geometry && !m.userData.helper && !m.userData.sharp && !m.userData.grass && !(m.material && [].concat(m.material).every((x) => x && x.transparent && (x.opacity ?? 1) < 0.3));
    const targets = []; root.traverse((m) => { if (solid(m)) { let top = m; while (top.parent && top.parent !== root) top = top.parent; if (!['label', 'particles', 'glow', 'atmosphere', 'light', 'flow', 'curve', 'vectorfield'].includes(top.userData.kind)) targets.push(m); } });
    const boxOf = (n) => { const b = new THREE.Box3(), t = new THREE.Box3(); n.traverse((m) => { if (solid(m)) { t.setFromObject(m); if (!t.isEmpty()) b.union(t); } }); return b; };
    const items = cand.filter((n) => pos.get(n)).map((n) => ({ n, b: boxOf(n) })).filter((it) => !it.b.isEmpty()).sort((a, b) => a.b.min.y - b.b.min.y);
    const ray = new THREE.Raycaster(), down = new THREE.Vector3(0, -1, 0);
    for (const it of items) {
      const b = boxOf(it.n), sz = b.getSize(new THREE.Vector3()), h = sz.y; if (h <= 1e-4 || sz.length() > 60 * upm) continue;
      const own = new Set(); it.n.traverse((m) => own.add(m));
      const others = targets.filter((m) => !own.has(m)), y0 = b.min.y + 0.5 * h, c = b.getCenter(new THREE.Vector3());
      const kit = !!it.n.userData.kit && !it.n.userData.placed;   /* a teaching piece left hanging over furniture comes down onto its top */
      const thing = (scope.realLook && (it.n.userData.kind === 'model' || it.n.userData.prefab)) || kit;   // a real object in a real place never hangs in the air
      const tolUp = thing ? Math.max(0.35 * h, (this.cfg.renderer.realDropMax ?? 40) * upm) : Math.max(0.35 * h, 0.02 * upm);   // a still, real thing falls onto whatever is under it, however far (moving and hanging things are left alone)
      let mid = null; let top = scope.groundY !== undefined && scope.groundY < y0 ? scope.groundY : -Infinity;
      for (const [dx, dz] of [[0, 0], [0.3, 0], [-0.3, 0], [0, 0.3], [0, -0.3]]) {
        ray.set(new THREE.Vector3(c.x + dx * sz.x, y0, c.z + dz * sz.z), down); ray.far = 0.5 * h + tolUp + 0.05 * upm;
        const hit = ray.intersectObjects(others, false)[0]; if (hit) { top = Math.max(top, hit.point.y); if (dx === 0 && dz === 0) mid = hit.point.y; }
      }
      if (kit && mid !== null) top = mid;   /* a piece rests on what is under its middle, not on a lamp brushing its edge */
      if (!isFinite(top)) continue;
      ray.set(new THREE.Vector3(c.x, b.max.y - 0.02 * h, c.z), new THREE.Vector3(0, 1, 0)); ray.far = 0.04 * h + 0.03 * upm;
      if (ray.intersectObjects(others, false).length) continue;   // hangs from what is above it (a pulley from a beam, a lamp from the ceiling): not dropped or lifted
      const gap = b.min.y - top, tolIn = 0.35 * h, eps = 0.002 * upm;
      if (thing && !kit && gap > Math.max(0.35 * h, 0.6 * upm)) {   /* a teaching piece is never hung on a wall */   // far up: only if nothing holds it from the side (a clock or picture on a wall stays)
        let mounted = false;
        for (const d of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]]) { ray.set(c.clone(), new THREE.Vector3(...d)); ray.far = 0.5 * Math.max(sz.x, sz.z) + 0.06 * upm; if (ray.intersectObjects(others, false).length) { mounted = true; break; } }
        if (mounted) continue;
      }
      if ((gap > eps && gap <= tolUp) || (gap < -eps && -gap <= tolIn)) {
        const dy = -gap; it.n.userData.nudge = (it.n.userData.nudge || new THREE.Vector3()).add(new THREE.Vector3(0, dy, 0));
        it.n.position.y += dy; it.n.updateMatrixWorld(true); it.n.userData.settled = dy;
      }
    }
  }

  // `place` (any object): where it goes, said as a relation instead of numbers. The engine measures both real shapes and puts it there:
  //   {on: "<id>", at: [u, v]}         standing on that object's top (u, v from -0.5 to 0.5 across its width and depth; default centre)
  //   {in: "<id>", at: [u, v]}         inside it (a basket, bowl, box): resting just above its floor
  //   {beside: "<id>", side: left|right|front|behind, gap}   next to it on the same floor, not touching
  // Targets are placed before what refers to them; a missing target is reported and the object stays where its position put it.
  placeRelations(scope, root) {
    const nodes = []; root.traverse((n) => { if (n.userData.place && n.userData.kind) nodes.push(n); }); if (!nodes.length) return;
    const index = {}; root.traverse((n) => { if (n.name && !(n.name in index) && n.userData.kind) index[n.name] = n; });
    const upm = scope.unitsPerMetre || 1, done = new Set(), visiting = new Set();
    const solid = (m) => m.isMesh && m.geometry && !m.userData.helper && !m.isLine2 && !m.isLineSegments2;
    const box = (n) => { const b = new THREE.Box3(), t = new THREE.Box3(); n.updateMatrixWorld(true); n.traverse((m) => { if (solid(m)) { t.setFromObject(m); if (!t.isEmpty()) b.union(t); } }); return b; };
    const go = (n) => {
      if (done.has(n) || visiting.has(n)) return; visiting.add(n);
      const P = n.userData.place, id = P.on || P.in || P.beside, T = index[id];
      if (!T) { this.warn(`"${n.name}": place target "${id}" is not an object id`); done.add(n); return; }
      if (T.userData.place) go(T);
      const tb = box(T), b = box(n); if (tb.isEmpty() || b.isEmpty()) { done.add(n); return; }
      const tc = tb.getCenter(new THREE.Vector3()), ts = tb.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
      const [u, v] = Array.isArray(P.at) ? P.at.map((x) => Math.max(-0.5, Math.min(0.5, +x || 0))) : [0, 0];
      const want = new THREE.Vector3(c.x, c.y, c.z);
      if (P.on || P.in) {
        const inner = P.in ? 0.82 : 1;   // inside: keep clear of the walls
        want.x = tc.x + u * Math.max(0, ts.x * inner - s.x); want.z = tc.z + v * Math.max(0, ts.z * inner - s.z);
        const floor = P.in ? tb.min.y + Math.min(0.12 * ts.y, 0.03 * upm) : tb.max.y;
        want.y = floor + s.y / 2;
      } else {
        const gap = (P.gap ?? 0.06) * upm, side = P.side || 'right';
        want.y = tb.min.y + s.y / 2; want.x = tc.x; want.z = tc.z;
        if (side === 'left') want.x = tb.min.x - gap - s.x / 2; else if (side === 'right') want.x = tb.max.x + gap + s.x / 2;
        else if (side === 'front') want.z = tb.max.z + gap + s.z / 2; else want.z = tb.min.z - gap - s.z / 2;
      }
      const d = want.sub(c), w = n.getWorldPosition(new THREE.Vector3()).add(d);
      if (n.parent) { n.parent.updateMatrixWorld(true); n.parent.worldToLocal(w); }
      n.userData.nudge = (n.userData.nudge || new THREE.Vector3()).add(w.clone().sub(n.position)); n.position.copy(w); n.updateMatrixWorld(true);
      n.userData.placed = true; done.add(n); visiting.delete(n);
    };
    for (const n of nodes) go(n);
  }

  // Solid things never pass into one another: two still objects whose boxes overlap a lot are pushed apart sideways, the
  // smaller one moving the short way out. One resting on another (a pot on a stove) and one mostly inside another (a ball in a
  // box, liquid in a glass) are meant to be together and stay; moving objects are left alone.
  separate(scope, root, dur) {
    const skip = new Set(['particles', 'light', 'glow', 'curve', 'flow', 'vectorfield', 'label', 'atmosphere', 'water', 'plane', 'surface', 'image', 'actor', 'presenter', 'person_head']);
    const cand = root.children.filter((n) => n.userData.kind && !skip.has(n.userData.kind) && !n.userData.background && !n.userData.helper && n.userData.separate !== false && !['narrator', 'humanoid', 'crowd'].includes(n.userData.prefab));
    if (cand.length < 2) return;
    const still = this.stillOver(scope, root, dur, cand);
    const boxOf = (n) => { const b = new THREE.Box3(), t = new THREE.Box3();
      n.traverse((m) => { if (!m.isMesh || !m.geometry || m.userData.helper) return; for (let q = m; q && q !== n; q = q.parent) if (q.userData.kind === 'label') return; t.setFromObject(m); if (!t.isEmpty()) b.union(t); }); return b; };
    const vol = (b) => { const s = b.getSize(new THREE.Vector3()); return Math.max(1e-9, s.x * s.y * s.z); };
    const items = cand.filter((n) => still.get(n)).map((n) => ({ n, b: boxOf(n) })).filter((it) => !it.b.isEmpty());
    for (let pass = 0; pass < 3; pass++) {
      let moved = false;
      for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
        const A = items[i], B = items[j]; if (!A.b.intersectsBox(B.b)) continue;
        const I = A.b.clone().intersect(B.b), small = vol(A.b) <= vol(B.b) ? A : B, big = small === A ? B : A, share = vol(I) / vol(small.b);
        if (share < 0.12 || share > 0.8) continue;   // barely touching, or meant to be inside
        const hS = small.b.max.y - small.b.min.y, hB = big.b.max.y - big.b.min.y;
        if (small.b.min.y >= big.b.max.y - 0.25 * hS || big.b.min.y >= small.b.max.y - 0.25 * hB) continue;   // resting on top of the other
        const cs = small.b.getCenter(new THREE.Vector3()), cb = big.b.getCenter(new THREE.Vector3());
        const ox = Math.min(small.b.max.x, big.b.max.x) - Math.max(small.b.min.x, big.b.min.x), oz = Math.min(small.b.max.z, big.b.max.z) - Math.max(small.b.min.z, big.b.min.z);
        const ss = small.b.getSize(new THREE.Vector3()), foot = (ox * oz) / Math.max(1e-9, ss.x * ss.z);
        if (foot > 0.6 && small.b.min.y > big.b.min.y + 0.15 * hB) continue;   // sitting in or on it (a lime in a bowl, a book on a shelf)
        const pad = 0.04 * Math.max(small.b.getSize(new THREE.Vector3()).length(), 1e-3), d = new THREE.Vector3();
        if (ox <= oz * 1.5) d.x = (cs.x >= cb.x ? 1 : -1) * (ox + pad); else d.z = (cs.z >= cb.z ? 1 : -1) * (oz + pad);   // sideways (the camera's usual axis) unless depth is much shorter
        small.n.userData.nudge = (small.n.userData.nudge || new THREE.Vector3()).add(d); small.n.position.add(d); small.n.updateMatrixWorld(true);
        small.b.translate(d); moved = true;
      }
      if (!moved) break;
    }
  }

  spreadApart(scope, root, dur, eye, f, fov) {
    const skip = new Set(['particles', 'light', 'glow', 'curve', 'flow', 'vectorfield', 'label', 'atmosphere', 'water', 'plane', 'surface', 'image', 'actor', 'presenter']);
    const peopleJson = JSON.stringify([scope.presenter?.P || null, ...(scope.actors || []).map((a) => a.world?.P || null)]);
    const cand = root.children.filter((n) => n.userData.kind && !skip.has(n.userData.kind) && !n.userData.background && !n.userData.helper && !(n.name && peopleJson.includes(`"${n.name}"`)));
    if (cand.length < 2) return;
    const r = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(), u = new THREE.Vector3().crossVectors(r, f);
    const tanV = Math.tan(fov * DEG / 2), tanH = tanV * (this.W / this.H);
    const shown = (n) => { for (let q = n; q && q !== root; q = q.parent) if (!q.visible) return false; return true; };
    const info = new Map(), b = new THREE.Box3();
    for (const p of [0, 0.5, 1]) {   // where each object is over the beat, and the room it takes while shown
      const ctx = { ...scope.ctxExtra, t: p * dur, p, T: 0, dur, ts: 0 };
      for (const rec of scope.dyn) { try { rec.update(ctx); } catch { /* reported by the frame loop */ } }
      root.updateMatrixWorld(true);
      for (const n of cand) {
        const I = info.get(n) || { box: new THREE.Box3(), pos: n.getWorldPosition(new THREE.Vector3()), moves: false };
        if (n.getWorldPosition(new THREE.Vector3()).distanceTo(I.pos) > 1e-4) I.moves = true;
        n.traverse((m) => { if ((m.isMesh || m.isPoints) && m.geometry && !m.userData.helper && !m.userData.sharp && shown(m)) { b.setFromObject(m); if (!b.isEmpty()) I.box.union(b); } });
        info.set(n, I);
      }
    }
    const items = [...info.entries()].filter(([, I]) => !I.box.isEmpty() && I.box.getSize(new THREE.Vector3()).length() < 200).map(([n, I]) => ({ n, ...I }));
    const rect = (bx) => {   // the box on screen (NDC) from where the camera will stand, plus its depth
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; const q = new THREE.Vector3();
      for (let i = 0; i < 8; i++) {
        q.set(i & 1 ? bx.max.x : bx.min.x, i & 2 ? bx.max.y : bx.min.y, i & 4 ? bx.max.z : bx.min.z).sub(eye); const z = q.dot(f); if (z <= 0.05) return null;
        const x = q.dot(r) / (z * tanH), y = q.dot(u) / (z * tanV); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
      return { x0, x1, y0, y1, a: Math.max(1e-6, (x1 - x0) * (y1 - y0)), z: bx.getCenter(q).sub(eye).dot(f) };
    };
    const meshes = []; for (const n of root.children) { if (!n.userData.kind || skip.has(n.userData.kind) || n.userData.helper) continue; n.traverse((m) => { if (m.isMesh && m.geometry && !m.userData.helper && !m.isLine2 && !m.isLineSegments2 && !m.isInstancedMesh) { m.userData._top = n; meshes.push(m); } }); }   // fat lines need a camera to be hit: never rest on them
    const ray = new THREE.Raycaster();
    const restsOn = (it) => {   // a short ray down from its base meets something (the floor at y = 0 does not count: standing things may slide)
      const B = it.box, h = Math.max(1e-3, B.max.y - B.min.y), upm = scope.unitsPerMetre || 1; if (B.min.y < 0.03 * upm) return false;
      const c = B.getCenter(new THREE.Vector3());
      for (const [fx, fz] of [[0, 0], [-0.25, 0], [0.25, 0], [0, -0.25], [0, 0.25]]) {
        ray.set(new THREE.Vector3(c.x + fx * (B.max.x - B.min.x), B.min.y + 0.05 * h, c.z + fz * (B.max.z - B.min.z)), new THREE.Vector3(0, -1, 0)); ray.far = 0.12 * h + 0.04 * upm;
        if (ray.intersectObjects(meshes, false).some((x) => x.object.userData._top !== it.n)) return true;
      }
      return false;
    };
    let allX0 = 1e9, allX1 = -1e9; for (const it of items) { const R = rect(it.box); if (R) { allX0 = Math.min(allX0, R.x0); allX1 = Math.max(allX1, R.x1); } }
    for (let pass = 0; pass < 3; pass++) {
      let moved = false;
      for (let i = 0; i < items.length; i++) for (let j = 0; j < items.length; j++) {
        if (i === j) continue;
        const B = items[i], F = items[j];   // B behind, F in front
        const pad = 0.03 * Math.max(B.box.getSize(b.min).length(), F.box.getSize(b.max).length());
        if (B.box.clone().expandByScalar(pad).intersectsBox(F.box)) continue;   // touching or stacked: meant to be together
        const RB = rect(B.box), RF = rect(F.box); if (!RB || !RF || RB.z <= RF.z) continue;
        const iw = Math.min(RB.x1, RF.x1) - Math.max(RB.x0, RF.x0), ih = Math.min(RB.y1, RF.y1) - Math.max(RB.y0, RF.y0);
        if (iw <= 0 || ih <= 0 || iw * ih / RB.a <= 0.3) continue;
        if (B.moves || RB.a > 0.35 * 4 || RB.a > 3 * RF.a) continue;   // a moving thing, or a backdrop (a wall, a table) that small things stand in front of
        if (restsOn(B)) continue;   // sitting on a counter, a palm or a plate: sliding it sideways would leave it floating in the air
        const gap = 0.08 * Math.min(RB.x1 - RB.x0, RF.x1 - RF.x0);
        const cB = (RB.x0 + RB.x1) / 2, cF = (RF.x0 + RF.x1) / 2, mid = (allX0 + allX1) / 2;
        const dir = Math.abs(cB - cF) > 1e-3 ? Math.sign(cB - cF) : (cF >= mid ? -1 : 1);
        const amt = dir > 0 ? RF.x1 - RB.x0 + gap : RB.x1 - RF.x0 + gap;
        if (amt <= 0 || amt > 2.5 * Math.max(RB.x1 - RB.x0, RF.x1 - RF.x0)) continue;
        const dW = r.clone().multiplyScalar(dir * amt * RB.z * tanH), p0 = B.n.getWorldPosition(new THREE.Vector3());
        const dL = B.n.parent.worldToLocal(p0.clone().add(dW)).sub(B.n.parent.worldToLocal(p0.clone()));
        B.n.userData.nudge = (B.n.userData.nudge || new THREE.Vector3()).add(dL); B.n.position.add(dL);
        B.box.translate(dW); B.pos.add(dW); moved = true;
        (scope.spread ||= []).push(`${B.n.name || B.n.userData.kind} clear of ${F.n.name || F.n.userData.kind}`);
        console.warn('spread', B.n.name, 'clear of', F.n.name, amt.toFixed(2), JSON.stringify(dW.toArray().map((x) => +x.toFixed(2))));
      }
      if (!moved) break;
    }
  }

  // A real molecule from the library (PDB or SDF, CC0 from the Protein Data Bank), in true atomic geometry, sized to `size` units.
  makeMoleculeNode(o, scope) {
    const node = new THREE.Group(), meta = (this.assets.molecules || {})[o.molecule];
    if (!meta) { this.warn(`Unknown molecule "${o.molecule}". Known: ${Object.keys(this.assets.molecules || {}).join(', ')}`); return node; }
    const url = `/library/${meta.file}`;
    this.texCache[url] = this.texCache[url] || fetch(url).then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.text(); });
    const defaultStyle = meta.format === 'pdb' && !/dna|rna/.test(o.molecule) ? 'ribbon_and_ligands' : 'ball_and_stick';   // proteins read best as backbone + ligands
    scope.pending.push(this.texCache[url].then((text) => {
      const data = meta.format === 'pdb' ? parsePDB(text, { hydrogens: !!o.hydrogens }) : parseSDF(text, { hydrogens: o.hydrogens !== false });
      const mat = (c) => new THREE.MeshPhysicalMaterial({ color: new THREE.Color(c), roughness: 0.28, metalness: 0, clearcoat: 0.8, clearcoatRoughness: 0.15 });
      node.add(buildMolecule(THREE, data, { style: o.style || defaultStyle, size: o.size ?? 2, materialFor: mat, upright: o.upright !== false }));
    }).catch((e) => this.warn(`Molecule "${o.molecule}" failed to load (${e.message}); run scripts/fetch_assets.py`)));
    return node;
  }

  // Real PBR surface from the library (Poly Haven CC0): colour, normal and roughness maps, tiled so one tile covers `tile` scene units
  // (default: the surface's real tile size). The base colour tints the texture; white keeps it natural.
  applySurface(mat, p, scope) {
    const surf = (this.assets.surfaces || {})[p.texture];
    if (!surf) { this.warn(`Unknown surface "${p.texture}". Known: ${Object.keys(this.assets.surfaces || {}).join(', ')}`); return; }
    const size = (p._size || [1, 1, 1]).map((v) => (typeof v === 'number' ? v : 1)), tile = p.tile ?? (surf.tile_m ?? 2) * (p._auto ? scope.unitsPerMetre || 1 : 1);
    const rep = p.repeat || [Math.max(1, size[0] / tile), Math.max(1, (size[2] ?? size[1]) / tile)];
    if (p._auto && !p._detail && p._tint && surf.avg) { const a = new THREE.Color(surf.avg); mat.color.setRGB(...['r', 'g', 'b'].map((k) => Math.min(3, mat.color[k] / Math.max(0.01, a[k])))); }
    else if (!p.color || (p._auto && !p._detail)) mat.color.set('#ffffff');
    const texs = [];
    for (const [role, file] of Object.entries(surf.maps)) {
      if (p._detail && (role === 'map' || role === 'metalnessMap')) continue;   // keep the object's own colour and metal-or-not
      const url = `/library/${file}`;
      this.texCache[url] = this.texCache[url] || new THREE.ImageLoader().loadAsync(url);
      const tex = new THREE.Texture(); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(rep[0], rep[1]); tex.anisotropy = 8;
      if (role === 'map') tex.colorSpace = THREE.SRGBColorSpace;
      scope.pending.push(this.texCache[url].then((img) => { tex.image = img; tex.needsUpdate = true; }));
      mat[role] = tex; texs.push(tex);
    }
    if (mat.normalMap) mat.normalScale = new THREE.Vector2(p.normalScale ?? 1, p.normalScale ?? 1);
    if (p._auto) {   // an object's material: keep the preset's shine (lacquer, glaze); the photo adds the variation
      if (mat.roughnessMap) mat.roughness = (p.roughness ?? 0.6) / 0.6;   // scales the photo's roughness (matte presets push it towards fully rough)
      if (surf.metal && !p._detail) mat.metalness = 1; else if (!p._detail) mat.specularIntensity = p.specularIntensity ?? 0.5;   // wood and stone: a soft sheen, not a mirror of the studio lights
      if (!p.repeat && !p._size) mat.userData.surfTile = { tile, texs };   // tiled by the object's real size once it is built
    } else {
      if (mat.roughnessMap) mat.roughness = 1;
      mat.metalness = 0; mat.clearcoat = 0; mat.sheen = 0; mat.specularIntensity = p.specularIntensity ?? 0.35;   // natural ground: no lacquer reflecting the sky
    }
    mat.needsUpdate = true;
  }

  // The photographed surface a material name asks for ("oak table" -> wood), through config surfaceWords; none in diagram looks.
  surfaceFor(name, look) {
    if (!look || look.autoSurfaces === false || this.cfg.renderer.autoSurfaces === false) return null;
    const words = this.cfg.surfaceWords || {}, have = this.assets.surfaces || {};
    for (const w of String(name).toLowerCase().split(/[^a-z0-9]+/)) if (words[w] && have[words[w]]) return words[w];
    if (have[name]) return name;
    return null;
  }

  libraryTexture(id, scope) {
    const meta = (this.assets.textures || {})[id];
    if (!meta) { this.warn(`Unknown texture "${id}"`); return null; }
    const tex = new THREE.Texture(); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
    const url = `/library/${meta.file}`;
    this.texCache[url] = this.texCache[url] || new THREE.ImageLoader().loadAsync(url);
    scope.pending.push(this.texCache[url].then((img) => { tex.image = img; tex.needsUpdate = true; }).catch(() => this.warn(`Texture "${id}" failed to load; run scripts/fetch_assets.py`)));
    return tex;
  }

  // A real solar-system body: NASA surface map, real axial tilt and spin direction (config/assets/bodies.json), optional atmosphere
  // glow and Saturn's rings banded by real radius. Size: `radius` in units, or true relative size from the scene's `km_per_unit`.
  makePlanet(o, scope, look) {
    const body = (this.assets.bodies || {})[o.body];
    const node = new THREE.Group();
    if (!body) { this.warn(`Unknown body "${o.body}". Known: ${Object.keys(this.assets.bodies || {}).filter((k) => !k.startsWith('_')).join(', ')}`); return node; }
    const kpu = o.km_per_unit ?? scope.kmPerUnit;
    const R = o.radius ?? (kpu ? body.radius_km / kpu : 1);
    node.userData.body = body; node.userData.radius = R; node.userData.notToScale = !!(o.notToScale || o.stylised);   // for the accuracy checks
    const tilt = new THREE.Group(); tilt.rotation.x = (o.tilt ?? body.tilt_deg) * DEG; node.add(tilt);   // tilted towards the viewer, so rings show as an open ellipse
    const spin = new THREE.Group(); tilt.add(spin);
    const params = { roughness: 0.92, metalness: 0, color: new THREE.Color('#ffffff') };
    if (body.texture) params.map = this.libraryTexture(body.texture, scope); else params.color = new THREE.Color(body.color || '#cccccc');
    let mat;
    if (body.emissive) mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(body.color).multiplyScalar(2.2), map: params.map || null, toneMapped: true });
    else mat = new THREE.MeshStandardMaterial(params);
    const globe = new THREE.Mesh(new THREE.SphereGeometry(R, 128, 96), mat); globe.castShadow = !body.emissive; globe.receiveShadow = true; spin.add(globe);
    const atm = o.atmosphere ?? body.atmosphere;
    if (atm) {   // thin limb glow: brightest where the view grazes the sphere
      const am = new THREE.ShaderMaterial({ uniforms: { c: { value: new THREE.Color(atm) }, k: { value: o.atmosphereStrength ?? 1 } }, transparent: true, depthWrite: false, side: THREE.FrontSide, blending: THREE.AdditiveBlending,
        vertexShader: 'varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix*vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }',
        fragmentShader: 'uniform vec3 c; uniform float k; varying vec3 vN; varying vec3 vV; void main(){ float f = pow(1.0 - max(dot(vN, vV), 0.0), 4.0); gl_FragColor = vec4(c * f * 1.4 * k, 1.0); }' });
      tilt.add(new THREE.Mesh(new THREE.SphereGeometry(R * 1.018, 96, 64), am));
    }
    if (body.rings && o.rings !== false) {
      const r = body.rings, geo = new THREE.RingGeometry(R * r.inner, R * r.outer, 256, 1);
      const pos = geo.attributes.position, uv = geo.attributes.uv, v = new THREE.Vector3();
      for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i); uv.setXY(i, (v.length() / R - r.inner) / (r.outer - r.inner), 0.5); }   // u = radial position across the rings
      const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 4; const cx = cv.getContext('2d'); const base = new THREE.Color(r.color);
      for (let x = 0; x < 1024; x++) {
        const rr = r.inner + (r.outer - r.inner) * x / 1023;
        let a = 0.35 + 0.45 * (0.5 + 0.5 * Math.sin(rr * 61.0) * Math.sin(rr * 13.7)); if (rr < 1.52) a *= 0.35;   // the faint C ring
        if (r.cassini && rr > r.cassini[0] && rr < r.cassini[1]) a = 0.04;                                             // Cassini division
        const sh = 0.75 + 0.25 * Math.sin(rr * 37.0);
        cx.fillStyle = `rgba(${Math.round(base.r * 255 * sh)},${Math.round(base.g * 255 * sh)},${Math.round(base.b * 255 * sh)},${a.toFixed(3)})`; cx.fillRect(x, 0, 1, 4);
      }
      const rt = new THREE.CanvasTexture(cv); rt.colorSpace = THREE.SRGBColorSpace;
      const ring = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: rt, transparent: true, side: THREE.DoubleSide, depthWrite: false, color: new THREE.Color().setScalar(o.ringBrightness ?? 0.85) }));   // ice scatters sunlight, so the rings stay bright even at grazing light
      ring.rotation.x = -Math.PI / 2; ring.receiveShadow = true; tilt.add(ring);
    }
    // visual spin: `spin` degrees per second (default 10), in the body's real direction (retrograde bodies turn the other way)
    const rate = (o.spin ?? 10) * Math.sign(body.rotation_h || 1) * DEG;
    // `longitude`: the meridian (degrees east) that faces +z, i.e. the camera in a front view, at t = 0 (an equirectangular map's u = 0.5 is 0 deg)
    const lon0 = -((o.longitude ?? 0) + 90) * DEG;
    node.userData.prepareFrame = (c) => { spin.rotation.y = lon0 + rate * c.t; };
    return node;
  }

  buildObject(o, parent, look, scope, index) {
    const warn = this.warn;
    let node; let geoUpdate = null; let castShadow = o.castShadow !== false; let lineMat = null;
    const mat = () => this.makeMaterial(o.material && typeof o.material === 'object' && o.material.texture && Array.isArray(o.size) ? { ...o.material, _size: o.size } : o.material, look, scope);
    const N = (v, d) => numeric(v ?? d, warn);
    const st = (v, d, name) => this.staticNum(v, d, name, o, scope);

    switch (o.type) {
      case 'group': node = new THREE.Group(); break;
      case 'sphere': {
        const r = N(o.radius, 0.5); node = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), mat());
        node.userData.sizeFn = (c) => { const k = r(c); return [k, k, k]; }; break;
      }
      case 'box': {
        const sz = (o.size || [1, 1, 1]).map((v) => N(v, 1));
        node = new THREE.Mesh(new RoundedBoxGeometry(1, 1, 1, 5, st(o.bevel, 0.06, 'bevel')), mat());
        node.userData.sizeFn = (c) => sz.map((f) => f(c)); break;
      }
      case 'cylinder': {
        const r = N(o.radius, 0.5), h = N(o.height, 1);
        const rb = st(o.radiusBottom, 1, 'radiusBottom'), rt = st(o.radiusTop, 1, 'radiusTop'); // relative to `radius`
        node = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, 1, Math.max(3, Math.min(64, o.sides ?? 64)), 1, !!o.openEnded), mat());   // sides: 6 for a pencil
        node.userData.sizeFn = (c) => { const k = r(c); return [k, h(c), k]; }; break;
      }
      case 'cone': {
        const r = N(o.radius, 0.5), h = N(o.height, 1);
        node = new THREE.Mesh(new THREE.ConeGeometry(1, 1, Math.max(3, Math.min(64, o.sides ?? 64))), mat());
        node.userData.sizeFn = (c) => { const k = r(c); return [k, h(c), k]; }; break;
      }
      case 'torus': {
        const r = N(o.radius, 1), r0 = Math.max(1e-3, r({ ...scope.ctxExtra, t: 0, p: 0, T: 0 }));
        node = new THREE.Mesh(new THREE.TorusGeometry(1, st(o.tube, 0.15, 'tube') / r0, 32, 128), mat());
        node.userData.sizeFn = (c) => { const k = r(c); return [k, k, k]; }; break;
      }
      case 'capsule': node = new THREE.Mesh(new THREE.CapsuleGeometry(st(o.radius, 0.3, 'radius'), st(o.length, 1, 'length'), 12, 32), mat()); break;
      case 'plane': {
        const sz = (o.size || [1, 1]).map((v) => N(v, 1));
        node = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat()); if (!o.material?.doubleSided) node.material.side = THREE.DoubleSide;
        node.userData.sizeFn = (c) => [sz[0](c), sz[1](c), 1]; break;
      }
      case 'ring': node = new THREE.Mesh(new THREE.RingGeometry(st(o.inner, 0.7, 'inner'), st(o.outer, 1, 'outer'), 96), mat()); node.material.side = THREE.DoubleSide; break;
      case 'lathe': {
        const pts = (o.profile || [[0.3, 0], [0.5, 0.5], [0.3, 1]]).map(([r, y]) => new THREE.Vector2(r, y));
        const smooth = o.smooth ? new THREE.SplineCurve(pts).getPoints(Math.max(24, pts.length * 12)) : pts;
        node = new THREE.Mesh(new THREE.LatheGeometry(smooth, 96), mat()); node.material.side = THREE.DoubleSide; break;
      }
      case 'extrude': {
        const shape = new THREE.Shape((o.shape || [[-1, -1], [1, -1], [0, 1]]).map(([x, y]) => new THREE.Vector2(x, y)));
        const geo = new THREE.ExtrudeGeometry(shape, { depth: st(o.depth, 0.4, 'depth'), bevelEnabled: true, bevelThickness: st(o.bevel, 0.04, 'bevel'), bevelSize: st(o.bevel, 0.04, 'bevel'), bevelSegments: 4, curveSegments: 32 });
        geo.translate(0, 0, -st(o.depth, 0.4, 'depth') / 2); node = new THREE.Mesh(geo, mat()); break;
      }
      case 'tube': {
        const pts = (o.points || [[0, 0, 0], [1, 1, 0], [2, 0, 0]]).map((p) => new THREE.Vector3(...p));
        node = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), o.segments ?? 128, st(o.radius, 0.05, 'radius'), 16, !!o.closed), mat()); break;
      }
      case 'image': {
        const w = o.size?.[0] ?? 3, h = o.size?.[1] ?? 4;
        const m = new THREE.MeshBasicMaterial({ transparent: true, side: THREE.DoubleSide, toneMapped: false, color: new THREE.Color().setScalar(o.dim ?? 0.82) });
        node = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m); castShadow = false;
        if (o.src) {
          scope.pending.push(new THREE.TextureLoader().loadAsync(this.assetBase + o.src).then((tex) => {
            tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; m.map = tex; m.needsUpdate = true;
            const img = tex.image; const asp = img.width / img.height; // contain-fit inside the requested box
            const fit = asp > w / h ? [1, (w / asp) / h, 1] : [(h * asp) / w, 1, 1];
            node.userData.baseScale = fit;
          }).catch(() => warn(`Image failed to load: ${o.src}`)));
        } else { node.userData.noImage = true; if (!o.query) warn(`Image object "${o.id}" has neither src nor query`); }
        if (o.frames) { // frame-exact playback of a generated clip: a numbered JPEG sequence, one texture swap per rendered frame
          const count = Math.max(1, o.frame_count | 0), ffps = o.frame_fps || 24, base = `${this.assetBase}${o.frames}/f_`;
          let shown = -1;
          node.userData.prepareFrame = async (c) => {
            const k = Math.max(0, Math.min(count - 1, Math.floor(c.t * ffps))); // holds the last frame if the beat outlasts the clip
            if (k === shown) return; shown = k;
            try {
              const tex = await new THREE.TextureLoader().loadAsync(`${base}${String(k + 1).padStart(4, '0')}.jpg`);
              tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
              const old = m.map; m.map = tex; m.needsUpdate = true; if (old) old.dispose();
              const asp = tex.image.width / tex.image.height; node.userData.baseScale = asp > w / h ? [1, (w / asp) / h, 1] : [(h * asp) / w, 1, 1];
            } catch { warn(`Clip frame failed to load: ${o.frames} #${k + 1}`); }
          };
        }
        break;
      }
      case 'flame': {   // a real flame (candle, burner, fire): a soft flickering shader flame that faces the camera, with its own warm light
        const kindF = { candle: 0, burner: 1, fire: 2 }[o.kind || 'candle'] ?? 0, h = N(o.size ?? o.height, kindF === 2 ? 0.4 : 0.06), seedF = ((typeof index === "number" ? index : 0) * 0.137) % 1;
        const uT = { value: 0 }, fm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: true,
          uniforms: { uT, uKind: { value: kindF }, uSeed: { value: seedF } },
          vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
          fragmentShader: `uniform float uT, uKind, uSeed; varying vec2 vUv;
            float hs(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
            float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hs(i), hs(i + vec2(1, 0)), f.x), mix(hs(i + vec2(0, 1)), hs(i + vec2(1, 1)), f.x), f.y); }
            void main(){
              float y = vUv.y, t = uT * (uKind > 1.5 ? 1.6 : 1.0) + uSeed * 10.0;
              float n = ns(vec2(vUv.x * 3.0, y * 4.0 - t * 3.0)) + 0.5 * ns(vec2(vUv.x * 7.0, y * 9.0 - t * 5.0));
              float sway = (ns(vec2(t * 0.9, 1.3)) - 0.5) * 0.14 * y * y, x = (vUv.x - 0.5 - sway) * 2.0;
              float w = uKind > 0.5 && uKind < 1.5 ? mix(0.5, 0.06, y) : uKind > 1.5 ? mix(0.95, 0.12, pow(y, 0.8)) : 0.62 * pow(sin(3.1416 * pow(y, 0.62)), 0.9) * (1.0 - 0.15 * y);
              w *= 0.85 + 0.3 * (n - 0.75) * (uKind > 1.5 ? 1.6 : 0.6) * y;
              float dd = abs(x) / max(w, 1e-3);
              float a = smoothstep(1.0, 0.55, dd) * smoothstep(0.0, 0.06, y) * smoothstep(1.0, 0.82, y + (n - 0.7) * 0.15);
              float core = smoothstep(0.75, 0.0, dd) * smoothstep(0.65, 0.15, y);
              vec3 col;
              if (uKind > 0.5 && uKind < 1.5) col = mix(vec3(0.25, 0.45, 1.6), vec3(0.6, 0.8, 2.2), core);
              else { col = mix(vec3(2.4, 1.1, 0.25), vec3(3.2, 2.6, 1.4), core); col = mix(vec3(0.15, 0.25, 1.2), col, smoothstep(0.0, 0.18, y)); if (uKind > 1.5) col = mix(col, vec3(1.6, 0.35, 0.05), smoothstep(0.4, 1.0, y)); }
              gl_FragColor = vec4(col * a, a);
            }` });
        const fg = new THREE.PlaneGeometry(kindF === 2 ? 0.8 : 0.5, 1); fg.translate(0, 0.5, 0);
        const fl = new THREE.Mesh(fg, fm); fl.renderOrder = 6; fl.userData.sharp = false; const wp = new THREE.Vector3();
        fl.onBeforeRender = (r, sc, cam) => { fl.getWorldPosition(wp); fl.rotation.y = Math.atan2(cam.position.x - wp.x, cam.position.z - wp.z); };   // turns about its upright axis to face the lens
        node = new THREE.Group(); node.add(fl);
        const upmF = scope.unitsPerMetre || 1, L = new THREE.PointLight(kindF === 1 ? '#9fb8ff' : '#ffb35c', 0, 0, 2); L.position.set(0, 0.45, 0); node.add(L);
        const hS = typeof (o.size ?? o.height) === 'number' ? (o.size ?? o.height) : (kindF === 2 ? 0.4 : 0.06), base = (o.light ?? 1) * (kindF === 1 ? 0.6 : 1.0) * Math.pow(3 * hS, 2);   // about as bright as daylight three flame-heights away: a candle lights the wick's surroundings, it does not blow out a pan beside it
        scope.timeHooks.push((t) => { uT.value = t; L.intensity = base * (0.86 + 0.1 * Math.sin(t * 13.0 + 7 * seedF) + 0.06 * Math.sin(t * 23.7 + 3 * seedF)) * (node.visible ? 1 : 0); });
        node.userData.sizeFn = (cx) => { const k = h(cx); return [k, k, k]; }; castShadow = false; break;
      }
      case 'glow': {
        const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d');
        const gr = x.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.25, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
        x.fillStyle = gr; x.fillRect(0, 0, 256, 256);
        const m = new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), color: this.color(o.color ?? 'primary', look), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.9, fog: false });
        node = new THREE.Sprite(m); const size = N(o.size, 1.5), inten = N(o.intensity, 0.9);
        node.userData.isSprite = true; node.userData.intensity = inten;
        node.userData.sizeFn = (cx) => { const k = size(cx); return [k, k, 1]; }; castShadow = false; break;
      }
      case 'label': node = this.makeLabel(o, look); castShadow = false; break;
      case 'light': {
        node = this.makeLight({ type: o.kind || 'point', color: o.color ?? '#ffffff', intensity: 1, position: [0, 0, 0], distance: st(o.distance, 0, 'distance') }, look);
        node.userData.lightIntensity = N(o.intensity, 20); break;
      }
      case 'curve': { const r = this.makeCurve(o, look, scope); node = r.node; geoUpdate = r.update; lineMat = r.mat; castShadow = false; break; }
      case 'rope': {
        const pts = (o.points || [[0, 0, 0], [0, 1, 0]]).map((p) => p.map((v) => N(v, 0)));
        const radius = st(o.radius, 0.03, 'radius');
        node = new THREE.Mesh(new THREE.BufferGeometry(), mat());
        geoUpdate = (c) => {
          const v = pts.map((p) => new THREE.Vector3(p[0](c), p[1](c), p[2](c))); const path = new THREE.CurvePath();
          for (let i = 1; i < v.length; i++) if (v[i].distanceToSquared(v[i - 1]) > 1e-10) path.add(new THREE.LineCurve3(v[i - 1], v[i]));
          if (!path.curves.length) return;
          node.geometry.dispose(); node.geometry = new THREE.TubeGeometry(path, Math.min(800, v.length * 3), radius, 10, false);
        };
        break;
      }
      case 'arrow': { const r = this.makeArrow(o, look, scope); node = r.node; geoUpdate = r.update; break; }
      case 'surface': { const r = this.makeSurface(o, look, scope); node = r.node; geoUpdate = r.update; break; }
      case 'particles': { const r = this.makeParticles(o, look, scope); node = r.node; geoUpdate = r.update; break; }
      case 'flow': { const r = this.makeFlow(o, look, scope); node = r.node; geoUpdate = r.update; castShadow = false; break; }
      case 'vectorfield': { const r = this.makeVectorField(o, look, scope); node = r.node; geoUpdate = r.update; break; }
      case 'model': node = this.makeModel(o, scope, castShadow, o.receiveShadow !== false, index, look); break;
      case 'planet': node = this.makePlanet(o, scope, look); castShadow = false; break;
      case 'molecule': node = this.makeMoleculeNode(o, scope); break;
      case 'water': node = this.makeWater(o, look, scope); castShadow = false; break;
      case 'sky': {   // a real sky seen through a window: physically based atmosphere with clouds (three.js Sky); the sun stands at
        // `elevation` degrees (an expression of t: morning low, noon high, below 0 at night) and `azimuth`; `lift` tilts the view up
        const base = Sky.SkyShader, U = THREE.UniformsUtils.clone(base.uniforms); U.uLift = { value: N(o.lift, 0.35)({}) }; U.uGain = { value: N(o.gain, 0.22)({}) }; const g0 = U.uGain.value;   // the sky is in real light units: scaled to sit with the room's exposure
        U.turbidity.value = N(o.turbidity, 3)({}); U.rayleigh.value = N(o.rayleigh, 1.4)({}); U.mieCoefficient.value = 0.005; U.mieDirectionalG.value = 0.8;
        U.cloudCoverage.value = N(o.clouds, 0.35)({});
        const sm = new THREE.ShaderMaterial({ uniforms: U, side: THREE.DoubleSide, depthWrite: true,
          vertexShader: base.vertexShader.replace('gl_Position.z = gl_Position.w; // set z to camera.far', ''),
          fragmentShader: 'uniform float uLift, uGain;\n' + base.fragmentShader.replace('vec3 direction = normalize( vWorldPosition - cameraPosition );', 'vec3 direction = normalize( normalize( vWorldPosition - cameraPosition ) + vec3( 0.0, uLift, 0.0 ) );').replace('gl_FragColor = vec4( texColor, 1.0 );', 'gl_FragColor = vec4( max( texColor * uGain, vec3( 0.004, 0.008, 0.026 ) ), 1.0 );') });   // night keeps a deep navy, not a black hole
        if (!/uLift, 0\.0/.test(sm.fragmentShader)) this.warn('sky: shader hook not found; the sky is not tilted');
        node = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), sm);
        const sz = (o.size || [1, 1]).map((v) => N(v, 1)); node.userData.sizeFn = (c) => [sz[0](c), sz[1](c), 1];
        const el = N(o.elevation, 35), az = N(o.azimuth, 180), sun = new THREE.Vector3();
        scope.timeHooks.push((t) => { const c = { ...scope.ctxExtra, t, p: 0, T: 0, dur: 0, ts: 0 };
          const e = el(c); sun.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - e), THREE.MathUtils.degToRad(az(c))); U.sunPosition.value.copy(sun); U.time.value = t;
          const k = Math.min(1, Math.max(0, (e - 8) / 40)); U.uGain.value = g0 * (1 - 0.6 * k * k * (3 - 2 * k)); });   // a high sun floods the sky: dim it so noon stays blue
        node.userData.helper = false; castShadow = false; break;
      }
      case 'atmosphere': node = this.makeAtmosphere(o, look, scope); castShadow = false; break;
      default: warn(`Unknown object type "${o.type}"`); node = new THREE.Group();
    }

    node.name = o.id || o.type; node.userData.kind = o.type; node.userData.autosize = o.type === 'label' && !!(o.id || o.pin) && o.autosize !== false && !(o._series && !o.pin && o.autosize !== true); /* a series of labels (a scale's numbers) keeps the designer's spacing: growing one pushes its neighbours out of order */ node.userData.fixed = o.type === 'label' && o.autosize === false; node.userData.noGrass = !!o.noGrass; node.userData.background = !!o.background; node.userData.helper = !!o.helper; if (o.type === 'label') { node.userData.labelText = o.text; node.userData.pinTarget = o.pin || null; node.userData.appearAt = o.appear && typeof o.appear.at === 'number' ? o.appear.at : 0; } if (o.settle === false) node.userData.settle = false; if (o.separate === false) node.userData.separate = false; if (o.prefab) node.userData.prefab = o.prefab; if (o.kit) node.userData.kit = o.kit; if (o.place && typeof o.place === 'object') node.userData.place = o.place;
    if (o.id) index[o.id] = node;
    node.traverse((n) => { if (n.isMesh) { n.castShadow = castShadow; n.receiveShadow = o.receiveShadow !== false; } });
    if (o.silhouette) {   // a flat dark shape of the thing (its shadow on a wall): every part, also model parts that load later, gets one matte colour
      const sil = new THREE.MeshStandardMaterial({ color: new THREE.Color(o.silhouette === true ? '#1d1f24' : o.silhouette), roughness: 1, metalness: 0 });
      const paint = () => node.traverse((m) => { if (m.isMesh && m.material !== sil) { m.material = sil; m.castShadow = false; } });
      paint(); scope.dyn.push({ node, materials: [], update: paint });
    }

    const pos = (o.position || [0, 0, 0]).map((v) => numeric(v, warn));
    const rot = (o.rotation || [0, 0, 0]).map((v) => numeric(v, warn));
    let scl;
    if (o.scale === undefined) scl = [() => 1, () => 1, () => 1];
    else if (Array.isArray(o.scale)) scl = o.scale.map((v) => numeric(v, warn));
    else { const f = numeric(o.scale, warn); scl = [f, f, f]; }
    const sizeFn = node.userData.sizeFn;
    const appear = o.appear ? { t0: numeric(o.appear.at ?? 0, warn), dur: o.appear.duration ?? 0.5, style: o.appear.style || 'pop' } : null;
    const vanish = o.vanish ? { t0: numeric(o.vanish.at, warn), dur: o.vanish.duration ?? 0.3 } : null;
    const visible = o.visible !== undefined ? numeric(o.visible, warn) : null;
    const acts = o.do ? this.makeActions(o.do, pos, index, warn, o.id || o.type) : null;   // ready-made teaching motions
    const route = o.path ? this.makeRoute(o.path) : null;   // walking/flying along waypoints, turning to face the way it goes
    if (route) node.userData.route = route;   // a walking clip reads the distance travelled from here

    // `vars` binds extra expression variables for this object only (e.g. {X: 'ts'}), so one expression can be reused at another X
    const varFns = o.vars ? Object.entries(o.vars).map(([k, v]) => [k, numeric(v, warn)]) : null;
    const rec = {
      node, o,
      update: (c0) => {
        let c = c0; if (varFns) { c = { ...c0 }; for (const [k, f] of varFns) c[k] = f(c); }   // variables may use the ones defined before them
        node.position.set(pos[0](c), pos[1](c), pos[2](c));
        node.rotation.set(rot[0](c) * DEG, rot[1](c) * DEG, rot[2](c) * DEG);
        if (route) { const r = route(c.t); node.position.add(r.p); if (r.yaw !== null) node.rotation.y += r.yaw - (node.userData.frontYaw || 0); }
        if (node.userData.nudge) node.position.add(node.userData.nudge);   // set by the camera fit when this object hid behind another
        const kAct = acts ? acts(node, c) : 1;
        let k = kAct, alpha = 1, show = true;
        if (appear) { const a = appear.t0(c); const x = (c.t - a) / appear.dur; if (x <= 0) show = false; else { const xx = Math.min(1, x); k = kAct * (appear.style === 'fade' ? 1 : popEase(xx)); alpha = Math.min(1, xx * 1.6); } }
        if (vanish) { const v = vanish.t0(c); const x = (c.t - v) / vanish.dur; if (x >= 1) show = false; else if (x > 0) { k *= 1 - x * 0.35; alpha *= 1 - x; } }
        if (visible && visible(c) <= 0) show = false;
        node.visible = show && !node.userData.noImage;
        const baseS = node.userData.baseScale || [1, 1, 1];
        const sz = sizeFn ? sizeFn(c) : [1, 1, 1];
        node.scale.set(baseS[0] * scl[0](c) * sz[0] * k, baseS[1] * scl[1](c) * sz[1] * k, baseS[2] * scl[2](c) * sz[2] * k);
        if (!node.userData.surfSized && node.material && node.material.userData && node.material.userData.surfTile && k > 0.5) {
          node.userData.surfSized = true; const T = node.material.userData.surfTile, g = node.geometry;
          if (g) { if (!g.boundingBox) g.computeBoundingBox(); const d = g.boundingBox.getSize(new THREE.Vector3()).multiply(node.scale);
            const round = ['sphere', 'cylinder', 'cone', 'capsule', 'torus'].includes(o.type), w = Math.max(d.x, d.z) * (round ? Math.PI : 1), h = o.type === 'sphere' ? d.y * Math.PI / 2 : (d.y < 0.05 * w ? Math.min(d.x, d.z) : d.y);
            for (const t of T.texs) t.repeat.set(Math.max(0.2, w / T.tile), Math.max(0.2, h / T.tile)); }
        }
        node.userData.alpha = alpha;
        if (node.userData.lightIntensity) node.intensity = Math.max(0, node.userData.lightIntensity(c)) * alpha;
        if (node.userData.isSprite) node.material.opacity = Math.max(0, Math.min(1.5, node.userData.intensity(c))) * alpha;
        if (geoUpdate && show) geoUpdate(c, alpha);
      },
      materials: [],
    };
    scope.dyn.push(rec);
    if (o.renderOrder !== undefined) node.traverse((m) => { m.renderOrder = o.renderOrder; });   // e.g. glass drawn after the liquid inside it
    if (o.pin && o.type === 'label') (scope.pins ||= []).push({ node, o, index, gap: o.pinGap ?? 0.1, off: o.pinOffset || [0, 0, 0] });   // `pin`: the label rides on top of that object
    // propagate fade to materials of this node (only when appear/vanish present)
    if (appear || vanish) rec.fadeMats = true;

    if (o.parent && index[o.parent]) index[o.parent].add(node); else parent.add(node);
    if (o.children) for (const ch of o.children) this.buildObject({ ...ch }, node, look, scope, index);
    return node;
  }

  // Fields that shape geometry once (not per frame) must be plain numbers; expressions are evaluated at t=0 and flagged.
  staticNum(v, d, name, o, scope) {
    if (v === undefined || v === null) return d;
    if (typeof v === 'number') return v;
    this.warn(`${o.type} "${o.id || ''}": field "${name}" must be a plain number, not an expression`);
    try { const f = numeric(v, this.warn)({ ...scope.ctxExtra, t: 0, p: 0, T: 0 }); return Number.isFinite(f) ? f : d; } catch { return d; }
  }

  makeLabel(o0, look) {
    const o = { ...o0, text: String(o0.text ?? '').replace(/^\((-?\d+(?:\.\d+)?)\)$/, '$1') };   // prefab params that contain an operator arrive parenthesised: show plain numbers as numbers
    const res = this.cfg.renderer.labelResolution; const fam = this.cfg.typography.family;
    const size = 96; const c = document.createElement('canvas'); const x = c.getContext('2d');
    x.font = `800 ${size}px "${fam}"`; const w = Math.ceil(x.measureText(o.text).width) + 72;   // room for the plate's rounded ends
    c.width = w * res / 2 * 2; c.height = (size + 40) * res; const s = res;
    const x2 = c.getContext('2d'); x2.scale(s, s); x2.font = `800 ${size}px "${fam}"`; x2.textBaseline = 'middle'; x2.textAlign = 'center';
    const colC = this.color(o.color ?? 'ink', look), col = colC.getStyle();
    if (o.plate ?? ((o.id || o.pin) ? this.cfg.renderer.labelPlate ?? true : false)) {   // (named labels only: prefab parts such as axis ticks stay bare) a rounded plate behind the words keeps them readable over any background or clutter
      const lum = 0.2126 * colC.r + 0.7152 * colC.g + 0.0722 * colC.b;   // linear luminance of the label colour
      const pw = c.width / s, ph = c.height / s, r = (ph - 16) / 2;
      x2.fillStyle = col; x2.beginPath(); x2.roundRect(6, 8, pw - 12, ph - 16, r); x2.fill();   // a filled tag in the label's colour
      x2.lineWidth = 7; x2.strokeStyle = lum > 0.3 ? 'rgba(11,16,32,0.9)' : 'rgba(255,255,255,0.9)'; x2.stroke();   // a rim that contrasts with the tag, so a green tag on green grass still stands out
      x2.fillStyle = lum > 0.3 ? '#0b1020' : '#ffffff'; x2.fillText(o.text, pw / 2, ph / 2);
      const tex0 = new THREE.CanvasTexture(c); tex0.colorSpace = THREE.SRGBColorSpace; tex0.anisotropy = 8;
      return this.labelMesh(o, tex0, c);
    }
    x2.shadowColor = col; x2.shadowBlur = o.glow ? 24 : 0; x2.fillStyle = col; x2.fillText(o.text, (c.width / s) / 2, (c.height / s) / 2);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
    return this.labelMesh(o, tex, c);
  }

  labelMesh(o, tex, c) {
    const h = this.staticNum(o.size, 0.5, 'size', o, { ctxExtra: {} }); const aspect = c.width / c.height;
    const m = new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(h * aspect, h), m);
    mesh.userData.billboard = o.billboard !== false;
    mesh.userData.sharp = true;   // words stay in focus when the lens blurs the scene (see the sharp pass)
    if (o.id && o.onTop !== false) { m.depthTest = false; mesh.renderOrder = 20; }   // a named tag is read like screen text: never hidden behind a person or a prop
    return mesh;
  }

  makeCurve(o, look, scope) {
    const n = o.samples ?? 160; const [u0, u1] = o.range || [0, 1];
    const fx = numeric(o.x ?? 'u', this.warn), fy = numeric(o.y ?? '0', this.warn), fz = numeric(o.z ?? '0', this.warn);
    const pts = o.points ? o.points.map((p) => p.map((v) => numeric(v, this.warn))) : null;
    const geo = new LineGeometry(); const arr = new Float32Array(n * 3);
    const mat = new LineMaterial({ color: this.color(o.color ?? 'primary', look), linewidth: o.width ?? 6, worldUnits: false, transparent: true, opacity: o.opacity ?? 1, dashed: !!o.dashed, dashSize: 0.15, gapSize: 0.1 });
    mat.resolution.set(this.W, this.H);
    const line = new Line2(geo, mat);
    const draw = numeric(o.draw ?? 1, this.warn); // fraction 0..1 of the curve drawn so far
    const plot = o.plot; const vname = o.var || 'X';
    const rng = (r) => r && r.map((v) => (typeof v === 'number' ? v : numeric(v, this.warn)({})));   // plot ranges may arrive as constant expressions (prefab parameters)
    const pr = plot ? { x: rng(plot.x), y: rng(plot.y), s: rng(plot.s) } : null;
    const update = (c, alpha) => {
      const nn = pts ? pts.length : n; const a = pts ? new Float32Array(nn * 3) : arr; const cc = { ...c };
      if (plot) {   // data-space plotting: x and y are expressions of the variable (default X) over plot.x, mapped into a w x h box
        const [x0, x1] = pr.x, [y0, y1] = pr.y, Wd = plot.w ?? 2, Hd = plot.h ?? 1.5;
        let last = -1, firstIn = -1; const inside = new Array(nn);
        for (let i = 0; i < nn; i++) {
          const [s0, s1] = pr.s || pr.x; const X = s0 + (s1 - s0) * (i / (nn - 1)); cc.u = i / (nn - 1); cc[vname] = X;   // plot.s: parameter range when it differs from the x range (sideways curves)
          const xv = o.x === undefined ? X : fx(cc), yv = fy(cc), yn = (yv - y0) / (y1 - y0);
          a[i * 3] = ((xv - x0) / (x1 - x0)) * Wd; a[i * 3 + 1] = Math.max(-0.05, Math.min(1.05, yn)) * Hd; a[i * 3 + 2] = 0;
          inside[i] = yn >= -0.05 && yn <= 1.05; if (inside[i] && firstIn < 0) firstIn = i;
        }
        if (o.clip !== false && firstIn >= 0) {   // a curve leaving the plot area is cut there, not drawn flat along its edge
          for (let i = 0; i < nn; i++) {
            if (inside[i]) { last = i; continue; }
            const src = last >= 0 ? last : firstIn; a[i * 3] = a[src * 3]; a[i * 3 + 1] = a[src * 3 + 1];
          }
        }
        const frac = Math.max(0.0001, Math.min(1, draw(c))); const cnt = Math.max(2, Math.floor(nn * frac));
        geo.setPositions(a); geo.instanceCount = cnt - 1; mat.opacity = (o.opacity ?? 1) * alpha; if (o.dashed) line.computeLineDistances();
        return;
      }
      for (let i = 0; i < nn; i++) {
        if (pts) { a[i * 3] = pts[i][0](c); a[i * 3 + 1] = pts[i][1](c); a[i * 3 + 2] = pts[i][2](c); }
        else { cc.u = u0 + (u1 - u0) * (i / (nn - 1)); a[i * 3] = fx(cc); a[i * 3 + 1] = fy(cc); a[i * 3 + 2] = fz(cc); }
      }
      const frac = Math.max(0.0001, Math.min(1, draw(c))); const cnt = Math.max(2, Math.floor(nn * frac));
      // Always upload the full path (same buffer size every frame) and limit what is drawn: re-uploading a growing array leaves a stale GPU buffer.
      geo.setPositions(a); geo.instanceCount = cnt - 1; mat.opacity = (o.opacity ?? 1) * alpha;
      if (o.dashed) line.computeLineDistances();
    };
    scope.lineMats.push(mat);
    return { node: line, update, mat };
  }

  makeArrow(o, look, scope) {
    const g = new THREE.Group(); const col = this.color(o.color ?? 'accent', look);
    const m = () => this.makeMaterial({ color: o.color ?? 'accent', emissive: o.color ?? 'accent', emissiveIntensity: o.glow ?? 0.6, roughness: 0.35 }, look, scope);
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 24), m()); const head = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 32), m());
    g.add(shaft, head);
    const from = (o.from || [0, 0, 0]).map((v) => numeric(v, this.warn)), to = (o.to || [0, 1, 0]).map((v) => numeric(v, this.warn));
    const thick = numeric(o.thickness ?? 0.04, this.warn); const up = new THREE.Vector3(0, 1, 0);
    const update = (c) => {
      const a = new THREE.Vector3(from[0](c), from[1](c), from[2](c)), b = new THREE.Vector3(to[0](c), to[1](c), to[2](c));
      const dir = b.clone().sub(a); const len = dir.length();
      if (len < 1e-5) { g.visible = false; return; }
      const th = thick(c); const headLen = Math.min(len * 0.45, th * 5), headR = th * 2.4, shaftLen = Math.max(len - headLen, 1e-4);
      dir.normalize(); const q = new THREE.Quaternion().setFromUnitVectors(up, dir);
      shaft.scale.set(th, shaftLen, th); shaft.position.copy(a).addScaledVector(dir, shaftLen / 2); shaft.quaternion.copy(q);
      head.scale.set(headR, headLen, headR); head.position.copy(a).addScaledVector(dir, shaftLen + headLen / 2); head.quaternion.copy(q);
    };
    g.userData.noTransform = true;
    return { node: g, update };
  }

  makeSurface(o, look, scope) {
    const [nu, nv] = o.resolution || [64, 64]; const [u0, u1] = o.uRange || [-1, 1], [v0, v1] = o.vRange || [-1, 1];
    const fx = numeric(o.x ?? 'u', this.warn), fy = numeric(o.y ?? '0', this.warn), fz = numeric(o.z ?? 'v', this.warn);
    const geo = new THREE.PlaneGeometry(1, 1, nu, nv); const posAttr = geo.attributes.position;
    const mesh = new THREE.Mesh(geo, this.makeMaterial({ doubleSided: true, ...(typeof o.material === 'string' ? { preset: o.material } : o.material || {}) }, look, scope));
    if (o.wireframe) { const w = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: this.color(o.wireColor ?? 'ink', look), wireframe: true, transparent: true, opacity: 0.25 })); mesh.add(w); }
    const update = (c) => {
      const cc = { ...c };
      for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
        cc.u = u0 + (u1 - u0) * (i / nu); cc.v = v0 + (v1 - v0) * (j / nv);
        posAttr.setXYZ(j * (nu + 1) + i, fx(cc), fy(cc), fz(cc));
      }
      posAttr.needsUpdate = true; geo.computeVertexNormals(); geo.computeBoundingSphere();
    };
    return { node: mesh, update };
  }

  makeParticles(o, look, scope) {
    const n = Math.min(o.count ?? 200, 4000); const fx = numeric(o.x ?? '0', this.warn), fy = numeric(o.y ?? '0', this.warn), fz = numeric(o.z ?? '0', this.warn);
    const rad = numeric(o.radius ?? 0.05, this.warn);
    const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 16, 12), this.makeMaterial(o.material ?? { color: o.color ?? 'primary', emissive: o.color ?? 'primary', emissiveIntensity: 0.7, roughness: 0.6 }, look, scope), n);
    mesh.frustumCulled = false; const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
    const update = (c) => {
      const cc = { ...c, n };
      const raw = mesh.userData.raw || (mesh.userData.raw = new Float32Array(n * 4));
      for (let i = 0; i < n; i++) { cc.i = i; cc.f = i / Math.max(1, n - 1); const r = rad(cc); p.set(fx(cc), fy(cc), fz(cc)); raw.set([p.x, p.y, p.z, r], i * 4); s.set(r, r, r); m4.compose(p, q, s); mesh.setMatrixAt(i, m4); }
      mesh.instanceMatrix.needsUpdate = true;
    };
    mesh.userData.capField = n >= 30;
    if (n >= 100 && !o.material && mesh.material.emissiveIntensity !== undefined) mesh.material.emissiveIntensity *= 0.5;   // a big field glows softly: hundreds of bloom halos add up to haze   // a field of many dots (stars, dust, a crowd of molecules) is size-capped on screen every frame
    return { node: mesh, update };
  }

  // Explainer kit: dots travelling along a path (blood, current, fuel, data), optionally inside a translucent pipe.
  makeFlow(o, look, scope) {
    const raw = Array.isArray(o.points) ? o.points : [];
    const pts = raw.filter((p) => Array.isArray(p) && p.length === 3 && p.every((v) => Number.isFinite(Number(v)))).map((p) => new THREE.Vector3(...p.map(Number)));
    if (pts.length < 2) { this.warn('flow needs `points`: at least 2 [x,y,z] numbers'); return { node: new THREE.Group(), update: () => {} }; }
    const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
    const n = Math.min(Math.max(1, Math.floor(o.count ?? 40)), 600); const speed = numeric(o.speed ?? 0.25, this.warn); const size = Number(o.size ?? 0.06); const spread = Number(o.spread ?? 0.0);
    const g = new THREE.Group();
    if (o.pipe) {
      const r = typeof o.pipe === 'number' ? o.pipe : Math.max(spread * 1.6, size * 3);
      g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(24, pts.length * 24), r, 16, false), this.makeMaterial({ color: o.pipeColor ?? 'muted', opacity: 0.22, roughness: 0.2, doubleSided: true }, look, scope)));
    }
    const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 10), this.makeMaterial(o.material ?? { color: o.color ?? 'primary', emissive: o.color ?? 'primary', emissiveIntensity: 0.8, roughness: 0.5 }, look, scope), n);
    mesh.frustumCulled = false; g.add(mesh);
    const hash = (k) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
    const off = Array.from({ length: n }, (_, i) => [(hash(i) - 0.5) * 2 * spread, (hash(i + 101) - 0.5) * 2 * spread, (hash(i + 202) - 0.5) * 2 * spread]);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(size, size, size), p = new THREE.Vector3();
    const update = (c) => {
      const base = speed(c) * c.t;
      for (let i = 0; i < n; i++) {
        let u = i / n + base; u = o.loop === false ? Math.min(1, Math.max(0, u)) : u - Math.floor(u);
        curve.getPointAt(u, p); p.x += off[i][0]; p.y += off[i][1]; p.z += off[i][2];
        m4.compose(p, q, s); mesh.setMatrixAt(i, m4);
      }
      mesh.instanceMatrix.needsUpdate = true;
    };
    return { node: g, update };
  }

  makeVectorField(o, look, scope) {
    const [nx, ny, nz] = o.grid || [5, 5, 1]; const [[x0, x1], [y0, y1], [z0, z1]] = o.bounds || [[-2, 2], [-2, 2], [0, 0]];
    const fx = numeric(o.vx ?? '0', this.warn), fy = numeric(o.vy ?? '0', this.warn), fz = numeric(o.vz ?? '0', this.warn);
    const scale = numeric(o.scale ?? 0.4, this.warn); const n = nx * ny * nz;
    const geo = new THREE.ConeGeometry(0.06, 0.3, 14); geo.translate(0, 0.15, 0);
    const mesh = new THREE.InstancedMesh(geo, this.makeMaterial(o.material ?? { color: o.color ?? 'primary', emissive: o.color ?? 'primary', emissiveIntensity: 0.9, roughness: 0.4 }, look, scope), n);
    mesh.frustumCulled = false; const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), d = new THREE.Vector3();
    const update = (c) => {
      const cc = { ...c }; let k = 0;
      for (let a = 0; a < nx; a++) for (let b = 0; b < ny; b++) for (let e = 0; e < nz; e++) {
        cc.x = nx > 1 ? x0 + (x1 - x0) * a / (nx - 1) : x0; cc.y = ny > 1 ? y0 + (y1 - y0) * b / (ny - 1) : y0; cc.z = nz > 1 ? z0 + (z1 - z0) * e / (nz - 1) : z0;
        d.set(fx(cc), fy(cc), fz(cc)); const len = d.length(); p.set(cc.x, cc.y, cc.z);
        if (len < 1e-6) s.set(0, 0, 0); else { d.normalize(); q.setFromUnitVectors(up, d); const m = Math.min(len * scale(c), 1.6); s.set(1, m * 3, 1); }
        m4.compose(p, q, s); mesh.setMatrixAt(k++, m4);
      }
      mesh.instanceMatrix.needsUpdate = true;
    };
    return { node: mesh, update };
  }

  // Screen rectangle (window pixels) covered by the narrator's portrait, or null when there is none or it is not a photo.
  narratorRect() {
    if (!this.narrator || this.narrator.kind !== 'photo') return null;
    const F = this.narrator.photo.frame, W = this.win.width, H = this.win.height, side = this.narrator.side || this.layout.narrator.side;
    const ph = F.heightFrac * H, pw = (this.narrator.photo.crop.x1 - this.narrator.photo.crop.x0) / (this.narrator.photo.crop.y1 - this.narrator.photo.crop.y0) * ph, y1 = H - F.bottomFrac * H;
    const x0 = side === 'left' ? F.marginFrac * W : W - F.marginFrac * W - pw;
    return { x0, x1: x0 + pw, y0: y1 - ph, y1, side };
  }

  // Photo narrator: a framed portrait pinned to a corner of the picture, flat to the screen.
  placePhoto(pn, cam) {
    const slot = this.layout.narrator, F = this.narrator.photo.frame, d = this.narrator.distance ?? 2.4;
    const visH = 2 * d * Math.tan(cam.fov * DEG / 2), visW = visH * (this.win.width / this.win.height), sc = F.heightFrac * visH;
    const sign = (this.narrator.side || slot.side) === 'left' ? -1 : 1;
    const x = sign * (visW / 2 - F.marginFrac * visW - (pn.aspect * sc) / 2), y = -visH / 2 + F.bottomFrac * visH + sc / 2;
    pn.group.position.copy(cam.position).add(new THREE.Vector3(x, y, -d).applyQuaternion(cam.quaternion));
    pn.group.quaternion.copy(cam.quaternion); pn.group.scale.setScalar(sc); pn.group.updateMatrixWorld(true);
  }

  // Narrator layer: keeps the character at a fixed place on screen whatever the camera does. The layout's `narrator` slot gives the
  // side, the share of the window height the visible part (hips up) fills, and where the hips sit relative to the bottom edge.
  // Named labels stay readable and in the picture whatever the camera does: one too small on screen is scaled up (it grows
  // upwards, so it stays on what it names) and one running off an edge of the window is slid back inside. Applied every
  // frame after the camera is placed; positions and scales are rebuilt every frame, so nothing accumulates.
  // One caption per thing: a label saying what another object's label already says is hidden (repeats inside one teaching
  // piece, like "1/2" on both halves, are meant and stay); a designer label or tag on a piece that labels itself is hidden;
  // several labels pinned to one object show only the newest. Fixed labels (numbers on a scale or a board) are never touched.
  dedupeLabels(S) {
    const labs = [];
    S.root.traverse((n) => { if (n.userData.kind !== 'label' || !n.visible || n.userData.fixed) return; for (let q = n.parent; q && q !== S.root; q = q.parent) if (!q.visible) return; labs.push(n); });
    const norm = (x) => String(x || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim().split(' ').filter((w) => !['a', 'an', 'the'].includes(w)).map((w) => (w.length > 3 && /[^s]s$/.test(w) ? w.slice(0, -1) : w)).join(' ');   // "An apple" = "Apples"; "Carbon" and "Carbon dioxide" stay different
    const top = (n) => { let q = n; while (q.parent && q.parent !== S.root) q = q.parent; return q; };
    const selfLabelled = new Map(), isSelf = (g) => { if (!selfLabelled.has(g)) { let has = false; g.traverse((m) => { if (m !== g && m.userData.kind === 'label') has = true; }); selfLabelled.set(g, has); } return selfLabelled.get(g); };
    labs.sort((a, b) => (a.userData.appearAt ?? 0) - (b.userData.appearAt ?? 0));
    const orphan = new Set((S.ctxScope.pins || []).filter((p) => !p.index[p.o.pin]).map((p) => p.node)), newestPin = new Map();
    for (const n of labs) if (n.userData.pinTarget) newestPin.set(n.userData.pinTarget, n);
    const seen = [];
    for (const n of labs) {
      const tx = norm(n.userData.labelText), owner = top(n), pin = n.userData.pinTarget;
      let hide = !!tx && seen.some((s) => s.owner !== owner && s.tx === tx);
      if (pin && newestPin.get(pin) !== n) hide = true;
      if (pin && orphan.has(n)) hide = true;   // names nothing in the picture (warned when pinned): a stray word in mid-air would mislead
      if (pin && owner === n) { const tg = S.objIndex[pin]; if (tg && tg.userData.kind === 'group' && tg !== n && isSelf(tg)) hide = true; }
      if (hide) { n.visible = false; continue; }
      if (tx) seen.push({ tx, owner });
    }
    S.shownLabelTexts = new Set(seen.map((x) => x.tx));
  }

  fitLabels(S, cam) {
    const minShare = this.cfg.renderer.labelMinShare ?? 0.054, maxGrow = 3.2;   // words at least ~2.7% of the frame height: readable on a phone
    const full = !(this.layout.overlayAnchors && this.win.height < this.cfg.canvas.height);
    const minShareW = full ? minShare : Math.max(minShare, 0.04 * this.cfg.canvas.height / this.win.height);   // in a window layout, at least 4% of the whole phone screen
    const xLim = 0.94, yTop = full ? 0.76 : 0.92, yBot = full ? -0.44 : -0.92;   // the full-screen layout keeps its header and caption bands
    const box = new THREE.Box3(), v = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3();
    right.setFromMatrixColumn(cam.matrixWorld, 0); up.setFromMatrixColumn(cam.matrixWorld, 1);
    const tanV = Math.tan(cam.fov * DEG / 2), tanH = tanV * cam.aspect;
    const ndc = () => {
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, zc = 0;
      for (let i = 0; i < 8; i++) {
        v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z);
        const zv = -v.clone().applyMatrix4(cam.matrixWorldInverse).z; if (zv <= 0.05) return null; zc += zv / 8;
        v.project(cam); x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y);
      }
      return { x0, x1, y0, y1, z: zc };
    };
    S.root.traverse((n) => {
      if (n.userData.kind !== 'label' || n.userData.fixed || !n.visible) return;   // every movable label stays inside the picture; only named or pinned ones also grow
      if (n.parent && n.parent !== S.root && !n.userData.autosize) return;   // words that are part of an object (a price on a sign, a number on a scale) stay on it
      for (let q = n.parent; q && q !== S.root; q = q.parent) if (!q.visible) return;
      n.updateMatrixWorld(true); box.setFromObject(n); if (box.isEmpty()) return;
      let r = ndc(); if (!r) return;
      const share = (r.y1 - r.y0) / 2 * 0.72;   // the words are about 72% of the tag's height
      if (n.userData.autosize && share > 1e-4 && share < minShareW) {
        const k = Math.min(maxGrow, minShareW / share), hW = box.max.y - box.min.y;
        n.scale.multiplyScalar(k); n.position.y += (k - 1) * hW / 2;
        n.updateMatrixWorld(true); box.setFromObject(n); r = ndc(); if (!r) return;
      }
      if (r.x1 - r.x0 > 2 * xLim * 0.96) {   // wider than the picture: shrink to fit (a long tag cut at the edge reads worse than a smaller one)
        const k = (2 * xLim * 0.96) / (r.x1 - r.x0); n.scale.multiplyScalar(k);
        n.updateMatrixWorld(true); box.setFromObject(n); r = ndc(); if (!r) return;
      }
      let dx = 0, dy = 0;
      if (r.x1 - r.x0 < 2 * xLim) { if (r.x0 < -xLim) dx = -xLim - r.x0; else if (r.x1 > xLim) dx = xLim - r.x1; }
      if (r.y1 - r.y0 < yTop - yBot) { if (r.y1 > yTop) dy = yTop - r.y1; else if (r.y0 < yBot) dy = yBot - r.y0; }
      if (dx || dy) {   // slide in the camera's own plane at the label's depth
        const world = n.parent ? n.parent.matrixWorld.clone().invert() : null;
        const shift = right.clone().multiplyScalar(dx * r.z * tanH).add(up.clone().multiplyScalar(dy * r.z * tanV));
        const p = n.getWorldPosition(new THREE.Vector3()).add(shift); if (world) p.applyMatrix4(world); n.position.copy(p);
      }
    });
    // Labels never sit on each other: a label that collides with one already placed slides the short way out (sideways when
    // they barely touch, else above it, or below when above would leave the picture).
    const labs = [];
    S.root.traverse((n) => {
      if (n.userData.kind !== 'label' || !n.visible || (n.userData.alpha ?? 1) < 0.3) return;
      for (let q = n.parent; q && q !== S.root; q = q.parent) if (!q.visible) return;
      n.updateMatrixWorld(true); box.setFromObject(n); if (box.isEmpty()) return; const r = ndc(); if (r) labs.push({ n, r });
    });
    labs.sort((a, b) => a.r.y0 - b.r.y0);   // from the bottom up: labels usually sit above what they name, so the stack grows upwards
    const slide = (L, dx, dy) => {
      const n = L.n, world = n.parent ? n.parent.matrixWorld.clone().invert() : null;
      const p = n.getWorldPosition(new THREE.Vector3()).add(right.clone().multiplyScalar(dx * L.r.z * tanH)).add(up.clone().multiplyScalar(dy * L.r.z * tanV));
      if (world) p.applyMatrix4(world); n.position.copy(p); n.updateMatrixWorld(true);
      L.r = { ...L.r, x0: L.r.x0 + dx, x1: L.r.x1 + dx, y0: L.r.y0 + dy, y1: L.r.y1 + dy };
    };
    // Labels never cover each other or an object: each moves to the nearest free spot (up first, then sideways, then down),
    // keeping last frame's choice while it stays free so it does not flicker. Big set pieces (ground, a wall, a table filling
    // the frame) and the piece a label belongs to are not obstacles. A label moved off what it names gets a leader line.
    const stays = (n) => n.userData.fixed || (n.parent && n.parent !== S.root && !n.userData.autosize);   // a dial's numbers, a price printed on a sign
    const pad = 0.012, placed = labs.filter((L) => stays(L.n));   // fixed labels (a dial's numbers) stay put; the others move around them
    const skip = new Set(['label', 'particles', 'light', 'glow', 'curve', 'flow', 'vectorfield']), obst = [];
    const addObst = (n, depth) => {   // a group (a teaching piece: rows of mangoes, a tray, plates) counts item by item, so its own labels keep off its things
      if (!n.userData.kind || skip.has(n.userData.kind) || n.userData.background || n.userData.helper || !n.visible) return;
      const parts = n.children.filter((c) => c.userData.kind && !skip.has(c.userData.kind));
      if (depth < 3 && (n.userData.kind === 'group' || n.userData.kit) && parts.length > 1) { for (const c of parts) addObst(c, depth + 1); return; }
      n.updateMatrixWorld(true); box.setFromObject(n); if (box.isEmpty()) return;
      { const sz = box.getSize(new THREE.Vector3()); if (sz.y < 0.2 * Math.max(sz.x, sz.z)) return; }   // a flat surface (a board, tray, mat, table top) is where words may sit; only things standing up are in the way
      const r = ndc(); if (!r) return;
      const w = Math.min(r.x1, 1) - Math.max(r.x0, -1), h = Math.min(r.y1, 1) - Math.max(r.y0, -1);
      if (w <= 0 || h <= 0 || w * h > 0.35 * 4) return; obst.push({ n, r });
    };
    for (const n of S.root.children) addObst(n, 0);
    const related = (a, b) => { for (let q = a; q; q = q.parent) if (q === b) return true; for (let q = b; q; q = q.parent) if (q === a) return true; return false; };
    const hit = (a, b) => Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > -pad && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > -pad;
    const inside = (a) => a.x0 >= -xLim - 1e-3 && a.x1 <= xLim + 1e-3 && a.y0 >= yBot - 1e-3 && a.y1 <= yTop + 1e-3;
    const pinOf = new Map((S.ctxScope.pins || []).map((p) => [p.node, p.index[p.o.pin]]));
    const free = (L, r) => inside(r) && !placed.some((Q) => hit(r, Q.r)) && !obst.some((O) => { for (let q = L.n.parent; q; q = q.parent) if (q === O.n) return false; const t = pinOf.get(L.n); if (t && related(t, O.n)) return false; return hit(r, O.r); });   // the thing a label names is not in its way
    const shifted = (r, dx, dy) => ({ ...r, x0: r.x0 + dx, x1: r.x1 + dx, y0: r.y0 + dy, y1: r.y1 + dy });
    for (const L of labs) {
      if (stays(L.n)) { continue; }
      const home = { ...L.r };
      if (!free(L, L.r)) {
        const tries = [], last = L.n.userData.lastOff; if (last) tries.push(last);
        for (let k = 1; k <= 12; k++) { const d = 0.035 * k; tries.push([0, d], [-d, 0], [d, 0], [-d, d], [d, d], [0, -d], [-d, -d], [d, -d]); }
        const freeOfLabels = (r) => inside(r) && !placed.some((Q) => hit(r, Q.r));
        const cover = (r) => obst.reduce((a, O) => { for (let q = L.n.parent; q; q = q.parent) if (q === O.n) return a; const t = pinOf.get(L.n); if (t && related(t, O.n)) return a; return a + Math.max(0, Math.min(r.x1, O.r.x1) - Math.max(r.x0, O.r.x0)) * Math.max(0, Math.min(r.y1, O.r.y1) - Math.max(r.y0, O.r.y0)); }, 0);
        let got = tries.find(([dx, dy]) => free(L, shifted(L.r, dx, dy)));
        if (!got) {   // nowhere fully free: of the spots clear of other labels, the one that hides least of the things (near home on a tie)
          let best = null, bc = cover(L.r) - 1e-6;
          for (const tr of tries) { const r = shifted(L.r, tr[0], tr[1]); if (!freeOfLabels(r)) continue; const c = cover(r); if (c < bc - 1e-4) { bc = c; best = tr; } }
          got = best || (freeOfLabels(L.r) ? [0, 0] : tries.find(([dx, dy]) => freeOfLabels(shifted(L.r, dx, dy))));
        }
        if (got) { slide(L, got[0], got[1]); L.n.userData.lastOff = got; }
        else {   // nowhere fully free: at least clear the other labels, as before
          L.n.userData.lastOff = null;
          for (let guard = 0; guard < 8; guard++) {
            const P = placed.find((Q) => Math.min(L.r.x1, Q.r.x1) - Math.max(L.r.x0, Q.r.x0) > 0 && Math.min(L.r.y1, Q.r.y1) - Math.max(L.r.y0, Q.r.y0) > 0);
            if (!P) break;
            const ox = Math.min(L.r.x1, P.r.x1) - Math.max(L.r.x0, P.r.x0), oy = Math.min(L.r.y1, P.r.y1) - Math.max(L.r.y0, P.r.y0);
            if (ox < 0.35 * (L.r.x1 - L.r.x0) && ox < oy) slide(L, (L.r.x0 + L.r.x1 < P.r.x0 + P.r.x1 ? -1 : 1) * (ox + pad), 0);
            else { let dy = P.r.y1 - L.r.y0 + pad; if (L.r.y1 + dy > yTop) dy = -(L.r.y1 - P.r.y0 + pad); slide(L, 0, dy); }
          }
          const ar = Math.max(1e-6, (L.r.x1 - L.r.x0) * (L.r.y1 - L.r.y0));
          if (L.n.parent === S.root && placed.some((Q) => Math.max(0, Math.min(L.r.x1, Q.r.x1) - Math.max(L.r.x0, Q.r.x0)) * Math.max(0, Math.min(L.r.y1, Q.r.y1) - Math.max(L.r.y0, Q.r.y0)) > 0.3 * ar)) {   // a free-standing label still printed over another: unreadable, so it is left out (a teaching piece lays out its own labels)
            L.n.visible = false; if (L.n.userData.leaderLine) L.n.userData.leaderLine.visible = false;
            this.warn(`label "${L.n.userData.labelText ?? L.n.name}" left out: no room beside the other labels`); continue;
          }
        }
      } else L.n.userData.lastOff = null;
      placed.push(L);
      this.leader(S, L.n, pinOf.get(L.n), Math.hypot((L.r.x0 + L.r.x1 - home.x0 - home.x1) / 2, (L.r.y0 + L.r.y1 - home.y0 - home.y1) / 2) > 0.05);
    }
    for (const L of labs) if (L.n.userData.fixed && L.n.userData.leaderLine) L.n.userData.leaderLine.visible = false;
  }

  // A field of many glowing dots must not merge into one white mass when the camera comes close: each dot is at most
  // `particleMaxDot` of the picture height across, and all of them together cover at most `particleMaxCover` of the picture
  // (bloom adds a halo to each). Applied after the camera is placed, from the radii the frame's update just computed.
  capParticles(S, cam) {
    const maxDot = this.cfg.renderer.particleMaxDot ?? 0.014, maxCover = this.cfg.renderer.particleMaxCover ?? 0.03;
    const tanV = Math.tan(cam.fov * DEG / 2), tanH = tanV * cam.aspect, v = new THREE.Vector3(), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    S.root.traverse((m) => {
      if (!m.isInstancedMesh || !m.userData.capField || !m.userData.raw || !m.visible) return;
      const raw = m.userData.raw, n = m.count, ry = new Float32Array(n); let cover = 0;
      m.updateMatrixWorld(true); const scale = m.matrixWorld.getMaxScaleOnAxis();
      for (let i = 0; i < n; i++) {
        v.set(raw[i * 4], raw[i * 4 + 1], raw[i * 4 + 2]).applyMatrix4(m.matrixWorld).applyMatrix4(cam.matrixWorldInverse);
        const d = -v.z; if (d <= 0.05) { ry[i] = 0; continue; }
        ry[i] = raw[i * 4 + 3] * scale / (d * tanV); cover += Math.PI * ry[i] * ry[i] * (tanV / tanH) / 4;
      }
      const kAll = cover > maxCover ? Math.sqrt(maxCover / cover) : 1;
      let changed = false;
      for (let i = 0; i < n; i++) {
        const r = raw[i * 4 + 3]; if (!(r > 0) || !ry[i]) continue;
        const k = Math.min(kAll, ry[i] > maxDot ? maxDot / ry[i] : 1);   // ry is the radius in half-heights, so the diameter's share of the height is ry
        if (k >= 0.999) continue;
        s.setScalar(r * k); v.set(raw[i * 4], raw[i * 4 + 1], raw[i * 4 + 2]); m4.compose(v, q, s); m.setMatrixAt(i, m4); changed = true;
      }
      if (changed) m.instanceMatrix.needsUpdate = true;
    });
    // a glow (additive sprite) bigger than half the picture is a veil over everything: keep it faint
    S.root.traverse((g) => {
      if (!g.userData.isSprite || !g.visible || !g.material) return;
      v.setFromMatrixPosition(g.matrixWorld).applyMatrix4(cam.matrixWorldInverse); const d = -v.z; if (d <= 0.05) return;
      const hShare = g.scale.y / (2 * d * tanV);   // the sprite's height as a share of the picture's
      if (hShare > 0.5) g.material.opacity = Math.min(g.material.opacity, 0.12 / hShare);
    });
  }

  // Shader extras on a standard material, kept in userData so a cloned material can be decorated again: `wear` [colour, shine,
  // bump] (surface imperfections in world space, scaled to real metres) and `rim` {color, k} (an edge light).
  decorate(mat, add) {
    if (!mat || !(mat.isMeshStandardMaterial)) return;
    Object.assign(mat.userData, add.wear ? { wear: add.wear, wearUpm: add.upm || 1 } : {}, add.rim ? { rim: add.rim } : {});
    const w = mat.userData.wear, r = mat.userData.rim; if (!w && !r) return;
    // a shader the material already has (an animal's coat, living tissue) runs first; ours is added on top
    const base = THREE.Material.prototype.onBeforeCompile, prev = mat.onBeforeCompile !== base && !mat.userData.decorated ? mat.onBeforeCompile : null;
    const prevKey = prev ? mat.customProgramCacheKey.bind(mat) : () => ''; mat.userData.decorated = true;
    (this.decoPrev ||= new WeakMap()).set(mat, prev ? { fn: prev, key: prevKey } : null);   // so a clone can be rebuilt on the original shader
    const U = { uWear: { value: new THREE.Vector3(...(w || [0, 0, 0])) }, uWearF: { value: 1 / (mat.userData.wearUpm || 1) },
      uRimC: { value: new THREE.Color(r ? r.color : '#ffffff') }, uRimK: { value: r ? r.k : 0 } };
    mat.onBeforeCompile = (sh, rr) => {
      if (prev) prev.call(mat, sh, rr);
      Object.assign(sh.uniforms, U);
      sh.vertexShader = 'varying vec3 vWPos;\n' + sh.vertexShader.replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
 { vec4 wp4 = vec4(transformed, 1.0);
 #ifdef USE_INSTANCING
 wp4 = instanceMatrix * wp4;
 #endif
 vWPos = (modelMatrix * wp4).xyz; }`);
      sh.fragmentShader = `uniform vec3 uWear; uniform float uWearF; uniform vec3 uRimC; uniform float uRimK; varying vec3 vWPos;
 float wHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float wNoise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
   return mix(mix(mix(wHash(i), wHash(i + vec3(1,0,0)), f.x), mix(wHash(i + vec3(0,1,0)), wHash(i + vec3(1,1,0)), f.x), f.y),
              mix(mix(wHash(i + vec3(0,0,1)), wHash(i + vec3(1,0,1)), f.x), mix(wHash(i + vec3(0,1,1)), wHash(i + vec3(1,1,1)), f.x), f.y), f.z); }
 float wFbm(vec3 p) { return 0.55 * wNoise(p) + 0.3 * wNoise(p * 2.13 + 3.1) + 0.15 * wNoise(p * 4.37 + 7.7); }
` + sh.fragmentShader
        .replace('#include <color_fragment>', `#include <color_fragment>
 vec3 wP = vWPos * uWearF; diffuseColor.rgb *= 1.0 + uWear.x * 2.0 * (wFbm(wP * 7.0) - 0.5);`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
 roughnessFactor = clamp(roughnessFactor + uWear.y * 2.0 * (wFbm(wP * 13.0 + 5.0) - 0.5) * (0.6 + 0.8 * wNoise(wP * 2.0)), 0.03, 1.0);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
 if (uWear.z > 0.0) {   // fine bumps (derivative bump mapping), faded out where they would be smaller than a pixel
   vec3 bp = wP * 160.0; float bh = wFbm(bp), fw = length(fwidth(bp)); float bk = uWear.z * 0.005 / max(1e-4, uWearF) * (1.0 - smoothstep(0.4, 1.2, fw));
   vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition); float dhx = dFdx(bh), dhy = dFdy(bh);
   vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx); float det = dot(dpx, r1);
   normal = normalize(abs(det) * normal - bk * sign(det) * (dhx * r1 + dhy * r2));   // tilt ~ uWear.z * 0.8 at most
 }`)
        .replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, uRimC * max(1.0, dot(outgoingLight, vec3(0.33))), uRimK * pow(1.0 - clamp(abs(dot(normal, normalize(vViewPosition))), 0.0, 1.0), 3.0));
 #include <opaque_fragment>`);
    };
    mat.customProgramCacheKey = () => `${prevKey()}|deco${w ? 1 : 0}${r ? 1 : 0}`;
    mat.needsUpdate = true;
  }

  // A soft edge light on a subject that blends into its background: light edges over a darker surround, shaded edges over a
  // light one, as a film's backlight or a studio's edge shading separates a subject; unlike a drawn outline it stays photographic.
  addRim(n, darkBg) {
    n.traverse((m) => {
      if (!m.isMesh || m.userData.helper || m.userData.sharp) return;
      m.material = [].concat(m.material).map((mt) => { if (!mt || !mt.isMeshStandardMaterial) return mt; const c = mt.clone(), base = THREE.Material.prototype.onBeforeCompile;
        const orig = mt.userData.decorated ? this.decoPrev?.get(mt) : (mt.onBeforeCompile !== base ? { fn: mt.onBeforeCompile, key: mt.customProgramCacheKey.bind(mt) } : null);
        c.userData.decorated = false; if (orig) { c.onBeforeCompile = orig.fn; c.customProgramCacheKey = orig.key; } this.decorate(c, { rim: darkBg ? { color: '#fff3dc', k: 0.75 } : { color: '#20242e', k: 0.5 } }); return c; });
      if (m.material.length === 1) m.material = m.material[0];
    });
  }

  // Faint subjects: a white egg on pale water, a green frog on green grass, a grey rock on grey ground blend into the picture
  // (the reviewer's "faint / hard to see" complaints). The first frame each subject is on screen, a small probe render
  // measures its colour against the ring of picture around it; when the two are too close, the subject gets a thin outline
  // in the colour that contrasts with its surroundings (dark on light, light on dark), as an illustrator would draw it. An
  // object's own `outline: true|false` forces or forbids it; the scene's `outlines: false` turns the check off.
  outlineFaint(S, cam) {
    const C = S.contrast || (S.contrast = { done: new Set(), spec: new Map(S.ctxScope.dyn.filter((r) => r.o).map((r) => [r.node, r.o])) });
    const skip = new Set(['particles', 'light', 'glow', 'curve', 'flow', 'vectorfield', 'label', 'atmosphere', 'water', 'plane', 'surface', 'image', 'actor', 'presenter']);
    const shown = (n) => { for (let q = n; q; q = q.parent) if (!q.visible) return false; return true; };
    const W = this.W, H = this.H, v = new THREE.Vector3(), b = new THREE.Box3(), todo = [];
    for (const n of S.root.children) {
      if (C.done.has(n) || !n.userData.kind || skip.has(n.userData.kind) || n.userData.background || n.userData.helper || !shown(n) || (n.userData.alpha ?? 1) < 0.9) continue;
      const o = C.spec.get(n) || {};
      if (o.outline === false) { C.done.add(n); continue; }
      b.setFromObject(n); if (b.isEmpty()) continue;
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, ok = true;
      for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); if (v.z > 1) ok = false; x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); }
      const area = (x1 - x0) * (y1 - y0) / 4;
      if (!ok || x1 < -1 || x0 > 1 || y1 < -1 || y0 > 1 || area < 0.002) continue;   // off screen or not drawn yet: try again on a later frame
      C.done.add(n);
      if (o.outline === true) { this.addOutline(n, '#10131c'); continue; }
      if (area > 0.5) continue;   // the whole picture: there is no "around" to stand out from
      todo.push(n);
    }
    if (!todo.length) return;
    const pw = 96, ph = Math.round(96 * H / W);
    const rt = this.probeRT || (this.probeRT = new THREE.WebGLRenderTarget(pw, ph)), px = new Uint8Array(pw * ph * 4), mk = new Uint8Array(pw * ph * 4);
    const r0 = this.renderer.getRenderTarget(), toS = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);
    const cc = this.renderer.getClearColor(new THREE.Color()), ca = this.renderer.getClearAlpha();
    this.renderer.setRenderTarget(rt); this.renderer.render(S.scene, cam); this.renderer.readRenderTargetPixels(rt, 0, 0, pw, ph, px);
    const white = this.maskMat || (this.maskMat = new THREE.MeshBasicMaterial({ color: 0xffffff }));
    for (const n of todo) {
      const mine = new Set(); n.traverse((q) => mine.add(q));
      const hidden = []; S.scene.traverse((q) => { if ((q.isMesh || q.isLine || q.isPoints || q.isSprite) && q.visible && !mine.has(q)) { q.visible = false; hidden.push(q); } });
      const bg = S.scene.background, ov = S.scene.overrideMaterial; S.scene.background = null; S.scene.overrideMaterial = white;
      this.renderer.setClearColor(0x000000, 1); this.renderer.clear();
      this.renderer.render(S.scene, cam); this.renderer.readRenderTargetPixels(rt, 0, 0, pw, ph, mk);
      S.scene.background = bg; S.scene.overrideMaterial = ov; for (const q of hidden) q.visible = true;
      let mx0 = pw, my0 = ph, mx1 = -1, my1 = -1, cnt = 0;
      for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) if (mk[(y * pw + x) * 4] > 127) { cnt++; mx0 = Math.min(mx0, x); mx1 = Math.max(mx1, x); my0 = Math.min(my0, y); my1 = Math.max(my1, y); }
      if (cnt < 6) continue;
      const pad = Math.max(2, Math.round(0.3 * Math.max(mx1 - mx0, my1 - my0))), sum = [[0, 0, 0, 0], [0, 0, 0, 0]];
      for (let y = Math.max(0, my0 - pad); y <= Math.min(ph - 1, my1 + pad); y++) for (let x = Math.max(0, mx0 - pad); x <= Math.min(pw - 1, mx1 + pad); x++) {
        const k = (y * pw + x) * 4, s = sum[mk[k] > 127 ? 0 : 1];
        s[0] += toS(px[k] / 255); s[1] += toS(px[k + 1] / 255); s[2] += toS(px[k + 2] / 255); s[3]++;
      }
      if (!sum[1][3]) continue;
      const [a0, a1] = sum.map((s) => [s[0] / s[3], s[1] / s[3], s[2] / s[3]]), L = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
      const dL = Math.abs(L(a0) - L(a1)), dC = Math.hypot(a0[0] - a1[0], a0[1] - a1[1], a0[2] - a1[2]);
      const lc = this.cfg.layoutChecks || {};
      if (dL < (lc.faintLuma ?? 0.07) && dC < (lc.faintColor ?? 0.13)) { this.addRim(n, L(a1) <= 0.45); (S.outlined ||= []).push(n.name || n.userData.kind); }
    }
    this.renderer.setRenderTarget(r0); this.renderer.setClearColor(cc, ca);
  }

  // A thin line around a shape (the back faces, pushed out a few pixels along their normals on screen), riding on each mesh.
  addOutline(n, color) {
    const px = (this.cfg.renderer.outlinePx ?? 3.5) * (this.H / 1920), uPx = { value: new THREE.Vector2(2 * px / this.W, 2 * px / this.H) };
    const meshes = []; n.traverse((m) => { if (m.isMesh && !m.isSkinnedMesh && !m.isInstancedMesh && m.geometry && m.geometry.attributes.normal && !m.userData.helper && !m.userData.sharp && !m.userData.outline) meshes.push(m); });
    for (const m of meshes) {
      const mat = new THREE.MeshBasicMaterial({ color: this.color(color, this.current?.look), side: THREE.BackSide, transparent: true, opacity: 0.92, toneMapped: false });
      mat.onBeforeCompile = (sh) => {
        sh.uniforms.uPx = uPx;
        sh.vertexShader = 'uniform vec2 uPx;\n' + sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
 vec3 nV = normalize(normalMatrix * normal); vec2 d = length(nV.xy) > 1e-4 ? normalize(nV.xy) : vec2(0.0);
 gl_Position.xy += d * uPx * gl_Position.w;`);
      };
      mat.customProgramCacheKey = () => 'outline';
      const o = new THREE.Mesh(m.geometry, mat); o.userData.helper = true; o.userData.outline = true; o.castShadow = false; o.receiveShadow = false; o.renderOrder = m.renderOrder;
      m.add(o);
    }
  }

  // A thin line from a moved label to the object it names (its pin target), drawn over the scene like the label itself.
  leader(S, n, target, on) {
    let line = n.userData.leaderLine;
    if (!on || !target || !target.visible) { if (line) line.visible = false; return; }
    if (!line) {
      const mat = new LineMaterial({ color: this.color('ink', S.look), linewidth: 3, worldUnits: false, transparent: true, opacity: 0.9, depthTest: false });
      mat.resolution.set(this.W, this.H);
      line = new Line2(new LineGeometry(), mat); line.renderOrder = 19; line.userData.helper = true; line.frustumCulled = false; line.userData.sharp = true;
      S.root.add(line); n.userData.leaderLine = line;
    }
    const b = new THREE.Box3().setFromObject(target), a = new THREE.Box3().setFromObject(n);
    if (b.isEmpty() || a.isEmpty()) { line.visible = false; return; }
    const p0 = new THREE.Vector3((a.min.x + a.max.x) / 2, a.min.y, (a.min.z + a.max.z) / 2), p1 = new THREE.Vector3((b.min.x + b.max.x) / 2, b.max.y, (b.min.z + b.max.z) / 2);
    p1.lerp(b.getCenter(new THREE.Vector3()), 0.25);
    line.geometry.setPositions([p0.x, p0.y, p0.z, p1.x, p1.y, p1.z]); line.material.opacity = 0.9 * (n.userData.alpha ?? 1); line.visible = true;
  }

  placeNarrator(node, cam) {
    const slot = this.layout.narrator, nr = this.narrator, d = nr.distance ?? 2.4, bust = 1.25 /* hips to top of head at scale 1 */;
    const visH = 2 * d * Math.tan(cam.fov * DEG / 2), visW = visH * (this.win.width / this.win.height);
    const sc = (slot.heightFrac * visH) / bust, halfW = 0.5 * sc;
    const sign = (nr.side || slot.side) === 'left' ? -1 : 1;
    const x = sign * (visW / 2 - slot.marginFrac * visW - halfW);
    const hipsY = -visH / 2 + slot.bottomFrac * visH;
    const local = new THREE.Vector3(x, hipsY - 0.91 * sc, -d).applyQuaternion(cam.quaternion);
    node.position.copy(cam.position).add(local);
    const yaw = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (nr.yaw_degrees ?? -14) * DEG * -sign, 0));
    node.quaternion.copy(cam.quaternion).multiply(yaw);
    node.scale.set(sc * sign, sc, sc);   // a negative x scale mirrors the character when it stands on the left
    node.updateMatrixWorld(true);
  }

  // ---------- post-processing ----------
  setupComposer(look) {
    const { W, H } = this;
    const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: this.cfg.renderer.msaaSamples });
    const comp = new EffectComposer(this.renderer, rt); comp.setSize(W, H);
    const rp = new RenderPass(null, this.camera); comp.addPass(rp);
    const ao = new GTAOPass(new THREE.Scene(), this.camera, W, H); ao.enabled = false; comp.addPass(ao);
    {   // glows are flat additive squares: in the occlusion pass's depth and normals they are solid quads that darken what lies behind
      const render = ao.render.bind(ao);
      ao.render = (...args) => {
        const hidden = []; ao.scene.traverse((n) => { if (n.isSprite && n.visible) { n.visible = false; hidden.push(n); } });
        try { render(...args); } finally { for (const n of hidden) n.visible = true; }
      };
    }
    // AO is a contact effect: beyond aoMaxDistance (set per frame from the far plane) it is skipped, so the pixel stays
    // unoccluded. Without this, the far sky dome of a photographed environment (hundreds of units away, where depth
    // precision runs out) came out fully occluded, i.e. a black sky, whenever the camera stood back from the subject.
    ao.gtaoMaterial.uniforms.aoMaxDistance = { value: 1e9 };
    ao.gtaoMaterial.fragmentShader = 'uniform float aoMaxDistance;\n' + ao.gtaoMaterial.fragmentShader.replace('vec3 viewPos = getViewPosition(vUv, depth);',
      'vec3 viewPos = getViewPosition(vUv, depth);\n\t\t\tif (-viewPos.z > aoMaxDistance) { discard; return; }');
    if (!ao.gtaoMaterial.fragmentShader.includes('aoMaxDistance) {')) console.warn('GTAO shader changed: far-distance AO cutoff not applied');
    ao.gtaoMaterial.needsUpdate = true;
    // The photographed backdrop (sky dome, projected ground, depth-only earth) stays out of AO: screen-space AO cannot read a
    // dome hundreds of units away (it blackened the sky and the horizon), and the subjects are grounded by real sun shadows.
    { const base = ao._overrideVisibility.bind(ao);
      ao._overrideVisibility = function () { base(); this.scene.traverse((o) => { if (o.userData.background && o.visible) { o.visible = false; this._visibilityCache.push(o); } }); }; }
    // and an invalid AO value (NaN at depth edges far away) must never multiply the picture to black
    ao.blendMaterial.fragmentShader = ao.blendMaterial.fragmentShader.replace('vec4 texel = texture2D( tDiffuse, vUv );',
      'vec4 texel = texture2D( tDiffuse, vUv ); if (any(isnan(texel.rgb)) || any(isinf(texel.rgb))) texel.rgb = vec3(1.0); texel.rgb = clamp(texel.rgb, 0.0, 1.0);');
    ao.blendMaterial.needsUpdate = true;   // ground-truth ambient occlusion: contact darkening where things meet
    const dof = new BokehPass(new THREE.Scene(), this.camera, { focus: 5, aperture: 0.0004, maxblur: 0.006 }); dof.enabled = false; comp.addPass(dof);   // depth of field: real-lens focus on the subject
    // With depth of field on, labels and their leader lines are left out of the scene render (so the lens does not blur the
    // words) and drawn afterwards on top of the blurred picture, as screen text would be. They never hid behind anything anyway.
    const sharp = new RenderPass(null, this.camera); sharp.clear = false; sharp.clearDepth = true; sharp.enabled = false; sharp.needsSwap = false;
    {
      const leaves = (scene, keep) => { const hidden = []; scene.traverse((n) => { if ((n.isMesh || n.isLine || n.isPoints || n.isSprite) && n.visible && !!n.userData.sharp !== keep) { n.visible = false; hidden.push(n); } }); return hidden; };
      const rpRender = rp.render.bind(rp), shRender = sharp.render.bind(sharp);
      const dofRender = dof.render.bind(dof);   // (and out of the lens's depth map, so the scene behind a label blurs normally; grass too: its thin blades are sharp depth
      // steps the lens turns into ringed discs, and the ground right under it has the same depth)
      dof.render = (...args) => { const h = leaves(dof.scene, false); dof.scene.traverse((n) => { if (n.userData.grass && n.visible) { n.visible = false; h.push(n); } }); try { dofRender(...args); } finally { for (const n of h) n.visible = true; } };
      rp.render = (...args) => { if (!dof.enabled || !rp.scene) return rpRender(...args); const h = leaves(rp.scene, false); try { rpRender(...args); } finally { for (const n of h) n.visible = true; } };
      sharp.render = (...args) => {
        const sc = sharp.scene; if (!sc) return; const h = leaves(sc, true), bg = sc.background; sc.background = null;
        try { shRender(...args); } finally { sc.background = bg; for (const n of h) n.visible = true; }
      };
    }
    comp.addPass(sharp);
    comp.addPass(new ShaderPass(SanitizeShader));
    const shafts = new ShaderPass(ShaftsShader); shafts.enabled = false; comp.addPass(shafts);   // light shafts (god rays) from the sun's screen position
    const b = look.post.bloom; const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), b.strength, b.radius, b.threshold); comp.addPass(bloom);
    comp.addPass(new OutputPass());
    const smaa = new SMAAPass(W * this.renderer.getPixelRatio(), H * this.renderer.getPixelRatio()); comp.addPass(smaa);   // clean edges on shader-made detail (fur strands, thin curves) that MSAA cannot reach
    const fin = new ShaderPass(FinishShader); comp.addPass(fin);
    return { comp, rp, ao, dof, sharp, bloom, fin, shafts };
  }

  applyPost(look) {
    if (!this.post) this.post = this.setupComposer(look);
    const p = look.post, b = p.bloom;
    Object.assign(this.post.bloom, { strength: b.strength, radius: b.radius, threshold: b.threshold });
    const u = this.post.fin.uniforms;
    const g = p.grade || {}; const v3 = (a, d) => new THREE.Vector3(...(a || d));
    u.lift.value = v3(g.lift, [0, 0, 0]); u.gammaV.value = v3(g.gamma, [1, 1, 1]); u.gain.value = v3(g.gain, [1, 1, 1]);
    u.shadowTint.value = v3(g.shadowTint, [0, 0, 0]); u.highTint.value = v3(g.highlightTint, [0, 0, 0]);
    { const ln = p.lens || {}; this.overlays.lensK = ln.distortion ?? 0; u.distortion.value = ln.distortion ?? 0; u.softness.value = ln.softness ?? 0; }   // lens character (photographic looks)
    u.vignette.value = p.vignette; u.grain.value = p.grain; u.chroma.value = p.chromatic; u.contrast.value = p.contrast; u.saturation.value = p.saturation;
    this.renderer.toneMappingExposure = look.exposure ?? 1;
    this.renderer.toneMapping = { agx: THREE.AgXToneMapping, neutral: THREE.NeutralToneMapping, aces: THREE.ACESFilmicToneMapping }[look.toneMapping || this.cfg.renderer.toneMapping || 'aces'] ?? THREE.ACESFilmicToneMapping;   // AgX: camera-like highlight roll-off for photographed looks
    const df = this.post.dof, dcfg = (this.current && this.current.spec.dof) || p.dof;   // a scene may override the look's lens
    df.enabled = !!(dcfg && dcfg.enabled !== false);
    if (df.enabled) { df.uniforms.aperture.value = dcfg.aperture ?? 0.0004; df.uniforms.maxblur.value = dcfg.maxblur ?? 0.006; }
    const sh = this.post.shafts, scfg = (this.current && this.current.spec.shafts) ?? p.shafts;
    sh.enabled = !!(scfg && scfg.enabled !== false);
    if (sh.enabled) { const su = sh.uniforms; su.strength.value = scfg.strength ?? 0.5; su.decay.value = scfg.decay ?? 0.965; su.density.value = scfg.density ?? 0.85; su.threshold.value = scfg.threshold ?? 0.8; su.tint.value = this.color(scfg.color ?? '#fff1d6', look); }
    const ao = this.post.ao, a = p.ao;
    ao.enabled = !!(a && a.enabled !== false);
    if (ao.enabled) {
      const key = JSON.stringify(a);
      if (ao.userData_key !== key) {
        ao.updateGtaoMaterial({ radius: a.radius ?? 0.5, distanceExponent: a.distanceExponent ?? 1.5, thickness: a.thickness ?? 1, scale: a.scale ?? 1, samples: a.samples ?? 16 });
        ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });
        ao.blendIntensity = a.intensity ?? 1; ao.userData_key = key;
      }
    }
  }

  // ---------- timeline ----------
  sceneAt(T) {
    let idx = this.scenes.findIndex((s) => T >= s.start && T < s.end);
    if (idx < 0) idx = T < this.scenes[0].start ? 0 : this.scenes.length - 1;
    return idx;
  }

  // Transition into scene `idx`: {style, duration} from the scene's own `transition`, else the render config default. The first scene has none.
  transitionFor(idx) {
    if (idx <= 0) return null;
    const def = (this.cfg.transitions && this.cfg.transitions.default) || {}, own = this.scenes[idx].transition || def;
    const style = own.type || own.style || 'none';
    const duration = Math.min(Number(own.duration ?? 0), 0.5 * (this.scenes[idx].end - this.scenes[idx].start));
    return style !== 'crossfade' || !(duration > 0) ? null : { style, duration };   // 'dip' is drawn by the overlay layer, 'none' is a cut
  }

  // Keeps the scene being left alive while a transition into the next one plays, then disposes it.
  async ensureScene(idx) {
    if (idx === this.currentIdx) return;
    const old = this.current, oldIdx = this.currentIdx;
    const handoff = old && oldIdx === idx - 1 ? this.cameraPoseAt(old, old.spec.end - old.spec.start) : null;   // where the last beat's camera ended
    if (this.prev && this.prev !== old) { this.prev.dispose(); this.prev = null; }
    if (old && oldIdx === idx - 1 && this.transitionFor(idx)) { this.prev = old; this.prevIdx = oldIdx; }
    else if (old) old.dispose();
    this.current = this.buildScene(this.scenes[idx]); this.currentIdx = idx; this.current.handoff = handoff;
    this.overlays.notToScale = !!this.current.ctxScope.notToScale; this.overlays.setScene(this.scenes[idx], this.current.look);
    for (let n = 0, P = this.current.ctxScope.pending; n < P.length;) { const k = P.length; await Promise.all(P.slice(n)); n = k; }   // loads may start more loads (a model's parts get photo surfaces)
    const C = this.current, cam = C.spec.camera || {};   // a hand-placed, touring or following camera: objects still rest on what holds them and never pass into one another
    if (!C.ctxScope.fitSettles && !C.ctxScope.sim) {
      const dur = C.spec.end - C.spec.start;
      if (cam.settle !== false && this.cfg.renderer.settle !== false) this.settle(C.ctxScope, C.root, dur);
      if (cam.separate !== false && this.cfg.renderer.separate !== false) this.separate(C.ctxScope, C.root, dur);
    }
  }

  // Accumulation buffer for motion blur and transitions: each pass adds weight * frame; the result is copied to the canvas once.
  accumulator() {
    if (this.acc) return this.acc;
    const pr = this.renderer.getPixelRatio(), w = Math.round(this.W * pr), h = Math.round(this.H * pr);
    const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false });
    const vs = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }';
    const add = new THREE.ShaderMaterial({ uniforms: { map: { value: null }, weight: { value: 1 } }, vertexShader: vs,
      fragmentShader: 'uniform sampler2D map; uniform float weight; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(map, vUv).rgb * weight, 1.0); }',
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, depthTest: false, depthWrite: false });
    const copy = new THREE.ShaderMaterial({ uniforms: { map: { value: null } }, vertexShader: vs,
      fragmentShader: 'uniform sampler2D map; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(map, vUv).rgb, 1.0); }', depthTest: false, depthWrite: false });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), add), scene = new THREE.Scene(); quad.frustumCulled = false; scene.add(quad);
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.acc = { rt, add, copy, quad, scene, cam };
    return this.acc;
  }

  // How far (in pixels) anything moves on screen between scene times Ta and Tb: subjects (their centre and three points on
  // their bounds, so spinning and scaling count), and a far point ahead of the camera (so pans and turns count). Bone
  // animation inside a model is not measured; the node's own motion is.
  screenMotion(S, Ta, Tb) {
    const spec = S.spec, dur = spec.end - spec.start, sm = S.ctxScope.sim, W = this.win.width, H = this.win.height;
    const mk = (T) => { const t = T - spec.start, ts = sm ? Math.max(0, Math.min((t - (spec.sim.start ?? 0)) * (spec.sim.timeScale ?? 1), sm.duration)) : 0; return { ...S.ctxScope.ctxExtra, t, p: Math.min(1, t / dur), T, dur, ts }; };
    const cam = this.motionCam || (this.motionCam = new THREE.PerspectiveCamera());
    const nodes = S.root.children.filter((n) => !n.userData.background && !n.userData.helper);
    const sample = (T) => {
      const ctx = mk(T); for (const r of S.ctxScope.dyn) r.update(ctx); this.applyPins(S.ctxScope);
      const pose = this.cameraPose(S, ctx); cam.fov = pose.fov; cam.aspect = W / H; cam.near = 0.05; cam.far = 1e5; cam.position.copy(pose.pos);
      cam.up.set(Math.sin(pose.roll * DEG), Math.cos(pose.roll * DEG), 0); cam.lookAt(pose.tgt); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
      const pts = [];
      for (const n of nodes) {
        n.updateWorldMatrix(true, true);
        if (n.userData.motionR === undefined) { const b = new THREE.Box3().setFromObject(n); n.userData.motionR = b.isEmpty() ? 0 : b.getSize(new THREE.Vector3()).length() / 2 / Math.max(1e-6, n.getWorldScale(new THREE.Vector3()).x); }
        const r = n.userData.motionR;
        for (const o of [[0, 0, 0], [r, 0, 0], [0, r, 0], [0, 0, r]]) pts.push(new THREE.Vector3(...o).applyMatrix4(n.matrixWorld));
      }
      return { cam: cam.clone(), pts, ahead: pose.pos.clone().add(pose.tgt.clone().sub(pose.pos).normalize().multiplyScalar(100)) };
    };
    const A = sample(Ta), B = sample(Tb);
    const scr = (p, c) => { const v = p.clone().project(c); return v.z > 1 ? null : [v.x * W / 2, v.y * H / 2]; };
    let mx = 0;
    const cmp = (pa, pb) => { const a = scr(pa, A.cam), b = scr(pb, B.cam); if (a && b) mx = Math.max(mx, Math.hypot(a[0] - b[0], a[1] - b[1])); };
    A.pts.forEach((p, i) => cmp(p, B.pts[i])); cmp(B.ahead, B.ahead);
    return mx;
  }

  async renderAt(T, opts = {}) {
    const idx = this.sceneAt(T);
    await this.ensureScene(idx);
    const S = this.current, spec = S.spec;
    const tr = this.transitionFor(idx), into = T - spec.start;
    const mix = tr && this.prev && this.prevIdx === idx - 1 && into < tr.duration ? smooth01(into / tr.duration) : 1;
    if (this.prev && (!tr || into >= tr.duration)) { this.prev.dispose(); this.prev = null; }
    let samples = opts.samples || 1;
    if (opts.adaptive && samples > 1) {   // blur only where something moves on screen: 1 sub-frame for still shots, up to maxSamples for fast motion
      const fps = opts.fps || this.spec.fps || 30, px = this.screenMotion(S, Math.max(spec.start, T - (opts.shutter ?? 0.5) / fps), T);
      samples = Math.max(1, Math.min(opts.maxSamples ?? 8, Math.ceil(px / (opts.pxPerSample ?? 3))));
      this.blurStats = this.blurStats || { frames: 0, sub: 0 }; this.blurStats.frames++; this.blurStats.sub += samples;
    }
    const times = shutterTimes(T, samples, opts.shutter ?? 0.5, opts.fps || this.spec.fps || 30, spec.start, spec.end);
    let ctx;
    if (times.length === 1 && mix >= 1) {   // fast path: one sample, no transition, straight to the canvas
      ctx = await this.drawScene(S, T, T, null);
    } else {
      const acc = this.accumulator(), r = this.renderer;
      r.setRenderTarget(acc.rt); r.setClearColor(0x000000, 0); r.clear(true, false, false); r.setRenderTarget(null);
      const passes = [];
      if (mix < 1) { const P = this.prev, pt = shutterTimes(T, opts.samples || 1, opts.shutter ?? 0.5, opts.fps || this.spec.fps || 30, P.spec.start, Infinity); for (const tt of pt) passes.push([P, tt, (1 - mix) / pt.length]); }
      for (const tt of times) passes.push([S, tt, mix / times.length]);   // the current scene goes last, so the camera ends where the overlays expect it
      for (const [sc, tt, w] of passes) ctx = await this.drawScene(sc, tt, T, { acc, w, style: tr && tr.style, mix });
      acc.quad.material = acc.copy; acc.copy.uniforms.map.value = acc.rt.texture;
      r.setRenderTarget(null); r.render(acc.scene, acc.cam); acc.quad.material = acc.add;
    }
    const t = T - spec.start, dur = spec.end - spec.start;
    this.overlays.update({ T, t, dur, S, camera: this.camera, captions: this.captions, scenes: this.scenes, idx, ctx });
  }

  // Updates scene `S` to time `T` and renders it: to the canvas (target null) or added into the accumulator with weight `target.w`.
  // `Tframe` is the output frame's time (film grain stays identical across its sub-frames, so blur does not average it away).
  async drawScene(S, T, Tframe, target) {
    const spec = S.spec; const t = T - spec.start; const dur = spec.end - spec.start;
    const sm = S.ctxScope.sim; setSimProvider(sm ? (k, i, tau) => simValue(sm, k, i, tau) : null);
    const ts = sm ? Math.max(0, Math.min((t - (spec.sim.start ?? 0)) * (spec.sim.timeScale ?? 1), sm.duration)) : 0;
    const ctx = { ...S.ctxScope.ctxExtra, t, p: Math.min(1, t / dur), T, dur, ts };
    this.applyPost(S.look);

    const frameJobs = S.ctxScope.dyn.map((r) => r.node.userData.prepareFrame && r.node.userData.prepareFrame(ctx)).filter(Boolean);
    if (frameJobs.length) await Promise.all(frameJobs);
    for (const r of S.ctxScope.dyn) r.update(ctx);
    S.ctxScope.lastCtx = ctx;   // the moment being drawn: a camera solved later in this frame puts this state back, not the moment it was asked about
    this.applyPins(S.ctxScope);
    for (const f of S.ctxScope.timeHooks) f(ctx.t);
    if (S.ctxScope.contact) this.updateContactShadows(S);
    if (S.ctxScope.grass && !S.ctxScope.grass.built) this.buildGrass(S);   // shader-driven motion: wind sway, water waves
    if (this.post.shafts.enabled) this.placeShafts(S);
    // fade child materials for appear/vanish and apply dynamic material expressions
    for (const r of S.ctxScope.dyn) {
      if (r.node.userData.billboard) r.node.quaternion.copy(this.camera.quaternion);
    }
    for (const e of S.ctxScope.mats) {
      if (e.dyn.opacity) e.mat.opacity = e.dyn.opacity(ctx);
      if (e.dyn.emissiveIntensity) e.mat.emissiveIntensity = e.dyn.emissiveIntensity(ctx);
    }
    this.applyFades(S, ctx);

    const c = S.cexp; const cam = this.camera, pose = this.cameraPose(S, ctx);
    {   // exposure: look exposure x 2^(camera.exposure stops); auto: up to +-autoRange stops from the sky brightness the lens faces
      const ce = (S.spec.camera || {}).exposure; let stops = 0;
      if (ce !== undefined && ce !== null && typeof ce !== 'object') stops = (S.expFn || (S.expFn = numeric(ce, this.warn)))(ctx);
      if (ce && typeof ce === 'object' && ce.auto && S.sun && S.sun.meter) { const m = S.sun.meter(pose.tgt.clone().sub(pose.pos)), rng = ce.autoRange ?? 0.7; stops = Math.max(-rng, Math.min(rng, -0.5 * Math.log2(Math.max(1e-3, m)))) + (ce.bias ?? 0); }
      this.renderer.toneMappingExposure = (S.look.exposure ?? 1) * Math.pow(2, stops);
    }
    cam.position.copy(pose.pos);
    cam.fov = pose.fov; cam.far = Math.max(200, S.ctxScope.far || 0); cam.updateProjectionMatrix();
    if (this.post) { const ao = this.post.ao; ao.gtaoMaterial.uniforms.cameraFar.value = cam.far; ao.depthRenderMaterial.uniforms.cameraFar.value = cam.far; ao.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(cam.projectionMatrixInverse); }   // GTAO's depth view and its denoiser read the lens only when built: with a far sky dome a stale projection blackened the sky from a distance
    cam.up.set(Math.sin(pose.roll * DEG), Math.cos(pose.roll * DEG), 0);
    cam.lookAt(pose.tgt); cam.updateMatrixWorld(true);
    S.root.traverse((n) => { if (n.userData.billboard) n.quaternion.copy(cam.quaternion); });
    this.capParticles(S, cam);
    this.dedupeLabels(S);
    this.fitLabels(S, cam);
    if (this.cfg.renderer.faintOutline !== false && S.spec.outlines !== false) this.outlineFaint(S, cam);
    if (S.photo) { this.placePhoto(S.photo, cam); S.photo.update(T, t, this.voiceFn, S.nods); }
    const nrNode = this.narrator && S.objIndex.__narrator;
    if (nrNode) this.placeNarrator(nrNode, cam);
    if (this.vrmNarrator) this.vrmNarrator.frame({ cam, scene: S.scene, T, t: ctx.t, spec: S.spec, slot: S.ctxScope.narrSlot || this.layout.narrator, nr: this.narrator, wins: S.nods || [], voiceFn: this.voiceFn, talking: this.voiceFn(T) > 0.01 || this.voiceFn(T - 0.15) > 0.01, world: S.ctxScope.presenter || null, words: this.captions });
    for (const a of S.ctxScope.actors || []) a.inst.frame({ cam, scene: S.scene, T, t: ctx.t, spec: S.spec, slot: null, nr: a.nr, wins: a.wins, voiceFn: null, talking: false, world: a.world, words: null });
    const people = [...(this.vrmNarrator && S.ctxScope.presenter ? [this.vrmNarrator] : []), ...(S.ctxScope.actors || []).map((a) => a.inst)];
    for (const h of people.flatMap((p) => p.held || [])) {   // props in a hand follow it; put down, they stay
      const n = S.objIndex[h.id]; if (!n || h.state === 'free' || (h.state === 'placed' && !h.on)) continue;
      n.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(n); if (bb.isEmpty()) continue;
      const origin = n.getWorldPosition(new THREE.Vector3()), want = h.state === 'held' ? h.palm.clone().sub(bb.getCenter(new THREE.Vector3()).sub(origin))
        : h.on.clone().sub(new THREE.Vector3((bb.min.x + bb.max.x) / 2, bb.min.y, (bb.min.z + bb.max.z) / 2).sub(origin));
      n.position.copy(n.parent.worldToLocal(want)); n.updateMatrixWorld(true);
    }

    if (this.post.dof.enabled) {   // autofocus: the distance from the lens to what the camera looks at (or to a named object)
      // `dof.focus`: an object id, or a rack-focus list [{at, target}, ...] (at may be a spoken word): the focus pulls from one
      // target to the next over `dof.rack` seconds (default 0.7), like a focus puller moving the viewer's eye.
      const dcfg = S.spec.dof || {}, distTo = (id) => {
        const fn = id && S.objIndex[id];
        if (id && !fn && !S.focusWarned) { S.focusWarned = true; this.warn(`dof.focus: unknown object "${id}"`); }
        const fp = fn ? new THREE.Box3().setFromObject(fn).getCenter(new THREE.Vector3()) : pose.tgt;
        return cam.position.distanceTo(fp);
      };
      let focusD;
      if (Array.isArray(dcfg.focus) && dcfg.focus.length) {
        const list = dcfg.focus.map((f) => ({ at: Number(f.at ?? 0), target: f.target })).sort((a, b) => a.at - b.at), rack = dcfg.rack ?? 0.7;
        let i = 0; while (i + 1 < list.length && ctx.t >= list[i + 1].at) i++;
        focusD = distTo(list[i].target);
        if (i > 0 && ctx.t < list[i].at + rack) { const k = smooth01((ctx.t - list[i].at) / rack), d0 = distTo(list[i - 1].target); focusD = d0 + (focusD - d0) * k; }
      } else focusD = distTo(dcfg.focus);
      this.post.dof.scene = S.scene; this.post.dof.uniforms.focus.value = focusD;
    }
    this.post.sharp.enabled = this.post.dof.enabled; this.post.sharp.scene = S.scene;
    if (S.ctxScope.grass && S.ctxScope.grass.uFocus) S.ctxScope.grass.uFocus.value = this.post.dof.enabled ? this.post.dof.uniforms.focus.value : 0;
    if (!S.shadowFitted) { this.fitShadows(S); this.bakeProbes(S); }
    const aoBox = S.aoBox || null; if (this.post.aoBox !== aoBox) { this.post.ao.setSceneClipBox(aoBox); this.post.aoBox = aoBox; }
    {   // AO reaches just past the farthest subject (or 60% of the far plane when there is no subject box)
      let reach = cam.far * 0.6;
      if (aoBox) { reach = 0; const v = new THREE.Vector3(); for (let i = 0; i < 8; i++) { v.set(i & 1 ? aoBox.max.x : aoBox.min.x, i & 2 ? aoBox.max.y : aoBox.min.y, i & 4 ? aoBox.max.z : aoBox.min.z); reach = Math.max(reach, v.distanceTo(cam.position)); } reach = reach * 1.25 + 2; }
      this.post.ao.gtaoMaterial.uniforms.aoMaxDistance.value = reach;
    }   // only on change: three recompiles on every call
    this.post.rp.scene = S.scene; this.post.ao.scene = S.scene; this.post.fin.uniforms.time.value = (Tframe * 60) % 97;
    const comp = this.post.comp;
    if (!target) { comp.renderToScreen = true; comp.render(); return ctx; }
    comp.renderToScreen = false; comp.render();
    const acc = target.acc; acc.add.uniforms.map.value = comp.readBuffer.texture; acc.add.uniforms.weight.value = target.w;
    this.renderer.setRenderTarget(acc.rt); this.renderer.autoClear = false; this.renderer.render(acc.scene, acc.cam); this.renderer.autoClear = true;
    this.renderer.setRenderTarget(null);
    return ctx;
  }

  // The scene's own camera at scene time t (no hand-off, no shake): used to hand the pose on to the next beat.
  cameraPoseAt(S, t) {
    const spec = S.spec, dur = spec.end - spec.start, sm = S.ctxScope.sim;
    const ts = sm ? Math.max(0, Math.min((t - (spec.sim.start ?? 0)) * (spec.sim.timeScale ?? 1), sm.duration)) : 0;
    const ctx = { ...S.ctxScope.ctxExtra, t, p: Math.min(1, t / dur), T: spec.start + t, dur, ts }, c = S.cexp;
    const pose = { pos: new THREE.Vector3(c.pos[0](ctx), c.pos[1](ctx), c.pos[2](ctx)), tgt: new THREE.Vector3(c.tgt[0](ctx), c.tgt[1](ctx), c.tgt[2](ctx)), fov: c.fov(ctx), roll: c.roll(ctx) };
    return this.applyFollow(S, pose);
  }

  // `camera.follow`: an object id, or {target, mode: 'pan'|'track', offset: [x,y,z], amount}. 'pan' (default): the camera stays
  // where it is and turns to keep the subject in view. 'track': `position` is read as an offset from the subject, so the camera
  // travels alongside it (a dolly shot). `offset` shifts the aim point from the subject's centre; `amount` (0..1) blends between
  // the scene's own target and the subject. Uses the subject's position in the frame being drawn, so it follows any motion.
  applyFollow(S, pose) {
    const f0 = (S.spec.camera || {}).follow; if (!f0) return pose;
    const f = typeof f0 === 'string' ? { target: f0 } : f0, node = S.objIndex[f.target];
    if (!node) { if (!S.followWarned) { S.followWarned = true; this.warn(`camera.follow: unknown object "${f.target}"`); } return pose; }
    const box = new THREE.Box3().setFromObject(node); if (box.isEmpty()) return pose;
    const ctr = box.getCenter(new THREE.Vector3()); if (f.offset) ctr.add(new THREE.Vector3(...f.offset));
    const k = Math.max(0, Math.min(1, f.amount ?? 1));
    if (f.mode === 'track') { const p = ctr.clone().add(pose.pos); pose.pos.lerp(p, k); }
    pose.tgt.lerp(ctr, k);
    return pose;
  }

  // Camera pose for a frame. `camera.continue` (true = 1.2 s, or seconds): the beat opens where the previous beat's camera ended
  // and glides into its own move, so a cut between beats in the same place reads as one continuous shot. `camera.handheld`
  // (true = 1, or a strength): a slight, smooth drift like a hand-held camera, scaled to the viewing distance and driven by
  // the reel time, so it runs on unbroken across cuts. Both are deterministic.
  cameraPose(S, ctx) {
    const cam = S.spec.camera || {}, pose = this.cameraPoseAt(S, ctx.t);
    const blend = cam.continue === true ? 1.2 : Number(cam.continue || 0);
    if (blend > 0 && S.handoff && ctx.t < blend) {
      const k = smooth01(ctx.t / blend), h = S.handoff;
      pose.pos.lerpVectors(h.pos, pose.pos, k); pose.tgt.lerpVectors(h.tgt, pose.tgt, k);
      pose.fov = h.fov + (pose.fov - h.fov) * k; pose.roll = h.roll + (pose.roll - h.roll) * k;
    }
    const hh = cam.handheld === true ? 1 : cam.handheld === undefined ? (S.ctxScope && S.ctxScope.realLook ? (this.cfg.renderer.realHandheld ?? 0.35) : 0) : Number(cam.handheld || 0);   // a real camera is never perfectly still
    if (hh > 0) {
      const T = ctx.T, d = pose.pos.distanceTo(pose.tgt);
      const n = (a, b, c2) => 0.55 * Math.sin(T * a + c2) + 0.3 * Math.sin(T * b + 1.7 * c2) + 0.15 * Math.sin(T * (a + b) * 1.3 + 2.3 * c2);
      pose.pos.add(new THREE.Vector3(n(0.9, 2.3, 0.4), n(1.1, 1.9, 2.1), n(0.7, 2.9, 4.2)).multiplyScalar(0.006 * hh * d));
      pose.tgt.add(new THREE.Vector3(n(1.3, 2.1, 5.3), n(0.8, 2.7, 1.1), 0).multiplyScalar(0.004 * hh * d));
      pose.roll += 0.25 * hh * n(0.6, 1.7, 3.3);
    }
    return pose;
  }

  // Accuracy checks (run by lint on every beat). Messages starting "accuracy:" are factual errors and block publishing;
  // "accuracy (check):" ones are advisory. Objects marked `notToScale` (or `stylised`) are exempt from size checks.
  accuracyReport() {
    const S = this.current, out = [], upm = S.ctxScope.unitsPerMetre, ws = new THREE.Vector3();
    const models = [];
    const inSet = (n) => { for (let q = n; q && q !== S.root; q = q.parent) if (q.userData.background) return true; return false; };   // a room's or a meadow's own dressing is scenery, not a subject to measure
    S.root.traverse((n) => { const M = n.userData.model; if (!M || M.free || inSet(n)) return; const realH = M.own || M.meta.real_height_m, realL = M.meta.real_size_m && Math.max(...M.meta.real_size_m);
      if (!realH && !realL) return; n.getWorldScale(ws);
      const shownH = M.size.y * ws.y, shownL = Math.max(M.size.x * ws.x, M.size.y * ws.y, M.size.z * ws.z);
      models.push({ id: n.name, asset: M.asset, ratio: realH ? shownH / realH : shownL / realL, n, M, fixed: !!realH }); });   // fixed: a species' size; otherwise one specimen (plants, rocks vary)
    const name = (m) => (m.M.meta.name || m.asset).replace(/^animal_/, '');
    if (upm) for (const m of models) { const r = m.ratio / upm, lim = m.fixed ? 2 : 3; if (r > lim || r < 1 / lim) out.push(`accuracy${m.fixed ? '' : ' (check)'}: "${m.id}" (${name(m)}) is shown ${r > 1 ? r.toFixed(1) + 'x bigger' : (1 / r).toFixed(1) + 'x smaller'} than its real size at this scene's scale (units_per_metre ${upm}): remove its height/size so it keeps true size, give its own real_height_m (e.g. a kitten), or mark it notToScale and say so on screen`); }
    else if (models.length > 1) {   // no scale given: real things must still keep their sizes relative to each other
      const rs = models.map((m) => m.ratio).sort((a, b) => a - b), med = rs[Math.floor(rs.length / 2)];
      for (const m of models) { const r = m.ratio / med, lim = m.fixed ? 2 : 3; if (r > lim || r < 1 / lim) out.push(`accuracy${m.fixed ? '' : ' (check)'}: "${m.id}" (${name(m)}) is ${r > 1 ? r.toFixed(1) + 'x too big' : (1 / r).toFixed(1) + 'x too small'} compared with the other real objects in the scene: set units_per_metre and drop the sizes, or mark it notToScale`); }
    }
    if (upm) S.root.traverse((n) => {   // speed along a path against what the animal can really do
      const M = n.userData.model, rt = n.userData.route; if (!M || !rt || !M.meta.max_speed_mps) return;
      const v = rt.peakSpeed / upm; if (v > 1.3 * M.meta.max_speed_mps) out.push(`accuracy: "${n.name}" moves at about ${v.toFixed(1)} m/s, faster than a real ${(M.meta.name || M.asset).replace(/^animal_/, '')} can (about ${M.meta.max_speed_mps} m/s at most): give its path more time`);
    });
    const kpu = S.ctxScope.kmPerUnit, planets = [];   // planets: radius against NASA's mean radius
    S.root.traverse((n) => { if (n.userData.kind === 'planet' && n.userData.body) planets.push(n); });
    for (const n of planets) { const B = n.userData.body, R = n.userData.radius; if (!B || !R || n.userData.notToScale) continue; n.getWorldScale(ws);
      if (kpu) { const r = (R * ws.x * kpu) / B.radius_km; if (r > 1.5 || r < 0.67) out.push(`accuracy: "${n.name}" has a radius of ${Math.round(R * ws.x * kpu)} km at this scene's scale, but the real one is ${B.radius_km} km: drop its radius so the real value is used, or mark it notToScale and say so on screen`); } }
    if (!kpu && planets.length > 1 && !S.ctxScope.notToScale) {
      const rel = planets.filter((n) => !n.userData.notToScale).map((n) => { n.getWorldScale(ws); return { n, r: (n.userData.radius * ws.x) / n.userData.body.radius_km }; });
      if (rel.length > 1) { const rs = rel.map((x) => x.r).sort((a, b) => a - b), med = rs[Math.floor(rs.length / 2)];
        for (const x of rel) { const k = x.r / med; if (k > 2 || k < 0.5) out.push(`accuracy (check): "${x.n.name}" is not to scale against the other bodies (${k > 1 ? k.toFixed(1) + 'x too big' : (1 / k).toFixed(1) + 'x too small'}): fine for a diagram, but mark it notToScale and say "not to scale" on screen`); } }
    }
    const sim = S.spec.sim;   // physics: real constants, possible materials, honest playback speed
    if (sim) {
      const G = { earth: 9.81, moon: 1.62, mars: 3.71, mercury: 3.7, venus: 8.87, jupiter: 24.79, saturn: 10.44, uranus: 8.69, neptune: 11.15, sun: 274 };
      const g = sim.gravity ? Math.hypot(...sim.gravity) : 9.8, world = String(sim.world || 'earth').toLowerCase();
      if (g > 0 && !sim.notToScale) {
        const want = G[world], near = Object.entries(G).find(([, v]) => Math.abs(g - v) / v < 0.03);
        if (want && Math.abs(g - want) / want > 0.03) out.push(`accuracy: gravity in this simulation is ${g.toFixed(2)} m/s², but on ${world === 'earth' ? 'Earth' : world} it is ${want} m/s²${near ? ` (${g.toFixed(2)} is ${near[0]}'s: set sim.world "${near[0]}")` : ''}: use the real value, or set sim.notToScale and say so on screen`);
      }
      for (const b of sim.bodies || []) if (b.m !== undefined && !(b.m > 0)) out.push(`accuracy: body "${b.id || '?'}" has mass ${b.m}: a mass must be positive`);
      for (const f of [...(sim.surfaces || []), ...(sim.bodies || [])]) {
        if (f.e !== undefined && f.e > 1) out.push(`accuracy: "${f.id || 'a surface'}" bounces with restitution ${f.e}: above 1 a bounce would create energy (real values are 0 to 1)`);
        if (f.mu !== undefined && (f.mu < 0 || f.mu > 1.5)) out.push(`accuracy (check): friction coefficient ${f.mu} on "${f.id || 'a surface'}" is outside real materials (about 0 to 1.5)`);
      }
      const ts = sim.timeScale ?? 1;
      if (ts < 0.7 || ts > 1.5) out.push(`accuracy (check): the simulation plays at ${ts}x real speed: say "${ts < 1 ? 'slow motion' : 'sped up'}" on screen`);
    }
    const tok = (s) => String(s || '').toLowerCase().replace(/[_/|-]/g, ' ').split(/[^a-z0-9]+/).filter((w) => w.length >= 3).map((w) => w.replace(/(ies|es|s)$/, ''));
    for (const o of S.spec.overlays || []) {   // a tag's words should name what it points at (advisory: tags may also name a state, e.g. "alive")
      if (o.kind !== 'tag' || !o.target) continue;
      const node = S.objIndex[o.target]; if (!node) continue;
      let host = node; while (host && !host.userData.model) host = host.parent;
      const M = host && host.userData.model; if (!M) continue;
      const words = new Set([...tok(o.target), ...tok(M.asset), ...tok(M.meta.name), ...(M.meta.tags || []).flatMap(tok), ...tok(M.meta.about)]);
      const hit = (w, set) => set.has(w) || [...set].some((x) => (x.length >= 4 && w.startsWith(x)) || (w.length >= 4 && x.startsWith(w)));
      if (!this.nameVocab) { this.nameVocab = new Set(); for (const [id, m] of Object.entries(this.assets.models || {})) [...tok(id.replace(/^animal_|^anatomy_/, '')), ...tok(m.name)].forEach((w) => this.nameVocab.add(w)); }
      const others = new Set([...this.nameVocab, ...Object.keys(S.objIndex).flatMap(tok)].filter((w) => !words.has(w)));
      const said = tok(o.text);   // flag only a label that names some other thing and not this one (state words like "alive" pass)
      if (said.length && !said.some((w) => hit(w, words)) && said.some((w) => hit(w, others))) out.push(`accuracy (check): the label "${o.text}" points at "${o.target}" (${M.meta.name || M.asset}): check that it names the right thing`);
    }
    return out;
  }

  // Screen-space layout checks (free, deterministic): cropped subjects, cards covering subjects, titles on bright areas.
  // Must-show check: each item a beat promises ({what, ids, at}) must exist, be on screen at its moment, big enough to read and
  // not hidden under an overlay. Messages start "MISSING KEY VISUAL" (a hard problem: the beat is re-designed).
  mustShowReport(item, T) {
    const S = this.current, cam = this.camera, W = this.win.width, H = this.win.height, out = [], v = new THREE.Vector3(), box = new THREE.Box3();
    const what = String(item.what || '').slice(0, 70), ids = [].concat(item.ids ?? item.id ?? []);
    if (!ids.length) return [`MISSING KEY VISUAL "${what}": the item names no object ids; list the ids that show it`];
    for (const id of ids) {
      const n = S.objIndex[id];
      if (!n) { out.push(`MISSING KEY VISUAL "${what}": no object has id "${id}"; build it`); continue; }
      let shown = (n.userData.alpha ?? 1) >= 0.5; for (let q = n; q && shown; q = q.parent) if (!q.visible) shown = false;
      if (!shown) { out.push(`MISSING KEY VISUAL "${what}": "${id}" is not showing at ${T.toFixed(1)}s of the beat (not appeared yet or already gone)`); continue; }
      n.updateMatrixWorld(true); box.setFromObject(n); if (box.isEmpty()) { out.push(`MISSING KEY VISUAL "${what}": "${id}" has nothing to draw`); continue; }
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, behind = 0;
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        v.set(x, y, z).project(cam); if (v.z > 1) { behind++; continue; } const sx = (v.x * 0.5 + 0.5) * W, sy = (-v.y * 0.5 + 0.5) * H;
        x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy); }
      const iw = Math.max(0, Math.min(x1, W) - Math.max(x0, 0)), ih = Math.max(0, Math.min(y1, H) - Math.max(y0, 0)), area = Math.max(1, (x1 - x0) * (y1 - y0));
      if (behind === 8 || iw * ih <= 0) { out.push(`MISSING KEY VISUAL "${what}": "${id}" is outside the picture; frame it (camera.fit or focus)`); continue; }
      if (iw * ih / area < 0.6) out.push(`MISSING KEY VISUAL "${what}": only ${Math.round(100 * iw * ih / area)}% of "${id}" is inside the picture; frame it`);
      const minH = this.cfg.layoutChecks?.mustShowMinHeight ?? 0.05;   // what the narration promises must read on a phone: 5% of the height, or a wide thing of the same area
      if (ih < minH * H && iw * ih < 0.008 * W * H) out.push(`MISSING KEY VISUAL "${what}": "${id}" is too small to see (${Math.round(100 * ih / H)}% of the picture height); bring the camera closer or make it bigger`);
      for (const { it, node, tag } of this.overlays.items) {
        if (tag || it.kind === 'spotlight' || parseFloat(node.style.opacity || '0') < 0.5) continue;
        const r = node.getBoundingClientRect(), ox = Math.max(0, Math.min(r.right - this.win.x, x1) - Math.max(r.left - this.win.x, x0)), oy = Math.max(0, Math.min(r.bottom - this.win.y, y1) - Math.max(r.top - this.win.y, y0));
        if (ox * oy / Math.max(1, iw * ih) > 0.45) out.push(`MISSING KEY VISUAL "${what}": "${id}" is hidden under the ${it.kind} overlay; move one of them`);
      }
    }
    return out;
  }

  layoutReport() {
    const S = this.current, cam = this.camera, W = this.win.width, H = this.win.height, out = [];
    const skip = new Set(['particles', 'atmosphere', 'water', 'flow', 'glow', 'light', 'plane', 'curve', 'vectorfield', 'surface', 'label', 'image']);
    const v = new THREE.Vector3(), box = new THREE.Box3(), objs = [];
    for (const n of S.root.children) {
      if (!n.visible || !n.userData.kind || n.userData.background || n.userData.helper || skip.has(n.userData.kind)) continue;   // (no kind: the look's floor, not a scene object)
      box.setFromObject(n); if (box.isEmpty()) continue;
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, behind = false;
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        v.set(x, y, z).project(cam); if (v.z > 1) behind = true;
        const sx = (v.x * 0.5 + 0.5) * W, sy = (-v.y * 0.5 + 0.5) * H; x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
      }
      const area = (x1 - x0) * (y1 - y0); if (behind || area < 0.01 * W * H || (['box', 'cylinder'].includes(n.userData.kind) && area > 0.55 * W * H)) continue;
      const iw = Math.max(0, Math.min(x1, W) - Math.max(x0, 0)), ih = Math.max(0, Math.min(y1, H) - Math.max(y0, 0));
      objs.push({ id: n.name, x0, y0, x1, y1, area, visibleShare: (iw * ih) / area, b3: box.clone() });
    }
    for (let a = 0; a < objs.length; a++) for (let b = a + 1; b < objs.length; b++) {
      const A = objs[a], B = objs[b], iw = Math.max(0, Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0)), ih = Math.max(0, Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0));
      const part = (iw * ih) / Math.min(A.area, B.area); // fully contained (> 0.85) means stacked or inside, which is intentional
      const pad = 0.02 * Math.max(A.b3.getSize(v).length(), B.b3.getSize(v).length());
      if (A.b3.clone().expandByScalar(pad).intersectsBox(B.b3)) continue;   // touching in 3D: a pot standing on a counter, a lid on a jar
      if (part > 0.35 && part < 0.85) out.push(`"${A.id}" and "${B.id}" overlap each other on screen: move them apart or re-frame`);
    }
    if (S.ctxScope.sim) {   // simulated bodies must stay large enough to read
      for (const b of S.ctxScope.sim.bodies) {
        const n = S.objIndex[b.id]; if (!n || !n.visible) continue; box.setFromObject(n); if (box.isEmpty()) continue;
        let y0 = 1e9, y1 = -1e9;
        for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) { v.set(x, y, z).project(cam); const sy = (-v.y * 0.5 + 0.5) * H; y0 = Math.min(y0, sy); y1 = Math.max(y1, sy); }
        if (y1 - y0 < 0.035 * H) out.push(`simulated body "${b.id}" is tiny on screen (the motion covers too large an area): shorten the run, slow it with timeScale, add a floor or wall to stop it, or enlarge the body`);
      }
    }
    // the subject must fill a reasonable part of the picture, and must stay clear of the narrator's corner
    let hx0 = 1e9, hy0 = 1e9, hx1 = -1e9, hy1 = -1e9, anyHero = false;
    for (const n of S.root.children) {
      if (!n.visible || !n.userData.kind || n.userData.background || n.userData.helper || ['particles', 'flow', 'glow', 'light', 'plane', 'surface', 'label', 'image', 'vectorfield'].includes(n.userData.kind)) continue;
      box.setFromObject(n); if (box.isEmpty()) continue; anyHero = true;
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) { v.set(x, y, z).project(cam); if (v.z > 1) continue; hx0 = Math.min(hx0, (v.x * 0.5 + 0.5) * W); hx1 = Math.max(hx1, (v.x * 0.5 + 0.5) * W); hy0 = Math.min(hy0, (-v.y * 0.5 + 0.5) * H); hy1 = Math.max(hy1, (-v.y * 0.5 + 0.5) * H); }
    }
    const minShare = this.cfg.layoutChecks?.minSubjectShare ?? 0.06;
    if (anyHero && hx1 > hx0 && ((Math.min(hx1, W) - Math.max(hx0, 0)) * (Math.min(hy1, H) - Math.max(hy0, 0))) / (W * H) < minShare) out.push(`the subject fills only ${Math.round(100 * (Math.min(hx1, W) - Math.max(hx0, 0)) * (Math.min(hy1, H) - Math.max(hy0, 0)) / (W * H))}% of the picture: move the camera closer or make the objects bigger so the viewer can read them`);
    {   // each of the beat's own heroes (its `focus`) must read on a phone, however big the bench or room around it is
      let ids = S.spec.focus; if (typeof ids === 'string') { try { ids = JSON.parse(ids.replace(/'/g, '"')); } catch { ids = [ids]; } }
      const want = new Set([].concat(ids || []).filter((x) => typeof x === 'string')), small = [];
      if (want.size) for (const n of S.root.children) {
        if (!want.has(n.name) || !n.visible || ['label', 'curve', 'flow', 'particles', 'glow', 'light'].includes(n.userData.kind)) continue;
        box.setFromObject(n); if (box.isEmpty()) continue; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) { v.set(x, y, z).project(cam); if (v.z > 1) continue; x0 = Math.min(x0, (v.x * 0.5 + 0.5) * W); x1 = Math.max(x1, (v.x * 0.5 + 0.5) * W); y0 = Math.min(y0, (-v.y * 0.5 + 0.5) * H); y1 = Math.max(y1, (-v.y * 0.5 + 0.5) * H); }
        const fh = Math.min(y1, H) - Math.max(y0, 0), fw = Math.min(x1, W) - Math.max(x0, 0);
        if (fh > 0 && fw > 0 && fh < (this.cfg.layoutChecks?.focusMinHeight ?? 0.05) * H && fw < (this.cfg.layoutChecks?.focusMinWidth ?? 0.1) * W) small.push(`${n.name} ${Math.round(100 * Math.max(fh / H, fw / W))}%`);
      }
      if (small.length) out.push(`the focus is tiny on screen (${small.join(', ')} of the picture): a thing the beat is about should read on a phone; frame it closer (camera.fit on the focus, not the bench or room) or make it bigger`);
    }
    const nr = this.narratorRect();
    if (nr) for (const o of objs) {
      const iw = Math.max(0, Math.min(o.x1, nr.x1) - Math.max(o.x0, nr.x0)), ih = Math.max(0, Math.min(o.y1, nr.y1) - Math.max(o.y0, nr.y0));
      if ((iw * ih) / (o.area * Math.max(o.visibleShare, 0.05)) > (this.cfg.layoutChecks?.narratorOverlap ?? 0.3)) out.push(`"${o.id || 'an object'}" sits behind the narrator's portrait in the lower ${nr.side} corner: move it or re-frame so the narrator does not cover it`);
    }
    for (const o of objs) if (o.visibleShare <= 0.05) out.push(`"${o.id}" is entirely out of shot: re-aim the camera if it belongs in this beat`);   // not a crop (nothing is cut in half), but maybe a mis-aimed camera
    for (const o of objs) if (o.visibleShare < 0.9 && o.visibleShare > 0.05) out.push(`"${o.id}" is cropped by the edge of the 3D window (${Math.round(o.visibleShare * 100)}% visible): move the camera back or re-target it`);
    // 3D labels (words and numbers in the scene): every letter must be inside the window and big enough to read
    const minLabel = this.cfg.layoutChecks?.minLabelShare ?? 0.025;   // ~30 px in a 1180 px window
    S.root.traverse((n) => {
      if (n.userData.kind !== 'label' || !n.visible || (n.userData.alpha ?? 1) < 0.5) return;
      for (let q = n.parent; q; q = q.parent) if (!q.visible) return;
      box.setFromObject(n); if (box.isEmpty()) return;
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) { v.set(x, y, z).project(cam); if (v.z > 1) return; const sx = (v.x * 0.5 + 0.5) * W, sy = (-v.y * 0.5 + 0.5) * H; x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy); }
      const area = Math.max(1, (x1 - x0) * (y1 - y0)), share = Math.max(0, Math.min(x1, W) - Math.max(x0, 0)) * Math.max(0, Math.min(y1, H) - Math.max(y0, 0)) / area;
      if (share < 0.97) out.push(`"${n.name}" is cropped by the edge of the 3D window (${Math.round(share * 100)}% visible): pin the label to its object and frame them with camera.fit`);
      else if (n.name !== 'label' && (y1 - y0) < minLabel * H) out.push(`label "${n.name}" is too small to read (${Math.round(y1 - y0)} px tall): raise its size or bring the camera closer`);
    });
    for (const { it, node, tag } of this.overlays.items) {   // a tag must point at its object, not at the air beside it
      if (!tag || !it.offset || parseFloat(node.style.opacity || '0') < 0.5) continue;
      const tn = S.objIndex[it.target]; if (!tn || !tn.visible) continue;
      box.makeEmpty(); const mb = new THREE.Box3();
      tn.traverse((q) => { if ((q.isMesh || q.isPoints) && q.geometry && !q.userData.helper && q.visible) { mb.setFromObject(q); if (!mb.isEmpty()) box.union(mb); } });
      if (box.isEmpty()) continue;
      const pt = tn.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(...it.offset));
      if (!box.clone().expandByScalar(0.12 * box.getSize(v).length()).containsPoint(pt)) out.push(`the "${(it.text || '').toString().slice(0, 30)}" tag points at empty space beside "${it.target}" (its offset leaves the object): drop the offset, or give the part its own object and point at that`);
    }
    const probe = document.createElement('canvas'); probe.width = 108; probe.height = Math.round(108 * H / W); const px = probe.getContext('2d', { willReadFrequently: true });
    px.drawImage(this.renderer.domElement, 0, 0, probe.width, probe.height);
    for (const { it, node, tag } of this.overlays.items) {
      if (tag || parseFloat(node.style.opacity || '0') < 0.5) continue;
      const r = node.getBoundingClientRect(), cx0 = r.left - this.win.x, cy0 = r.top - this.win.y, cx1 = r.right - this.win.x, cy1 = r.bottom - this.win.y;
      if (it.kind !== 'title' && (cy1 > H + 2 || cx1 > W + 2 || cx0 < -2 || cy0 < -2)) out.push(`the ${it.kind} card "${(it.text || it.latex || it.value || '').toString().slice(0, 30)}" runs past the edge of the 3D window: shorten it, shrink it or use another anchor`);
      if (it.kind !== 'title') {
        for (const o of objs) {
          const iw = Math.max(0, Math.min(cx1, o.x1) - Math.max(cx0, o.x0)), ih = Math.max(0, Math.min(cy1, o.y1) - Math.max(cy0, o.y0));
          const share = (iw * ih) / (o.area * Math.max(o.visibleShare, 0.05));
          if (share > 0.4) out.push(`the ${it.kind} card "${(it.text || it.latex || it.value || '').toString().slice(0, 30)}" covers ${Math.round(Math.min(1, share) * 100)}% of "${o.id}": use another anchor, shrink the card, or move the subject`);
        }
      } else {
        const sx = probe.width / W, d = px.getImageData(Math.max(0, Math.floor(cx0 * sx)), Math.max(0, Math.floor(cy0 * sx)), Math.max(1, Math.floor((Math.min(cx1, W) - Math.max(cx0, 0)) * sx)), Math.max(1, Math.floor((Math.min(cy1, H) - Math.max(cy0, 0)) * sx))).data;
        let sum = 0; for (let i = 0; i < d.length; i += 4) sum += (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
        if (sum / (d.length / 4) > 0.45) out.push(`the title "${(it.text || '').slice(0, 30)}" sits on a bright area (white text is hard to read): move the camera/subject or use another anchor`);
      }
    }
    return [...new Set(out)];
  }

  // Mean luminance and share of clipped pixels of the last rendered frame (used by lint to catch black or blown-out scenes).
  frameStats() {
    const c = document.createElement('canvas'); c.width = 54; c.height = 96; const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(this.renderer.domElement, 0, 0, 54, 96); const d = x.getImageData(0, 0, 54, 96).data;
    let sum = 0, sq = 0, clipped = 0, bright = 0; const n = d.length / 4;
    for (let i = 0; i < d.length; i += 4) { const l = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255; sum += l; sq += l * l; if (l > 0.2) bright++; if (d[i] > 245 && d[i + 1] > 245 && d[i + 2] > 245) clipped++; }
    return { mean: sum / n, bright: bright / n, clipped: clipped / n, contrast: Math.sqrt(Math.max(0, sq / n - (sum / n) ** 2)) };
  }

  applyFades(S, ctx) {
    for (const r of S.ctxScope.dyn) {
      if (!r.fadeMats || r.node.userData.alpha === undefined) continue;
      const a = r.node.userData.alpha;
      r.node.traverse((n) => {
        if (!n.isMesh || !n.material || n.material.isLineMaterial) return;
        for (const m of (Array.isArray(n.material) ? n.material : [n.material])) {
          if (!m || !m.userData) continue;
          if (m.userData.baseOp === undefined) { m.userData.baseOp = m.opacity; m.userData.baseTransparent = m.transparent; }
          m.transparent = a < 0.999 || m.userData.baseTransparent; m.opacity = m.userData.baseOp * a;
        }
      });
    }
  }
}

// Real surfaces reflect at most ~80-85% of light (fresh snow ~0.9, white paint ~0.8); flat-coloured models in pure white
// (furniture, counters) rendered as glowing, blooming blocks. Scale a too-bright colour down to the cap, keeping its hue.
function capAlbedo(c, cap) { if (!c) return; const m = Math.max(c.r, c.g, c.b); if (m > cap) c.multiplyScalar(cap / m); }

function popEase(x) { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); }

// Smooth shading for meshes exported flat: every corner that sits at the same position gets the average of its faces'
// normals, whatever other data (UVs, skin weights, colours) the corners carry, so facets read as one curved surface.
function smoothNormalsByPosition(g) {
  const pos = g.attributes.position; if (!pos) return g;
  if (!g.attributes.normal) g.computeVertexNormals();
  const nrm = g.attributes.normal, key = (i) => `${Math.round(pos.getX(i) * 1e4)},${Math.round(pos.getY(i) * 1e4)},${Math.round(pos.getZ(i) * 1e4)}`;
  const sum = new Map();
  for (let i = 0; i < pos.count; i++) { const k = key(i); const a = sum.get(k) || [0, 0, 0]; a[0] += nrm.getX(i); a[1] += nrm.getY(i); a[2] += nrm.getZ(i); sum.set(k, a); }
  for (let i = 0; i < pos.count; i++) { const a = sum.get(key(i)), L = Math.hypot(a[0], a[1], a[2]) || 1; nrm.setXYZ(i, a[0] / L, a[1] / L, a[2] / L); }
  nrm.needsUpdate = true; g.userData = { ...g.userData, smoothed: true };   // a cloned geometry shares userData with its source: mark only this copy
  return g;
}
