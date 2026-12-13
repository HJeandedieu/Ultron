# ULTRON

Ultron is a local agent built to automate daily tasks. I built Ultron out of my passion for autonomous systems and task automation.

**[Visit the Ultron showcase](https://ultron-showcase.vercel.app/)** · **[Watch the 63-second demo](https://ultron-showcase.vercel.app/#demo)** · **[Download for Windows](https://github.com/hjeandedieu/ultron/releases/download/v0.1.0/Ultron_0.1.0_x64-setup.exe)**

> The website is a showcase of the desktop release, not an interactive browser version. You can watch the demo on any platform without downloading anything. System monitoring, app tracking and the global shortcut require the Windows app.

## How It Was Made

Building Ultron, especially this first release, hasn't been easy work, given the high expectations I had for the system and the limited knowledge I had about anything. With my basic Python understanding and strong React skills, I still had room to learn new tech skills, including using Python FastAPI for my backend.

I also noticeably had quite a limitation with making some features fully work in the first implementation, which stalled my progress. So I decided to have a rough working version first and polish it later.

## Features

For this release, Ultron includes:

- System status checks showing CPU usage, RAM usage, and battery percentage when available.
- Local app usage tracking with your consent.
- Recorded app launches and foreground usage time.
- Startup app suggestions based on recorded usage, with controls to approve, disable, or dismiss suggestions.
- A dashboard with recent activity and command history.
- A HUD window accessible through a global keyboard shortcut.
- Light and dark themes with a saved preference.
- Backend connection status and recovery controls.

## Tech Stack

| Part | Built with |
| --- | --- |
| Interface | React, TypeScript |
| Desktop app | Tauri, Rust |
| Backend | Python, FastAPI, SQLAlchemy |
| Storage | SQLite (local) |

Rust starts and manages the Python backend, and the interface communicates with it through an authenticated local API.

## Screenshots

### Dashboard (Dark)
![Ultron dashboard in dark mode](docs/screenshots/dashboard-dark.png)

### Dashboard (Light)
![Ultron dashboard in light mode](docs/screenshots/dashboard-light.png)

### Activity History
![Locally stored activity history](docs/screenshots/activity-history.png)

### Settings (Dark)
![Settings in dark mode](docs/screenshots/settings-dark.png)

### Settings (Light)
![Settings in light mode](docs/screenshots/settings-light.png)

## Installation

**Requirements:** Windows x64 (tested on Windows 11) with Microsoft Edge WebView2 Runtime.

1. [Download the Windows installer](https://github.com/hjeandedieu/ultron/releases/download/v0.1.0/Ultron_0.1.0_x64-setup.exe).
2. Install Ultron using the downloaded `.exe` file.
3. Open Ultron from its shortcut or executable.
4. Press **Ctrl + Shift + Space** to open the HUD.
5. Enter `show system status` and submit the command.

> **Note:** Windows may flag the installer with an unknown-publisher warning. Download it only from this repository's [release page](https://github.com/hjeandedieu/ultron/releases/tag/v0.1.0), where you'll also find the SHA256 checksum.

## Usage

- Press **Ctrl + Shift + Space** to show the HUD without interrupting your work.
- Press **Esc** to hide it without terminating the process.
- Supported commands for now check the system status: `show system status` or `system status`.
- To record app usage, open **Settings** and enable **Activity tracking**.
- Close Ultron using the window's close button.

## Run from Source

**You need:** Git, Node.js with npm, Python 3.13, Rust (MSVC toolchain), Microsoft C++ Build Tools (Desktop development with C++) and WebView2 Runtime. See the [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/).

Run these in PowerShell:

```powershell
# 1. Get the code
git clone https://github.com/hjeandedieu/ultron.git
cd ultron

# 2. Install dependencies
npm ci
py -3.13 -m venv backend/venv
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements-build.lock.txt

# 3. Build the backend
Push-Location backend
.\venv\Scripts\python.exe -m PyInstaller --clean --noconfirm ultron_backend.spec
Pop-Location

# 4. Start Ultron
npm run tauri dev
```

Once Ultron opens, press **Ctrl + Shift + Space** and enter `show system status`.

## Privacy

Ultron stores app usage data locally at `%APPDATA%\Ultron\ultron.db`. App tracking requires your consent. Disabling it stops further collection but does not delete previously recorded data.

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

To implement Ultron, AI was used as an assistant for reviewing code quality, debugging, and implementing unfamiliar and complex features.

## Feedback

Report bugs or suggest improvements through [GitHub Issues](https://github.com/hjeandedieu/ultron/issues). For anything else, email me at **[hashimweyesujeandedie@gmail.com]**.

## License

Ultron is licensed under the [MIT License](LICENSE).