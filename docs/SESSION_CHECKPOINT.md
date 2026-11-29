# Session Checkpoint — 2026-11-28

## Resume identity
Repository: Pawar-47/Cartoon-Studio
Working branch: feature/cartoon-character-foundry
HEAD at checkpoint: ce9530543f31b5653bed96694286e660d19b206c
Old main at checkpoint: f6d9001b79f1cfb3108561f31c6ab6a88ebc7a23
Default branch at checkpoint: main
Latest feature CI: #630 / run 46106043505 — FAILURE (Blender-to-Godot verification job); inspect raw logs before diagnosis.

## Strategy to retain
Blender is the shared authoring/generation foundation for characters, worlds and props. Godot 4.7.2 is the production engine. Browser/FastAPI controls projects and jobs. GLB/glTF is interchange; FFmpeg assembles MP4. Blender is not an installed-app runtime dependency.

## Current task
Rewrite all repository documentation to align with this strategy, preserving existing implementation and old main. This docs batch must not change application code or trigger full packaging CI.

## After docs
1. Verify only documentation files changed.
2. Complete independent primary-branch promotion safely without overwriting old main or merging PR #23.
3. Inspect CI #630 logs and fix actual issue in a separate batch.
4. Resume real Blender tool development, starting with high-quality character authoring and shared world/prop primitives.

## User workflow
English only; concise substantive reports; no redundant CI; no extra branches; commit/push coherent batches; report what was implemented and actually tested. The user decides visual acceptance by seeing the generated assets.


## Resume checkpoint — Foundry v3 Batch 1 in progress

Continue on `feature/cartoon-character-foundry` only. Keep `main` untouched and PR #23 draft. The character correction brief supplements the shared Blender asset-generation strategy and must not narrow it.

Code added: `scripts/blender/foundry/skeleton_spec.py`, `body_builder.py`, `diagnostics.py`, package entry point and default dispatch from `asset_factory.py`. The former character builder is preserved as explicit `fallback_prototype`. The Blender verifier has a Foundry v3 integrity/import path and retains the legacy checks. A pure-Python test module was added.

Not yet tested: pytest, Blender generation, Blender topology/weights, Godot import, review images. No Actions workflows have been restored. Historical CI #630 is unavailable; do not invent its failure cause. Next action is execute pure-Python tests and resolve issues, then run male/female Blender-to-Godot verification on an approved runner and stop for user visual review.


## Resume checkpoint — 2026-11-29

Feature branch head at this checkpoint: `6d928f6abc325ec20c2e9d82e9ff8a62778d5843`. Batch 1 now includes the body graph/armature/weight path, mesh integrity report, pose-battery measurement source, weight integrity measurements and configured male/female review renders (four turnarounds plus hand/foot close-ups). The verifier copies review directories and pose JSON and checks the pose battery. Test additions exist.

Still unverified: Python test execution, Blender generation, actual mesh manifold/island counts, bone-heat success/fallback, pose measurements, GLB export, Godot 4.7.2 import, review images, target hardware budgets and user visual approval. No workflows were recreated and no CI was run. Continue with Batch 1 runtime validation; Batch 2 is gated on owner review.


Latest Batch 1 source additions: smoothstep fallback; finger-chain isolation; bilateral weight mirroring and actual mirrored-weight error; armature endpoint, hierarchy and bilateral symmetry metrics; 38 rendered pose cases; six-panel contact sheet. Tests are source assertions only and remain unexecuted. No Blender or Godot runtime is available in this session, and no Actions workflows have been recreated.


The pose battery now measures elbow/wrist/knee cross-section retention at a 70% minimum against rest-pose radii. No measured results exist until the Blender runtime executes.


Gate 0 remains unresolved. The original #630 raw logs and run record were removed by the requested cleanup; main's current CI workflow does not contain the Blender-to-Godot verification job. No new workflow is authorized. Current source changes are untested. Batch 1 remains incomplete and Batch 2 must not start.



## Resume checkpoint — Batch 1 crash fix and in-repository review pack

HEAD at checkpoint: `e7778a2`. Both jobs of run 46232224816 were red for
concrete, diagnosed reasons:

- `blender-runtime` — Blender reached the weight builder and raised
  `TypeError: 'set' object is not subscriptable` at
  `body_builder.py:540`. The per-side leg loop used `for side, groups in (...)`,
  which rebound the `groups` name that held the vertex-group dictionary. Renamed
  to `side_leg_groups`.
