# CyberPanel

A cyberpunk-themed desktop dashboard for Windows that displays live system information — hostname, serial number, IP address, uptime, performance score, and hardware specs — in a frameless neon-on-black window.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)
![Platform](https://img.shields.io/badge/Platform-Windows-informational?style=flat-square&logo=windows)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## What it does

| Section | Information shown |
|---|---|
| **System Identity** | Hostname, BIOS serial number, local IP address, OS version |
| **Uptime** | Live counter (days / hours / minutes / seconds) since last restart |
| **Performance Index** | Score 0–100 based on free RAM (60 %) and free disk (40 %), with status: OPTIMAL / NOMINAL / CRITICAL |
| **Hardware Specs** | CPU model, core/thread count, total RAM, primary GPU |

The window is frameless and draggable. All data refreshes every 4 seconds; the uptime counter ticks every second.

---

## Screenshots

> Run `python main.py` to see it live — the neon green / cyan / pink color scheme adapts its status color based on system load.

---

## Requirements

- Windows 10 or 11
- Python 3.10 or higher
- [`psutil`](https://pypi.org/project/psutil/) — the only third-party dependency

Install the dependency:

```bash
pip install psutil
```

---

## How to run

```bash
cd CyberPanel
pip install psutil
python main.py
```

The window opens centered on screen. Drag it anywhere by clicking the title bar. Use **−** to minimize and **×** to close.

---

## How to build the executable

The included `build.bat` script handles everything:

```bash
build.bat
```

Or run PyInstaller manually:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name CyberPanel --hidden-import psutil main.py
```

The compiled executable is written to `dist/CyberPanel.exe` (~11 MB). It is fully self-contained — no Python installation is needed to run it.

> **Note:** The `build/` and `dist/` folders are excluded from version control via `.gitignore`.

---

## Project structure

```
CyberPanel/
├── main.py          # Application entry point — builds and runs the UI
├── sysinfo.py       # System information collection (hardware queries, formatting)
├── requirements.txt # Python dependencies
├── build.bat        # One-click build script (PyInstaller)
└── .gitignore       # Excludes build artifacts and cache files
```

### File responsibilities

#### `main.py`
The UI layer. Builds a frameless `tkinter` window with five sections (title bar, identity, uptime, performance, hardware specs). Calls `sysinfo.py` every 4 seconds to refresh displayed values. Handles the blink loop for the live cursor and the draggable window logic.

Key class: `CyberPanel(tk.Tk)` — self-contained; calling it starts the app.

#### `sysinfo.py`
The data layer. Collects all system metrics and exposes them through a single `SystemInfo.collect()` call that returns a plain dict.

- Hardware queries (serial number, CPU, GPU, OS) use `Get-CimInstance` via PowerShell — the modern replacement for the deprecated `wmic` command, compatible with Windows 11.
- GPU selection picks the adapter with the most VRAM, automatically skipping virtual display adapters (Parsec, VMware, etc.).
- Slow queries are cached after the first call since they never change at runtime.

Key helpers: `format_uptime()`, `perf_status()`, `human_bytes()`, `_best_gpu()`, `_cim()`.

#### `requirements.txt`
Lists `psutil` (system metrics) and `pyinstaller` (build tooling).

#### `build.bat`
Installs dependencies and runs PyInstaller with the correct flags to produce a single windowed executable.

---

## How the performance score works

```
score = (free_RAM_percent × 0.6) + (free_disk_percent × 0.4)
```

| Score | Status | Color |
|---|---|---|
| ≥ 65 | OPTIMAL | Neon green |
| 35 – 64 | NOMINAL | Gold |
| < 35 | CRITICAL | Red |

---

## Tech stack

| Tool | Purpose |
|---|---|
| `tkinter` | GUI — built into Python, no install needed |
| `psutil` | RAM, disk usage, uptime, CPU core count |
| PowerShell `Get-CimInstance` | Serial number, CPU name, GPU name, OS version |
| `PyInstaller` | Compiling to a standalone `.exe` |

---

## License

MIT — do whatever you want with it.
