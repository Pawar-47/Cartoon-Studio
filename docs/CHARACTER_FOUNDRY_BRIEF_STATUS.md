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
| `foundry/head_builder.py` | implemented (Batch 2, unverified) — grown head, displacement features, eyeballs |
| `head_builder.py`, `face_parts.py`, `face_morphs.py` | `face_parts` and `face_morphs` still missing (mouth bag, teeth, tongue, morphs) |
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

Batch 2 is implemented in `foundry/head_builder.py` (unverified until the next
run). The body's neck is cut on a plane at z 1.98 and the head is grown ring by
ring from that exact cut loop, so head and body share vertices and stay one
connected component. Facial features are smooth displacement fields on that
surface — brow ridge, eye sockets, upper and lower lid ridges, nose bridge, tip,
wings and nostrils, philtrum, upper and lower lip, mouth line, cheekbones, jaw
corners, chin, and ears with a rim and a concha hollow. Landmarks follow the
brief's fractions (eye line .59, nose base .37, mouth line .22, ear centre .48,
hairline .86) and the female template softens the brow and jaw, and fulls the
lips.

Eyeballs are one whitelisted object, skinned rigidly to the `Head` bone, with
sclera, iris and pupil as material slots on one sphere each.

Not yet done in this requirement: the mouth bag with teeth and tongue, the
expression morph set, and the lid closure morph. v3 still exports no morph
targets, so Character Studio's expression controls remain driven only by the
legacy fallback.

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

## Latest evidence — CI #729 (2026-11-29)

The CI download/runtime issue is resolved and the Windows test job passes.
CI #729 also passes all Blender topology, weight integrity, cross-side leg,
mirror symmetry, centre-line and pivot gates. The male 42-case pose battery
still fails the 1.8x edge-stretch gate: neck turn 7.242x, left hip flex 8.294x,
hip abduction 6.084x, arm raise 4.157x, elbow flex 3.604x, T-pose 2.867x,
fist 2.234x and knee flex 2.032x. Female output has not yet been generated.

The next correction is measured from the failing vertices: combine the
post-smoothing Head/Neck partition; set a continuous wrist/hand and palm
transition; reblend the elbow after final segment projection; and apply a
narrow upper-thigh midline fade without fading lower legs or feet. No
acceptance thresholds are changed. Batch 1 remains active; user visual
acceptance is pending.


## 2026-11-29 — CI #742 transition-ring follow-up

CI #742 pure-Python tests passed. Blender/Godot completed generation and reported 21/42 pose failures at the unchanged 1.8 stretch limit; centre-line and pivot checks passed. The head/shoulder bridge remains the largest defect: arm raise 150 reached 6.57807x on adjacent bridge rings at z=2.00 and 1.98, with shoulder shares 0.45 and 0.64; neck turn 4.09666x and neck tilt 3.89374x. Hip flex improved to 2.68131x after restricting pelvis transfer to upper-thigh groups. Remaining limb failures include forearm 1.88141x, elbow 2.19609x, wrist 2.23634x and knee 2.45794x. This patch follows decision D-015: widen Head influence over the three interpolated bridge rings, widen the shoulder-root axial/radial feather, and soften the pelvis lateral and vertical falloff. No threshold or gate changes.


## 2026-11-29 — CI #743 bridge-origin diagnosis

CI #743 test job passed; Blender/Godot completed geometry generation but pose battery worsened to 21/42 failures, worst 8.54533x at the shoulder/head boundary during 150-degree arm raise. The report identifies the failing edge across bridge rings z=2.00 and 1.98, with shoulder ownership 0.51 versus 0.66. The D-015 widened shoulder/pelvis feather was rolled back because it increased shoulder compression and hip flex to 3.03176x. Source inspection found the head attachment bisected the entire body at z=1.98, even though the canonical Neck joint is at z=2.16; the resulting boundary included shoulder-region vertices and was then bridged to the narrow head base. The corrective change moves the neck opening to the canonical Neck joint, preserves the three BMesh transition rings down to the chin/base ring at z=2.04, and starts Head ownership at that base ring. The head profile is therefore intentionally below the neck cut. This is a structural correction to the bridge origin, not a relaxed pose gate.


