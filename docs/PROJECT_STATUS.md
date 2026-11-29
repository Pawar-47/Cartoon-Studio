# Project Status — 2026-11-28

## Authoritative product direction

Cartoon Studio is an original Pakistani 3D cartoon production studio for children and adults. Pakistani culture is the creative foundation across character design, clothing, architecture, streets, vehicles, props, locations, Urdu dialogue and humour. Existing cartoons are quality references only; characters, stories, designs and intellectual property must remain original.

Blender is the shared authoring and generation platform for characters, worlds, buildings, roads, vegetation, interiors, vehicles, furniture and props. Godot 4.7.2 is the production engine. Browser/FastAPI is the control plane. GLB/glTF is the interchange format. FFmpeg assembles MP4. Blender is not a required installed-app runtime.

## Repository checkpoint

- Repository: Pawar-47/Cartoon-Studio.
- Active development branch: `feature/cartoon-character-foundry`.
- Current work is restricted to this feature branch until Phase 2 is complete.
- `main` remains untouched and is not to be overwritten or merged into implicitly.
- PR #23 remains a draft and must not be merged until the user authorizes integration after Phase 2 and both branches are reconciled.
- The historical Blender/Godot CI workflow was recovered from commit history and temporarily restored on this feature branch to reproduce correction-brief Gate 0. Initial fresh runs exposed the Blender manifold API misuse and subsequent topology/weight issues; later Windows lint and pytest passed at an intermediate checkpoint. The current source corrections are awaiting a fresh full run.

## Existing application foundation

- FastAPI backend, browser workspaces, project persistence and job infrastructure.
- Dashboard, Story Generator, Character Studio and World Builder foundations.
- Character Foundry recipes and generated rigged GLB workflow.
- Blender worker/toolchain, editable `.blend` sources, GLB export and review previews.
- Godot 4.7.2 import/inspection and Blender-to-Godot round-trip verification.
- Existing modular character assets, animation assets and curated CC0 catalogues.
- FFmpeg and episode/render foundations.

These are foundations, not evidence that the complete production studio or episode pipeline is finished. Preserve and extend them.

## Current implementation status

| Area | Status | Verified evidence / remaining limitation |
|---|---|---|
| Shared Blender toolchain | IN PROGRESS | Six initial asset builders exist and run through Blender/Godot CI. They are not the complete Master Brief requirement set. |
| Pakistani character authoring | IN PROGRESS | Male/female procedural characters, Pakistani clothing, editable `.blend`, GLB and preview are generated. Current geometry still needs substantial production-quality refinement. |
| Character rig | PARTIAL | Canonical 19-bone humanoid rig exports and imports. Current component weights are largely rigid; production deformation and full animation controls remain. |
| Facial controls | IMPLEMENTED / CI VERIFIED | 26 morph targets per character: 10 body-shape controls and 16 facial controls including gaze, blink, brow, frown, wide-eye, squint, smile, jaw and phoneme controls. Godot import verification and browser morph-group/preset tests pass. |
| Pakistani clothing materials | IN PROGRESS | Colour palettes and textile metadata are present. This batch adds packed woven/Ajrak-inspired image textures and UV export verification; final CI result pending. |
| World and buildings | EARLY FOUNDATION | Lahore bazaar/shopfront and building blockouts generate; full towns, neighbourhoods, interiors and persistent location authoring remain. |
| Vehicles | EARLY FOUNDATION | Auto-rickshaw blockout generates; other vehicle families and functional controls remain. |
| Vegetation | EARLY FOUNDATION | Mango-tree blockout generates; broader botanical asset coverage remains. |
| Props and furniture | EARLY FOUNDATION | Charpai/chai proof exists; full reusable object catalogue remains. |
| Browser control plane | PARTIAL | Character workflows and browser acceptance tests exist; complete durable production job orchestration remains. |
| Story and Pakistani Urdu | PARTIAL | Story-plan foundations exist; full prompt-to-approved-scene generation and continuity remain. |
| Animation | PARTIAL | Rig, morph and retarget foundations exist; complete motion library, timeline and polished animation remain. |
| Voice and lip-sync | NOT COMPLETE | Urdu TTS, character voice continuity and full dialogue lip-sync are not production-integrated. |
| Episode production | NOT COMPLETE | Complete 5–7 minute scene render, audio mix, MP4 assembly and restart recovery are not yet accepted end-to-end. |
| Visual acceptance | PENDING USER REVIEW | Automated tests prove contracts, not artistic quality. User must inspect actual character/world previews before visual acceptance. |

## Quality and acceptance rule

