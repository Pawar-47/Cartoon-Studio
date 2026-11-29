# Blender Character Foundry — Shared Asset Platform First

## Objective
Produce original, visually compelling, editable cartoon characters using Blender, then export them for Godot production. The Foundry is the first quality-critical domain built on the same Blender foundation that will generate worlds and props.

## Shared platform requirement
Character tools must use common Blender services for scene lifecycle, asset IDs, recipes, materials, geometry utilities, rigging, textures, validation, export, thumbnails, metadata and provenance. These services must also be usable by building, road, vegetation, interior, vehicle, furniture and prop tools.

## Character authoring pipeline
1. Select a versioned original character template/style recipe.
2. Generate/edit body and facial geometry with coherent topology and controlled proportions.
3. Create readable eyes, brows, nose, mouth, ears and silhouette; avoid primitive-looking placeholder faces.
4. Build fitted clothing, footwear, hair and accessories as editable components.
5. Create a reusable humanoid rig, bind skin weights and validate deformation.
6. Author facial expression morphs/visemes and reusable animation-ready rig metadata.
7. Save editable `.blend` source and a versioned recipe.
8. Export GLB/glTF with materials, textures, skeleton, skin, morph targets and stable metadata.
9. Import into Godot 4.7.2, save/reopen a scene and test animation/pose compatibility.
10. Present the actual character to the user for visual acceptance.

## Recipe contract
Persist stable character ID, schema version, template ID, generator version, style preset, body/face parameters, component asset IDs, rig profile, material choices, expressions, source provenance, output hash and dependency versions. Editing regenerates from recipe/source, not destructive edits to the last GLB.

## Quality gates
- Structural: topology, nonzero geometry, rig hierarchy, skin weights, morph targets, export validity.
- Functional: GLB imports, scene saves/reopens, animation/rig data survives.
- Visual: user sees the actual output and judges style, face readability, proportions, clothing fit, hair and overall quality. Automated screenshots/clipping are diagnostics only.
- Do not claim broad rig compatibility based on one fixture.

## Preservation
Keep existing Foundry APIs/UI, recipe persistence, pure-Python generator as prototype/fallback, imported-GLB workflows, modular Quaternius/Kenney catalogues and Godot worker. The Blender authoring path must improve output quality, not break existing projects.


## Foundry v3 — body-first implementation status

The correction brief is a character-generation addendum, not a reduction of the shared Blender factory. The existing `asset_factory.py` entry point still dispatches all non-character domains. Character generation now defaults to the new `scripts/blender/foundry/` package; the former primitive character generator is retained only when a recipe explicitly sets `generator_path: "fallback_prototype"`.

Batch 1 source now defines a single joint/radius specification used by the Blender Skin-modifier body graph and armature, including a head placeholder, torso, arms, four articulated fingers plus thumb per hand, legs and feet. Male/female body radii differ. Bone-heat weights with deterministic segment-distance fallback are smoothed, mirrored and limited to four influences. Integrity diagnostics report connected components, manifold edges, loose vertices, zero-area faces, zero-weight vertices and influence counts. These are implementation claims from source inspection only; Blender execution, Godot import and user visual acceptance remain pending.


## Batch 1 — pose and review instrumentation

The Foundry v3 body path now computes a diagnostic pose battery over arm raise/forward, elbow and wrist flexion/ulnar deviation, forearm and thigh twist, neck/spine motion, hip/knee/ankle/toe motion, fist closure and finger spread. Per-pose output records maximum bidirectional edge-stretch ratio, minimum edge-length ratio, surface-area ratio and volume ratio where Blender exposes it. It explicitly reports garment clearance/seam separation as not applicable until garments exist, and measures elbow, wrist and knee cross-section retention against the 70% rest-radius floor. Weight diagnostics report zero-weight vertices, over-four influence vertices, normalization errors and finger-chain mixing.

The existing Blender factory now emits male and female turnaround views (front/side/back/three-quarter), hand and foot close-ups, all 38 numeric pose cases as rendered PNGs, a six-panel contact sheet, a review index and pose-battery JSON alongside the editable .blend, GLB and integrity JSON. Weight generation now uses smoothstep segment-distance fallback, per-finger chain isolation, mirrored vertex-pair averaging and measured mirrored-weight error. Rig diagnostics compare joint endpoints, parent hierarchy and left/right bone symmetry. The existing Blender-to-Godot verifier copies those review files and rejects a missing/failed Foundry v3 body pose battery. This is source implementation only; no Blender render, Godot import, pose measurements or user visual approval has yet occurred.



## Review delivery

The Blender verification job now publishes the generated pack into
`docs/review-pack/{male,female}/` and commits it to this branch. The owner
judges the real asset from those files; the Actions artifact keeps the `.blend`,
`.glb` and the 38 individual pose renders. `scripts/publish_review_pack.py` is
the only writer. Requirement-by-requirement status against the correction brief
lives in `docs/CHARACTER_FOUNDRY_BRIEF_STATUS.md`.


