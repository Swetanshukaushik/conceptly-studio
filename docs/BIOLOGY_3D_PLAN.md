# Biology in 3D: what we use and why

Decided 2026-12-12 after a web search of free sources. Every source below is free; each licence is recorded beside the asset in `config/assets/`.

## Decision

| Need | Source | Licence | Status |
| --- | --- | --- | --- |
| **Human anatomy** (organs, vessels, bones, brain) | [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html): medical-grade meshes of every atomic body part, each named with its FMA anatomical term | **CC BY 4.0**: free for any use with attribution (changed from CC BY-SA in 2025) | **Built**: heart (40 named parts), lungs (75), brain (53) |
| **2D anatomy illustrations** (overlays, side panels) | [Servier Medical Art](https://smart.servier.com/): about 1,100 anatomy drawings | CC BY 4.0 | Next |
| **Molecules of life** (DNA, haemoglobin, chlorophyll, enzymes) | [RCSB Protein Data Bank](https://www.rcsb.org/pages/policies): real atomic coordinates | **CC0** | Next (three.js already ships a PDB loader) |
| **Plants and trees** | [EZ-Tree](https://github.com/dgreenheck/ez-tree): procedural trees with growth parameters | MIT (code; its leaf textures are licensed separately, so we draw our own leaves) | Next |
| **Plant processes** (phototropism, germination) | Our own procedural stems and leaves | ours | Done (used in "Alive or Not?") |
| **Animals, stylised** | Quaternius packs | CC0 | Done: 12 animated animals |
| **Animals, photoreal and animated** | Sketchfab CC BY models (for example the WildMesh realistic animated series) | CC BY per model; some are NC (not allowed) | Needs a Sketchfab account token from you, and a per-model licence check |
| Cells and organelles | NIH 3D | varies per model | Only per-model, after checking each licence |

Considered and not chosen:
- **Z-Anatomy:** built on the same BodyParts3D data, but ships as Blender files and is CC BY-SA.
- **NIH 3D as a bulk source:** its licences vary per model.
- **The Smithsonian scans:** not every item is CC0.

## Built on 2026-12-12 (second pass)
**Anatomy: 19 models from BodyParts3D (CC BY 4.0)**, each with named, taggable parts:
- **Organs:** heart, lungs, brain, stomach, liver, small intestine, large intestine, kidney, eye, skull, spinal cord, tongue.
- **Systems, in true body position:**
  - skeleton (197 bones, including arms, hands, legs and feet);
  - circulatory system (heart with 275 named arteries and veins);
  - digestive system (oesophagus to rectum, with liver, gallbladder and pancreas);
  - respiratory system (trachea, bronchial tree, pulmonary vessels, translucent diaphragm);
  - urinary system (kidneys, ureters, bladder, urethra);
  - central nervous system (brain and spinal cord);
  - skin as a translucent "x-ray" shell.
- **Not available in this dataset:** peripheral nerves, the muscular system, and the outer lung surface.

**Molecules from the Protein Data Bank (CC0)**, 16 structures:
- **Large structures:** DNA (1BNA), haemoglobin (4HHB), green fluorescent protein (1EMA), insulin (4INS).
- **Small molecules:** chlorophyll a, glucose, ATP, heme, caffeine, water, carbon dioxide, oxygen, and the four DNA bases.

How the molecule type works:
- `{"type": "molecule", "molecule": "dna_1bna", "style": "ribbon"}`. Styles are ball_and_stick, spacefill, sticks, ribbon (the DNA ribbon includes A/T/G/C base-pair rungs) and ribbon_and_ligands, the default for proteins.
- Atoms take CPK colours; bonds come from the file with real bond orders, or from covalent radii.
- Long molecules stand upright automatically, to fit the portrait frame.
- Unit tests check the science on the real files: DNA has 2 strands with phosphates about 6.5 Å apart, haemoglobin has 4 iron atoms, chlorophyll's magnesium is bonded to 4 nitrogens, and water's angle is 104.5°.

The demo is `docs/engine_demo_biology.mp4`: heart, blood vessels, skeleton, digestion, breathing, brain, DNA, haemoglobin and chlorophyll.

## How anatomy works now
- `scripts/build_anatomy.py` downloads the BodyParts3D archive once (md5-checked) and builds each organ listed in `config/assets/anatomy.json`:
  - every part is named by its most specific anatomical term ("trunk of right coronary artery", "anterior leaflet of mitral valve");
  - parts are coloured by textbook convention, with organ-specific rules (pulmonary arteries are blue because they carry deoxygenated blood);
  - units are converted from millimetres and Z-up to metres and Y-up;
  - meshes are simplified with meshoptimizer for real-time rendering.
- In a scene: `{"type": "model", "asset": "anatomy_heart", "id": "heart"}`. Any named part can be labelled: `{"kind": "tag", "target": "heart/wall of right atrium"}`.
- A heartbeat or breathing motion is a `scale` expression. The demo uses a lub-dub pulse at 72 beats per minute.
- The attribution line is stored with each organ, so the reel's credits can show it.
- The demo is `docs/engine_demo_anatomy.mp4`.

## Next, in order
1. **More organs from the same archive, one config line each:** the digestive system (stomach, liver, intestines), kidneys, skeleton, eye, ear and skin.
2. **System views:** organs placed in their true body positions, which BodyParts3D preserves; an "x-ray" skin; exploded views; blood flow along real vessels using the existing `flow` object.
3. **PDB molecules:** a `molecule` type that loads a PDB id (1BNA is DNA, 4HHB is haemoglobin) and draws it in true atomic positions.
4. **EZ-Tree plants:** a `tree` type with growth over time and wind.
5. **Photoreal animals:** once you provide a Sketchfab token (or download chosen models yourself), each with its licence and attribution recorded.

## Known limits
- **Lungs:** BodyParts3D's lung "part-of" set has no separate lobe surface, so lungs show as the bronchial tree with pulmonary vessels. A lung outline needs the "is-a" set or a hand-made translucent shell.
- **A stray vessel piece** still sits below the lungs in the demo, because it is grouped with nearby parts of the same name.
- **CC BY needs credit:** every reel that uses anatomy must show the BodyParts3D attribution.