- `test` — 227 tests passed, one failed: a stale source assertion expecting a
  pelvis-midline guard that had been dropped from the weight builder. The guard
  is restored properly (leg influence now fades to zero on the centre column
  above the hip cap, reaching zero at the hip joint height) rather than the
  assertion being relaxed.

Added: `scripts/publish_review_pack.py`, which copies the generated turnarounds,
close-ups, contact sheet, `integrity.json` and `pose-battery.json` into
`docs/review-pack/{male,female}/`, and two CI steps that run it with
`if: always()` and commit the result back to this branch. Actions artifacts were
never reachable from the owner's device, so the owner could not previously see
any generated image at all. The `blender-runtime` job now takes
`permissions: contents: write` for that commit only.

Added: `docs/CHARACTER_FOUNDRY_BRIEF_STATUS.md`, the requirement-by-requirement
audit against the correction brief.

Still unverified: Blender generation, real integrity and pose numbers, Godot
import, and the owner's visual acceptance. The next run is the first one that
can produce them.



## First measured generation — 2026-11-29, CI run 46232943631

Blender 4.5.17 generated the male Foundry v3 character and Godot 4.7.2 imported
it. The generated pack is committed at `docs/review-pack/male/`; the run's
artifact holds the `.blend`, the `.glb` and the 38 individual pose renders.

Measured body (`integrity.json`): 1802 vertices, 1800 faces, 3600 triangles,
1 island, 0 non-manifold edges, 0 wire edges, 0 loose vertices, 0 zero-area
faces, 0 zero-weight vertices, maximum 4 influences, weight-sum error 8.1e-07,
0 finger-isolation violations, 0 upper-body leg-weight leaks, 0 twist-share
violations, mirrored-weight error exactly 0.0 over 836 pairs (92.8% coverage).
Failing: `cross_side_leg_violations` = 1, one vertex carrying an opposite-side
thigh group after joint redistribution.

Measured rig (`pose-battery.json`): limb centre-line alignment passes for all
eight limb bones at the 0.02 tolerance. Joint-pivot containment fails. Edge
stretch fails in 15 of 38 poses against the 1.8 limit: arm raise 150 degrees
6.24, arm raise 90 degrees 4.26, arm forward 90 degrees 3.93, spine bend 3.35,
hip flex 3.16, t-pose 2.93, elbow flex 2.66, hand fist 2.54, knee flex 2.30,
finger spread 2.63, neck turn 2.39, hip abduction 2.02. Cross-section retention
passes almost everywhere (0.97 or better), so the failure is localised worst
edges rather than wholesale collapse.

Visual reading of the pack: the body is one continuous silhouette with no seam
between limbs and torso, five separated digits per hand and a distinct foot —
the connectivity goal is visibly met. It is not acceptable as a character: the
head is the Batch 1 placeholder egg, proportions are still childlike (chest too
narrow against the hips, straight tube arms, pinched ankles), the hand is
rotated so the digits point forward instead of down, and the review cameras
framed the figure at a third of the frame, which made judging harder than it
needed to be.

Cause of the stretch failure, from the code: the shoulder, hip, elbow and knee
"joint redistribution" steps overwrite weights inside a hard region test
(`if -0.20 <= shoulder_t <= .70 and distance <= .30`). Weights therefore jump
discontinuously at the region boundary, and the worst edge in each failing pose
spans exactly such a boundary. The fix is a continuous falloff instead of a
region gate, which is a redesign of `_create_armature_and_weights`, not a
threshold relaxation.

This batch fixes the one-sided leg leak by re-applying the anatomical side rule
after joint redistribution, tightens the review cameras so the figure fills the
frame, and moves the torso and limb radii toward adult proportions. The stretch
redesign and Batch 2 (head and face) are the next work.



## Batch 2 — grown head and face

Added `scripts/blender/foundry/head_builder.py`. The body's neck is bisected at
z 1.98; the head is grown from that cut loop as 14 profile rings plus a crown
apex, so the head shares the body's boundary vertices and the body stays one
connected component with no bridge operation. Features are Gaussian
displacement fields on the grown surface, not placed primitives: brow ridge,
eye sockets, lid ridges, nose bridge/tip/wings/nostrils, philtrum, lips, mouth
line, cheekbones, jaw corners, chin, ears with rim and concha. The female
template softens the brow ridge and jaw and fulls the lips.

