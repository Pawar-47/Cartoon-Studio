# Decision Log — Current Architecture

## D-001 — Blender is the shared asset-authoring foundation (2026-11-28)
**Decision:** Use Blender Python API and a shared reusable toolchain to author/generate all 3D asset domains: characters, clothing/hair, buildings, roads, terrain, vegetation, interiors, vehicles, furniture and props.
**Reason:** Previous procedural character outputs were below desired quality. A real DCC authoring platform provides editable geometry, rigging, materials, procedural tools and consistent reusable assets.
**Consequences:** Preserve .blend sources and recipes; export GLB/glTF; maintain common tools across domains. Blender is not required at app runtime.
**Rejected:** Blender as an optional add-on used only for character extras; separate incompatible world/prop generators.

## D-002 — Godot remains the production engine (2026-11-28)
Godot 4.7.2 handles scene assembly, animation, cameras, timeline, preview and rendering. It consumes approved Blender exports; it is not the editable modeling source of truth.

## D-003 — Browser/FastAPI remains the control plane
The existing web application orchestrates projects, Blender jobs, asset libraries, approvals, scenes and render jobs. Preserve its current APIs and persistence.

## D-004 — GLB/glTF is the asset interchange
Blender retains editable .blend files; production assets are exported as GLB/glTF with textures and manifests. Godot must import/reopen and preserve required rig/animation data.

## D-005 — No MPFB product foundation or copied GPL MPFB code
MPFB is not adopted as the product base. Evaluate other tools/assets under their exact licenses. Blender itself is GPL-3.0; external application/API use and any redistribution/bundling must receive license review.

## D-006 — Existing pure-Python GLB generator is a prototype/fallback
It may remain useful for tests or fallback, but cannot define the visual-quality ceiling or displace Blender-authored assets.

## D-007 — User owns visual acceptance
Automated checks establish structural/function correctness. The user must see actual characters/worlds to approve visual quality. Screenshot/clipping automation is diagnostic only.

## D-008 — Preserve old main and make feature line independent
The feature branch is the intended independent primary development line. Old main must remain preserved and must not receive merges. Changing default branch or renaming the feature branch requires safe repository-level handling and must not destroy old main.


## D-009 — Character correction is additive to the shared Blender factory (2026-11-28)

The body-first correction brief governs character anatomy, rigging, garments, headwear and expressions. It does not narrow Blender's scope. One shared Blender authoring platform continues to generate characters, worlds, buildings, roads, terrain, vegetation, interiors, vehicles, furniture, props and set dressing. Character-specific modules must use reusable shared services rather than fork or replace them. The old primitive character generator remains an explicit prototype fallback; the new Blender path is the default for character generation.


## D-010 — Batch-gated Foundry correction implementation (2026-11-29)

Follow the correction brief's six batches in order. Batch 1 includes a user visual review gate; do not start the head/face batch until the owner has seen and accepted the real male and female anatomy. Source-only code and static tests do not constitute completion. The body pose battery and review renders are diagnostics/review evidence, not product features. The correction brief remains additive to the shared Blender generation platform.


## D-010 — Preserve deformation thresholds while fixing measured seams (2026-11-29)

**Decision:** Keep the correction brief's body stretch limit (1.8), joint cross-section retention floor (70%), centre-line tolerance (.02) and pivot containment limit (.25 x radius) unchanged. Fix weight diffusion and joint envelopes from Blender's measured worst-edge coordinates and endpoint weight maps; do not hide failures by relaxing thresholds or deleting tests. Reapply head/neck, shoulder-root, palm and pelvis ownership after mirrored-weight averaging because that operation can restore influences that earlier cleanup removed.

**Evidence:** CI #732 passed topology, base weight integrity, centre-line and pivot gates, but failed 21/42 poses with worst edge stretch 4.11242. User visual acceptance remains a separate mandatory gate.


## D-011 — Revert over-broad joint envelopes from measured pose evidence (2026-11-29)

**Decision:** Do not keep broader elbow/knee masks or the expanded pelvis midline band merely because they look smoother in code. CI #735 measured worse edge stretch (21/42 failures; worst 4.11562), so revert those changes and target the actual seam. Retain the expanded wrist-to-hand handoff because wrist-extension stretch improved from 2.9798 to 2.22058. Constrain Head weights to the actual head profile start and fade shoulder weights above the shared shoulder pivot.

**Acceptance:** Keep the 1.8 stretch, 70% cross-section, .02 centre-line and .25 pivot thresholds unchanged. No visual acceptance is implied.


## D-012 — Prefer anatomical joint envelopes over broad diffusion (2026-11-29)

**Decision:** CI #738 shows that expanding all joint smoothing to six passes at .42 is not a valid global fix: hip stretch improved, but forearm, neck and shoulder failures worsened. Restore narrow segment-specific masks, keep the wrist handoff improvement, and constrain Shoulder/Head/Neck/Hips influences to their anatomical regions. Do not alter the 1.8 pose threshold or other acceptance gates.


## D-013 — Smooth measured head, shoulder and crotch seams (2026-11-29)

**Decision:** The CI #739 endpoint maps show that a partial Head weight on the first head ring collapses a short head-base edge, and narrow Shoulder/Hips masks create abrupt adjacent-vertex splits. Give the first head ring full Head influence, widen only the shoulder-root feather, and soften the pelvis transition across both dimensions. Preserve the 1.8 pose limit and all other acceptance gates.


## D-014 — Enforce the correction brief's bridge and pelvis group scope (2026-11-29)

**Decision:** Implement the neck/head connection as a BMesh bridge between the resampled neck loop and grown head-profile loops, with interpolated transition rings. Restrict pelvis midline transfer to UpperLeg and UpperLegTwist; never transfer LowerLeg, Foot or Toes to Hips. Bound Neck influence using the 3D cross-section and the canonical Chest-to-Neck vertical span. Keep all pose and topology thresholds unchanged.


## D-015 — Tune transition rings from measured CI #741 edges (2026-11-29)

**Decision:** Keep the BMesh bridge and upper-thigh-only pelvis transfer, both validated in Blender. Widen the head influence transition over the interpolated bridge rings, widen the shoulder-root window so it does not start at zero on the measured edge, and soften the pelvis lateral falloff. Fix lint formatting only; do not relax pose thresholds.