- No Master Brief requirement may be dropped, replaced with a placeholder, or marked complete because a broad asset category exists.
- Every requirement needs a real capability and evidence.
- Automated functional verification and user visual approval are separate gates.
- The current character previews remain development outputs, not user-approved production characters.
- The current six asset kinds are an initial foundation, not the complete factory scope.

## Immediate implementation priorities

1. Finish packed Pakistani textile texture generation and verify embedded GLB images/materials in Blender and Godot.
2. Improve character silhouette, face topology, hair, hands, clothing fit and deformation quality using the shared Blender tools.
3. Produce a visually reviewable character variant for the user; do not self-approve its appearance.
4. Extend the same authoring primitives into the complete Master Brief environment, interior, vehicle, furniture and prop families.
5. Keep the requirement registry and traceability aligned with real implementation and test evidence.
6. Preserve one active CI run at a time; batch coherent work and do not trigger CI for trivial edits.


## Foundry v3 development update — 2026-11-28

The body-first character path has started on `feature/cartoon-character-foundry`. It is additive to the shared Blender asset platform: world, prop, building, vehicle and vegetation dispatch remains in the same factory. The old primitive character path is explicitly labelled as a prototype fallback, not the default generator.

Implemented in source: a deterministic skeleton/radius table, Skin-modifier graph for one connected body including articulated hands and feet, v2 armature extension while retaining the 19 canonical names, bone-heat weights with deterministic segment-distance fallback and four-influence cleanup, and per-body integrity diagnostics. The verifier now distinguishes the v3 anatomy gate from legacy character checks. Tests were added but have not been run. Blender/Godot runtime verification and user visual review are pending; this is not a production-quality or Phase 2 completion claim.


## 2026-11-29 — Foundry v3 Batch 1 instrumentation added

Added source implementation for a body pose battery, normalized-weight/finger-isolation diagnostics, male/female turnaround render outputs, hand/foot close-ups, review index and pose JSON. The existing verifier copies the review directory and rejects missing/failed pose-battery results. Tests were added but not run. The branch has no Actions workflows following the owner's cleanup, so no CI run was triggered. Blender/Godot runtime and visual acceptance remain pending. Batch 1 remains open.


## 2026-11-29 — Batch 1 rig and review-pack extension

Added finger-chain weight isolation, smoothstep distance fallback, mirrored weight averaging, actual mirrored-weight diagnostics, rig endpoint/hierarchy/symmetry diagnostics, all 38 pose-case renders and a six-panel contact sheet. The verifier now gates these measured rig/weight conditions. These are source changes only; no runtime results or generated images exist yet. Batch 1 remains open.


## 2026-11-29 — Batch 1 cross-section measurement added

The pose battery measures elbow, wrist and knee cross-section radii for every pose and rejects retention below 70% of rest. It also measures joint-pivot offset from cross-section centroid (maximum 0.25 x radius) and limb centre-line offset from the corresponding bone (maximum 0.02 units). The weight builder distributes upper-arm, forearm and thigh influence into twist bones with a smooth 0-to-1 ramp. These checks are implemented but require a successful current Blender/Godot run; Batch 1 remains open.


## Gate 0 status — Blender job reproduced; Batch 1 technical gates remain open

The original CI #630 raw logs were unavailable after the requested Actions cleanup. The historical Blender/Godot workflow was recovered from repository history and temporarily restored on this feature branch. Fresh run #678 exposed the unsupported `MeshEdge.is_manifold` property; BMesh diagnostics fixed that API error. The next Blender run reached anatomy integrity and reported two isolated Skin vertices, 28 cross-digit weight violations and 104 unmatched mirrored vertices. The generator now removes isolated non-surface vertices, restricts finger weights to the nearest chain, uses the brief's 0.02 mirrored-pair tolerance, and distributes limb weights into twist bones. It also measures joint-pivot containment and limb centre-line alignment.

The Windows browser job then failed because that runner has no Blender executable, while the Linux Blender job does. The existing browser acceptance step has been moved into the Linux Blender/Godot job, reusing the already-installed Blender and Godot runtimes instead of downloading a second 380 MB Blender build. The current source and workflow changes are awaiting one fresh full run. Batch 1 remains open; do not start Batch 2 until the real male/female review pack is generated and the user accepts the anatomy.


## 2026-11-29 — Latest Blender integrity result and mirror correction