Eyeballs are one whitelisted object skinned to the `Head` bone with sclera,
iris and pupil material slots. Two face renders (`face-front`,
`face-three-quarter`) were added to the review pack and to the in-repository
publisher, and the contact sheet now shows the face.

Unverified: the whole of Batch 2. No run has executed this code. The remaining
correction-brief work is Batch 3 (body-derived kameez, shalwar, footwear and
drape), Batch 4 (Sindhi topi, pakol, rooted hair, dupatta), Batch 5 (morph and
viseme set with jaw and eye bones) and Batch 6 (modular kit, budgets, LOD).

## 2026-11-29 — Pose battery evidence and active correction

CI #729 completed both jobs successfully on the test side and executed the full
male Blender pose battery. All topology/weight integrity gates passed:
connected/manifold body, influence cap/normalization, finger isolation,
twist-share, strict cross-side ownership, bilateral mirror error, limb
centre-line (<=0.02) and pivot containment. The female pack remains blocked
until the male pose gate passes.

The male pose battery still fails the 1.8x stretch gate. Latest measured worst
cases: T-pose 2.867x; wrist/arm raise 4.157x; elbow flex 3.604x; fist 2.234x;
neck turn 7.242x; neck tilt 1.978x; left hip flex 8.294x; hip abduction
6.084x; knee flex 2.032x. The current correction batch is based on the exact
vertex coordinates and weight maps in CI #729:
- The neck/head surface needs one combined post-smoothing Head/Neck partition,
  not separate pre-smoothing masks.
- Wrist/hand weights need a continuous 0.95 target through the wrist transition;
  palm webbing uses a continuous front/height mask and 0.95 palm target.
- Elbow weights need a final post-projection upper/lower reblend.
- Upper-thigh weights need a narrow midline fade after final projection, while
  lower-leg/foot/toe weights must not be faded toward Hips near the centreline.
- Knee and hip blend shares remain smooth and the acceptance thresholds stay
  unchanged.

Do not proceed to Batch 2 or request visual acceptance yet. The male pose gate
must pass and both male/female review packs must be generated first.


## Resume checkpoint — CI #732 measured pose failures (2026-11-29)

Branch: feature/cartoon-character-foundry only. Latest CI #732 produced artifact blender-generated-assets from Blender 4.5.17 / Godot 4.7.2. Integrity passed: 1 island, 0 non-manifold/wire/loose/zero-area, 0 zero weights, max 4 influences, normalized weights, 0 finger isolation, 0 cross-side and upper-body leg violations. Centre-line max .0132828 <= .02; pivot ratio max .11949 <= .25. Pose battery failed 21/42 poses at the unchanged 1.8 stretch limit; worst 4.11242. The failing edge maps identify elbow/wrist, shoulder/head, neck/shoulder, pelvis and knee transitions. The test job failed on two stale assertions: expected global six-pass smoothing and expected an obsolete ownership comment/order. Update those assertions to the current measured algorithm without weakening any acceptance check. Artifact contains male only; female output remains required. Do not proceed to Batch 2 or request visual acceptance until both genders and all technical gates pass. Keep main untouched.


## Resume checkpoint — CI #735

Branch remains feature/cartoon-character-foundry; main untouched. CI #735 pure-Python tests passed. Blender/Godot pose battery failed 21/42 poses at the unchanged 1.8 edge-stretch limit; worst 4.11562. Centre-line and pivot gates passed. The measured run showed broader elbow/knee masks and a wide pelvis midline band worsened deformation; roll them back/narrow them. The wider wrist-to-hand transition improved wrist-extension stretch from 2.9798 to 2.22058. The head/shoulder seam is tied to Head influence below the head profile's z=2.04 start and shoulder influence above the shoulder pivot. Female output is still missing. Do not proceed to Batch 2 or request visual acceptance.


## Pending verification — measured seam correction

Commit 34aaa621e0d179e610ef39529ccb76da1644352e restores the narrower elbow/knee transitions, constrains the pelvis correction to the measured crotch band, keeps the improved wrist handoff, starts Head influence at the lower head profile and strengthens the shoulder-root fade. The test expectations were updated to those exact rules; no acceptance threshold was changed. Run the existing CI once before any further push.


