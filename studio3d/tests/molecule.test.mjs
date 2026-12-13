// Molecule parsing and bonding against real structure files. Run: node --test studio3d/tests
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parsePDB, parseSDF, bondsByDistance, backboneTraces, element } from '../web/molecule.js';

const lib = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'library', 'molecules');
const have = (f) => fs.existsSync(path.join(lib, f));
const read = (f) => fs.readFileSync(path.join(lib, f), 'utf8');

const WATER_SDF = `HOH\n  test\n\n  3  2  0  0  0  0  0  0  0  0999 V2000\n    0.0000    0.0000    0.0000 O   0  0\n    0.9572    0.0000    0.0000 H   0  0\n   -0.2400    0.9266    0.0000 H   0  0\n  1  2  1  0\n  1  3  1  0\nM  END\n`;

test('SDF: water has 3 atoms, 2 single bonds and the real 104.5 degree angle', () => {
  const m = parseSDF(WATER_SDF);
  assert.equal(m.atoms.length, 3); assert.deepEqual(m.bonds.map((b) => b[2]), [1, 1]);
  const [o, h1, h2] = m.atoms; const v1 = [h1.x - o.x, h1.y - o.y], v2 = [h2.x - o.x, h2.y - o.y];
  const ang = Math.acos((v1[0] * v2[0] + v1[1] * v2[1]) / (Math.hypot(...v1) * Math.hypot(...v2))) * 180 / Math.PI;
  assert.ok(Math.abs(ang - 104.5) < 0.5);
});

test('distance bonding finds O-H bonds but never bonds distant atoms', () => {
  const atoms = [{ x: 0, y: 0, z: 0, el: 'O' }, { x: 0.96, y: 0, z: 0, el: 'H' }, { x: 5, y: 0, z: 0, el: 'O' }];
  assert.deepEqual(bondsByDistance(atoms).map((b) => b.slice(0, 2)), [[0, 1]]);
});

test('CPK colours: carbon grey, oxygen red, nitrogen blue, phosphorus orange, iron', () => {
  assert.equal(element('C').color, '#909090'); assert.equal(element('O').color, '#ff0d0d'); assert.equal(element('N').color, '#3050f8');
  assert.equal(element('P').color, '#ff8000'); assert.equal(element('Fe').color, '#e06633');
});

test('DNA 1BNA: two strands, 12 base pairs, phosphorus backbone, no waters', { skip: !have('dna_1bna.pdb') }, () => {
  const m = parsePDB(read('dna_1bna.pdb'));
  assert.ok(!m.atoms.some((a) => a.res === 'HOH'));
  assert.deepEqual([...new Set(m.atoms.map((a) => a.chain))].sort(), ['A', 'B']);
  const traces = backboneTraces(m.atoms).filter((t) => t.kind === 'nucleic');
  assert.equal(traces.length, 2);
  for (const t of traces) assert.ok(t.points.length >= 10 && t.points.length <= 12);
  const pp = traces[0].points; const d = Math.hypot(pp[1].x - pp[0].x, pp[1].y - pp[0].y, pp[1].z - pp[0].z);
  assert.ok(d > 5.5 && d < 7.5, `adjacent phosphates are ~6.5 A apart, got ${d}`);
});

test('haemoglobin 4HHB: four protein chains and four iron atoms (one per heme)', { skip: !have('haemoglobin_4hhb.pdb') }, () => {
  const m = parsePDB(read('haemoglobin_4hhb.pdb'));
  assert.equal(m.atoms.filter((a) => a.el === 'FE').length, 4);
  assert.equal(new Set(backboneTraces(m.atoms).filter((t) => t.kind === 'protein').map((t) => t.chain)).size, 4);
});

test('chlorophyll a: a magnesium centre bonded to four nitrogens', { skip: !have('chlorophyll_a.sdf') }, () => {
  const m = parseSDF(read('chlorophyll_a.sdf'));
  const mg = m.atoms.findIndex((a) => a.el === 'MG'); assert.ok(mg >= 0);
  const partners = m.bonds.filter((b) => b[0] === mg || b[1] === mg).map((b) => m.atoms[b[0] === mg ? b[1] : b[0]].el);
  assert.deepEqual(partners.sort(), ['N', 'N', 'N', 'N']);
});

import { principalAxis, isBaseAtom } from '../web/molecule.js';

test('principal axis of a line of atoms is that line', () => {
  const v = principalAxis([0, 1, 2, 3, 4].map((k) => ({ x: k, y: 0.01 * (k % 2), z: 0 })));
  assert.ok(Math.abs(Math.abs(v[0]) - 1) < 1e-3);
});

test('DNA bases are told apart from the sugar-phosphate backbone', { skip: !have('dna_1bna.pdb') }, () => {
  const m = parsePDB(read('dna_1bna.pdb'));
  const bases = m.atoms.filter(isBaseAtom);
  assert.ok(bases.length > 150 && bases.every((a) => !["P", "C1'", "O4'"].includes(a.name)));
  assert.deepEqual([...new Set(bases.map((a) => a.res))].sort(), ['DA', 'DC', 'DG', 'DT']);
});