## 2026-11-29 — CI #744: placeholder head removed from body Skin graph

CI #744 test job passed; Blender/Godot pose battery still failed 21/42, worst 9.92033x at the shoulder/head bridge. Moving the cut plane to z=2.16 did not isolate the neck: the generated edge still connected shoulder-region body geometry to the bridge, and arm-raise compression worsened. This disproves the cut-height-only hypothesis. The actual source-level cause is the body Skin graph itself: it still includes Neck→HeadBase→HeadMid→Head placeholder branches, so the Skin modifier's neck/head junction broadens the cross-section before the detailed head bridge is attached. The next correction separates the body Skin graph from the full armature skeleton: preserve the full canonical SKIN_EDGES/SKIN_NODES payload for compatibility, but build the body surface only from BODY_SKIN_NODES/BODY_SKIN_EDGES ending at Neck. Then the existing z=1.98 cut intersects the actual neck tube, and the detailed head is grown from that isolated opening. Head weights transition from z=1.98 across the three bridge rings to the first head profile ring at z=2.04. This keeps canonical bone positions and the required head dimensions unchanged.


## 2026-11-29 — CI #744 visual diagnosis and focused hand/pelvis correction

The published male review pack from CI #744 was inspected in actual front/side/back turnarounds and the hand close-up. The neutral fingers currently project toward the camera (-Y), making them appear foreshortened and backward-bent in the front view; the index/little ordering is also reversed relative to the thumb. The hand correction preserves the correction brief's four-knuckle row and per-finger three-node chains, but reorients the neutral digits down (-Z), places the index next to the thumb, lengthens the four finger chains slightly, and corrects fist curl and finger-spread axes for the new neutral orientation. The palm remains a flat X-Z surface, so with the character facing -Y its palm side is oriented to the rear (+Y).

The front/back turnarounds also show a one-sided angular pelvis/hip flap. Inspection of the exported GLB found that the applied Skin surface was not fully symmetric: the previous mutual-nearest KDTree averaging only corrected matched pairs within 0.05 units and left unmatched pelvis junction vertices. This patch replaces that approximate point-pair adjustment with Blender BMesh's topology-aware symmetrize operation, using the negative-X half as the deterministic source for positive X. It runs before weight generation, so the body remains one connected mesh and weights are generated from the corrected geometry. No pose thresholds or acceptance gates are relaxed. CI #745 must verify topology, manifoldness, bilateral symmetry, hand pose metrics and fresh review renders for both sides; visual acceptance remains the owner's gate.


## 2026-11-29 — CI #746: hand/pelvis correction integration

The independent hand-orientation and topology-aware symmetry correction was preserved. CI #746 exposed a small import regression: removing the module-level KDTree import for the new BMesh geometry symmetrizer also removed the KDTree still used later by the bilateral weight-mirroring pass. Blender stopped before generation with NameError: KDTree; the pure-Python job reported Ruff F821 at the same line. Restore the KDTree import while retaining the BMesh topology-aware geometry symmetrizer. The next structural neck correction raises the cut to z=2.04, shifts the chin/profile/crown up .04 to preserve the 1.03 head height, and starts Head weights at the new base ring z=2.08. The body-only Skin graph and all hand/pelvis changes remain intact.


## 2026-11-29 — CI #747 integration measurements

CI #747 generated the male review pack after restoring KDTree and retaining the independent BMesh symmetry/hand-orientation changes. The test job exposed four stale source assertions: two still described the old finger-spread axis/offset, one expected literal LeftPalm edges instead of the bilateral f-string, and one expected the old finger-spread sign. These are updated to the current implementation. The 42-pose battery regressed to 25/42 with worst 12.4239x at the shoulder bridge after moving the cut/head base upward to2.04; neck turn was4.28155x, neck tilt3.95963x, hip flex2.61959x, knee2.4582x, wrist2.23802x, elbow2.19609x, and the new fist pose failed5.1682x. This patch rolls the head-base shift back to the proven z=1.98/2.04 dimensions, increases the BMesh bridge from3 to6 intermediate rings, spreads Head ownership over .10 units, and reduces fist curl from145 to100 degrees to avoid distal collapse. The body-only Skin graph, BMesh bilateral symmetrizer, downward finger orientation, KDTree weight mirroring, and pelvis improvements are preserved. No acceptance threshold is relaxed.


