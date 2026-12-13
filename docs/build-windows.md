# Windows build and validation

## Prerequisites

Windows x64, Python 3.13 (the recorded environment used 3.13.7), Node/npm compatible with package-lock.json, Rust/Cargo with the MSVC target, Visual Studio C++ build tools, and WebView2. Tauri may download NSIS tooling on the first build. Versions of Node, npm, and Rust should be recorded with the validation results.

## Build from a clean checkout

Run from the repository root:

```powershell
.\scripts\build-windows.ps1
```

The script creates an ignored backend/.build-venv, installs the exact Python build lock and npm lock, checks Python dependencies, packages the backend including migration resources, and builds a fresh NSIS installer. It prints its SHA256 without installing or publishing it. Stop Vite/preview and Ultron first to avoid locked files. Do not use npm audit fix --force.

To reuse an already synchronized environment:

```powershell
.\scripts\build-windows.ps1 -BackendEnvironment backend/venv -SkipDependencyInstall
```

This skips dependency installation only; it still rebuilds both application layers. Use the default mode for clean-checkout validation. Python lock updates must be deliberate; npm and Cargo lockfiles stay committed. The lock does not guarantee byte-for-byte identical binaries or cover OS/WebView2/MSVC versions.

## Local data

The backend stores SQLite data under %APPDATA%/Ultron. Theme selection is stored in the Tauri app configuration directory as theme.txt and cached in WebView localStorage. Existing localStorage preferences migrate on first launch. Back up user data with the app closed before upgrade/uninstall tests. Never ship databases, tokens, .env files, virtual environments, generated installers, or Learning exercises as release source changes.

## Automated lifecycle checks

Close Ultron, then run:

```powershell
backend\.build-venv\Scripts\python.exe scripts/test-windows-lifecycle.py --report docs/validation-installed.json --require-csp
```

This tests the installed executable with temporary application data and a temporary local WebView debugging port. It checks three startups against ten seconds, saved theme restoration, authenticated backend access, production CSP, service recovery without replaying commands, shutdown during a command/startup, and preserved command history. It does not inspect personal app data. Reports identify the exact executable hash. `--exe` can select the release executable for pre-install checks. Diagnostic ports are enabled by the test environment only; the production app does not enable them by default.

## Content Security Policy

Production scripts are restricted to self; Tauri adds hashes for bundled inline scripts. HTTP and WebSocket connections are limited to the fixed authenticated loopback backend and Tauri IPC. Images/fonts are local (data/blob image support is retained). Frames, plugins, forms, and base URLs are blocked. Inline styles remain allowed because React, Radix, startup HTML, and theme handling use style attributes. Development permits Vite script injection and its fixed localhost HTTP/WebSocket ports; this allowance is not used in the production policy.

## Source review before publication

Include application source, both lockfiles, backend requirements/build lock/spec/migrations, scripts, Tauri configuration/capabilities/icons, public icon, imported logo, and native-icon helper. Keep unrelated Learning work separate. Review formatting-only UI edits separately rather than resetting user changes. The alternate unreferenced logos and generated Android/iOS icons are not needed for the Windows candidate. Do not tag or publish until the exact source revision and installer have passed acceptance checks.