## 2026-11-29 — Batch 1 measured deformation status

The first real Blender 4.5.17 / Godot 4.7.2 review artifact is available from Actions run #732 (artifact blender-generated-assets). Its body integrity report records 1 connected component, 0 non-manifold edges, 0 wire edges, 0 loose vertices, 0 zero-area faces, 0 zero-weight vertices, maximum 4 influences, normalization error below 1e-6, 0 finger-isolation violations, 0 cross-side leg violations and 0 upper-body leg violations. The measured limb centre-lines pass the 0.02 limit and joint-pivot ratios pass the 0.25 limit. The 42-pose battery still fails: 21 poses exceed the unchanged 1.8 edge-stretch limit, with a worst ratio of 4.11242. The run's test job also exposed two stale source assertions; these are being corrected to test the current algorithm, not to weaken its acceptance criteria. The artifact contains one male proof character only; female generation is still required before the Batch 1 user gate. No visual acceptance is claimed.


## 2026-11-29 — CI #735 follow-up

The pure-Python test job now passes after correcting stale source assertions; no API/fallback tests or acceptance thresholds were removed. Blender/Godot still fails the unchanged 1.8 pose gate: 21/42 poses fail, worst 4.11562. The latest endpoint maps show the broad elbow/knee masks and expanded pelvis band made those transitions worse; those particular envelopes are being rolled back. The wrist handoff expansion improved wrist-extension stretch from 2.9798 to 2.22058 and is retained. The measured head/shoulder seam points to head influence below the actual head start at z=2.04 and shoulder influence above the shoulder pivot; the next pass constrains those boundaries from the shared skeleton/profile. Male-only artifact remains insufficient for the user gate.


## 2026-11-29 — CI #738 follow-up

The owner-authored experimental joint-envelope commit was tested unchanged in CI #738. Blender/Godot remained red: 21/42 poses failed, worst stretch 4.66705; centre-line and pivot gates passed. The wider shoulder/elbow/hip/knee masks and six-pass .42 smoothing moved failures into forearm, hip and neck boundaries. The head start at z=1.90 also left measurable Head influence at the z=1.98 neck-cut loop. The next correction restores narrower measured envelopes, starts Head at z=1.98, localizes Shoulder influence to its shoulder-to-elbow segment, tightens Neck to its canonical radius, and restricts pelvis transfer to the crotch band. No acceptance threshold is changed.


## 2026-11-29 — CI #739 measured outcome

CI #739 passed the pure-Python tests but failed the Blender pose battery (21/42 poses; centre-line and pivot gates passed). The endpoint maps show three specific remaining discontinuities: a short head-base edge collapses to 0.0004079 from 0.009819 at the first head ring; the shoulder-root edge at z=1.918-1.98 has a 0.04 vs 0.52 Shoulder-weight split; and the crotch edge at z=.597-.692 has a near-zero vs .96 Hips-weight split. The next pass makes the first head ring fully Head-weighted, broadens the shoulder-root feather, and softens the pelvis transfer across both z and lateral position. Other elbow/wrist/knee/neck-tilt issues remain open.


## 2026-11-29 — CI #740: head and pelvis topology correction

CI #740 fixed the short head-base collapse, but the pose battery still failed 21/42 (worst neck-turn 5.77573; hip flex 4.43405; arm raise 150 3.65397). Endpoint maps exposed a separate design defect: the post-mirror pelvis transfer was moving LowerLeg, Foot and Toes weights into Hips, although the correction brief permits only upper-thigh groups at the crotch. The current head builder also lofted a wide neck-cut loop directly to the narrower first head ring with hand-built faces instead of the required BMesh bridge. This batch changes the pelvis transfer to upper-thigh groups only, bounds Neck in 3D and by the Chest-to-Neck interval, and bridges the neck loop through two interpolated transition rings to the head profile using bmesh.ops.bridge_loops. Acceptance thresholds remain unchanged.


## 2026-11-29 — CI #741 follow-up

The BMesh bridge and upper-thigh-only pelvis scope executed in Blender without topology/runtime errors. The pose battery remains red: 21/42 failures; worst arm-raise-150 stretch 7.20593, neck-turn 5.47595, hip-flex 2.74744. The hip failure improved from 4.43405 to 2.74744 after lower-leg/foot/toe groups stopped transferring into Hips. The first head-base collapse is resolved, but the head transition feather was too steep across the new intermediate rings and the shoulder window began exactly at the first measured point, leaving a .04/.61 Shoulder split. The next pass widens the shoulder window, softens Head weighting over the three bridge rings, broadens the pelvis lateral feather, and fixes three Ruff E501 line-length errors. No acceptance threshold changes.
