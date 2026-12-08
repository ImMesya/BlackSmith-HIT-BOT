<p align="center">
  <img src="assets/forge.jpg" alt="A hammer striking a glowing ingot on an iron anvil" width="900">
</p>

<h1 align="center">BlackSmith HIT Bot</h1>

<p align="center">A portable Windows bot for the Steam edition of BlackSmith HIT.<br>It reads the ingot on your anvil and presses <kbd>A</kbd> for hot metal or <kbd>D</kbd> for cold metal.</p>

<p align="center">
  <a href="https://github.com/ImMesya/BlackSmith-HIT-BOT/releases/latest"><img src="https://img.shields.io/badge/Download-Windows%20x64-c85027?style=for-the-badge" alt="Download for Windows x64"></a>
  <a href="https://www.patreon.com/mesya"><img src="https://img.shields.io/badge/Support%20on-Patreon-202020?style=for-the-badge&amp;logo=patreon" alt="Support on Patreon"></a>
</p>

## Quick start

1. Download the Windows x64 ZIP from the [latest release](https://github.com/ImMesya/BlackSmith-HIT-BOT/releases/latest) and extract the entire archive.
2. Run `BlackSmith-HIT-Bot.exe` from the extracted folder. Python is included in the package.
3. Launch your installed copy of **BlackSmith HIT**. With the game in focus, press <kbd>F8</kbd> and start a round.

Press <kbd>F8</kbd> again to pause or <kbd>F9</kbd> to quit. Switching away from the game pauses the bot. Press <kbd>F8</kbd> in the game to resume.

## Capture and compatibility

- The bot calculates where to sample from the game viewport. You can move the window or change the resolution without entering desktop coordinates.
- It captures a small strip around the conveyor using DXGI Desktop Duplication, with GDI available as a fallback. The default capture limit is 120 checks per second. The separate 215 ms hit interval gives the game's conveyor time to update.
- Single player and local split-screen (Player 1) are supported. The detector also recognizes the top-left quadrant layout.
- **Steam online matchmaking is effectively unavailable** due to the lack of active players. Online matches remain untested. [Steam player activity](https://steamdb.info/app/508170/charts/)
- The portable build targets Windows 10 and 11 on x64. For exclusive fullscreen, the graphics driver must expose the game frame to DXGI. If capture fails in fullscreen, try windowed mode. Keep the game visible and close overlays covering the conveyor.
- You need a copy of the game in your Steam library. [Steam delisting notice](https://steamcommunity.com/app/508170)

The release includes a SHA-256 checksum for the unsigned portable build.

### Command-line options

```powershell
.\BlackSmith-HIT-Bot.exe --help
.\BlackSmith-HIT-Bot.exe --dry-run
.\BlackSmith-HIT-Bot.exe --capture gdi --fps 60
```

Dry run reports detections in the console without sending gameplay input. Use `--interval-ms` to tune the spacing between hits and `--verbose` to show capture diagnostics.

## Run from source

Use 64-bit Python 3.12 on Windows.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

To build the same portable ZIP and its SHA-256 checksum, install `requirements-build.txt` and run `./build.ps1 -Python ./.venv/Scripts/python.exe` in PowerShell. The outputs are written to `dist/`.

Run detector tests with `.\.venv\Scripts\python.exe -m unittest discover -s tests`.

## Support the project

Support development on [Patreon](https://www.patreon.com/mesya). To report a capture issue, include your resolution, game mode, and the console output from `--dry-run`. [GitHub Issues](https://github.com/ImMesya/BlackSmith-HIT-BOT/issues)

BlackSmith HIT Bot is a fan-made utility. BlackSmith HIT is developed by ENTERi and published by Forever Entertainment.