## Resume checkpoint — CI #738

Branch: feature/cartoon-character-foundry. CI #738 tested the owner-authored experimental joint pass. Blender/Godot failed 21/42 poses, worst 4.66705; centre-line and pivot gates passed. Failures concentrated at shoulder/chest, forearm, neck, hip and knee transitions. Pure-Python suite had one stale head-envelope assertion. Next correction restores narrow limb envelopes, localizes Shoulder to its bone segment, starts Head at z=1.98, tightens Neck to its canonical radius and restricts Hips transfer to the crotch band. Keep main untouched; female output and owner visual acceptance remain pending.


## Resume checkpoint — CI #739

Branch: feature/cartoon-character-foundry; main untouched. CI #739 pure-Python tests passed; Blender/Godot failed 21/42 poses while centre-line and pivot gates passed. Critical edges: head base .009819 to .0004079; shoulder-root .04/.52 Shoulder split; crotch .00/.96 Hips split. Next pass fully weights the first head ring to Head, widens the shoulder feather and smooths the crotch Hips transition. Elbow/wrist/knee/neck tilt remain open. Female output and owner visual acceptance are pending.


## Resume checkpoint — CI #740

Branch: feature/cartoon-character-foundry; main untouched. CI #740 generated the new head base but still failed 21/42 poses; centre-line and pivot gates passed. The pure-Python suite failed one stale pelvis assertion. The latest code correction implements the correction brief's neck/head bridge with bmesh.ops.bridge_loops and transition rings, restricts pelvis transfer to upper-thigh groups, and uses a 3D Neck radial envelope with a Chest-to-Neck vertical range. Female output and owner visual acceptance remain pending.


## Resume checkpoint — CI #741

Branch: feature/cartoon-character-foundry; main untouched. BMesh neck/head bridge executed without topology errors. CI #741 pose battery failed 21/42; worst arm raise 150 7.20593, neck turn 5.47595, hip flex 2.74744. Centre-line and pivot gates pass. Upper-thigh-only pelvis transfer improved hip flex from 4.43405 to 2.74744. Pure-Python job failed only three Ruff E501 lines in radial Neck math. Next pass widens shoulder/head transition feathers and fixes formatting. Female output and owner visual acceptance remain pending.


## Resume checkpoint — CI #742 (2026-11-29)

Branch: feature/cartoon-character-foundry; main untouched. CI #742 run 46243338280: test job PASS; Blender/Godot runtime FAIL only on the 42-pose battery (21/42). Integrity, centre-line and pivot gates pass; stretch threshold remains 1.8. Measured worst: arm raise 150 6.57807x across adjacent BMesh bridge rings z=2.00/1.98; neck turn 4.09666x; neck tilt 3.89374x; hip flex 2.68131x; knee flex 2.45794x; wrist flex 2.23634x; elbow flex 2.19609x. The previous CI #741 corrections (BMesh bridge, upper-thigh-only pelvis ownership) are retained. This patch implements D-015: head transition feather .08→.12 over bridge rings, shoulder window/radial feather widened, pelvis lateral/vertical feather softened. Next run once; inspect the new pose battery and address the largest remaining edge clusters. Female output still pending; do not ask for visual acceptance or begin Batch 2 until both gender packs and all technical gates pass.


## Resume checkpoint — CI #743 (2026-11-29)

Branch: feature/cartoon-character-foundry; main untouched. CI #743 run 46243695943: test PASS; Blender/Godot runtime FAIL on pose battery (21/42), centre-line and pivot gates pass, stretch limit 1.8 unchanged. Worst arm raise 150 8.54533x at adjacent bridge rings z=2.00/1.98; neck turn 3.36689x; neck tilt 3.27608x; hip flex 3.03176x; knee 2.45794x; wrist 2.23634x; elbow 2.19609x. The D-015 broad shoulder/pelvis feathers worsened the shoulder and hip metrics and have been reverted. Root cause identified: head builder cut at z=1.98, which intersects the broad upper torso/shoulder cross-section instead of the canonical neck opening. Next patch moves the neck cut to skeleton_spec.JOINTS[Neck][2] (2.16), bridges the isolated neck opening down to the head base at z=2.04 using the existing three BMesh transition rings, and starts Head weighting at the base ring. Update geometry tests to recognize the profile base below the neck opening. Next: run one CI, inspect topology and pose report. No visual acceptance or Batch 2 expansion until male and female outputs and all technical gates pass.


