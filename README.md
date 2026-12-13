# Spotify Now Playing Widget

A small, frameless, always-on-top desktop widget for Windows that shows what you're listening to on Spotify.

- Album art, track title and artist
- Previous / play-pause / next buttons
- Live progress bar (click it to seek)
- Drag anywhere to move, right-click for a menu (always on top, quit)

It reads Windows' built-in media session (the same source as the volume flyout), so **no Spotify login, developer account or API key is needed**.

## Requirements

- Windows 10 or 11
- Python 3.9+
- The Spotify **desktop app** (the web player in a browser isn't detected)

## Run from source

```
python -m pip install -r requirements.txt
python main.py
```

## Build an .exe

```
build.bat
```

The result is `dist\SpotifyNowPlaying.exe`, a single file with no console window.

## Project layout

| File | Purpose |
| --- | --- |
| `main.py` | Entry point, enables DPI awareness |
| `media.py` | Reads playback state and sends commands via the Windows media session |
| `ui.py` | The widget window (Tkinter) |
| `build.bat` | Builds the exe with PyInstaller |

## Troubleshooting

- **Nothing appears:** run `python main.py` from a Command Prompt so errors stay visible. The widget has no title bar and isn't in the taskbar, so try Alt+Tab.
- **"No module named ..."**: install with `python -m pip install -r requirements.txt` so the packages go into the same Python you run.
- **Shows "Spotify not running":** make sure the Spotify desktop app is open.

## License

MIT, see [LICENSE](LICENSE).