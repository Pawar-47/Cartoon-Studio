# Next Steps — Cartoon Studio

## Active branch and safety

Continue only on `feature/cartoon-character-foundry` until Phase 2 is complete. Keep `main` intact. Do not merge PR #23 or change the default branch without explicit authorization and a deliberate reconciliation of the two lines of work.

## Current checkpoint

- CI #663 passed at `ff32d086e41d15c40210aa7e065ded65360081e5`.
- Blender 4.5.17 generated male and female Foundry characters with editable `.blend` sources and GLB exports.
- Godot 4.7.2 imported both characters, each with the full 26-target body/facial morph set.
- Character Studio browser workflow and expression-control tests passed.
- The current models are still development-quality blockouts; CI success is not visual acceptance.

## Next implementation batch

1. Finish actual Pakistani textile texture support: packed woven and Ajrak-inspired image textures, UV mapping, embedded GLB images and Godot import verification.
2. Improve character production geometry: head/face proportions, eye sockets and lids, mouth/lips, hair clumps, connected clothing silhouette, hands/fingers and footwear.
3. Improve rig deformation beyond rigid component weights; preserve the canonical humanoid mapping while adding functional controls and animation compatibility.
4. Produce a dedicated male and female character preview variant for user inspection. User visual approval remains separate from CI.
5. Extend the same shared Blender geometry/material/UV/assembly tools to all Master Brief environment, interior, building, road, vehicle, furniture, vegetation and prop requirements.

## Completion discipline

- Use the complete Master Brief and requirement registry, not only the current six builder names.
- Do not call primitive blockouts production assets.
- Keep editable Blender sources, GLB outputs, manifests, stable IDs and provenance.
- Run one CI at a time; use CI to prove coherent milestones.
- Report only work actually implemented and tested.

## Active implementation sequence — Character Foundry Correction Brief

Batch 1: shared skeleton spec, continuous male/female body, v2 armature, surface weights, integrity diagnostics and review outputs. Stop for user visual review of anatomy.

Then proceed in order: Batch 2 head/face topology and grown features; Batch 3 body-derived kameez/shalwar/footwear and drape; Batch 4 Pakistani headwear/hair/facial hair/dupatta; Batch 5 expressions and Urdu visemes; Batch 6 modular export, performance/LOD and traceability closure. Do not skip a visual gate or mark a placeholder complete. Shared Blender services must remain reusable by every non-character asset domain.

The original CI #630 log was unavailable after cleanup, so the historical Blender/Godot workflow was recovered from repository history and temporarily restored to reproduce the required job. It exposed a Blender API error, then real topology and weight failures. Corrections are now in source; the next single milestone run must prove the body, weights, twist distribution, pivot and centre-line checks before visual review. The review pack is configured but does not exist until the generation job succeeds.


## Immediate continuation — correction brief Batch 1

1. Execute male and female Foundry v3 generation in the existing Blender/Godot verification environment when an approved runner is available.
2. Resolve any Blender Skin topology, weight, pose, GLB export or Godot import failures from actual logs.
3. Capture actual integrity and pose metrics and the generated review files.
4. Present the real male/female anatomy pack for owner visual acceptance. Do not start Batch 2 before that gate.

The branch has no GitHub Actions workflow files after the requested storage cleanup. Do not recreate workflows. CI #630 raw logs are unavailable, so its failure cause remains unknown. The new tests and Blender-specific code have not been executed in this session.


## Mandatory Gate 0 — reproduced; Batch 1 proof in progress

The original CI #630 raw logs were removed during the requested cleanup. The historical Blender/Godot workflow was recovered from repository history and temporarily restored on the feature branch. Run #678 reproduced the unsupported Blender API use. The next run advanced to body connectivity/weight integrity and exposed the two loose vertices, finger-weight leakage and mirrored-pair threshold issue. Those findings have source fixes, with additional twist, pivot and centre-line measurements now added.

A later browser job failed for an independent environment reason: it ran on Windows without Blender installed. Browser acceptance has been moved into the Linux job that already downloads Blender 4.5.17 and Godot 4.7.2, and will reuse those exact executables. One current-source full run must now prove the body, rig, browser workflow and Blender-to-Godot round-trip. No Batch 2 work starts until Batch 1 has passed and the user has visually accepted the actual Blender review pack.


