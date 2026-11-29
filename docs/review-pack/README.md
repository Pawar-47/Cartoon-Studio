# Generated character review pack

These files are written by CI, not by hand. The `blender-runtime` job generates
the male and female Foundry v3 characters with the pinned Blender 4.5.17 build,
imports them into Godot 4.7.2, copies the generated review images and
measurements here, and commits them back to this branch. Do not edit them.

Each folder (`male/`, `female/`) contains:

- `turnaround-front.png`, `turnaround-side.png`, `turnaround-back.png`,
  `turnaround-three-quarter.png` — the silhouette the owner judges.
- `hands-closeup.png`, `feet-closeup.png` — digit separation and foot shape.
- `contact-sheet.png` — the six views on one sheet.
- `review-pack.json` — the factory's index of every rendered view.
- `integrity.json` — connectivity, manifold edges, loose vertices, influence
  counts, mirrored-weight error.
- `pose-battery.json` — per-pose edge stretch, volume ratio, cross-section
  retention, centre-line and joint-pivot measurements.

The 38 individual pose renders and the `.blend`/`.glb` sources stay in the
`blender-generated-assets` Actions artifact to keep the repository small.

Visual acceptance is the owner's decision made from these images. The numbers
in the JSON files prove contracts; they do not prove the character looks good.