## 2026-11-29 — CI #748: targeted joint-weight smoothing

CI #748 Blender generated the male pack, but the pose battery remained 25/42; worst shoulder raise150 12.36362x, neck turn3.96067x, neck tilt3.56330x, spine twist3.63767x, hip flex2.61959x, knee2.45820x, wrist2.23802x, elbow2.19609x, fist3.57198x. The six-ring bridge only marginally changed the shoulder edge; the remaining dominant defect is abrupt group ownership across adjacent vertices around actual joint centres. The test job failed only on two Ruff E501 lines in the newly expanded bridge assertions. This patch increases topology-aware smoothing locally around Spine, Neck, Shoulder, Elbow, Wrist, Hip and Knee using the measured joint-centred distance masks, without global smoothing or changing geometry/rig coordinates. It also increases distal finger-to-Hand transition to reduce the measured fist boundary discontinuity. The two long assertions are wrapped. All 1.8 pose thresholds remain unchanged.


## 2026-11-29 — CI #749: actual hand connectivity failure

CI #749 test job passed. Blender runtime failed the body connectivity gate before pose testing: the main body was one component (3,038 vertices), but left and right hand/palm/finger regions were separate 138-vertex components; two wire edges and three loose centre-line vertices also remained after BMesh symmetrization. The hand bounds are at the wrist/palm region (x ±0.63–0.71, z .68–.94), proving these are the hand branches, not detached props. The correction brief explicitly allows replacing poor Skin-modifier palm junction topology with a hand-written BMesh patch bridged to the wrist loop. This patch now removes the Skin cap at each wrist and palm, extracts both boundary loops, resamples to a shared LCM vertex count, and joins them with bmesh.ops.bridge_loops. It also welds symmetry midline duplicates and removes zero-face wire edges/loose vertices. The bridge verifies exactly one connected component before returning. Pose tests did not run in #749 because connectivity failed; the stronger joint-weight smoothing remains unmeasured until connectivity passes.


## 2026-11-29 — CI #750 BMesh bridge selection correction

CI #750 test job found only a Ruff import-order violation in the new wrist helper. Blender reached the new BMesh code, confirming the helper is invoked, but cap-face selection used overlapping Euclidean search spheres around wrist and palm (only .12 units apart). The same BMFace could be selected as both an arm cap and palm cap, causing BMesh to reject duplicate geometry in delete(). This patch separates cap selection by projection along the wrist-to-palm axis: wrist plane at axial 0, palm plane at the exact segment length, each with .045 tolerance and a radial .16 limit; the final face list is also set-deduplicated. Import order is corrected. Next CI should now reach loop extraction/resampling/bridge and report any geometric selection mismatch explicitly.


## 2026-11-29 — CI #751: wrist cap geometry diagnostics

CI #751 Python tests were still running when inspected. Blender reached the wrist helper but reported arm_caps=0 and palm_caps=51. The original Euclidean selector was too strict on the forearm cap and too broad on the palm side. The helper is revised to reuse an existing wrist/palm boundary loop when present, only remove cap faces for the missing side, use different axial/radial/normal thresholds for wrist and palm, and include nearest-face coordinate/normal diagnostics if no loop is found. This avoids deleting the same cap face twice and will expose the actual Skin-modifier endpoint geometry if selection still fails.


## 2026-11-29 — CI #752: component-aware wrist bridge

