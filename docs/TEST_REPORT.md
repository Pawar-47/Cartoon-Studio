## 2026-11-28 — Batch D passed Windows CI

- **Result:** commit `f4e776f` passed both jobs: `test` 1m 57s (job `141054471473`) and `real-media` 40s (job `141054471164`). The pinned-Godot location-staging test ran in the `test` job: five scenes were staged across two saved world locations with their own objects plus the shared road, and other locations were dropped. The real-media job still produced its verified MP4 after the location change.

## 2026-11-28 — Batch E: licensed clip library with baked cross-fading

- **Finding:** Part 10 requires a reusable animation library with smooth transitions (audit B6). `worker.gd` had only procedural pose anchors and sampled bone rotations; no clip was ever loaded, and the brief's 28 action families were not backed by licensed clips.
- **Licence check:** the official Quaternius page and itch.io listing for the *Universal Animation Library* both state CC0 for that exact pack. QAL packs are excluded: QAL v1.0 forbids redistributing the assets themselves. No clip is bundled by default.
- **Change 1 — reviewed installer.** `app/animation_library.py` is the single mapping from stable `action_id` to normalised clip name and holds the manifest contract. `scripts/install_animation_clips.py <archive.zip> <project> --source-url … --sha256 …` verifies the archive hash, extracts GLB files under a size and path guard, reads their named glTF animations, requires a clip for every brief action, and writes `animation_clips/animation_clips.json`. A bad hash, missing clip or unsafe name is a hard error; nothing is written.
- **Change 2 — baked blending in the worker.** `worker.gd` lazily loads the installed pack and resolves an action's clip by normalised name. `_add_episode_clip_track` samples the clip's bone rotation tracks into the episode animation at 12 samples per second and slerps from the rest pose across a 0.25 s fade-in and fade-out at each cue boundary, so cross-fades survive the headless MovieWriter render without a runtime AnimationTree. A missing or incompatible clip falls back to the existing procedural tracks; the scene result reports `clip_action_count`, `procedural_fallback_action_count` and the cross-fade seconds.
- **Tests added:** action mapping and manifest validation; installer acceptance, bad-hash refusal (with no files written) and missing-action refusal; and a pinned-Godot test that installs a verified clip GLB, produces five scenes and asserts the wave cue used a clip with baked keys instead of the procedural fallback.
- **Result:** awaiting the next Windows CI run. The native clip test runs only there; nothing in this batch was executed locally.
- **Still open:** the installed pack is owner-supplied, not bundled — the real Quaternius download is gated behind itch.io, so CI proves the installer against a synthetic GLB while the actual CC0 pack needs the owner's download. `piper-tts` remains outside the locked environment, and lip-sync is still a loudness envelope (audit B7).

## 2026-11-28 — Batch D: one vocabulary for story, world and production

- **Finding:** a scene's `location_id` was decorative. It had to be one of 70 Ara-derived catalog names (`street-cafe`, `cyclorama`, `night-club`…), while the World Builder's vocabulary was object kinds with coordinates, so a saved episode could not name a saved place. `worker.gd` instantiated the entire world into every scene and stored `location_id` as metadata nothing read, so "the same place looks the same every episode" was unenforced (audit B5).
- **Change 1 — the world owns its locations.** A world document (schema 1.0.2) carries `locations: [{id, label}]`, and each object carries `location_id`, where empty means shared scenery. Migration `1.0.1 → 1.0.2` adds the array and the normaliser drops malformed entries. Both the world API and `GodotEngineAdapter.export_world_scene` refuse an object whose location the world does not declare, and refuse duplicate, non-slug or unlabelled location IDs.
- **Change 2 — the scene names one.** `ScenePlan.location_id` accepts a catalog ID or `world:<location-id>`. `PUT /story` refuses an unknown world location, refuses a `world:` reference with no selected world, and names the world's valid locations in the error. Production refuses a location the world has since retired instead of staging the scene somewhere else.
- **Change 3 — production stages it.** `worker.gd` records each world object's location on its anchor node. Each episode scene then keeps only that location's objects plus the world's shared scenery (dropping the rest), places the cast at the location's centre and aims the episode camera at it. Scene results carry `location_id`, `location_object_count` and `removed_object_count`, and the production manifest records them.
- **Change 4 — the story prompt knows.** `POST /api/story-prompts` accepts `world_locations` and lists them as `world:<id>: <label>`, instructing the model to use them for a world-bound episode while the catalog stays available for scenes outside the world. The Story page sends the selected world's locations.
- **Tests added:** world locations persist and reject undeclared or duplicate ones; the world migration adds `locations` and drops malformed entries; a plan accepts `world:corner-shop` at validation; the save route rejects an unknown location and a reference without a world; the prompt lists the saved locations; the adapter refuses an undeclared object location, malformed location IDs and an invalid scene location; and a pinned-Godot test stages five scenes across two saved locations and asserts each `.tscn` keeps its own location's objects plus the shared road and drops the other location's.
- **Result:** awaiting the next Windows CI run. The pinned-Godot staging test is the real proof of the worker half and only runs there; nothing in this batch was executed locally.
- **Still open:** scene `props` remain free text and scene `audio` cues are still consumed by nothing (audit D4/D5), and `piper-tts` remains outside the locked environment.


## 2026-11-28 — The FFmpeg pin pointed at a moving release

- **Finding:** the `real-media` job failed before rendering (job `141023008299`): `FFmpeg archive SHA-256 mismatch: expected 84cde51e…, got 404617f0…`. `engine/ffmpeg_runtime.json` pointed at `.../releases/download/latest/...`, and FFmpeg-Builds publishes a new auto-build to `latest` continuously, so the same URL's bytes change. The hash check could therefore only pass until the next upstream rebuild; the manifest's warning described the defect instead of preventing it.
- **Change:** the manifest now pins the dated release `autobuild-2026-11-28-13-45` and the exact asset `ffmpeg-n8.1.3-1004-g8524289d26-win64-lgpl-8.1.zip`, with the SHA-256 `9d158940…` taken from that release's `checksums.sha256`, plus the new `release_tag` and `checksums_url` fields. The upstream repository rename (`BtbN/FFmpeg-Builds` → `FFmpeg-Builds/FFmpeg-Builds`) is reflected in the URLs.
- **Guard:** new `tests/test_ffmpeg_runtime_manifest.py` fails if the download URL is not a dated release, if the release tag is missing from the download or checksums URL, if the hash is not 64 hex characters, if the archive name is not in the URL, or if a GPL encoder appears among the allowed encoders.
- **Result:** awaiting the next run. Godot rendering and FFmpeg assembly were already carried to a finished MP4 by the earlier runs; this pin has to get the job back to that point and past verification.
- **Still open:** `piper-tts` remains outside the locked environment, and `docs/DECISION_LOG.md` still describes the upstream as BtbN although the release now lives under FFmpeg-Builds.

## 2026-11-28 — Real-media render: split subtitle verification from the timeline check

- **Finding:** after the subtitle-encoder fix, the real-media job failed its duration check: `expected 2.000s, decoded 1.000s` (run `46155429609`, job `141010918549`). The proof episode's subtitle file has one cue ending at exactly 1.000s, so the check's measured timeline ended where the subtitle stream ended, not where the video and audio ended.
- **Change:** `_verify_rendered_mp4` now decodes video and audio only and measures the duration from that pass, then verifies the subtitle stream in a separate pass that decodes it back to SRT text (`_verify_rendered_subtitles`). A missing, empty or corrupt subtitle track still fails, and a short subtitle track can no longer decide the measured timeline.
- **Tests:** the render fakes answer the SRT decode pass; the render test asserts the duration pass maps no subtitle stream and the last call decodes subtitles to SRT.
- **Result so far:** the real-media run already proved Godot rendering and FFmpeg assembly; this run has to show whether the MP4 itself is 2s or whether the mux is also shortened by the subtitle track. If the latter, the fix belongs in the mux.
- **Still open:** `piper-tts` is still outside the locked environment.

## 2026-11-28 — Real-media render run: subtitle verification fix

- **Finding:** the new `real-media` job (run `46155136141`, job `141010017356`) rendered both real scenes with the pinned Godot runtime, muxed the MP4 with the bundled LGPL FFmpeg, and then failed in final verification: `The final MP4 failed its video/audio/subtitle decode check. … Default encoder for format null (codec none) is probably disabled. … [sost#0:2]`. The null muxer used by the verification pass has no default subtitle encoder, so mapping the subtitle stream into it required one that the LGPL build does not carry. Video and audio never reported a problem.
- **Change:** `_verify_rendered_mp4` now copies the subtitle stream into the null muxer (`-c:s copy`) instead of re-encoding it. The subtitle packets still have to demux cleanly for the check to pass, and video and audio are still fully decoded by the same pass. The mux command is unchanged.
- **Test:** the render test asserts the verification command carries `-c:s copy`.
- **Result so far:** the real-media job proves Godot renders a real episode scene and the bundled FFmpeg muxes it into an MP4; the next run has to show the corrected verification pass. The absolute episode-scene path passed to `render_runner.gd` worked, so that risk is closed.
- **Side finding:** the same verification pass runs on every Windows CI run only through mocked tests, so the subtitle-encoder assumption had never been exercised before.

## 2026-11-28 — Cache size cap and a real-media render job (Batch C, part 2)

