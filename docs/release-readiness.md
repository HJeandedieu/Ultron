# Windows candidate handoff — 13 December 2026

The local installed candidate passed the automated acceptance checks. Publication remains with the owner. Version remains 0.1.0; no commit, push, tag, or publication was performed.

## Validation

- Startup: 3.493, 3.103, 3.530 seconds, all below ten seconds.
- Theme persistence across restarts and dashboard/HUD synchronization passed. Native theme storage now survives WebView shutdown; existing localStorage selection migrates.
- Production CSP is present and blocks external connections; unauthenticated backend history requests return 401.
- Backend recovery replaced the failed process, preserved history, and did not replay commands.
- Controlled HUD response loss reached Outcome unknown after 5.041 seconds. Only one request and history entry occurred; duplicate submission remained blocked, including after HUD reopening. Hide button and Escape dismissal passed with the explicit window hide permission.
- Normal shutdown, shutdown during a command, and shutdown during startup exited successfully without backend leftovers. History survived reopening.
- npm audit: zero findings after compatible lockfile updates and clean npm ci. Python build-lock audit: no known vulnerabilities. These advisory checks are not a guarantee against all vulnerabilities; Rust advisory scanning was not performed because cargo-audit is unavailable.
- Fresh Python 3.13 environment exactly matched requirements-build.lock.txt; pip check, PyInstaller, TypeScript/Vite build, cargo check, and the full Windows build script passed. The final capability-only change was rebuilt and installed afterward.
- Product diff whitespace checks passed; unrelated Learning work was preserved.

Evidence: [installed acceptance](validation-installed.json), [npm audit](npm-audit.json), [Python audit](python-audit.json), [build instructions](build-windows.md).

## Artifact

Installer: src-tauri/target/release/bundle/nsis/Ultron_0.1.0_x64-setup.exe

SHA256: `024069491B1D6102288F3EA25A4159594DC0107CC0D4D982102797BBD68ABF6C`

Installed executable SHA256: `b3aa332e88c55ffa3c03a104b494a7aa4c59bb3d84e8c2b664c4ca27758f0d5d`

The installed executable contains NSIS bundle metadata, so its hash can differ from the unbundled release executable. The acceptance report identifies the installed file actually tested.

## Limits

These results cover this Windows machine. Other monitors, DPI configurations, clean-machine prerequisites, and uninstall/reinstall data behavior were not newly validated in this automated run. A full clean Git checkout cannot represent the current uncommitted work until the source changes are committed. The fresh dependency environments and build procedure were validated; bit-for-bit reproducible binaries are not claimed.

## Commit handoff

The following focused commit includes release preparation and the existing required branding files. It leaves Learning exercises, unrelated formatting edits, alternate logos, and unused platform icons unstaged. Review the staged diff before committing. Commands are supplied for the owner, not executed:

```powershell
cd C:\Users\HP\Documents\HackaTime\Ultron\Ultron
git status --short
git diff -- .gitignore README.md index.html package-lock.json src/App.tsx src/components/theme/ThemeProvider.tsx src-tauri/src/lib.rs src-tauri/tauri.conf.json src-tauri/capabilities/default.json
$releaseFiles = @(
  '.gitignore', 'README.md', 'index.html', 'package-lock.json',
  'backend/requirements.txt', 'backend/requirements-build.lock.txt',
  'src/App.tsx', 'src/components/theme/ThemeProvider.tsx', 'src/lib/windowIcon.ts',
  'src-tauri/src/lib.rs', 'src-tauri/src/preferences.rs',
  'src-tauri/tauri.conf.json', 'src-tauri/capabilities/default.json',
  'src-tauri/icons/32x32.png', 'src-tauri/icons/128x128.png',
  'src-tauri/icons/128x128@2x.png', 'src-tauri/icons/icon.ico', 'src-tauri/icons/icon.icns',
  'public/ultron-icon.png', 'scripts/build-windows.ps1', 'scripts/test-windows-lifecycle.py',
  'docs/build-windows.md', 'docs/release-readiness.md',
  'docs/validation-installed.json', 'docs/npm-audit.json', 'docs/python-audit.json'
)
git add -- $releaseFiles
git diff --cached --stat
git diff --cached --check
git commit -m "fix(release): prepare Windows candidate"
git push origin main
```