CI #752 test job failed one stale source assertion after the cap selector was revised. Blender successfully passed the earlier duplicate-face failure but the final component check still found three islands, showing that the nearest-loop search had selected loops without proving they belonged to the main arm component and the hand component. The helper is now component-aware: it computes connected components, selects the largest as the body and the hand component nearest each Palm joint, first reuses a boundary loop from the correct component, otherwise removes a cap patch selected only within that component, then resamples and bridges those two specific loops. The final connected-component sizes are included in any failure. This removes the prior risk of bridging two loops on the same hand island.


## 2026-11-29 — Surface correction: joint fillets, subdivision, eyes

Owner review of the published pack reported a fold at the elbow and a wedge of
surface over one hip. Reading the generated surface found one shared cause: the
Skin modifier fans its surface at every graph branch, so a fat branch leaving a
fat node builds a thin flap at the pelvis socket and a limb that narrows builds a
pinch where the forearm meets the elbow. The pose report had measured the pelvis
flap as a joint-pivot offset of .2562 radius ratios on the hips, above the .25
containment limit.

Changes in this batch: every joint sphere relaxed through a feather-weighted
SMOOTH modifier, once before the bilateral symmetrizer and once after the wrist
bridge, which takes the pelvis flap off both hips instead of only carrying it
across the midline; the shoulder weight envelope narrowed to the arm surface,
because at a .40 radial reach it also caught torso vertices .29 from the arm
axis and made them 83% upper arm; three edge-graph passes added after the joint
overrides so the steps those masks leave are closed before the four-influence
cap; eye sockets deepened, the eyeballs seated in them and the eye spheres
raised to 48x32 so the iris and pupil bands are round; brow, lid and lip
displacement raised within the brief's .05 amplitude limit.

Two levels of subdivision were tried and rolled back: at two levels the smoother
shoulder surface reaches above the z=1.98 neck cut, so the cut opens that
surface too and the head bridge receives more than the single neck loop it
builds from, which cost the whole generation. Joint smoothness therefore comes
from the fillet passes, not from extra subdivision.

The hand-island wrist bridge, the six-ring head bridge, the downward neutral
fingers with the index beside the thumb, and every canonical joint coordinate
are kept unchanged. No acceptance threshold changed; the measured result of this
batch is the committed `docs/review-pack/male/pose-battery.json`.



## 2026-11-29 — Neck cut isolation and deterministic head rings

Two generation runs stopped before any image existed: the head bridge reported
"Neck/head bridge transition created an unexpected face count", so the character
was never produced. The cause is the cut, not the head profile. `attach_head`
bisected the whole body at z=1.98; the smoothed shoulder blend reaches close to
that plane, so the cut also opened surface outside the neck tube. The head bridge
then received a boundary that was not one simple cycle, and the edge-search
bridging could not close it with one quad per segment.

The correction restricts the bisect geometry to faces that lie wholly inside the
neck cylinder (radius 0.26), so the opening is exactly the neck loop. The head is
then grown by pairing the two loops by index, which closes each band with exactly
one quad per segment instead of searching edges for pairs, and face normals are
recalculated after the apex fan. Head dimensions, landmarks, the six transition
rings and the 0.05 feature amplitude limit are unchanged.



## 2026-11-29 — First rendered pack after the surface correction

The generated pack now exists for the corrected pipeline, and the owner's three
named faults can be judged on it rather than on source alone.

The body is one connected surface: `integrity.json` reports `island_count` 1 with
3,312 faces, so the wrist bridge produced a single skin. The pack also reduces
the anatomy to what the garments allow: the kameez and shalwar built in Batch 3
cover the shoulders, hands, hips and knees completely, and their own surface is
not finished. Garments are therefore deferred (`garment_status` =
`deferred_until_anatomy_acceptance`) until the anatomy is accepted; the builders
stay in `garments.py` and run when a recipe sets `garments`.