The latest Blender 4.5.17 run produced a single manifold body: 1 component, 0 non-manifold edges, 0 wire edges, 0 loose vertices and 0 zero-area faces. Weight checks also passed for zero-weight vertices, four-influence limit, normalization and finger isolation. The remaining gate was mirrored-weight error (0.08922502 against 0.02), with 75 vertices lacking a matched counterpart at the 0.02 spatial tolerance. The remaining discrepancy was traced to a second per-vertex influence truncation after mirror averaging; the next change removes that destructive second truncation and records mirror coverage separately. The brief requires mirrored weights to match at mirrored vertices, not that every surface vertex have a one-to-one counterpart. The strict 0.02 weight-error gate remains.


## 2026-11-29 — Pose-battery measurement correction

The latest Blender execution cleared body topology and weight integrity after the mutual-mirror changes, then exposed a flaw in the new measurement code: the cross-section and centre-line samplers included unrelated torso/limb vertices from the same plane, and the pose battery used local XYZ rotations that did not represent the intended world-space poses. The diagnostics now constrain each sample to the expected joint/limb radius from the shared skeleton spec, and pose cases use world-axis quaternions transformed into each bone's local frame. The next run must validate the corrected measurements; no pose or visual gate is claimed yet.


## 2026-11-29 — Shared pose applier

The first run with world-axis quaternion pose cases reached the Blender review renderer but failed because the renderer still expected the old Euler tuple format. The numeric pose battery and the Blender review pack now share one `apply_pose_case` function, so the exact same world-axis quaternion transforms are used for measurements and rendered previews. The latest Blender attempt did not yet reach the corrected pose battery; a fresh run is required.


## 2026-11-29 — Pose diagnostics and failure artifact staging

The latest run showed joint-pivot containment now passes (all six measured offsets are within 0.07 radius, below the 0.25 limit). Limb centre-line sampling still misses some cross-sections because the selected ring is too sparse; it now selects the vertices nearest the expected gender-specific radius and expands the axial slice tolerance. The pose battery records the worst stretched edge and its two endpoint weight maps, plus per-bone weight coverage, to identify the remaining deformation cause. The verifier now stages real .blend, GLB, preview and review images before strict gates so failed technical runs can be inspected without pretending visual acceptance passed. Armature deformation now enables preserve-volume mode.


## 2026-11-29 — Hand, shoulder and hip deformation corrections

The latest review renders show the hand's four finger roots are too close and merge visually; the knuckle/finger radii are being reduced and the finger spread direction corrected outward. Finger-chain weights now blend progressively into the palm near each knuckle, with lower-arm influence capped at 8%. The pose report also showed upper-arm twist weight leaking too strongly into the elbow and upper-leg weights crossing the pelvis midline. Twist share is capped at 35% with a smooth central-segment ramp, and opposite-side leg influences are removed from each side of the body. Shoulder/clavicle motion is now included in arm-raise poses. The next run must prove the resulting deformation, not just the topology.



## 2026-11-30 — Foundry v3 Batch 1 unblocked and made reviewable

The first successful generation run was blocked by an ordinary programming
fault, not by the quality limits of the method: the weight builder's per-side
leg loop rebound the `groups` name that held the vertex-group dictionary, so
Blender aborted with `TypeError: 'set' object is not subscriptable` before it
wrote any mesh, measurement or image. That is fixed. A stale source assertion
about pelvis weighting is satisfied by restoring the guard it describes.

Generated character evidence is now published into the repository at
`docs/review-pack/` by the existing Blender verification job, because Actions
artifacts cannot be opened from the owner's device. The owner's visual
acceptance of the anatomy, which the correction brief requires before Batch 2,
was previously impossible to request.

`docs/CHARACTER_FOUNDRY_BRIEF_STATUS.md` records the honest position: Batch 1 is
partly implemented in source and has never executed successfully; Requirement B
(face), C (clothing), D (headwear) have no implementation at all in the v3 path,
and v3 characters currently export no morph targets, so the expression controls
in Character Studio are driven only by the legacy fallback. No batch is complete
and no character is visually accepted.



## 2026-11-29 — First measured Foundry v3 character

Blender 4.5.17 generated it and Godot 4.7.2 imported it. Body connectivity is
now a measured fact, not a claim: one island, 0 non-manifold edges, 0 loose
vertices, 0 zero-area faces, 3600 triangles, max 4 influences, weight-sum error
8.1e-07, mirrored-weight error 0.0. Limb centre-line alignment passes for all
eight limb bones.

It is not a finished character. Requirement B (face), C (clothing) and D
(headwear) have no v3 implementation, v3 exports no morph targets, and the pose
battery fails the deformation gate in 15 of 38 poses (worst edge stretch 6.24 at
150-degree arm raise) because the joint weight redistribution still uses hard
region tests that create weight discontinuities. The generated male pack is at
`docs/review-pack/male/`.

