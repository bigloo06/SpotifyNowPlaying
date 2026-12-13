"""Spotify Now Playing widget - entry point."""
 
import ctypes
 
 
def enable_dpi_awareness():
    """Stop Windows from bitmap-stretching the window 
    Must run before any window is created."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system DPI aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
 
 
enable_dpi_awareness()
 
import media  # noqa: E402
from ui import App  # noqa: E402
 
if __name__ == "__main__":
    media.start()
    App().mainloop()
 