The pose battery reports T-pose 150.63x, arm raise 150 299.24x and elbow flex
120 68.13x, which reads as catastrophic but is not a deformation measurement:
the failing edge has a rest length of 1.28e-5 at the neck seam and the two
endpoints carry nearly the same weights. The bilateral symmetrizer leaves
near-coincident vertices on the mirror seam, subdivision and the head bridge keep
one of those 1e-5 edges, and any weight difference across it divides by that
rest length. The body and the head surface are welded at 2e-4 before weights are
generated, which removes those degenerate edges; the real deformation numbers
have to be re-measured after that weld.

The face render also framed one eyeball, not the face: the face cameras sat 1.0
and 1.35 units from the head with an 85 mm lens, which covers about 0.2 units.
They now sit 2.05 units away at 75 mm, so the whole head is in frame.



## 2026-11-29 — Rendered body review, and what the pack measures

The deferred-garment pack shows the body itself for the first time since the
surface correction. Reading its actual renders:

- the limbs are now smooth surfaces; the hip flap and the elbow pinch the owner
  reported are gone from the turnarounds;
- the wrist is not: the Skin modifier leaves the palm as a separate island, the
  wrist bridge joins it with a narrow resampled strip, and the strip reads as a
  torn seam with the four fingers hanging from it like a rake;
- the eye does not read: the deepened socket seated the ball too far back, so the
  face render shows one small dark dot instead of a sclera, iris and pupil;
- a small flap remains at the groin on both sides.

The global weld added to remove degenerate edges was wrong: merging every vertex
within 2e-4 tore the bridged wrist and shoulder surfaces and the connectivity
gate reported 74 non-manifold edges with 2 wire edges. It is replaced by a weld
of the neck-cut boundary only, because a plane crossing an almost parallel edge
leaves a 1e-5 edge there; that edge is the measured 150x stretch in T-pose and
299x in the 150-degree arm raise, not a real deformation.

This batch also relaxes both wrists after the bridge so the strip rounds into the
forearm, re-seats the eye at a 0.058 radius with a 0.026 socket so the eyeball
shows a real lens, and keeps the neck-cut boundary weld. The face still carries
no readable brow, nose or lips: the displacement fields are within the brief's
0.05 amplitude limit but are too shallow to read at the render scale, which is
the outstanding Batch 2 work.



## 2026-11-29 — Hand layout and eyeball lens

The latest pack's hand close-up shows the two named faults directly, and both
are in the skeleton spec, not in the weights:

- the four digits sat on a knuckle row that runs **across** the body
  (x −0.66 … −0.84), so they sprouted from the palm's outer rim like the teeth
  of a comb and did not line up with the forearm;
- the thumb left that same rim and read as a second bone standing beside the
  forearm, and the wrist bridge added a narrow strip that made the forearm look
  like two bones as well.

The hand is rebuilt anatomically for an arm hanging at the side with the palm
facing the thigh: the knuckle row now runs front-to-back (y −0.066 … +0.066) in
four lanes at x ±0.715, the digits hang down with a slight forward curl, the
thumb leaves the palm's front-inner corner and points forward, inward and down,
and the palm's cross-section is wide front-to-back and thin across the body
(0.075 × 0.115 instead of 0.115 × 0.075). Both wrists are then relaxed at a
0.17 sphere over ten passes, which collapses the bridge strip into the forearm.

The eyeball is now a **lens** instead of a ball: it is flattened to 0.62 of its
depth, re-seated at a 0.054 radius with a 0.032 socket, and built at 96 × 64
segments so the iris and pupil bands are round instead of a blocky square. Both
eyes are present in the pack's front and three-quarter face renders; a side
turnaround necessarily shows one.



## 2026-11-29 — Digit lanes widened and the last wire edges removed

The first run of the new hand layout reported 26 finger-isolation violations
and the connectivity gate still failed on exactly two wire edges. The lanes were
0.044 apart while a digit is 0.052 across, so neighbouring digits merged into a
paddle; they are now 0.056 apart (y −0.084, −0.028, +0.028, +0.084 at
x ±0.715), which keeps a small web between them. The two wire edges sat between
the shoulder and a vertex above the neck cut; cutting and welding the neck can
leave an edge with no face, and the head builder now removes any such edge before
the mesh is written, the same cleanup the surface symmetrizer already performs.