## Current Foundry Batch 1 — 2026-11-29

CI #729 confirms the CI runtime repair and all pre-pose integrity gates:
topology, weight normalization/cap, finger isolation, twist share, cross-side
leg ownership, mirror symmetry, centre-line alignment and pivot containment
pass. The full male pose battery runs but fails the unchanged 1.8x stretch
limit. Worst measured cases include neck turn 7.242x, left hip flex 8.294x,
hip abduction 6.084x, wrist/arm raise 4.157x, elbow flex 3.604x, T-pose
2.867x and fist 2.234x. Female generation is not yet reached.

The current code batch addresses the measured post-smoothing Head/Neck,
wrist/hand, elbow, thigh-midline and knee transition defects. It is not
verified until CI #730 completes. Batch 1 remains open; no visual acceptance
has occurred and Batch 2 remains parked.


## 2026-11-29 — Latest measured Foundry Batch 1 checkpoint (CI #732)

The existing Blender/Godot verification job generated a real male proof asset and review pack. Body integrity passed: one connected component, zero non-manifold edges, zero wire edges, zero loose vertices, zero zero-area faces, zero zero-weight vertices, four-influence maximum, normalized weights (max error 9.3e-7), zero finger-isolation violations, zero cross-side/upper-body leg violations. Limb centre-line and joint-pivot gates also passed (max .0132828 vs .02; max .11949 vs .25). The pose battery remains red: 21 of 42 poses exceed the 1.8 edge-stretch limit; worst ratio 4.11242. The test job found two outdated source assertions, which are being updated to the current algorithm without changing acceptance thresholds or API/fallback tests. The artifact contains male only; female generation is still missing. Batch 1 remains open; do not start Batch 2 or ask for visual acceptance yet.


## 2026-11-29 — CI #735 deformation follow-up

The pure-Python test suite now passes. The Blender pose battery remains red at 21/42 failures and worst stretch 4.11562 (limit 1.8); centre-line and pivot gates pass. The wider elbow/knee masks and expanded pelvis band worsened deformation, so they are being rolled back based on the actual endpoint weight maps. Wrist extension improved from 2.9798 to 2.22058 with the broader wrist-to-hand handoff. The next correction constrains Head weights to the actual lower head profile and fades shoulder weights above the shared shoulder pivot. Female review output is still missing; Batch 1 remains open.


## 2026-11-29 — CI #738 deformation status

The latest owner-authored experimental joint pass did not pass Blender pose acceptance: 21/42 failures, worst 4.66705. Centre-line and pivot gates passed. The broad smoothing/masks reduced the previous hip maximum from 5.46705 to 4.66705 but increased arm/forearm and neck failures; this is not an acceptable trade. The next pass restores narrower limb envelopes, confines shoulder influence to the shoulder segment, starts Head at z=1.98 and restricts the pelvis band to z=.66-.76. Female generation remains outstanding; Batch 1 remains open.


## 2026-11-29 — CI #739 deformation status

The pure-Python suite passes; Blender pose acceptance remains red at 21/42. The head-base edge collapses by over 24x because the first head ring receives only about 65% Head weight; shoulder-root and crotch seams still have abrupt influence splits. The next pass gives the first head ring full Head influence, widens the shoulder-root feather and blends the Hips transition over a controlled crotch band. Elbow, wrist, knee and neck-tilt failures remain open; no visual gate is passed.


## 2026-11-29 — CI #740 deformation status

The head-base ring is now rigid enough to avoid the previous 24x collapse, but the remaining head/shoulder transition still stretches during arm raise. Hip-flex failure was traced to a correction-brief violation: the midline transfer included lower-leg, foot and toe groups. Neck influence was also using x-only distance and extending below the Chest-to-Neck region. The next batch uses a real BMesh neck/head bridge, upper-thigh-only pelvis transfer and 3D neck envelope. Batch 1 remains open; no visual acceptance is claimed.


## 2026-11-29 — CI #741 deformation status

The neck/head BMesh bridge is now running in Blender and no topology/runtime error was raised. Restricting pelvis transfer to upper-thigh groups materially improved hip flex, but the pose battery remains red. The remaining dominant failures are the head/shoulder transition and neck turn; the shoulder window and head transition still change too abruptly between adjacent bridge rings. The next correction widens those two influence feathers and the pelvis lateral feather while retaining the upper-thigh-only transfer. Female generation and owner visual acceptance remain pending.
