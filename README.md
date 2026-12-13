# ULTRON

Ultron is a local agent built to automate daily tasks. I built it to help me save time, avoid repetitive tasks, and focus on productivity.

For this release, Ultron includes:

- System status checks showing CPU usage, RAM usage, and battery percentage when available.
- Local app usage tracking with your consent.
- Recorded app launches and foreground usage time.
- Startup app suggestions based on recorded usage, with controls to approve, disable, or dismiss suggestions.
- A dashboard with recent activity and command history.
- A HUD window accessible through a global keyboard shortcut.
- Light and dark themes with a saved preference.
- Backend connection status and recovery controls.

## Website and demo

[![Ultron demo video preview](docs/screenshots/dashboard-dark.png)](https://ultron-showcase.vercel.app/#demo)

[Visit the Ultron showcase](https://ultron-showcase.vercel.app/) or [watch the 63-second demo inline](https://ultron-showcase.vercel.app/#demo). Reviewers on macOS, Linux, or other platforms can watch in their browser without downloading a file or installing the Windows app.

The site is a showcase of the desktop release, not an interactive browser version. Native system monitoring, app tracking, and the global shortcut require the Windows app. An [MP4 download](https://github.com/HJeandedieu/Ultron/releases/download/v0.1.0/ultron-v0.1.0-demo.mp4) remains available in the release assets.

The recording shows startup, dashboard navigation, light/dark themes, activity history, a system-status command through the HUD, and sidebar collapsing.

## Screenshots

### Dashboard — Dark Theme

![Ultron dashboard in dark mode](docs/screenshots/dashboard-dark.png)

### Activity History

![Locally stored activity history](docs/screenshots/activity-history.png)

### Settings — Dark Theme

![Appearance, tracking, and startup settings in dark mode](docs/screenshots/settings-dark.png)

### Settings — Light Theme

![Appearance, tracking, and startup settings in light mode](docs/screenshots/settings-light.png)

### Dashboard — Light Theme

![Ultron dashboard in light mode](docs/screenshots/dashboard-light.png)

## Windows Release

[Download Ultron v0.1.0 for Windows x64](https://github.com/hjeandedieu/ultron/releases/download/v0.1.0/Ultron_0.1.0_x64-setup.exe)

This is the first public **pre-release**. See the [release notes and assets](https://github.com/hjeandedieu/ultron/releases/tag/v0.1.0) for changes, limitations, and the SHA256 checksum.

## System Requirements

- A Windows laptop or desktop with an Intel or AMD 64-bit processor (x64).
- Microsoft Edge WebView2 Runtime.
- Tested on Windows 11 x64. Other Windows versions and ARM64 installations have not been validated for v0.1.0.
- Installer architecture: x64.

## Architecture

Ultron uses React and TypeScript for its interface, Tauri and Rust for the desktop application, and Python with FastAPI for the backend.

Rust starts and manages the Python backend and provides the connection details to the interface. The interface communicates with the backend through an authenticated local API. Data is stored locally using SQLite.

## Installation

1. Download the Windows installer from the release link above.
2. Run the `.exe` installer and follow the installation steps.
3. Open Ultron from its installed shortcut or executable.
4. Press **Ctrl + Shift + Space** to open the HUD.
5. Enter `show system status` and submit the command.

The installer is not code-signed, so Windows may show an unknown-publisher warning. Download it only from this repository's release page. To verify the downloaded installer in PowerShell, compare the following output with the release's `.sha256` file:

```powershell
Get-FileHash .\Ultron_0.1.0_x64-setup.exe -Algorithm SHA256
```

## Usage

Press **Ctrl + Shift + Space** to show or hide the HUD while working in another application. Press **Esc** to hide the HUD without closing Ultron.

Supported command examples:

- `show system status`
- `system status`

To record app usage, open **Settings** and enable **Activity tracking**. You can disable it again using the same control.

Startup suggestions appear after an app has at least five observed launches across three distinct days within the previous seven days. You can approve, disable, or dismiss suggestions through the dashboard. Approval currently saves a preference; it does not launch the app.

Choose a light or dark theme in **Settings**. Your preference is saved on your device.

Close the dashboard using its window close button to exit Ultron and shut down its backend.

## Run from Source

### Prerequisites

Install:

- Git.
- Node.js with npm.
- Python 3.13.
- Rust with the MSVC toolchain.
- Microsoft C++ Build Tools with the **Desktop development with C++** workload.
- Microsoft Edge WebView2 Runtime.

See the [Tauri Windows prerequisites](https://v2.tauri.app/start/prerequisites/) for Windows build-tool setup.

The current development environment uses Python 3.13 and Node.js 24.

### Setup

Run these commands in PowerShell:

```powershell
git clone https://github.com/hjeandedieu/ultron.git
cd ultron

npm ci

py -3.13 -m venv backend/venv
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements-build.lock.txt

Push-Location backend
.\venv\Scripts\python.exe -m PyInstaller --clean --noconfirm ultron_backend.spec
Pop-Location

npm run tauri dev
```

Runtime Python dependencies are listed in `backend/requirements.txt`. The full packaging environment is pinned in `backend/requirements-build.lock.txt`. Frontend dependencies are installed through npm, and Rust dependencies are managed through Cargo.

To build an installer, use `.\scripts\build-windows.ps1` from the repository root. See [Windows build and validation](docs/build-windows.md) for the complete procedure.

Ultron starts the packaged backend and applies database migrations automatically.

Once the application opens, press **Ctrl + Shift + Space** and enter `show system status`.

Rebuild the Python bundle after changing backend code.

## Privacy

In this release, Ultron stores app usage data locally.

App tracking requires your consent and can be disabled through the dashboard. Recorded information includes app names, executable paths, observed launches, and foreground usage time. Command and activity history are also stored locally.

The local database is stored at:

```text
%APPDATA%\Ultron\ultron.db
```

The interface communicates with the Python backend on your own computer using an authenticated local connection.

Disabling tracking stops further collection; it does not delete previously recorded data.

## Known Limitations

- System status is currently the only supported command type.
- Command recognition uses a fixed vocabulary. Unfamiliar words or punctuation may cause an otherwise reasonable request to be rejected.
- Startup suggestions require at least five observed launches across three distinct days within the previous seven days.
- Startup controls currently save suggestions and approval preferences. Automatic app launching at Windows startup is not implemented.
- App tracking only records activity while Ultron is running and tracking is enabled.
- Apps that Windows prevents Ultron from inspecting may be missing from recorded usage.
- Foreground usage tracking pauses when the session is locked or the user has been idle for five minutes.
- Battery information is unavailable on systems without a detectable battery.
- The global shortcut is fixed to **Ctrl + Shift + Space** and may conflict with another application.
- The backend requires local port `8765` to be available.
- The current backend implementation is Windows-specific.

## Credits and AI Assistance

Ultron is built with React, TypeScript, Tauri, Rust, FastAPI, SQLAlchemy, SQLite, and other open-source libraries.

I used AI to help me understand unfamiliar concepts, investigate bugs, and work through implementation questions.

## License

Ultron is licensed under the [MIT License](LICENSE).

## Feedback

Report bugs or suggest improvements through [GitHub Issues](https://github.com/hjeandedieu/ultron/issues).