## Resume checkpoint — CI #744 and structural correction (2026-11-29)

CI #744 run 46244114123: test PASS; Blender/Godot generated the mesh but pose battery FAIL (21/42), centre-line and pivot gates pass, threshold 1.8 unchanged. Worst shoulder/head edge 9.92033x; neck turn 4.56978x; hip flex 2.68131x; knee 2.45794x; wrist 2.23634x; elbow 2.19609x. Moving the cut plane to the canonical Neck joint z=2.16 did not solve the issue: the Skin graph still included placeholder head branches, so the neck/head junction remained wide and the head bridge still touched shoulder-region geometry. The next structural fix preserves full SKIN_NODES/SKIN_EDGES for canonical skeleton compatibility but introduces BODY_SKIN_NODES/BODY_SKIN_EDGES excluding HeadBase, HeadMid and Head. The body Skin modifier ends at Neck; head_builder then cuts the neck tube at z=1.98 and grows the real head from that isolated neck opening to the first profile ring z=2.04. The canonical Neck/Head bones remain unchanged. Head weight transition starts at z=1.98 and completes across the three bridge rings. This is intended to remove the placeholder junction that created the shoulder/head edge, without changing head height or rig coordinates.


## Resume checkpoint — focused hand/pelvis correction (2026-11-29)

Branch: feature/cartoon-character-foundry; base HEAD 73a9c71e089739d4390b76b3645bad438a1b9c32; main untouched. CI #744 male review pack visually confirms: fingers point forward (-Y) instead of hanging down (-Z), index/little finger order is reversed relative to the thumb, and the fist/spread pose axes follow the old orientation. The patch preserves the correction-brief-required four-knuckle row and per-finger 3-node chains, reorients digits downward, puts index beside thumb, lengthens digits modestly, and updates flex/spread axes. The same review shows a one-sided angular pelvis flap. GLB inspection found the current surface was not fully mirrored; the previous KDTree symmetrizer only adjusted mutual nearest pairs within 0.05 and left unmatched pelvis vertices. The patch replaces it with BMesh topology-aware symmetrize (-X to +X) before weight generation. Next: run one CI; inspect Blender test and 42-pose battery, exact bilateral mesh symmetry, manifold/connectivity gates, and new hand/pelvis review renders. If CI passes, request owner visual review of actual generated male/female assets. Batch 1 remains active.


## Resume checkpoint — CI #746 and combined correction (2026-11-29)

Latest independent commit bf62942 adds downward neutral fingers, corrects finger ordering/curl/spread axes, and replaces approximate KDTree geometry mirroring with BMesh topology-aware symmetrize from -X to +X. Preserve these changes. CI #746 run 46244783449 failed the Python job with Ruff F821 and Blender runtime with NameError: KDTree because the top-level import was removed even though the later weight-mirroring stage still uses KDTree. Restore the import. Combine that fix with the next neck taper correction: keep BODY_SKIN_NODES/BODY_SKIN_EDGES (no placeholder head), move neck cut to2.04, shift chin/head profile/crown +.04 while preserving 1.03 head height, bridge 2.04→2.08, and start Head weight at2.08 with .12 feather toward the Neck/Head pivot. Then run one CI and inspect both hand/pelvis symmetry and pose battery. Do not ask for visual acceptance until both gender packs and all technical gates pass.


## Resume checkpoint — CI #747 (2026-11-29)

CI #747 run 46244980993: Blender generated the male review pack; pose battery FAIL 25/42, worst12.4239x after raising cut to2.04. Test job failed four stale assertions: old spread offset/sign in skeleton spec, old finger-spread rotation sign, dynamic Palm-to-knuckle source assertion, and the head/fist expectations. KDTree import is restored; BMesh topology symmetrizer and hand orientation are preserved. Measured failures: shoulder raise15012.4239x, neck turn4.28155x, neck tilt3.95963x, hip flex2.61959x, knee2.4582x, wrist2.23802x, elbow2.19609x, fist5.1682x. Next patch restores original head base/cut (1.98/2.04), increases BMesh bridge from3 to6 rings, spreads Head weights over .10, reduces fist curl to30/40/30, and updates stale tests to match current code. Keep BODY_SKIN_NODES excluding head placeholders, BMesh geometry symmetry, downward fingers, and KDTree weight symmetry. Next: one CI run; verify tests, pose battery, exact geometry symmetry and both male/female generation. Do not relax 1.8 limit or request visual approval until all technical gates pass.


