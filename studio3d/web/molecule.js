// Real molecules from atomic coordinates: PDB (proteins, DNA) and SDF (small molecules) parsing, bonding, and a three.js builder.
// Coordinates are in angstroms. Pure functions (parse*, bondsByDistance, backboneTraces) are unit-tested in studio3d/tests/molecule.test.mjs.

// CPK colours (Jmol scheme) and radii in angstroms: covalent (bond detection) and van der Waals (space-filling).
export const ELEMENTS = {
  H: { color: '#ffffff', cov: 0.31, vdw: 1.2 }, C: { color: '#909090', cov: 0.76, vdw: 1.7 }, N: { color: '#3050f8', cov: 0.71, vdw: 1.55 },
  O: { color: '#ff0d0d', cov: 0.66, vdw: 1.52 }, P: { color: '#ff8000', cov: 1.07, vdw: 1.8 }, S: { color: '#ffff30', cov: 1.05, vdw: 1.8 },
  FE: { color: '#e06633', cov: 1.32, vdw: 2.0 }, MG: { color: '#8aff00', cov: 1.41, vdw: 1.73 }, ZN: { color: '#7d80b0', cov: 1.22, vdw: 1.39 },
  CA: { color: '#3dff00', cov: 1.76, vdw: 2.31 }, NA: { color: '#ab5cf2', cov: 1.66, vdw: 2.27 }, CL: { color: '#1ff01f', cov: 1.02, vdw: 1.75 },
  K: { color: '#8f40d4', cov: 2.03, vdw: 2.75 }, CU: { color: '#c88033', cov: 1.32, vdw: 1.4 }, F: { color: '#90e050', cov: 0.57, vdw: 1.47 },
};
const DEFAULT_EL = { color: '#ff1493', cov: 0.8, vdw: 1.7 };
export const element = (sym) => ELEMENTS[String(sym || '').toUpperCase()] || DEFAULT_EL;

// PDB fixed columns. Waters are skipped (they would bury the structure in red dots).
export function parsePDB(text, { keepWater = false, hydrogens = false } = {}) {
  const atoms = [], conect = [];
  for (const line of text.split(/\r?\n/)) {
    const rec = line.slice(0, 6).trim();
    if (rec === 'ATOM' || rec === 'HETATM') {
      const res = line.slice(17, 20).trim();
      if (!keepWater && (res === 'HOH' || res === 'WAT')) continue;
      let el = line.slice(76, 78).trim();
      if (!el) el = line.slice(12, 16).trim().replace(/[^A-Za-z]/g, '').slice(0, 1);
      if (!hydrogens && el.toUpperCase() === 'H') continue;
      const altLoc = line[16];
      if (altLoc && altLoc !== ' ' && altLoc !== 'A') continue;   // keep one conformation
      atoms.push({ serial: +line.slice(6, 11), name: line.slice(12, 16).trim(), res, chain: line[21] || 'A', resSeq: +line.slice(22, 26),
        x: +line.slice(30, 38), y: +line.slice(38, 46), z: +line.slice(46, 54), el: el.toUpperCase(), het: rec === 'HETATM' });
    } else if (rec === 'CONECT') {
      const nums = line.slice(6).trim().split(/\s+/).map(Number).filter(Number.isFinite);
      for (let k = 1; k < nums.length; k++) conect.push([nums[0], nums[k]]);
    } else if (rec === 'ENDMDL') break;   // NMR files: first model only
  }
  return { atoms, conect };
}

// MDL molfile V2000 (what RCSB's ideal ligand SDF files use). Bond orders are kept (1, 2, 3; 4 = aromatic).
export function parseSDF(text, { hydrogens = true } = {}) {
  const L = text.split(/\r?\n/);
  const na = parseInt(L[3].slice(0, 3), 10), nb = parseInt(L[3].slice(3, 6), 10);
  const all = [];
  for (let i = 0; i < na; i++) {
    const l = L[4 + i];
    all.push({ x: +l.slice(0, 10), y: +l.slice(10, 20), z: +l.slice(20, 30), el: l.slice(31, 34).trim().toUpperCase() });
  }
  const keep = all.map((a) => hydrogens || a.el !== 'H');
  const newIndex = []; const atoms = [];
  all.forEach((a, i) => { if (keep[i]) { newIndex[i] = atoms.length; atoms.push(a); } });
  const bonds = [];
  for (let i = 0; i < nb; i++) {
    const l = L[4 + na + i]; const a = parseInt(l.slice(0, 3), 10) - 1, b = parseInt(l.slice(3, 6), 10) - 1, order = parseInt(l.slice(6, 9), 10);
    if (keep[a] && keep[b]) bonds.push([newIndex[a], newIndex[b], order]);
  }
  return { atoms, bonds };
}

