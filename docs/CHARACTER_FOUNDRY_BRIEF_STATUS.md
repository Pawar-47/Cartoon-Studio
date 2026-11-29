# Correction-brief status audit — Foundry v3

This file tracks the correction brief requirement by requirement. It records
what exists in source, what has actually executed, and what is missing. A row
is only marked **verified** when a CI run produced the measurement or image;
source-only work is marked **implemented (unverified)**.

Last updated: after the batch that fixed the weight-builder crash and published
the review pack into the repository.

## Module layout (brief §2.2)

| Module | State |
|---|---|
| `foundry/skeleton_spec.py` | implemented (joint table, radii, bone table, gender variants) |
| `foundry/body_builder.py` | implemented (Skin-modifier body, armature, weights, cleanup) |
| `foundry/diagnostics.py` | implemented (integrity, weight, rig, pose battery) |
| `foundry/__init__.py` | implemented (dispatch + manifest payload) |
| `head_builder.py`, `face_parts.py`, `face_morphs.py` | **missing** |
| `garments.py`, `headwear.py`, `hair.py` | **missing** |
| `rigging.py`, `weights.py`, `drape.py`, `export.py` | **missing** (their current work is inside `body_builder.py` and `asset_factory.py`) |

`asset_factory.py` remains the single entry point and still dispatches every
non-character domain; character dispatch defaults to Foundry v3 and keeps
`character_legacy()` for an explicit `generator_path: "fallback_prototype"`.

## Requirement A — anatomy and connectivity (§3)

| Item | State | Evidence / gap |
|---|---|---|
| A.1 joint table drives mesh and armature | implemented | `skeleton_spec.JOINTS` / `BONES` / `RADII`; no second coordinate table |
| A.2 one continuous body from the Skin modifier + subdivision | implemented (unverified) | `_create_skin_graph` |
| A.3 hands part of the same surface, 4 digits + thumb, 3 segments each | implemented (unverified) | knuckle row + per-digit chains in `SKIN_EDGES` |
| A.3 nails grown from fingertips | **missing** | |
| A.4 feet part of the same surface | implemented (unverified) | heel/ball/toe chain |
| A.5 neck-head bridge with matched loops | **missing** | the head is still three Skin-graph nodes, i.e. the Batch 1 placeholder the brief permits |
| A.6 no voxel remesh for connection | satisfied | no remesh in the v3 path |
| A.7 whitelisted separate parts | n/a yet | one mesh only |
| A acceptance: 1 component, manifold, no loose verts, no zero-area faces | **verified** | first real run: 1 island, 0 non-manifold, 0 loose, 0 zero-area, 3600 tris |
| A acceptance: centre-line ≤ 0.02, pivot inside cross-section | centre-line **verified** (8/8 limb bones); pivot containment **fails** |
| A acceptance: deformation under the pose battery | **fails** — 15 of 38 poses exceed the 1.8 edge-stretch limit, worst 6.24 |
| A.4 feet, A.3 hands | present but the digits point forward instead of down; orientation fix pending |

## Requirement B — face and head (§4)

**Not implemented.** No head builder, no eye sockets, lids, nose, mouth bag,
lips, ears, eyeballs, teeth or tongue. The head is the placeholder sphere the
Batch 1 gate allows.

Consequence that must not be buried: the v3 path exports **no morph targets**,
so the Character Studio expression UI (`character-expression-presets.js`,
`character-morph-groups.js`) and the app's `MORPH_TARGETS` contract are not
driven by generated v3 characters yet. Only the legacy fallback path carries
the 26 morphs. Batch 5 closes this.

## Requirement C — clothing (§5)

**Not implemented in v3.** No body-derived kameez, shalwar, dupatta, footwear
or drape. The legacy fallback still has its primitive tube clothing.

## Requirement D — headwear (§6)

**Not implemented in v3.** No Sindhi topi cut-out arch, no pakol rolled brim;
the legacy fallback still uses lofted rings.

## Requirement E — male and female as separate designs (§7)

Partial. Gender-specific body radii, weights and bones exist; head, face,
hair, garment patterns, defaults and footwear do not differ yet.

## Requirement F — rigging and deformation (§8)

| Item | State |
|---|---|
| 19 canonical names preserved | implemented |
| v2 additions: Toes, 15 finger bones per hand, Eyes, Jaw, twist bones | implemented |
| bone-heat weights with deterministic smoothstep fallback | implemented |
| twist distribution, finger isolation, mirroring, limit 4, normalization | implemented |
| preserve-volume armature deformation | implemented |
| pose battery over all measured ranges | implemented (38 cases) |
| eye/jaw bones driving the mouth and gaze | **missing** (no face geometry, no morphs) |
| simplified mitten finger set for Low Hardware | **missing** |

## Brief §9 — recipe and API compatibility

Not started: no `schema_version` / `generator_version` bump, no
`body_build`, `garment_set`, `kameez_length`, `collar_style`,
`footwear_style`, `dupatta_style`, `drape_enabled`, `topi_variant`,
`pakol_variant`, `skin_tone`, `seed` keys. Existing recipe keys and the
validation contract are unchanged, so nothing regressed.

## Brief §10 — performance budgets

Not measured for v3. `mesh_integrity()` reports triangle count; bone count is in
the manifest. No texture, material or LOD accounting yet.

## Brief §11 — verification and review

| Item | State |
|---|---|
| integrity JSON per character | implemented |
| weight/rig integrity JSON | implemented |
| 38-case pose battery with stretch, volume, cross-section, centre-line, pivot | implemented |
| four turnarounds + hand/foot close-ups + contact sheet | implemented |
| `docs/review-pack/` in-repository publication for the owner | added in this batch |
| expression, viseme, garment, headwear and four-angle headwear renders | **missing** (depend on Batches 2-4) |
| explicit island whitelist report | **missing** |
| Godot 4.7.2 import + `/workspace/Characters` open/save/reopen | gated by the CI job |

## Brief §12 — batch plan position

Batch 1 is the active batch. It has never produced a successful generation run
on the current source: the job crashed in the weight builder before any
measurement or image existed. This batch fixes that crash and makes the
generated pack visible in the repository. Batch 2 must not start until the
owner has seen the Batch 1 pack.