## Resume checkpoint — CI #748 and joint smoothing batch (2026-11-29)

CI #748 run 46245395737: Blender generated the male review pack; pose battery FAIL 25/42. Test job failed only two Ruff E501 lines in bridge-fraction assertions. Worst: shoulder raise150 12.36362x, neck turn3.96067x, neck tilt3.56330x, spine twist3.63767x, hip flex2.61959x, knee2.45820x, wrist2.23802x, elbow2.19609x, fist3.57198x. The six-ring bridge did not materially fix the shoulder seam; measured evidence points to weight differences between adjacent vertices in joint transition bands. Next commit applies stronger localized topology smoothing around Spine, Neck, Shoulder, Elbow, Wrist, Hip and Knee; adds Spine/Chest/Hips centreline smoothing; raises distal Hand share to .18; and wraps Ruff E501 lines. Preserve the body-only Skin graph, six bridge rings, BMesh geometry symmetry, downward fingers, reduced fist curl and KDTree weight mirror. Run one CI and inspect the complete 42-pose report. No threshold changes and no visual acceptance request until male/female and all gates pass.


## Resume checkpoint — CI #749 and wrist connectivity repair (2026-11-29)

CI #749 run 46245783497: Python test job PASS; Blender body connectivity FAIL before pose battery. Main body component: 3,038 vertices; disconnected left/right hand components: 138 vertices each (bounds x ±.626–.715, z .681–.944); 3 loose centre-line vertices and 2 wire edges at x=0,y=±.2,z=.841. This is a real hand/wrist topology failure, not a weight-only issue. The correction brief's 3.1.3 specifically permits a hand-written BMesh palm patch bridged to the wrist loop when Skin topology is poor. Next patch removes wrist/palm cap faces, extracts and resamples each loop to a common count, bridges with bmesh.ops.bridge_loops, and verifies one component; symmetry cleanup also merges midline duplicates and deletes wire edges. The joint smoothing batch is retained but has not yet been measured because the pose battery was blocked by connectivity. Next: one CI run; first confirm one component/zero wires, then evaluate pose battery. Keep all thresholds fixed and keep main untouched.


## Resume checkpoint — CI #750 (2026-11-29)

CI #750 run 46246301281: test job failed only Ruff I001 import sorting in _bridge_wrist_hands; Blender failed in BMesh cap deletion with ValueError duplicate BMFace because wrist and palm Euclidean search radii overlapped. The cap planes are .12 units apart. Corrected selection now uses axial projection along wrist→palm, wrist at0 and palm at segment length, tolerance .045, radial bound .16; union is converted to a set before deletion. Import order corrected. Next: one CI run; verify cap faces are independently selected, boundary loops found/resampled, BMesh bridge produces one connected component, then proceed to pose battery. No CI overlap; no threshold changes.


## Resume checkpoint — CI #751 (2026-11-29)

CI #751 run 46246475512: test job failed earlier due Ruff import ordering (corrected in commit 347d5b7); Blender helper reached cap selection but found arm_caps=0 and palm_caps=51. The wrist and palm Euclidean/axial cap filters were not symmetric: the arm cap may already be a boundary loop or may sit outside the tight axial window; the palm selection included too many sloped faces. Next patch checks for existing boundary loops first, removes only the missing cap side, applies a broader wrist cap search (axial .085, radial .18, normal .35) and stricter palm search (axial .055, radial .13, normal .78), and logs nearest face centers/normals/projections on failure. This is diagnostic and corrective; no threshold changes.


## Resume checkpoint — CI #752 (2026-11-29)

CI #752 run 46246710272: test job failed one stale assertion after selector refactor; Blender wrist bridge ran but final component count remained3. The previous closest-loop routine was not component-aware and could select a loop on the hand island as the supposed arm loop. Replaced it with component-aware logic: largest component is body, hand component is nearest Palm, boundary loops are filtered by component membership, missing caps are selected from faces belonging only to that component, loops are resampled to LCM count and bridged. Next: one CI; inspect component sizes and cap/loop diagnostics if it still fails. No pose threshold changes.
