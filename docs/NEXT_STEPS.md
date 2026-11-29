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

No CI workflow files are present after the user's cleanup. Do not recreate them without explicit authorization. The historical CI #630 log is unavailable; its failure cause remains unknown. Run the added pure-Python tests and syntax checks in an approved environment, then execute the existing Blender/Godot verification job when a runner is available. The generated review pack includes 33 pose renders and a six-panel contact sheet.


## Immediate continuation — correction brief Batch 1

1. Execute male and female Foundry v3 generation in the existing Blender/Godot verification environment when an approved runner is available.
2. Resolve any Blender Skin topology, weight, pose, GLB export or Godot import failures from actual logs.
3. Capture actual integrity and pose metrics and the generated review files.
4. Present the real male/female anatomy pack for owner visual acceptance. Do not start Batch 2 before that gate.

The branch has no GitHub Actions workflow files after the requested storage cleanup. Do not recreate workflows. CI #630 raw logs are unavailable, so its failure cause remains unknown. The new tests and Blender-specific code have not been executed in this session.


## Mandatory Gate 0 — BLOCKED

The correction brief explicitly forbids beginning Batch 1 while CI #630's Blender-to-Godot verification failure remains unexplained. The historical run and raw logs were removed during the owner's requested Actions storage cleanup; the feature branch has no workflow files. The current main branch has a general CI workflow, but it does not run the Blender-to-Godot verification job, and this connector cannot dispatch workflows. Do not create a replacement workflow or claim Gate 0 is passed. Obtain the original failure evidence or an approved existing Blender runner before continuing to the next implementation batch.