- **Finding 1:** the scene cache kept every version of every rendered scene position. An episode edited and re-rendered at two presets could hold many gigabytes of intermediate movies with no limit.
- **Change 1:** `SCENE_CACHE_LIMIT_BYTES` (8 GiB per episode) and `_enforce_scene_cache_limit` drop the oldest cached movies once an episode's cache passes it, after each new scene is stored. A render already reading a movie keeps it through its own link.
- **Finding 2:** every render test mocks Godot and FFmpeg, so the real production chain had never produced an MP4 in CI — the audit's B1 claim rested on code reading alone.
- **Change 2:** a new `real-media` job in `.github/workflows/ci.yml` downloads the pinned Godot 4.7.2 runtime and the pinned LGPL FFmpeg, then runs `test_real_media_render_produces_a_playable_mp4`. That test builds two real `.tscn` scenes, a silent WAV and an Urdu SRT, calls `render_episode_video` with the real binaries, and asserts the finished MP4, its 2-second verified duration, its redistribution-safe encoder and the two cached scene movies. It is gated on `CARTOON_STUDIO_REAL_MEDIA=1`, so the fast test job skips it, and its MP4 and FFmpeg runtime report are uploaded as an artifact.
- **Tests added:** the cache-limit unit test (nothing dropped under the limit, oldest dropped over it) and the real-media test.
- **Result:** awaiting the next Windows CI run. The real-media job is the first execution of this path, so it may fail on a real-Godot detail such as loading a scene from outside the temporary render project; its log will show exactly where.
- **Still open:** `piper-tts` remains outside the locked environment, and the episode's own scene generation and audio are still proven only by mocked tests.

## 2026-11-28 — Scene cache and restart recovery (Batch C, part 1)