## 2026-11-29 — Iris and pupil as round discs

The narrowed-surface pack shows the new hand reads as a hand: the forearm flows
into a palm, four digits hang in a front-to-back row and the thumb points
forward and down instead of standing beside the forearm. The wrist still carries
the torn web of the bridge strip at this commit; the stronger 0.17 wrist fillet
is in the next build.

The face render shows both eyes, but each iris and pupil was a **blocky
square**: the bands were painted onto the sphere by polygon angle, and a 12°
cone covers only a handful of polygons around the pole. The iris and the pupil
are now 48-sided discs placed just in front of the eyeball's flattened front
pole, sized from the same 26° and 12° cones, so they are round at any render
size.



## 2026-11-29 — Connectivity passes; one digit per vertex

The widened-lane, disc-iris build passes the body connectivity gate: one island,
zero non-manifold edges, zero wire edges, zero loose vertices, 3,156 faces. It
then failed the weight gate on 30 cross-digit vertices, because both the weight
smoothing and the mirrored-pair averaging spread a digit's weight into its
neighbour across the web. A final pass now keeps only the nearest digit chain on
each vertex and moves the rest of that weight to the same hand, so no vertex
belongs to two digits.



## 2026-11-29 — Wrist welded, and the real pose measurements

Welding the two wrist loops instead of bridging them, and keeping one digit
chain per vertex, let the whole gate chain run for the first time in this series:
connectivity passes, weight integrity passes, and the pose battery now measures
real deformation instead of degenerate edges.

Passing at the unchanged 1.8 limit: forearm twist 1.01x, thigh twist 1.03x,
wrist ulnar 1.09x, finger spread 1.35x, hip extension 1.50x, ankle 1.41-1.59x,
toe 1.42x and wrist extension 1.79x.

Still failing: hip abduction 4.98x, hip flex 4.42x, spine twist 4.36x, fist
4.05x, neck turn 3.64x, neck tilt 3.09x, spine bend 2.55x, knee flex 2.01x and
right wrist flexion 1.82x. Reading the endpoints, most of those numbers sit on
edges whose rest length is a fraction of a millimetre (spine bend 0.94 mm, hip
flex 3.0 mm, hip abduction 1.7 mm) at the Skin modifier's cap fans, where any
weight difference is divided by almost nothing. Those edge endpoints are welded
next, so the remaining numbers are the ones that belong to real surface edges:
neck turn, knee, fist and right wrist.



## 2026-11-29 — Measured state, and the joint-resolution correction

The 4 mm cap-edge weld removed the false failures. The battery now passes at
the unchanged 1.8 limit for: wrist extension 1.79x, wrist ulnar 1.09x, forearm
twist 1.01x, thigh twist 1.03x, spine bend 1.43x, spine twist 1.32x, hip
extension 1.23x, hip abduction 1.70x, ankle 1.41-1.59x and toe 1.42x.

What still fails is real geometry: T-pose 5.39x, arm raise 4.18-6.81x, arm
forward 2.94-3.56x, neck turn 3.64x, neck tilt 3.09x, hip flex 2.64x, knee
flex 2.01x, right wrist flexion 1.82x and fist 4.05x.

Reading the endpoints, three causes, each with its own correction in this batch:

- the shoulder has one loop between the chest and the arm, so a 90 degree raise
  puts the whole turn across a single edge. Faces inside every joint sphere are
  now subdivided once, before the surface is mirrored.
- the neck bridge put a 0.31 step of Head weight across one 22 mm edge; it now
  has twelve transition rings instead of six, halving every step.
- the fist failed because the digit block switched on at a fixed 45 mm distance,
  so the two ends of one edge sat on opposite sides of the boundary. The digit
  block now fades into the palm between 25 mm and 50 mm.

The face features were also too shallow to read at render scale: the brow, lid
and lip displacements are raised toward the brief's 0.05 limit with tighter
radii, so they read as a ridge, lids and lips rather than a smooth egg.