## Latest measured Batch 1 checkpoint

The latest Blender 4.5.17 execution confirms one connected manifold body with no loose vertices, wire edges or zero-area faces. It also confirms 0 zero-weight vertices, 4 maximum influences, normalized weights and 0 finger-isolation violations. Remaining failure: mirrored-weight error 0.08922502 exceeds 0.02; 75 vertices are unmatched by the spatial mirror search. The source correction removes a second weight truncation after mirror averaging and records coverage separately; the 0.02 mirrored-weight threshold remains enforced. The latest full workflow is being aligned so browser acceptance runs in the same Linux job as the pinned Blender/Godot runtimes.


## Latest Blender finding

The latest run passed body connectivity and weight integrity, including the four-influence, normalized-weight and finger-isolation checks. It then failed the pose battery because the measurement sampler included unrelated geometry in each slice and the pose cases applied local XYZ rotations that did not produce the intended world-space motions. The centre-line and joint-pivot samplers now use the skeleton's gender-specific radii to isolate the correct limb cross-section; pose cases now apply world-axis rotations through bone-local quaternions. Run one fresh Blender/Godot checkpoint to validate these changes.


## Pose renderer compatibility correction

The latest run exposed a call-site mismatch: the numeric pose battery used the new world-axis quaternion format, but the Blender review renderer still interpreted pose values as XYZ Euler triples. A shared `apply_pose_case` helper now drives both the numeric measurements and the rendered pose images. The next full Blender run will test the shared implementation.


## Latest technical findings

The pose sampler now correctly isolates elbow/wrist/knee cross-sections: pivot containment passes all six joints, with maximum offset ratio below 0.07 against the 0.25 limit. Limb centre-line samples still need more robust ring selection; the sampler now ranks local vertices by proximity to the skeleton's expected gender-specific radius. The pose battery adds worst-edge endpoint weights and per-bone coverage diagnostics, and the verifier stages actual Blender review files before failing a technical gate. Preserve-volume armature deformation is enabled. The next run should expose the exact weight/joint responsible for remaining edge-stretch failures.


## Latest deformation work

Internal inspection of the generated review pack confirmed that the hand/finger roots are visually merged and the current pose battery still exceeds the edge-stretch threshold. Corrections now spread finger roots outward, reduce knuckle/finger radii, progressively blend finger weights into the palm, cap twist share at 35%, isolate left/right leg weights, and include clavicle motion in shoulder-raise tests. The upper-leg centre-line sampler now uses angular-sector-balanced surface samples. The next Blender/Godot run must validate these changes; no visual acceptance request is being made yet.



## Batch 1 — the review pack is now visible to the owner

The generator's first real run is now possible: the weight-builder name clash
that aborted Blender before any output existed is fixed, and the stale pelvis
weight assertion is satisfied by a real guard. `docs/review-pack/{male,female}/`
receives the generated turnarounds, hand and foot close-ups, contact sheet,
integrity JSON and pose-battery JSON from CI, committed to this branch, so the
owner can see the actual asset from the app without downloading an artifact.

The correction brief is audited requirement by requirement in
`docs/CHARACTER_FOUNDRY_BRIEF_STATUS.md`. Batch 1 is the only batch with any
implementation. Batches 2-6 (head and face, garments, headwear and hair,
morphs and Urdu visemes, modular export) have no code yet.

Next action, in order:

1. Read the first published pack and the pose-battery numbers; fix what the
   measurements expose, without loosening a threshold.
2. Present the male and female anatomy pack for owner visual acceptance.
3. Only then start Batch 2: quad-loop head, grown facial features, eyeballs,
   teeth and tongue, neck bridge, neutral face for both genders.

## Immediate continuation — Batch 1 (2026-11-29)

Run one CI for the measured pose corrections:
1. Reapply a combined continuous Head/Neck partition after graph smoothing.
2. Smooth wrist/hand weights toward a shared 0.95 wrist target; use continuous
   palm front/height falloff.
3. Reblend upper/lower arm weights at the elbow after final segment projection.
4. Fade only upper-thigh weights across a narrow pelvis midline; do not attenuate
   lower-leg, Foot or Toes weights there.