- **Finding:** every render started from scene one. A cancelled job, a crash or a single failing scene threw away all the scene movies already finished, so a seven-scene episode could re-render for hours to recover one scene.
- **Change 1 — content-keyed scene cache.** `render_episode_video` accepts `cache_directory` (the episode's `assets/episodes/{episode_id}/render_cache`). Each finished scene movie is stored as `scene-NN-<key>.avi`, where the key is a SHA-256 of the scene file's bytes, the frame rate, resolution, duration and `SCENE_CACHE_VERSION`. A cached key is hard-linked (or copied when linking is refused) into the render instead of being rendered again.
- **Change 2 — bounded and contained.** Only the newest cached version of each scene position is kept, and a cache path outside the project is refused with `RenderPathError`. `render.json` and the job result record `cached_scene_count` and `rendered_scene_count`, so a render states how much work it reused.
- **Change 3 — packages stay portable and small.** `_project_package_entries` omits `render_cache` while keeping scenes, documents and assets, because the cache is rebuilt from them.
- **Tests added:** cache reuse across two renders with no Godot call the second time, one edited scene invalidating only itself, newest-only pruning, the outside-project refusal, and the export omission.
- **Result:** green. Windows CI passed in 1m 54s (job `141008060654`) on `b77c8a2`, including the cache-reuse, invalidation, pruning, containment and export tests. No real Godot or FFmpeg ran in that job.
- **Still open:** there is no total size cap across many edited scenes or many episodes, and a real-media Windows job has still not rendered an episode end to end.

## 2026-11-28 — Story page queues its render and owns its subtitle mode

- **Finding 1 — the Story page still blocked the browser.** Its render button called the synchronous `POST /story/render`, so a long render held one HTTP request open and the page could not cancel it, although the job route and the Episode Renderer workspace already existed.
- **Change 1 — the page queues and hands off.** New `app/static/story-render-queue.js` posts to `POST /api/projects/{id}/story/render/jobs`, reads the `202` job id and opens `/renderer?project=…`, where the existing renderer shows `progress/total` and can cancel. A refused queue request (no saved plan, missing generated scenes or missing audio) shows the server's message and stays on the page.
- **Change 2 — the synchronous control is unreachable from the UI.** `#render-episode` is now a hidden, disabled element kept only because `story.js` binds and toggles it, so no user can start the synchronous render from the Story page. The HTTP route remains for API compatibility and keeps its own tests.
- **Change 3 — a subtitle-mode selector.** The Story page gains a Subtitles selector (`urdu`, `roman_urdu`, `english`, `none`). It reflects the pasted plan's `subtitle_mode`; a change rewrites the plan JSON and raises the same `input` event a paste would, so `story.js` drops its cached validated plan and the user re-validates. The status line says the subtitle file only matches after dialogue audio is regenerated.
- **Tests:** `test_renderer_and_logs_workspaces_are_served` now also asserts the Story page serves `#subtitle-mode`, `#queue-render` and `/static/story-render-queue.js`.
- **Result:** green. Windows CI passed in 1m 34s (job `141006605775`) on `e5b2e9b`: the JavaScript syntax check, `compileall` and pytest all passed, including the page assertions. No browser acceptance was performed.

## 2026-11-28 — Stale encoder assumptions in two render tests

- **Finding:** the redistribution-safe encoder batch added `video_encoder` selection, but two tests in `tests/test_render.py` still encoded the old contract. `test_render_rejects_ffmpeg_without_required_mp4_encoders_before_godot` expected the message to contain `libx264` although the guard had been split into "no safe encoder" and "GPL-only"; `test_render_removes_mp4_when_final_verification_fails` fed an encoder list whose only video encoder was the GPL `libx264`, so the render now stopped at encoder selection instead of reaching the verification it was written to test. The `test` job failed with exactly these three cases (two parametrised) on `7dd8658` ([job 140895039099](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/46117677402/job/140895039099)) and on `4fbeb9c` ([job 140895690392](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/46117892918/job/140895690392)).
- **Correction:** the first test asserts the "no redistribution-safe video encoder" guard; the second's fake build now lists VP9 beside `libx264`, and the test additionally asserts the mux command chose `libvpx-vp9` and never the GPL encoder — so it still covers the failure it was written for and now also pins the encoder policy at the mux step.
- **No application code changed;** `app/render.py` behaved as designed.
- **Result:** awaiting the next Windows CI run; no local pytest run was possible.


## 2026-11-28 — Dashboard roadmap alignment

- **Finding:** dashboard showed World Builder as a future milestone and episode rendering as “Pending”, although the World Builder foundation and local Godot/FFmpeg rendering path already exist.
- **Correction:** commit `49516e57577c74f25c33e3d481e0633fa5c2c724` marks Character Studio and World Builder foundations delivered, Story/Urdu audio and episode rendering as active partial work, and changes the render status to “Pipeline partial”.
- **Regression:** `test_dashboard_is_served` now asserts these status labels and evidence text.
- **Windows CI #618:** [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/46067945723) on `49516e5`; dependency lock/install, pinned Godot/fixture setup, Ruff, JavaScript syntax, Python compilation and full pytest step passed.

## 2026-11-28 — World asset selection persistence correction

- **Finding:** the browser installed a selected curated GLB and kept `asset_id`/`asset_path` in its object state, but `WorldObjectInput` omitted both fields. Pydantic therefore discarded them on create/update, so the selection did not persist to the world document.
- **Correction:** commit `4b1ed4be6beaa3048588e169ff0ca6024a364328` adds the catalogue `asset_id` to the request model. The server validates the catalogue ID and object-kind category, verifies/installs the project-local asset and derives `asset_path` itself; browser-supplied paths are discarded.
- **Regression tests:** create/save/reopen/update retains the selected asset reference; unknown and category-mismatched IDs are rejected; the engine adapter forwards a resolved project-local GLB path to the Godot worker.
- **Windows CI #617:** [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/46066598704) on `4b1ed4be6beaa3048588e169ff0ca6024a364328`. Locked dependency verification/install, pinned Godot/fixture setup, Ruff, JavaScript syntax, Python compile and full pytest step passed.
- **Not claimed:** the API regression uses a deterministic fixture and adapter test uses a fake worker call. A real downloaded Kenney GLB has not yet passed Godot import/render visual acceptance. No full episode visual/audio acceptance or target-PC benchmark was performed.

## 2026-11-28 — Documentation checkpoint correction

- Commit `8c95fd5` updated the registry/traceability/status/next-step checkpoint metadata. GitHub Actions automatically ran CI #616 for that documentation push, and it passed. The earlier assumption that a documentation-only push would not trigger CI was incorrect; future documentation-only commits will use `[skip ci]` when no workflow validation is needed.

# Test Report — 2026-11-28

## 2026-12-14 — Exact target hardware, real media and Windows release evidence

- The exact Dell Vostro 3558 / i3-5005U / HD 5500 / 8 GiB target was detected directly.
- Pinned Godot 4.7.2 produced a real 1280×720 / 24 FPS AVI: 240 frames, 10.00 seconds.
- The AVI was decoded by the pinned FFmpeg and contained MJPEG video plus 48 kHz stereo PCM audio.
- GitHub Actions Windows release workflow `49275808807` passed: pinned dependencies, real Godot tests, self-contained v1/v2 builds, NSIS installer builds, bootstrap smoke, and clean install/upgrade/uninstall/reinstall.
- Downloaded artifacts: 1.198 MiB bootstrap ZIP, 186.886 MiB self-contained installer, 214.758 KiB CycloneDX SBOM.
- GitHub Actions `49274885612` passed both `test` and `real-media` jobs.
- Remaining user-run acceptance: 5–7 minute visual/audio sample, native-speaker Urdu review, and interactive browser/target-PC UX validation.

## 2026-12-14 — Real runtime proofs

- Pinned Godot 4.7.2 installed and verified locally; full suite with the real Godot runtime: `270 passed, 1 skipped`.
- Pinned FFmpeg 8.1.4 dated release fetched by SHA-256 and its encoder/notice contract passed.
- Real-media proof passed: both scene movies rendered through Godot, muxed to MP4 by FFmpeg, and duration/subtitles verified.
- Piper 1.9.1 plus ONNX Runtime synthesized a real Urdu WAV for a Pakistani Urdu sample.
- Node.js 26 installed; 12 browser/animation unit tests passed and all first-party top-level browser scripts passed `node --check`.
- The real proof remains separate from native-speaker visual/audio acceptance and physical target-PC benchmarking.

## 2026-12-14 — Offline story, approval gate and resource workspaces

- Complete suite: `235 passed, 36 skipped, 0 failed`.
- Focused suite: `90 passed, 0 failed`.
- Ruff: passed across `app`, `tests`, and `scripts`.
- Added API coverage for offline Urdu plan generation, draft approval gating, AI provider catalog, story catalog and resource workspace routes.
- Added scene-manifest prop/audio-cue counts and named prop nodes in the Godot worker.
- Node.js/browser runtime was unavailable locally; browser resources and visual acceptance remain unexecuted.
- No real 5–7-minute MP4, native-speaker voice evaluation or physical target-PC benchmark was performed.

## 2026-12-14 — Repository audit, manifest repair and Urdu viseme-seed batch

- Environment: Windows, isolated `.venv` Python 3.12.10.
- Full suite: `232 passed, 36 skipped, 0 failed`.
- Static validation: Ruff passed for `app`, `tests`, and `scripts`; Python `compileall` passed.
- Dependency validation: `uv lock --check` passed after regenerating `uv.lock` and `requirements.lock`.
- Focused manifest/lip-sync/API run: `87 passed`.
- Fixed failures: animation-manifest build now validates missing and duplicate clip names correctly; the prior duplicate-clip test fixture also now uses an actual duplicate name.
- Added evidence: generated audio clips include a conservative Urdu-script `viseme_track` and the Godot worker consumes it when present.
- Not verified: real Piper synthesis, native-speaker Urdu quality, automatic Urdu phoneme alignment, real-Godot visual output and target-PC performance.

## Episode Renderer and Logs workspaces, recorded-line control (Batch C, UI)

- **Change 1 — Episode Renderer workspace.** `/renderer` lists the project's render jobs, shows each job's state and `progress/total` as a progress bar, refreshes while a render is active, cancels a queued or running job through the existing cancel endpoint, and links to the render details. The queue button posts to `POST /api/projects/{id}/story/render/jobs` (`202` + poll), so the browser never waits for the render.
- **Change 2 — Logs and Diagnostics workspace.** `/logs` shows the diagnostics from `GET /api/diagnostics` (Godot, FFmpeg with the chosen redistribution-safe encoder, speech engine, worker state, schema version, job counts) and reads a selected job's full event journal through `GET /api/projects/{id}/jobs/{job_id}`.
- **Change 3 — recorded dialogue control.** The Story page gains a recorded-line panel: it lists the plan's dialogue lines as `scene · line · character`, uploads a WAV to `PUT /api/projects/{id}/story/audio/lines/{scene}/{line}`, and lists the lines already recorded. It reads the plan from the page's existing JSON editor, so it needs no second plan source.
- **Change 4 — navigation.** The dashboard sidebar links both workspaces as real pages instead of leaving them unrepresented.
- **Correction:** `app/quality.py` exported the preset table as `QUALITY_PROFILES` while `tests/test_quality.py` imported `QUALITY_PRESETS`, which failed collection on every run. The constant is now `QUALITY_PRESETS` everywhere.
- **Tests:** a page test asserts `/renderer`, `/logs`, the Story recording panel and the two dashboard links are served.
- **Result:** awaiting the next GitHub Actions run; no local pytest run and no browser acceptance was possible in this batch.
- **Still open:** the Story page's own render button still uses the synchronous route (the renderer page is the queued path), there is no subtitle-mode selector yet, and `piper-tts` is still outside the locked environment.

## Background job execution, per-scene progress and cancellation (Batch B)

- **Change 1 — real worker.** New `app/worker.py` runs queued operations in one background thread: it claims a job, executes the registered handler, records completion or failure, and honours cancellation between units. The job is claimed with the operation's full budget, and every progress tick also extends the lease. `app/main.py` starts the worker in the FastAPI lifespan and stops it on shutdown.
- **Change 2 — progress and cancel.** `JobQueue.report_progress` persists progress/total (ownership checked, no journal noise per tick), `cancel_requested` reads the flag, and new `mark_cancelled` records a cancelled job after its worker honoured the request. `app/render.py` accepts `progress_callback` (called after each scene) and `cancel_check` (before each scene and before assembly), raising `RenderCancelled` so a cancelled render keeps its completed scenes and stops.
- **Change 3 — one render path, two callers.** The render route body moved into `_execute_episode_render(project_id, report, cancelled)`, used by both the synchronous route and the worker handler, so validation, rendering and manifest persistence cannot drift between them. The synchronous route still exists and now reports 409 on cancellation.
- **Change 4 — queueable render.** `POST /api/projects/{id}/story/render/jobs` enqueues the render, wakes the worker and returns `202` with the job id and its poll/cancel URLs, so the browser no longer holds one request open for the whole render.
- **Change 5 — diagnostics.** `GET /api/diagnostics` reports Godot, FFmpeg (resolved path, chosen encoder, or the reason it cannot run), the speech engine (installed or not, with the pinned voices), the schema version, job counts and whether the worker is running. It never pretends an optional dependency is installed.
- **Tests added:** `tests/test_worker.py` (registered operation completes with output, unknown operation fails, raising handler re-queues, cancellation honoured between units, cancelled exception marks the job cancelled, empty queue, progress ownership) and an app test for the `202` job plus diagnostics. The render API fake now asserts the progress/cancel callbacks are passed.
- **Result:** awaiting the next GitHub Actions run; no local pytest run was possible in this batch.
- **Still open:** the Episode Renderer, Logs and Diagnostics workspaces do not consume these endpoints yet (the Story page still uses the synchronous render), and `piper-tts` remains outside the locked environment.

## Recorded Urdu dialogue fallback (Batch A, voice half)

- **Owner decision applied:** voice uses both paths. The pinned Piper TTS path stays the default, and any dialogue line can now be recorded and used instead.
- **Change 1 — per-line recording.** `PUT /api/projects/{id}/story/audio/lines/{scene_id}/{line_index}` takes a WAV body (no form parser), validates mono 16-bit PCM at 22,050 Hz, refuses a line that runs past its scene, limits the body to 20 MiB, and stores it at `assets/episodes/{episode_id}/audio/recordings/scene-XX-line-YY.wav`. `GET /api/projects/{id}/story/audio/recordings` lists the recorded lines. File names are derived from scene and line positions, so no separate index can drift from disk.
- **Change 2 — mixed generation.** `generate_episode_audio(..., recordings=...)` uses a recorded WAV for a line and the speech engine for the rest, records each clip's `source` (`recorded`/`tts`) and returns `recorded_line_count`/`tts_line_count`, which the audio manifest also stores. A recorded line never calls the speech engine, so an episode can be produced with no TTS installed.
- **Change 3 — honest format contract.** `validate_recorded_audio` refuses non-WAV data, empty audio and any format other than mono 16-bit 22,050 Hz, instead of silently resampling it into the mix.
- **Tests added:** four in `tests/test_audio.py` (recorded line replaces the engine, missing file reported, format contract, plus the existing suite) and three in `tests/test_app.py` (store/list, rejection of bad audio/bad targets/oversize line, and the audio build receiving the stored recordings).
- **Result:** awaiting the next GitHub Actions run; no local pytest run was possible in this batch.
- **Still open:** `piper-tts` is not in the locked environment. Pinning it needs the dependency lock regenerated by `.github/workflows/resolve-python-lock.yml` (and the wheels vendored into the installer); until then the TTS path is unavailable and recorded lines are the working path. A record control in the Story workspace is the next UI step.

## Redistribution-safe video encoding and a bundled LGPL FFmpeg (Batch A, FFmpeg half)

- **Owner decision applied:** no GPL video encoder; the bundled FFmpeg is an LGPL build and the encoder is chosen from that build at render time. Voice stays a two-path decision (pinned Piper TTS plus a recorded fallback) and is the next batch.
- **Change 1 — encoder policy.** `app/render.py` gains `choose_video_encoder`: it lists the build's encoders and picks the first redistribution-safe one in order `libopenh264`, `libvpx-vp9`, `libaom-av1`, `libsvtav1`, `mpeg4`; it refuses a build without AAC/mov_text and refuses a build whose only video encoders are GPL (`libx264`, `libx265`, `libxvid`). The mux command uses the chosen encoder with its own quality options, and `render.json` records `video_encoder` and `video_codec`.
- **Change 2 — bundled FFmpeg.** `_find_ffmpeg` now resolves the bundled `engine/ffmpeg/ffmpeg.exe` first, then an explicit path, `CARTOON_STUDIO_FFMPEG`, and PATH. The installed application therefore assembles MP4s without a system FFmpeg.
- **Change 3 — pinned runtime.** New `engine/ffmpeg_runtime.json` pins BtbN's win64 LGPL FFmpeg n8.1 archive by URL and SHA-256; new `scripts/fetch_ffmpeg.py` downloads it, refuses a hash mismatch with a re-pin instruction, extracts `ffmpeg.exe`, extracts the archive's licence/notice files, and fails unless the build has AAC, mov_text and at least one allowed video encoder. `release-windows.yml` fetches it, adds it to the SBOM inventory via `scripts/augment_sbom.py`, and copies the binary and notices into both installer bundles.
- **Tests added:** `tests/test_render_encoder.py` (preference order, native fallback, GPL-only refusal, missing AAC/mov_text, no safe encoder, no GPL entry in the preference table, bundled binary preferred over PATH) and the render test now asserts VP9 is selected and `libx264` never appears in the mux command.
- **Result:** awaiting the next GitHub Actions run on `main`; no local pytest run was possible in this batch (no Windows host, no FFmpeg). The release workflow is `workflow_dispatch`, so the bundle step is proven only when it is run.
- **Still open:** the voice half of the owner decision (pinned Piper TTS dependency plus a recorded-WAV fallback) needs the dependency lock regenerated by `.github/workflows/resolve-python-lock.yml`; the recorded fallback endpoint is next.

## Episode contract truthfulness — quality presets, subtitle modes, Urdu-only guard (main)

- **Scope:** stop the app promising what it cannot produce, and make two stored-but-ignored settings real. Branch: `main` only.
- **Change 1 — quality presets are real.** New `app/quality.py` defines Preview (15 fps, 640x360), Low Hardware (24 fps, 854x480), Balanced (24 fps, 1280x720) and High Quality (30 fps, 1920x1080). New projects default to Balanced, which is what the renderer previously produced, so existing output is unchanged until the preset is changed. `GET /api/quality-presets`, `GET/PUT /api/projects/{id}/settings` store the preset in `project.json` and derive `frame_rate`/`resolution` from it, and `POST /story/render` passes the preset's fps/width/height to `render_episode_video`. `app/render.py` accepts only the preset frame rates (12/15/20/24/25/30) and keeps the 640x360 minimum. The Story page gains a Render quality selector (`render-settings.js`).
- **Change 2 — subtitle modes are honoured.** `app/audio.py` reads `subtitle_mode`: `urdu` writes the dialogue text, `roman_urdu` and `english` write the per-line `subtitle_text`, `none` writes an empty SRT and the renderer omits the subtitle input and stream. The audio manifest records `subtitle_mode`, `subtitle_entry_count`, and each clip's `subtitle_text`, so the render step decides from stored data rather than from the request.
- **Change 3 — the Urdu-only guard replaces a dead end.** `EpisodePlan.language` and `StoryPromptRequest.language` now accept `ur` only, the Story page no longer offers English, and the prompt says the bundled voice pack cannot switch language. An English episode is refused by validation with a field error instead of failing later at audio time.
- **Change 4 — voice profiles are validated before production.** `CharacterSpec.voice_profile` must be blank or a pinned `VOICE_CATALOG` id, so an unsupported voice is refused when the plan is validated instead of after the scenes were generated. The story prompt and JSON Schema carry the rule.
- **Change 5 — the schema asks for subtitle text.** `DialogueLine.subtitle_text` is part of the plan schema, and `roman_urdu`/`english` modes require it on every line at validation time.
- **Tests added:** `tests/test_quality.py` (preset table, default, settings round-trip, rejection), five subtitle-mode tests in `tests/test_audio.py`, four schema-guard tests in `tests/test_app.py`, and the render API test now asserts the balanced preset reaches the renderer.
- **Result:** awaiting the next GitHub Actions run on `main`. No local pytest run was possible in this batch (no Godot runtime, no Windows host), so nothing is claimed as passing.
- **Not claimed:** the shipped installer still cannot synthesise Urdu speech or assemble an MP4 on a clean machine — `piper-tts` and FFmpeg are not bundled. That remains the blocking finding B1 in `MASTER_BRIEF_AUDIT_2026-11-28.md`.

## Main work-in-progress audit — 2026-11-28

- **Failure:** Windows CI on `main` at `201c6dd` stopped during collection with `RuntimeError: Form data requires "python-multipart" to be installed` in six test modules. The new project-import endpoint used `UploadFile = File(...)`; `python-multipart` is neither in `pyproject.toml` nor in `requirements.lock`, and the lock check would have rejected adding it without regenerating the lock.
- **Change 1 — import without a form dependency.** `POST /api/projects/import` takes the ZIP as the request body. It rejects absolute, traversal and drive-letter members, duplicate members, uploads over 256 MiB and packages whose uncompressed total exceeds 512 MiB, and it removes the partly written project directory when any member is rejected.
- **Change 2 — imported identity.** World, episode and character documents are rewritten from the exporting project id to the imported one; without that every imported asset and preview URL pointed at a directory that does not exist.
- **Change 3 — queue correctness.** Retries now count whole attempts (`jobs.attempts`, schema migration 4) instead of incrementing `progress`, which previously corrupted the progress a client polls. A claim records `lease_owner` and `lease_expires_at`; the next claim reclaims a job whose lease expired, and `complete`/`fail`/`heartbeat` reject a worker that no longer owns the job. The routes claim their job for the whole budget of the operation (180s for scene generation and world export, an hour for audio, four hours for a render) rather than the queue's 120s default, so a long operation is never reclaimed from the process actually running it.
- **Change 4 — one schema, one owner.** `JobQueue` no longer creates its own copy of the `jobs`/`job_events` tables; migrations 3 and 4 in `app.storage` are the only definitions. The missing `job_events(job_id, event_id)` index was added.
- **Change 5 — bookkeeping cannot mask errors.** The routes record job failures through a helper that logs instead of raising a second exception, and a job is completed only after its documents are persisted.
- **Change 6 — world document shape.** `migrate_world_document` runs every registered step and then fills the required object defaults; the world list, detail, create, update, vehicle and scene-export paths all go through it.
- **Tests:** import tests rewritten for the body-based contract (round-trip, non-ZIP, missing project.json, path traversal), two job API tests, a world-defaults create/update test, and queue tests for attempt counting, lease ownership, lease reclaim and heartbeat. The legacy-migration test now expects schema version 4.
- **Result:** green. Windows CI on `main` at `c20ab8a` passed in 1m 48s (job `140713831551`): the lock check, uv sync, Godot fetch, lint, JS syntax, `compileall` and the full `Test` step all passed, including the Godot-backed generated-face, episode-scene and bundle tests the collection error had hidden. No local pytest run was possible in this batch (no Godot runtime, no Windows host).
- **Not claimed:** no visual browser acceptance, target-PC benchmark, installer rebuild or full episode render was performed in this batch.

## 2026-11-27 — Main CI repair: generated face surface marker

- **Scope:** repair the failing `Test` step on `main` without weakening generated-face coverage. Single branch: `main`.
- **Failure:** run [#591](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/46043255274) reported `app.engine.EngineExecutionError: Generated face surface was not found on the head mesh after export and re-import.` for `tests/test_engine.py::test_godot_worker_bakes_cartoon_face_geometry_and_preserves_animation` and `tests/test_engine_adapter.py::test_pinned_godot_worker_builds_episode_scenes_with_world_and_character_glb`. Every earlier step (lock check, uv sync, Godot fetch, lint, JS syntax, compileall) passed.
- **Cause:** the verification compared `mesh_resource.surface_get_name()` on a re-imported GLB against `CartoonStudio_GeneratedFace`. glTF has no per-primitive name field and the pinned Godot 4.7.2 importer never calls `surface_set_name`, so imported surfaces always report an empty name. glTF does store material names and the importer restores them into the material `resource_name`, which is how the existing `Skin`/`Eye`/`Brow` surface detection already works.
- **Change 1:** `_replace_skin_surface_with_generated_face` assigns the generated surface its own duplicated material named `CartoonStudio_GeneratedFace` (the ear spheres keep the plain skin material, so the marker stays unique to the head surface), preserves the head mesh `resource_name` for morph export mapping, fails fast with `face_surface_not_added` when Godot rejects the generated arrays, and clears the stale surface override at the new index.
- **Change 2:** `_export_character_appearance` verification now accepts the marker on the surface name *or* the material name, and the marker string is a single `GENERATED_FACE_SURFACE_NAME` constant.
- **Change 3:** `test_godot_worker_bakes_cartoon_face_geometry_and_preserves_animation` identifies the baked surface by the marker material name and still asserts it belongs to a skinned mesh.
- **Result:** green. Windows CI on `main` at `8ac27a0` passed in 2m 3s (job `140661860239`), including the two Godot-backed tests that had reported `Generated face surface was not found on the head mesh after export and re-import`. No local pytest run was possible in this batch (no Godot runtime, no Windows host).
- **Not claimed:** no visual browser acceptance, target-PC benchmark, installer rebuild or full episode render was performed in this batch.

## 2026-11-27 — P2.2 original face geometry implementation

- **Scope:** Implemented original face geometry authoring by replacing the separable Skin surface on the head mesh with procedurally generated face geometry skinned to the Head bone. Added `_replace_skin_surface_with_generated_face` to `engine/godot_worker/worker.gd`; updated verification in `_export_character_appearance` to check for `CartoonStudio_GeneratedFace` surface; added `face_skin_replaced` flag; updated `test_godot_worker_bakes_cartoon_face_geometry_and_preserves_animation` to assert skin replacement and generated-face surface presence.
- **Change 1:** `_replace_skin_surface_with_generated_face` builds an `ArrayMesh` from the generated face template geometry (vertex/normal/tangent/UV/bone-weight arrays), replaces the Skin surface on the head mesh, re-applies hidden materials to non-skin face surfaces after mesh replacement.
- **Change 2:** `_export_character_appearance` verification now checks for `CartoonStudio_GeneratedFace` surface on head-mesh records instead of requiring replaced surfaces to remain hidden; adds `face_skin_replaced` verification flag.
- **Change 3:** Test updated: `assert result["face_skin_replaced"] is True`; asserts generated-face surface exists on head mesh with `skin_bound == True`; removes obsolete `face_replaced_surface_count`/`face_replaced_surfaces` fields; drops `CartoonStudio_Face_Head` overlay assertion (now part of head surface); keeps all other face mesh assertions (ears, nostrils, mouth, tongue, etc.).
- **Environment:** Windows, Python 3.12.10, pinned Godot `4.7.2-stable` (`build/godot-runtime/Godot_v4.7.2-stable_win64.exe`), pinned CC0 Male Adventurer.
- **Command:** `python -m pytest -o addopts= -q -rs`
- **Result:** **122 passed, 34 skipped, 0 failed**. Skips: `test_animation_clip_resolver`, `test_browser_retarget`, `test_character_expression_presets` (Node.js unavailable locally; CI runs them) and `test_engine_adapter.py:132` (symlink creation unavailable). One existing Starlette/httpx deprecation warning.
- **Static checks:** `python -m ruff check app tests scripts` passed; `python -m compileall -q app scripts` passed.
- **Not claimed:** this is local proof, not GitHub Actions proof. No visual browser acceptance, target-PC benchmark, installer rebuild or full episode render was performed in this batch.

## 2026-11-27 — Main CI repair and local proof

- **Scope:** repair the failing main CI test without weakening generated-face coverage, and stop automatic deletion of non-main branches.
- **Change 1:** `tests/test_engine_adapter.py::test_pinned_godot_worker_builds_episode_scenes_with_world_and_character_glb` now obtains the pinned CC0 Male Adventurer via `ensure_model_asset` and bakes the generated face onto it. The previous RobotExpressive fixture has no separable `Skin` surface, so commit `3c57d1f` correctly rejects generated-face replacement on it. Expression and speech tracks target baked `CartoonStudio_Face_*` nodes, so the episode test needs a face-capable character. The test also asserts `face_features_verified is True`.
- **Change 2:** added `test_generated_face_replacement_rejects_rig_without_skin_surface`. It requests generated-face replacement on RobotExpressive, expects `EngineExecutionError` matching `separable skin surface`, and asserts the output GLB was not created. This pins the fail-fast contract introduced by `3c57d1f`.
- **Change 3:** `.github/workflows/cleanup-retired-branches.yml` is now manual-dispatch only. It deletes only exact branch names supplied by a maintainer and always preserves `main`. Previously it ran after every successful main CI and deleted every non-main branch, including open feature work.
- **Environment:** Windows, Python 3.12.10, pinned Godot `4.7.2-stable` (`build/godot-runtime/Godot_v4.7.2-stable_win64.exe`), pinned CC0 RobotExpressive fixture and cached CC0 Adventurer.
- **Command:** `python -m pytest -q -rs` with `CARTOON_STUDIO_GODOT_PATH` set.
- **Result:** **152 passed, 4 skipped, 0 failed**. Skips: `test_animation_clip_resolver`, `test_browser_retarget`, `test_character_expression_presets` (Node.js unavailable locally; CI runs them) and `test_engine_adapter.py:132` (symlink creation unavailable). One existing Starlette/httpx deprecation warning.
- **Targeted reruns:** the repaired episode test and the new rejection test both passed with the pinned Godot runtime; the dedicated Adventurer generated-face test also passed.
- **Static checks:** `python -m ruff check app tests scripts` passed; `python -m compileall -q app scripts` passed; all `.github/workflows/*.yml` parsed as valid YAML; `git diff --check` passed.
- **Not claimed:** this is local proof, not GitHub Actions proof. The new CI run is pending. No visual browser acceptance, target-PC benchmark, installer rebuild or full episode render was performed in this batch.
- **Follow-up:** the 171-row requirements registry and traceability matrix were reconciled; CHAR-R003 and CHAR-R005 now document generated-face geometry replacing the Skin surface.

## Historical test reports — 2026-11-26 and earlier

## Current main regression and working-branch verification — 2026-11-26

- Current main commit `062400e58cbbf491ec92869dc140b60a9b354d7f` failed Windows CI [#471](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45791209337): Godot rejected the duplicate `"action_cue_count"` dictionary key in `engine/godot_worker/worker.gd`, preventing the worker script from loading.
- The working-branch fix removes the redundant raw-list count and keeps the count returned by timeline generation. `tests/test_engine_adapter.py::test_pinned_godot_worker_builds_episode_scenes_with_world_and_character_glb` supplies one valid wave action cue and one targeted dolly camera cue, asserting counts of 1/1 and five animation tracks; empty scenes retain three camera tracks.
- Pinned Godot 4.7.2 targeted test: **1 passed**. Full local suite with `CARTOON_STUDIO_GODOT_PATH` set: **136 passed, 4 skipped, 1 existing Starlette/httpx deprecation warning** in 132.52 seconds.
- These are local results for commit `be169c4` on pushed branch `work/mainline-followup`. No post-fix GitHub Actions run has completed; the workflow runs on pushes to `main` and pull requests targeting `main`, so #471 is not yet fixed or passing in CI.

## Latest main validation and CI coverage audit — 2026-11-25

- Main quick CI [45663866235](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45663866235) passed on `d42a6e766fdae22e9a742435228cfdb4431c656b`: locked dependency verification/install, pinned Godot and RobotExpressive fixture acquisition, Ruff, Node syntax check, Python compileall and full pytest.
- Read-only coverage review found that the Ruff command named only selected scripts, omitting `scripts/patch_ara_foundation.py` and `scripts/set_build_version.py`; the browser syntax step directly checked only `characters.js`, leaving other first-party browser entry points unchecked.
- The accompanying maintenance change broadens Ruff to all of `scripts` and parses every first-party top-level `.js`/`.mjs` file under `app/static`, excluding the vendored subdirectory. The maintenance PR's CI result is recorded after that run completes; this entry does not pre-claim it passed.

## Phase 2 — imported morph metadata and appearance persistence — 2026-11-25

- Windows CI #303: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45631358729) on commit `0bfce71625d6e3084b4ceda9b64a9825cca95101`. Full lint, compile, pytest, pinned Godot 4.7.2 worker, bootstrap, both self-contained builds, NSIS installer and clean install/upgrade/uninstall/reinstall lifecycle passed.
- Added third-party animated morph fixture `tests/fixtures/third_party/animated_morph_cube_cc0.glb`. Godot imports it, reports two morph targets, deterministic fallback names `morph_0` / `morph_1`, default weights, and the embedded animation. Source fixture remains unchanged.
- A separate compact GLB fixture verifies named `Smile` and `Blink` targets, mesh association and imported default weights. This fixture is synthetic, not a production facial character.
- Added a FastAPI regression test for saving facial morph weights into the persistent character appearance recipe and rejecting weights outside [-1, 1].
- Windows CI #304: [IN PROGRESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45631770407) on commit `7b703ec14b116440f5d6f1401ffce8bec5c7a16c`. Lint, Python compilation and the full pytest suite passed, including the new persistence test; Windows packaging and installer lifecycle remain in progress at this checkpoint.
- Facial morph controls already preview in Three.js, save as a non-destructive appearance recipe, and reset to imported defaults. No genuinely facial third-party morph model or native Godot expression playback has yet been accepted; keep those requirements PARTIAL.


## Phase 2 — third-party humanoid retarget and facial morph inspection — 2026-11-25

- Windows CI #299: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45629963495) on commit `570c6f9b2d0fe35b64ec74e84ab8d0e702d7665d`.
- Full pipeline passed: Ruff, Python compilation, full pytest, pinned Godot 4.7.2 worker, dependency-lock checks, CycloneDX SBOM, Windows bootstrap package/smoke, both self-contained application builds, NSIS installer and clean install/upgrade/uninstall/reinstall lifecycle.
- Added the unchanged Khronos glTF Sample Assets **Rigged Figure** GLB (Cesium, 2017, CC-BY-4.0) with its upstream license and attribution. The Godot worker imports its distinct 19-joint rig, maps 15 core humanoid bones, and retargets its animated source to the canonical target after saving and reopening the scene. Both source and target files are checked byte-identical after the proof.
- The first real-model assertion exposed that comparing raw source/target local rotation angles is invalid when rest axes and bone-roll conventions differ. The worker now validates the target pose against Godot's documented model-space rest-correction transform, while separately requiring the source animation to be playing and the source pose to have changed. The full real-model test passes in CI #299.
- Windows CI #293: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45628963188) for Godot facial blend-shape import reporting, the valid two-target GLB fixture, Character Studio blend-shape reporting, signed morph weights and reset-to-imported-default behavior.
- Windows CI #285: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45627949590) for 3ds Max Biped, Character Creator, Unreal-style and Blender Rigify naming tests plus malformed hierarchy rejection.
- Compatibility remains PARTIAL: one real third-party humanoid model has passed native retarget acceptance. This does not establish universal GLB support, multi-clip support, every rest-pose convention or browser/native visual equivalence. The morph fixture is synthetic; a real facial model remains to be tested.


## Phase 2 retarget-preview and DCC rig compatibility — 2026-11-25

- Windows CI #281: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45626571819) on commit `dd0354d8c264a5d2449a0b5249b0502e5b9b6be8`.
- CI passed Ruff lint, Python compilation, the complete pytest suite (including the pinned Godot 4.7.2 native-worker fixture), runtime-lock verification, CycloneDX SBOM generation, bootstrap package/smoke test, both self-contained builds, NSIS installer compilation and clean install/upgrade/uninstall/reinstall lifecycle.
- The run validates the retarget-preview API contract and the existing native imported-pair retarget proof. It does not establish browser visual fidelity or arbitrary third-party GLB compatibility.
- After CI #281, code commits `e17ed5d`, `3e2e6e0`, `08f2392` and `bdad978` expanded bone-name normalization for 3ds Max Biped, Character Creator, Unreal-style and Blender Rigify naming conventions, rejected malformed duplicate/negative hierarchy indices, and added focused regression tests. These commits are newer than CI #281; their tests have not yet run in CI at this checkpoint.
- No real third-party GLB files with differing bone axes/rest poses or multiple animation clips have yet been accepted. No real facial blend-shape fixture has yet been validated. Do not mark those requirements VERIFIED.


## Current repository checkpoint
- Latest verified Windows CI: [run #176 — SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45585584886), commit 815cc32a1cb56c3357c37310745e900a8a197c7f.
- Run #176 passed exact dependency locking, Ruff, compilation, 22 pytest tests, bootstrap launcher smoke, self-contained PyInstaller builds, NSIS installer compilation, clean install, launch, upgrade, project-data preservation, uninstall, reinstall and artifact upload.
- Artifacts: installer 15008168874, bootstrap 15007954336, SBOM 15008014096.
- The self-contained installer no longer requires a user-installed Python/Node runtime. The separate bootstrap ZIP still requires Python 3.11.

## P0.5 architecture and dependency documentation
- Registry and traceability were parsed from live GitHub: 171 unique requirement IDs in each; exact ID-set equality; no missing or extra IDs.
- Added a 171-row architecture crosswalk. Planned module paths are ownership targets, not implemented-code claims.
- Reviewed current source: FastAPI/Uvicorn/Pydantic/stdlib SQLite, static HTML/CSS/JS, project metadata and saved story plan. No renderer, durable queue, asset registry, migration framework, provider registry or installer is implemented.
- Reviewed current requirements: range constraints only; no fully resolved runtime lock file.
- Confirmed no root LICENSE file in the current repository tree. Copyleft adoption/bundling remains excluded until the project distribution-license decision is made.
- P0.5 is documentation-complete; P0.6 proofs have not yet run.

## Target-PC benchmark policy
- scripts/run_target_pc_probe.ps1 and tools/godot_target_probe/ remain optional diagnostics.
- No PowerShell execution or Godot renderer launch on the user's PC has occurred.
- No actual FPS, frame-time, memory, driver, AVI or full episode render measurement exists.
- This is not a gate for P0.5/P0.6/P0.7 or Phases 1–7. Representative performance and quality-preset tuning are Phase 8.

## P1.1 project lifecycle and portable storage — 2026-11-25
- Implemented app/storage.py with per-user data directory, CARTOON_STUDIO_DATA override, connection PRAGMAs, numbered schema migrations (v1 legacy tables, v2 portable document index), and online SQLite backup before legacy upgrades.
- Added atomic JSON writes, SHA-256 document indexing, safe project-relative path resolution and startup reconciliation.
- Added project open/update APIs; project creation writes a versioned project.json. Story plans write versioned episode JSON under each project while retaining the legacy story_plans row for compatibility.
- Startup recovery rebuilds missing project/episode files from legacy SQLite rows and restores SQLite story_plans/index rows from portable episode files.
- CI run #115 on 565d211ce3009c081e60d48778d3ba89acd4a4f7: Ruff passed, compile passed, 21 pytest tests passed, Windows bootstrap ZIP packaged/uploaded. One Starlette TestClient/httpx deprecation warning remains; it is a P1.2 dependency/test-client follow-up, not a functional failure.
- Current artifact remains a bootstrap ZIP, not a self-contained installer.

## P0.4 Urdu/provider research
- Source-level inspection only: eSpeak NG Urdu rules/CLI, WhisperX Urdu alignment model, Qwen Urdu voice/regions/pricing, and official provider free-tier/region docs.
- No Pakistani Urdu audio sample was processed. No voice quality, WER, forced-alignment accuracy or phoneme timing has been tested.
- No API key/account has been connected and no content has been sent to an external provider.
- See docs/URDU_VOICE_FEASIBILITY.md for a repeatable acceptance protocol.

## Existing proof limitations
- Ara proof run #6 was cancelled during browser MP4 export. No successful production MP4 export artifact exists.
- Do not mark any production engine, character, world, animation, TTS, lip-sync, installer or episode pipeline verified based on current CI.

## Verification standard
Every new test result must record exact commit/version, environment, command, exit code, elapsed time, artifacts, observed output and unresolved limitations. CI success is not a substitute for target-PC or visual/audio quality verification.

## P0.4 follow-up model audit
- Inspected WhisperX Urdu aligner model card/file size, Urdu Whisper Turbo ASR model card/file size and Smol Urdu TTS source tree. Evidence is documented in URDU_VOICE_FEASIBILITY.md and CANDIDATE_SCORECARD.md.
- This was source/model-card inspection only. No model weights were downloaded, no inference was run, and no Pakistani audio was processed.


## P0.6 bounded functional proofs — 2026-11-25

See P0_6_PROOF_REPORT.md for exact run IDs, acceptance checks and limitations.

- Godot native-worker proof run #2: SUCCESS on b05024110e76b684a5f8cee35eb57fa0428b2c11. Godot 4.7.2-stable official, Compatibility renderer, GLB imported with MeshInstance3D, animation created/playing, scene saved/reopened, 72 frames at 24 FPS; AVI is 640x360, MJPEG/PCM, 3.0 seconds. All six JSON checks true. Runner adapter was Mesa llvmpipe, not the user's GPU.
- Godot + FFmpeg proof run #3: SUCCESS on ae9bad178c9999d5f5b7017a6409c7ee9c490786. Same scene checks passed; FFmpeg converted AVI to 640x360, 24 FPS, 3.0-second MP4 with MPEG-4 Part 2 video and AAC audio. This proves container/assembly path only, not final distribution codec choice.
- SQLite queue proof: Windows CI run #101 SUCCESS on b05024110e76b684a5f8cee35eb57fa0428b2c11; 17 tests passed, including five isolated queue-prototype tests for serial claims, lease-expiry retry, completed-scene preservation, cancellation and stale-worker rejection.
- First Godot attempt #1 failed: dynamically created nodes lacked PackedScene ownership and the MovieWriter output directory was not created inside the Godot project. Both were corrected; runs #2 and #3 passed. The failed attempt is retained as diagnostic history, not hidden.
- These are bounded hosted-runner proofs, not production app integration, full episode rendering, or user-PC benchmarks. Actual target-PC measurements remain Phase 8.

## P1.2 reproducible dependency lock and CI — 2026-11-25

- Added a committed universal uv.lock for the declared Python range (>=3.11,<3.14).
- Added requirements.lock, a fully pinned runtime export with package hashes; the Windows launcher uses pip's --require-hashes.
- Windows CI verifies uv lock --check, installs with uv sync --locked, runs Ruff, Python compileall and pytest, exports the runtime lock and fails if it differs from the committed file.
- Generated CycloneDX 1.5 dependency inventory for the complete locked environment.
- Replaced the deprecated TestClient dependency path with httpx2; the warning is not suppressed.
- CI #125 passed the initial locked environment; CI #136 passed the subsequent complete batch with 22 tests.

## P1.3 clean Windows bootstrap and launcher smoke test — 2026-11-25

- Added tests/smoke_windows_package.py; it validates ZIP members and required application files, extracts the artifact into a clean temporary directory and executes the real start.bat.
- The launcher creates a Python 3.11 virtual environment, installs hash-locked runtime dependencies, starts Uvicorn on loopback and optionally opens the browser. Test-only environment variables provide an ephemeral port, isolated data directory and browser suppression.
- Smoke test verified dashboard HTML, static CSS, health endpoint, project creation/opening, application restart and persistence of the saved project.
- CI #136: SUCCESS on commit d60def463e34575bab26b3a5da6c573b4f2bc4ee; 22 pytest tests passed; Ruff, compile, lock consistency, package creation, actual launcher smoke, artifact upload and SBOM upload all passed.
- Artifacts: Cartoon-Studio-Windows-Bootstrap (250,410 bytes; artifact ID 15002480559) and Cartoon-Studio-Dependency-SBOM (29,041 bytes; artifact ID 15002700150).
- Limitations: the bootstrap still requires Python 3.11 installed or available via the Windows Python launcher. It is not the P1.4 self-contained installer. No user-PC or rendering performance test was run.


## P1.4 self-contained Windows installer — 2026-11-25

- Built self-contained PyInstaller onedir application bundles for versions 0.1.0 and 0.1.1 and compiled per-user NSIS 3.13.0 installers.
- Installer default location: `%LOCALAPPDATA%\\Programs\\Cartoon Studio`; user data remains separate under `%LOCALAPPDATA%\\CartoonStudio` or the explicit `CARTOON_STUDIO_DATA` override.
- Upgrade replaces known program-owned files without invoking the prior uninstaller mid-install. The uninstaller restores its original install directory from the per-user registry before cleanup.
- Windows CI #175 passed: clean v1 install, launch and project creation; v1-to-v2 upgrade; project visibility after upgrade; uninstall; program/shortcut/registry cleanup; user project preservation; reinstall; project visibility after reinstall; final uninstall.
- Exact verified commit: `24f1617cff4d592e981908c7ceea641225c05ac0`.
- Artifacts: installer 17,543,577 bytes (ID `15009070345`); bootstrap 259,634 bytes (ID `15008472421`); CycloneDX SBOM 31,634 bytes (ID `15008008481`).
- Limitations: no code signing or automatic updater is claimed; no installation on the user's personal PC or target-PC performance benchmark was performed or required. Target-PC optimization remains Phase 8.


## P1.4 self-contained Windows installer — 2026-11-25

- Windows CI run #175: SUCCESS on commit 24f1617cff4d592e981908c7ceea641225c05ac0.
- Windows CI run #176: SUCCESS on commit 815cc32a1cb56c3357c37310745e900a8a197c7f.
- Both runs built application versions 0.1.0 and 0.1.1, compiled NSIS installers, installed v1, launched the app, created a project, upgraded to v2, confirmed project preservation, uninstalled, reinstalled v2 and confirmed the same project remained available.
- Uninstall removed program files and Start Menu/desktop shortcuts while preserving the isolated project-data directory.
- NSIS uninstaller path restoration is handled in un.onInit; the smoke test waits for the temporary uninstaller process to finish before checking cleanup.
- Artifacts from run #176: Cartoon-Studio-Windows-Installer (15008168874), Cartoon-Studio-Windows-Bootstrap (15007954336), Cartoon-Studio-Dependency-SBOM (15008014096).
- Full acceptance detail: docs/P1_4_INSTALLER_REPORT.md.
- No target-PC performance benchmark or user-PC installation was performed or required. Public redistribution remains subject to the project owner's license decision.


## P2.1 Godot native-worker integration — implementation in progress

- Pinned official Godot 4.7.2-stable Windows x86_64 release archive: `Godot_v4.7.2-stable_win64.exe.zip`, 86,013,866 bytes, SHA-256 `731980f9608d61333e5baf54a2ef17210acc7a538446c0cb9969f002aca1e953`.
- Added the Python adapter, one-shot JSON worker protocol, handshake and GLB inspection, project-root/symlink/path validation, timeout, cancellation and child-process cleanup.
- Added FastAPI engine status and project-relative GLB inspection endpoints.
- CI is being extended to download and hash-verify the official binary, execute real worker integration tests, add the runtime to CycloneDX and bundle it with both installer builds.
- Status: implementation committed; Windows CI result pending. No character creation, rigging, animation authoring or production rendering is claimed by this batch.


## P2.1 Godot native-worker integration — Windows CI #204 — 2026-11-25

- Commit: `1f68fe8e5e87dab3115c7ed95788a7eab4176aab`.
- Workflow: [Cartoon Studio CI #204](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45590769693).
- Result: SUCCESS. The pytest step displayed 39 passing tests (39 dots, no skips or failures) on Windows Server with Python 3.11 and the actual pinned Godot 4.7.2 executable supplied through `CARTOON_STUDIO_GODOT_PATH`.
- Verified in the real worker path: protocol/version handshake and capabilities; import/inspection of the checked-in GLB fixture; malformed GLB failure; independent worker-side project-root boundary rejection; FastAPI status and project-relative GLB inspection endpoints.
- Adapter-level tests additionally cover missing runtime, path traversal, symlink escape, non-GLB input, timeout termination, cancellation termination, wait/cleanup and structured failure logging.
- Ruff and Python compilation passed. Godot archive SHA-256 verification passed. CycloneDX inventory includes the Godot runtime. Both self-contained application builds include the runtime, worker project and upstream license/copyright/author notices.
- Installer smoke test passed clean install, first launch, project creation, v1-to-v2 upgrade, project preservation, uninstall cleanup and reinstall. The follow-up commits fixed worker-file removal and stop the app/worker before uninstaller cleanup; CI #204 confirms the final state.
- Limitations: this validates the native worker integration and GLB inspection only. It is not proof of character creation, rigging, modular appearance, rendered character preview, animation authoring or final episode rendering. Hosted runner renderer is not the user's Intel GPU; target-PC benchmarking remains Phase 8.


## P2.2 Character Studio import/profile vertical slice — 2026-11-25

New test module: `tests/test_characters.py`.

Coverage added:
- Character Studio page route.
- GLB 2.0 binary container validation and rejection of malformed files/unsafe filenames.
- Project-scoped upload and Godot worker inspection contract.
- Skeleton and animation readiness derived from engine inspection.
- Character profile create/list/get/update and revision increments.
- Canonical character IDs stored in project.json.
- Recovery of character profiles and document index from portable JSON after SQLite index loss.

The tests use a deterministic fake adapter for API contract tests; the existing Windows CI continues to exercise the real Godot worker with the pinned runtime. The combined suite has not yet been accepted by CI at the time this report was authored. No target-PC benchmark is required.


## P2.2 Character Studio vertical slice — Windows CI #208 — 2026-11-25

- Commit: `41aabbb627e36f3f02f306e79e3cba33bd19dc84`.
- Result: SUCCESS — [workflow run #208](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45593773278).
- Pytest: 45 tests passed on Windows Server / Python 3.11 with the pinned Godot 4.7.2 runtime path configured. This includes the new Character Studio API tests for GLB upload validation, worker-inspection contract, profile create/list/get/update, project references and portable-file recovery.
- Ruff: all checks passed. Python compilation passed.
- Runtime archive SHA-256 verification passed; dependency lock remained current; CycloneDX SBOM export and Godot runtime augmentation passed.
- Windows bootstrap smoke passed: archive integrity, actual `start.bat` launch, HTTP UI/API, project save/open and restart persistence.
- Both self-contained PyInstaller application builds passed. Both versioned NSIS installers compiled.
- Full installer smoke passed: clean install, shortcuts, v1-to-v2 upgrade, project-data preservation, uninstall and reinstall.
- All three CI artifacts uploaded: Windows bootstrap, self-contained Windows installer and dependency SBOM.
- Scope limitation: tests validate import and inspection, not live rendering/preview or mesh/rig authoring. Target-PC benchmarking remains Phase 8.


## P2.2 browser preview extension — Windows CI pending

New coverage: project-scoped retrieval of a validated imported GLB asset for browser preview. The vendored three.js runtime is added to the CycloneDX SBOM via `third_party/threejs-runtime.json`. CI will verify lint, Python compilation, the API regression test, package contents, installer build and lifecycle. Visual browser rendering still requires an interactive WebGL 2 browser; the headless Godot CI worker is not used as a screenshot renderer.


## Character material appearance batch — 2026-11-25

Added API coverage for material recipe validation, persistence, revision increments, reload and preservation through profile updates. The browser editor applies base colour, roughness and metalness to imported GLB materials through the locally bundled Three.js runtime. CI and visual browser review are pending; no mesh mutation or export is claimed.


## Imported facial morph-target batch — 2026-11-25

Added API coverage for saving morph-target weights and rejecting values outside 0–1. The browser viewer discovers morph targets from GLB mesh dictionaries and applies slider weights to the live preview. Windows CI and visual validation with a real morph-enabled character are pending.


## Character Studio appearance and morph-target checkpoint — 2026-11-25

- Windows CI #214: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45599984676), commit `e58b40d75ae10431051980246b468b736544f464`.
- All 49 pytest tests passed; Ruff lint and Python compilation passed.
- Both self-contained Windows application builds, NSIS installer compilation and clean install/upgrade/uninstall/reinstall smoke tests passed.
- This run validates the material/morph appearance API persistence and validation tests plus packaging. Browser visual review with a representative facial-morph GLB remains outstanding.


## Phase 2 retarget checkpoint — Windows CI #279

- Workflow: https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45622238283
- Commit: 56c61487089097108b6baa862f9ac9125568b9a5.
- Result: SUCCESS. The complete Windows job passed lint, Python compilation, full pytest, the actual pinned Godot 4.7.2 worker test, bootstrap packaging/smoke, both self-contained application builds, NSIS compilation, clean install, upgrade, uninstall, reinstall and artifact uploads.
- Artifacts: Windows installer 103,861,406 bytes; bootstrap 819,154 bytes; dependency SBOM 32,632 bytes.
- The Mixamo-named animated-source fixture and distinct target pose-transfer test passed.
- The browser retarget-preview API and UI are in the current implementation batch; this new code has not yet been tested by CI.


## Phase 2 — modular character assembly and mixed-outfit round-trip — 2026-11-25

- Feature integration commit: `67f31aed09a6b54e5a71869dd4ec5c8fe1d65386`.
- Feature CI: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45653413604).
- Merge commit: `b4dd8237e6369bbb74c58ef844e0fac5c9667c77`; main CI: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45653650908).
- Added a native Godot integration test using the pinned Quaternius CC0 outfits: Male Adventurer base, Beach head, Casual_2 body, Farmer legs and King feet. The worker imports all four sources, checks their shared skeleton, bone hierarchy/rest pose, rig transform and skin-bind references, then assembles the selected meshes on the base skeleton.
- Base skinned outfit meshes are removed before selected parts are attached, preventing the original outfit from remaining underneath the assembled outfit.
- The worker exports the assembled GLB, re-imports it, checks that all four named modular meshes remain, and verifies the complete base animation-name set. The integration test confirms the base's 24 animation clips are preserved.
- The API stores the base/part recipe in the versioned asset manifest; the Character Studio builder exposes slot-filtered selectors and restores saved assembly sources through manifest endpoints.
- A separate fix validates mesh skeleton paths relative to the cloned MeshInstance3D and rejects using the same source mesh for multiple slots.
- Limitations: CI proves the native mixed-outfit assembly and clip preservation, not interactive browser visual quality, arbitrary-rig conversion, animation deformation playback, mesh sculpting, new rig authoring, texture painting or final Character Studio acceptance. Phase 2 remains active.


## Phase 2 — modular accessories and bone attachment — 2026-11-25

- PR #4 feature commit tested by [CI run 45654673022](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45654673022): SUCCESS (Ruff, Python compilation, full pytest and Godot 4.7.2 integration).
- Merge commit: `f00bb3dbba55af7b6f3a02ca5b602bf773872a35`. Main-branch validation was queued as run 45654934870 at this checkpoint.
- Added accessory discovery to Godot mesh inventory, including source `BoneAttachment3D` bone metadata. The builder accepts up to eight accessories, records each source mesh and attachment bone, and supports removing selected accessory chips.
- Skinned accessories must match the base skeleton and rig transform and pass skin-bind checks before rebinding. Static accessories must originate from a matching `BoneAttachment3D` and are recreated under the same named bone on the target skeleton.
- The mixed-outfit integration test now adds the Quaternius Adventurer Backpack, exports/re-imports the result, verifies the accessory mesh is present, and confirms the base animation clips remain.
- The versioned assembly manifest stores accessory paths/bone names; reopening a saved assembly restores its accessory selections.
- Limitations remain: no arbitrary-rig conversion, general hair/face geometry authoring, or interactive visual acceptance is claimed.


## Phase 2 — outfit shuffle, GLB download and animation playback probe — 2026-11-25

- PR #6 feature CI [45655967987](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45655967987): SUCCESS. Main CI [45656217264](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45656217264): SUCCESS.
- Added a one-click outfit shuffler that selects four distinct source meshes and can add optional accessories. Saved and newly assembled characters now expose direct GLB download links.
- PR #7 feature CI [45655936153](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45655936153): SUCCESS. Main CI [45656445021](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45656445021): SUCCESS.
- Added the Godot `probe_glb_animation` worker operation and Python adapter. It imports a GLB, plays a requested clip at a deterministic sample ratio, compares skeleton bone poses, counts meshes whose skin binding resolves to the same Skeleton3D and reports valid BoneAttachment3D bones.
- The real mixed outfit plus Backpack test now probes `Walk` after export/re-import and asserts that bone poses change and at least four modular skinned meshes remain bound. This is stronger than clip-name preservation alone; it does not claim browser visual acceptance.
- PR #9 feature CI [45656755304](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45656755304): SUCCESS. Main CI run 45657010942 was pending at this checkpoint.
- Added Smile/Frown/Surprise/Angry semantic presets for imported morph targets, with name matching, unmatched-target preservation, manual slider integration, live preview and versioned appearance persistence. Presets are disabled when the model has no morph targets.
- PR #5 added Node 22 syntax validation for `app/static/characters.js`; feature CI 45655204627 and main CI 45655471623 passed.


## Phase 2 — rig-based body-proportion editing and morph grouping — 2026-11-25

- Main commit: `f9a03b9613d22c8bf99e96c5cf3d5de9997e0fd2`.
- Windows quick CI #417: [SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45672883272), completed in 73 seconds. Locked dependencies, pinned Godot 4.7.2 and the CC0 facial-morph fixture, Ruff, Node syntax checks, Python compilation and the full pytest step all passed. This quick workflow did not build the Windows application or installer.
- The new API/worker coverage checks that body-proportion edits create a verified new GLB, report changed bones, preserve animation clips/playback and leave the input GLB byte-identical. Face/body morph groups expose only morph targets already in the imported GLB; this does not create new blend shapes.
- Local Windows/Python 3.12.10 run (`.venv312\Scripts\python.exe`): `python -m pytest -o addopts= -q -r s tests/test_app.py tests/test_characters.py tests/test_engine.py`; exit code 0, 39 passed and 5 skipped in 7.54 seconds. The five skips require the pinned Godot runtime, which was unavailable locally; the same integration tests ran in CI.
- Local Ruff: `python -m ruff check app/main.py tests/test_app.py` passed. The isolated app smoke returned HTTP 200 for `/characters`, `ok` for `/api/health`, and the updated Character Studio milestone from `/api/status`.
- Earlier smoke only loaded the Character Studio shell; the later browser acceptance below supersedes that limited check.

## 2026-11-25 — Local integrated-browser acceptance

- With pinned Godot 4.7.2 enabled, imported the pinned CC0 Male Adventurer through the Character Studio library and confirmed browser rendering with 24 selectable animations. The Godot inspection reported 5 meshes, one skeleton, 13/15 humanoid-name coverage and hierarchy warnings.
- Applied a 1.10 torso-length edit in the browser. Godot exported a new GLB, reported two changed rig bones, and retained skin binding and all 24 animation clips. The source asset hash matched the pinned library SHA-256 (`2caf3ea58a06744c44a360c941c3355b499ba5adf8edf549b98fc347c45faa28`); the edited export hash differed (`a14529497467da31f4c8af3bd62d80cf141b131aa4352913cc4f55cc711116fa`).
- Saved the edited character profile, reloaded the page, reopened the profile and confirmed the stored 1.10 proportion and Walk playback. Also exercised the same UI path with the synthetic humanoid fixture; that fixture proves plumbing only, not character visual quality.
- Fixed two browser defects found during acceptance: the CSS grid rule overrode the preview placeholder's `hidden` state, and a loop variable shadowed the global DOM `document`, breaking saved-character card rendering. After the fixes, the preview placeholder was hidden while a model was loaded and both saved character cards rendered/reopened.
- Local targeted suite with the pinned Godot runtime: `tests/test_app.py tests/test_characters.py tests/test_engine.py` — 44 passed in 39.72 seconds. The first attempt lacked the CI-fetched RobotExpressive fixture; `scripts/fetch_robot_expressive_fixture.py` downloaded and checksum-verified it before the successful rerun.
- Node was not available on the local PATH for `node --check`; the changed browser module was fetched with a cache-busted URL and executed by the integrated browser during the acceptance workflow. CI #417's Node syntax checks apply to main, not this local branch.
- The Quaternius sample's rig warnings remain a compatibility limitation. This is functional browser acceptance, not blanket visual signoff, full modular-assembly acceptance, or original face/hair geometry authoring.

## 2026-11-25 — Upstream hairstyle and portrait-export integration

- Integrated the current main baseline `6a3406efb320a0895d4b2a7253395a107d6a394d`, containing PR #17 procedural Head-attached hairstyles and PR #19 transparent PNG portrait export. Main CI #421 and #423 passed; the hairstyle CI included pinned Godot worker coverage.
- The local feature branch preserves the saved-profile and preview-placeholder fixes. Current local full suite: `python -m pytest -o addopts= -q -rs` — **96 passed, 28 skipped** in 14.11 seconds. Skips: 24 pinned-Godot tests, three Node.js tests and one symlink-capability test. These runtimes/capabilities were unavailable locally.
- `python -m ruff check app tests`, `python -m compileall -q app tests` and `git diff --check` passed. Pytest emitted one Starlette deprecation warning about using `httpx`; it did not fail tests.
- PR #20's four-view turnaround export remains open and separate; CI #425 passed. Its feature is not included in this branch.
- No local visual acceptance was performed for generated hairstyles or PNG export. Existing Adventurer hierarchy warnings and the absence of original face geometry keep P2.2 PARTIAL.

## 2026-11-25 — Character preview default animation

- Added `resolveDefaultAnimationClip`: exact normalized `Idle` takes priority, followed by an Idle variant and then the first playable clip. RESET-only assets now show “No playable animations” without starting playback.
- Added Node tests for exact Idle preference, Idle-variant fallback, first-playable fallback and RESET-only behavior, plus a Python preview-wiring assertion.
- Local targeted run: `python -m pytest -o addopts= -q -rs tests/test_characters.py` — **16 passed**. Node.js was unavailable on the local PATH.
- Windows GitHub Actions [CI #429](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45691314081) passed on `4945beb7555c55fed2477de405e4e1a1b5b0f9a9`, including Node-backed helper tests, JavaScript syntax checks, Ruff, Python compilation and the full pytest suite. Packaging/installer validation was not part of this quick workflow.
- PR #21 remains open and separate from PR #20. No fresh visual browser acceptance was performed for this batch; Phase 2 and P2.2 remain active/partial.

## 2026-11-25 — Isolated branch integration validation

- Integrated the live proportion-preview/composable-edit branch, four-view turnaround export, Idle-default preview and geometry-aware hairstyle fit in a separate worktree based on `origin/main` at `4d2a7848b7c123358b868f56eac0704a80f6c58d`. The original checkout and user WIP stash were preserved. The tested integration was pushed to `main`; PRs #20 and #21 are now merged.
- `python -m pytest -o addopts= -q -rs tests/test_engine.py`: **14 passed** with the pinned Godot 4.7.2 runtime. Coverage includes short hair and ponytail placement on the real Male Adventurer, retained animation playback and unchanged source bytes.
- After fetching the checksum-verified RobotExpressive fixture in the integration worktree, `python -m pytest -o addopts= -q -rs`: **122 passed, 4 skipped**. Three skips require Node.js and one requires symlink support unavailable in this environment. One existing Starlette/httpx deprecation warning was reported.
- GitHub Actions run #431 initially failed at Ruff import ordering in `tests/test_characters.py`. Ruff's standard fix was pushed as `7d396e5`; run [#432](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45703715915) passed. Local Ruff, Python compilation and the full integrated test suite pass.
- No new browser visual acceptance was performed, so P2.2 remains PARTIAL.
