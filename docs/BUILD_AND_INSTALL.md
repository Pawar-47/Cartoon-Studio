# Build and Install

- The same-volume rule and atomic write policy above apply to `episode_render` manifests.
- The installer and both self-contained bundles carry the pinned Godot 4.7.2 runtime in `engine/`.
- They also carry a pinned **LGPL FFmpeg** build in `engine/ffmpeg/ffmpeg.exe` with the archive's licence and notice files in `engine/ffmpeg/notices/` (`scripts/fetch_ffmpeg.py`, manifest `engine/ffmpeg_runtime.json`). `app/render.py` prefers that bundled binary and refuses a build whose only video encoders are GPL; the redistribution-safe encoder is chosen at render time.
- Both runtime dependency manifests now pin `piper-tts` and `onnxruntime`; the PyInstaller/NSIS build can include their Python packages when the lock is installed. The two Urdu ONNX voice weights remain lazy, integrity-verified downloads under the user data directory rather than repository-bundled model files.


## Local data and migration behavior

- Windows default data root: `%LOCALAPPDATA%\CartoonStudio`.
- Override: set `CARTOON_STUDIO_DATA` to a custom writable directory before launching the app.
- SQLite index: `cartoon_studio.sqlite3`; numbered `schema_migrations` records database migrations.
- Existing databases are backed up under `backups/` before schema upgrades.
- Each project has a portable `projects/<project-id>/project.json` document; saved episode plans are stored under `projects/<project-id>/episodes/<episode-id>.json`.
- User data is separate from program files. Upgrades and uninstall must preserve project data.

## Windows artifacts

Latest successful workflow: [Windows CI run #176](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45585584886).

| Artifact | Purpose | Availability |
|---|---|---|
| `Cartoon-Studio-Windows-Installer` | Self-contained per-user Windows installer; Python runtime bundled | CI artifact, 30-day retention |
| `Cartoon-Studio-Windows-Bootstrap` | Portable source/runtime bootstrap ZIP; requires Python 3.11 | CI artifact, 14-day retention |
| `Cartoon-Studio-Dependency-SBOM` | CycloneDX dependency inventory | CI artifact, 30-day retention |

The installer is built with PyInstaller one-folder and NSIS 3.13.0. It installs under `%LOCALAPPDATA%\Programs\Cartoon Studio`, creates Start Menu and desktop shortcuts, and does not require a separately installed Python or Node.js runtime. The application stores project data separately under the per-user data directory.

## Installer validation

Windows CI #176 verifies:

1. Clean per-user installation of version 0.1.0.
2. First launch and health/API response.
3. Project creation and save.
4. Upgrade to version 0.1.1 without deleting the project.
5. Uninstall removes program files and shortcuts while preserving project data.
6. Reinstall of version 0.1.1 and recovery of the same project.
7. Final uninstall again preserves user project data.

The NSIS uninstaller runs a temporary copy; the application directory is restored from the per-user registry before file cleanup. The test waits for the temporary uninstaller to finish before inspecting the result.

Detailed evidence: `docs/P1_4_INSTALLER_REPORT.md`.

## Portable bootstrap

The bootstrap ZIP includes `start.bat`, application source, docs and hash-locked runtime requirements. It requires Python 3.11 through the Windows Python launcher. CI extracts it into a clean temporary directory, executes the actual launcher, checks dashboard/static/API, creates/opens a project, restarts the application and verifies persistence.

## CI pipeline

`.github/workflows/ci.yml` verifies `uv.lock`, installs the exact locked environment, runs Ruff, Python compile checks and pytest, exports and drift-checks `requirements.lock`, generates a CycloneDX SBOM, packages the bootstrap, builds both self-contained application versions, compiles the NSIS installers, exercises the complete installer lifecycle and uploads all artifacts.

## Release and licensing caveat

The project has no root `LICENSE` file yet. CI artifacts validate the build and installer; they are not authorization for a public software release. The project owner must approve the project's own distribution license and any remaining bundled dependency notices before public redistribution.

## Next integration milestone

Phase 2 P2.1 adds the pinned Godot 4.7.2 Windows runtime as a bundled native worker behind the FastAPI/browser control plane. The Godot executable must be SHA-256 verified and its MIT license/copyright notice included. The worker must not require a separate user installation.


## P2.1 Godot runtime packaging

The self-contained installer now includes the pinned Godot 4.7.2-stable Windows x86_64 runtime under `engine/`, the worker project and upstream MIT/COPYRIGHT notices. CI verifies the official archive SHA-256 before extraction and records Godot as a CycloneDX component. The browser/FastAPI app remains the control plane; the native worker runs headlessly and is not a separate user prerequisite. The bootstrap ZIP remains Python-dependent and does not bundle the 86 MB compressed Godot runtime. The self-contained installer includes the executable, worker project and upstream notices under its `engine/` directory.


## P2.1 bundled Godot worker — verified on 2026-11-25

- Latest Windows CI: [run #204 — SUCCESS](https://github.com/Pawar-47/Cartoon-Studio/actions/runs/45590769693), exact main commit `1f68fe8e5e87dab3115c7ed95788a7eab4176aab`.
- The official Godot 4.7.2-stable Windows x86_64 archive is downloaded in CI and checked against the SHA-256 in `engine/godot_runtime.json`.
- The self-contained installer bundles the native executable, `engine/godot_worker`, and Godot MIT/COPYRIGHT/AUTHORS notices. The portable bootstrap remains a separate Python-dependent option.
- The CI test environment points the adapter to the verified runtime; 39 pytest tests passed, including real worker handshake and GLB inspection.
- The installer lifecycle test passed after the final uninstall fixes: install, launch, upgrade, preserve project data, uninstall, reinstall and preserve the same project.
- The engine is launched headlessly as a supervised child process; users do not need to install Godot separately.