5. Keep the 1.8x pose, 0.02 centre-line and 0.25 pivot gates unchanged.

Use the exact failing vertex/weight evidence from CI #729. If the male pose gate
passes, continue the same run through female generation and Blender-to-Godot
verification. Ask the owner for visual inspection only after both packs exist
and all technical gates pass. Do not expand Batch 2 before approval.


## 2026-11-29 — Exact continuation after CI #732

1. Fix the measured arm-raise/head-shoulder, elbow, wrist, neck-turn, hip-flex and knee-flex deformation seams using the failing-edge coordinates and endpoint weight maps. Keep the 1.8 stretch and 70% cross-section thresholds unchanged.
2. Correct only the two stale source assertions reported by the test job; preserve API/fallback behavior tests.
3. Generate both male and female proof bodies and review packs in the existing Blender/Godot job; do not accept a male-only artifact as Batch 1 evidence.
4. Require all integrity and pose gates plus successful Godot import before presenting the actual anatomy pack to the owner. The owner alone decides visual acceptance. Batch 2 remains blocked.


## 2026-11-29 — Next measured Batch 1 correction

1. Keep the passing pure-Python test suite and the strict 1.8 pose threshold.
2. Roll back the widened elbow/knee masks and broad pelvis band, which worsened measured deformation; keep the improved wrist handoff.
3. Reassert the Head lower boundary at the profile's z=2.04 start and fade shoulder weights above the canonical shoulder pivot.
4. Generate male and female proof bodies/review packs in the same existing Blender/Godot job. Batch 1 stays blocked until all technical gates pass and the owner accepts both models visually.


## 2026-11-29 — Next exact Batch 1 actions after CI #738

1. Restore the narrow shoulder/elbow/hip/knee masks and 2-pass local smoothing based on the CI #738 endpoint maps.
2. Keep the improved wrist handoff, localize Shoulder influence to its canonical shoulder-to-elbow segment, and constrain Head/Neck to the profile and skeleton envelopes.
3. Narrow the Hips transfer to the measured crotch seam so it cannot pull lower-thigh vertices into Hips.
4. Generate both male and female proof bodies/review packs in the same Blender/Godot job; do not request visual acceptance until all technical gates pass.


## 2026-11-29 — Next measured actions after CI #739

1. Re-run the 42-pose battery after making the first head profile ring fully Head-weighted.
2. Feather Shoulder weights across the measured upper-shoulder edge instead of cutting them by a narrow projection window.
3. Blend Hips influence across the measured crotch edge in both height and lateral distance; avoid a hard band edge.
4. Continue only from actual failing-edge endpoint weights. Keep the stretch threshold unchanged; male/female proof generation and owner visual acceptance are still required.


## 2026-11-29 — Next actions after CI #740

1. Verify the new neck/head bridge remains one connected component with zero open edges and preserves the required head proportions.
2. Re-run the full 42-pose battery after restricting pelvis midline transfer to UpperLeg and UpperLegTwist only.
3. Measure neck turn/tilt after applying the 3D radial Neck envelope and Chest-to-Neck vertical bounds.
4. Continue with male and female proof generation; do not request visual acceptance until all technical gates pass.


## 2026-11-29 — Next actions after CI #741

1. Smooth the head influence across the neck-to-head transition rings and keep the first head profile ring connected through the bridge.
2. Widen the shoulder-root influence window to avoid a hard split across the upper shoulder edge.
3. Continue restricting pelvis transfer to upper-thigh groups; tune only the lateral feather based on the measured hip edge.
4. Fix Ruff line lengths, rerun CI once, then inspect the new pose endpoint map before further edits.



## 2026-11-29 — After the joint, hand and pelvis surface correction

1. Read the newly committed review pack and confirm the elbow, the hand and the
   hip surface before any further weight work.
2. Read the committed `pose-battery.json` for this batch: remaining failures are
   weight gradients along an edge, not surface shape.
3. If poses still exceed the 1.8 limit, replace the overlapping joint weight
   overrides with one anatomical rule — nearest bone plus its parent and child
   bones only — which makes cross-region leakage impossible by construction.
4. Keep the 1.8 stretch limit, the male and female packs, and owner visual
   acceptance unchanged.