// Covalent bonds from geometry: two atoms are bonded when closer than the sum of their covalent radii plus a tolerance. Grid hashing keeps it O(n).
export function bondsByDistance(atoms, tolerance = 0.45) {
  const cell = 2.2, grid = new Map(), key = (i, j, k) => `${i},${j},${k}`, bonds = [];
  atoms.forEach((a, n) => { const k = key(Math.floor(a.x / cell), Math.floor(a.y / cell), Math.floor(a.z / cell)); (grid.get(k) || grid.set(k, []).get(k)).push(n); });
  atoms.forEach((a, n) => {
    const ci = Math.floor(a.x / cell), cj = Math.floor(a.y / cell), ck = Math.floor(a.z / cell);
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) for (let dk = -1; dk <= 1; dk++) {
      for (const m of grid.get(key(ci + di, cj + dj, ck + dk)) || []) {
        if (m <= n) continue;
        const b = atoms[m], d = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
        if (d > 0.4 && d < element(a.el).cov + element(b.el).cov + tolerance) bonds.push([n, m, 1]);
      }
    }
  });
  return bonds;
}

// Backbone traces for the ribbon style: protein C-alpha atoms per chain, nucleic-acid phosphorus atoms per strand. Breaks at chain gaps.
export function backboneTraces(atoms) {
  const traces = new Map();
  for (const a of atoms) {
    if (a.het) continue;
    const isCA = a.name === 'CA' && a.el === 'C', isP = a.name === 'P' && a.el === 'P';
    if (!isCA && !isP) continue;
    const id = `${a.chain}:${isP ? 'na' : 'pr'}`;
    (traces.get(id) || traces.set(id, []).get(id)).push(a);
  }
  const out = [];
  for (const [id, pts] of traces) {
    let seg = [pts[0]];
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i - 1], q = pts[i], gap = Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z);
      if (gap > (id.endsWith('na') ? 8.5 : 4.5)) { if (seg.length > 1) out.push({ id, kind: id.endsWith('na') ? 'nucleic' : 'protein', chain: id[0], points: seg }); seg = [q]; } else seg.push(q);
    }
    if (seg.length > 1) out.push({ id, kind: id.endsWith('na') ? 'nucleic' : 'protein', chain: id[0], points: seg });
  }
  return out;
}

export function centroidAndSize(atoms) {
  let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const a of atoms) { const v = [a.x, a.y, a.z]; for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], v[k]); mx[k] = Math.max(mx[k], v[k]); } }
  return { center: mn.map((v, k) => (v + mx[k]) / 2), size: Math.max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) };
}

// Principal (longest) axis of a point cloud, by power iteration on the covariance matrix.
export function principalAxis(atoms) {
  const n = atoms.length; if (n < 2) return [0, 1, 0];
  const c = [0, 0, 0]; for (const a of atoms) { c[0] += a.x / n; c[1] += a.y / n; c[2] += a.z / n; }
  const M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (const a of atoms) { const d = [a.x - c[0], a.y - c[1], a.z - c[2]]; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) M[i][j] += d[i] * d[j]; }
  let v = [0.57, 0.58, 0.58];
  for (let k = 0; k < 60; k++) { const w = M.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]); const L = Math.hypot(...w) || 1; v = w.map((x) => x / L); }
  return v;
}

// Base colours used in textbooks for DNA/RNA base pairs.
export const BASE_COLORS = { DA: '#f25c54', A: '#f25c54', DT: '#ffd166', U: '#ffd166', DG: '#06d6a0', G: '#06d6a0', DC: '#3a86ff', C: '#3a86ff' };
const NA_BACKBONE = new Set(['P', 'OP1', 'OP2', 'OP3', 'O1P', 'O2P', "O5'", "C5'", "C4'", "O4'", "C3'", "O3'", "C2'", "C1'", "O2'"]);
export const isBaseAtom = (a) => !a.het && BASE_COLORS[a.res] !== undefined && !NA_BACKBONE.has(a.name);

const CHAIN_COLORS = ['#4cc3ff', '#ff7a59', '#7bd88f', '#c792ea', '#ffcb6b', '#f78c6c', '#89ddff', '#ff5370'];

