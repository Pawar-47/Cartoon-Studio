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