// three.js group for a parsed structure. style: ball_and_stick | spacefill | sticks | ribbon | ribbon_and_ligands.
export function buildMolecule(THREE, data, { style = 'ball_and_stick', size = 2, materialFor, upright = true } = {}) {
  const atoms = data.atoms, bonds = data.bonds || bondsByDistance(atoms);
  const { center, size: extent } = centroidAndSize(atoms);
  const s = size / Math.max(extent, 1e-6);   // angstroms -> scene units
  const P = (a) => new THREE.Vector3((a.x - center[0]) * s, (a.y - center[1]) * s, (a.z - center[2]) * s);
  const group = new THREE.Group(); const mat = materialFor || ((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.25, metalness: 0 }));
  const showAtom = (a) => (style.startsWith('ribbon') ? (a.het || isBaseAtom(a)) : true);   // ribbon: backbone tube, plus ligands and the DNA bases as rungs
  const colorOf = (a) => (style.startsWith('ribbon') && isBaseAtom(a) ? BASE_COLORS[a.res] : element(a.el).color);
  const atomR = (a) => (style === 'spacefill' ? element(a.el).vdw : (style === 'sticks' || (style.startsWith('ribbon') && isBaseAtom(a))) ? 0.2 : 0.24 * Math.sqrt(element(a.el).vdw / 1.7)) * s;
  // atoms: one instanced mesh per element
  const byEl = new Map();
  atoms.forEach((a, i) => { if (showAtom(a)) { const k = colorOf(a); (byEl.get(k) || byEl.set(k, []).get(k)).push(i); } });
  const sphere = new THREE.SphereGeometry(1, style === 'spacefill' ? 24 : 18, style === 'spacefill' ? 16 : 12), m4 = new THREE.Matrix4();
  for (const [el, idx] of byEl) {
    const mesh = new THREE.InstancedMesh(sphere, mat(el), idx.length);
    idx.forEach((i, k) => { const r = atomR(atoms[i]); m4.makeScale(r, r, r).setPosition(P(atoms[i])); mesh.setMatrixAt(k, m4); });
    mesh.castShadow = mesh.receiveShadow = true; mesh.name = `atoms_${el}`; group.add(mesh);
  }
  // bonds: two half-cylinders per bond so each half takes its atom's colour; double and triple bonds drawn as parallel rods
  if (style !== 'spacefill') {
    const halves = new Map(), up = new THREE.Vector3(0, 1, 0), rad = (style === 'sticks' ? 0.16 : 0.09) * s;
    for (const [i, j, order] of bonds) {
      const a = atoms[i], b = atoms[j]; if (!showAtom(a) || !showAtom(b)) continue;
      const pa = P(a), pb = P(b), mid = pa.clone().add(pb).multiplyScalar(0.5), dir = pb.clone().sub(pa), len = dir.length();
      const n = Math.min(order === 4 ? 2 : order || 1, 3), side = new THREE.Vector3().crossVectors(dir, Math.abs(dir.y) < 0.9 * len ? up : new THREE.Vector3(1, 0, 0)).normalize().multiplyScalar(rad * 2.2);
      for (let k = 0; k < n; k++) {
        const off = side.clone().multiplyScalar(k - (n - 1) / 2);
        for (const [from, to, at] of [[pa, mid, a], [mid, pb, b]]) {
          const ck = colorOf(at); const list = halves.get(ck) || halves.set(ck, []).get(ck);
          list.push({ from: from.clone().add(off), to: to.clone().add(off), r: n > 1 ? rad * 0.6 : rad });
        }
      }
    }
    const cyl = new THREE.CylinderGeometry(1, 1, 1, 12, 1, true), q = new THREE.Quaternion();
    for (const [el, list] of halves) {
      const mesh = new THREE.InstancedMesh(cyl, mat(el), list.length);
      list.forEach((h, k) => { const d = h.to.clone().sub(h.from); q.setFromUnitVectors(up, d.clone().normalize()); m4.compose(h.from.clone().add(h.to).multiplyScalar(0.5), q, new THREE.Vector3(h.r, d.length(), h.r)); mesh.setMatrixAt(k, m4); });
      mesh.castShadow = true; mesh.name = `bonds_${el}`; group.add(mesh);
    }
  }
  // ribbon: smooth tube through the backbone, one colour per chain (DNA strands in the classic orange/blue)
  if (style.startsWith('ribbon')) {
    backboneTraces(atoms).forEach((tr, k) => {
      const curve = new THREE.CatmullRomCurve3(tr.points.map(P), false, 'centripetal');
      const color = tr.kind === 'nucleic' ? (k % 2 ? '#4c8dff' : '#ff9f40') : CHAIN_COLORS[(tr.chain.charCodeAt(0) - 65 + 8) % CHAIN_COLORS.length];
      const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(16, tr.points.length * 8), (tr.kind === 'nucleic' ? 0.9 : 0.75) * s, 12, false), mat(color));
      tube.castShadow = true; tube.name = `ribbon_${tr.chain}`; group.add(tube);
    });
  }
  if (upright) {   // stand the molecule's long axis up: portrait frames show elongated molecules (DNA, fatty tails) whole
    const ax = principalAxis(atoms); group.quaternion.setFromUnitVectors(new THREE.Vector3(...ax), new THREE.Vector3(0, 1, 0));
  }
  group.userData.atomCount = atoms.length; group.userData.bondCount = bonds.length;
  return group;
}
