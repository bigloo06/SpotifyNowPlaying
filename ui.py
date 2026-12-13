"""The floating widget window."""

import io
import time
import tkinter as tk

from PIL import Image, ImageTk

import media

BG = "#121212"
CARD = "#181818"
FG = "#FFFFFF"
MUTED = "#B3B3B3"
TRACK = "#404040"
GREEN = "#1DB954"


def fmt(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def clip(text, limit):
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"


class IconButton(tk.Label):
    def __init__(self, parent, text, command, size=16, color=FG, padx=8):
        super().__init__(parent, text=text, bg=CARD, fg=color,
                         font=("Segoe UI Symbol", size), cursor="hand2",
                         padx=padx)
        self._color = color
        self.bind("<Button-1>", lambda e: command())
        self.bind("<Enter>", lambda e: self.config(fg=GREEN))
        self.bind("<Leave>", lambda e: self.config(fg=self._color))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        # Pixel sizes are scaled by the display's DPI so the widget looks the
        # same physical size on every screen (fonts scale on their own).
        self.k = self.winfo_fpixels("1i") / 96
        self.art_size = self.px(96)

        self.title("Now Playing")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.97)
        self.configure(bg=BG)
        self.topmost = tk.BooleanVar(value=True)

        pad = self.px(12)
        outer = tk.Frame(self, bg=CARD, padx=pad, pady=pad,
                         highlightthickness=1, highlightbackground="#2a2a2a")
        outer.pack()
        self.outer = outer

        top = tk.Frame(outer, bg=CARD)
        top.pack(fill="x")

        self.art_label = tk.Label(top, bg=CARD)
        self.art_label.pack(side="left", padx=(0, self.px(12)))

        info = tk.Frame(top, bg=CARD, width=self.px(250), height=self.art_size)
        info.pack(side="left", fill="both", expand=True)
        info.pack_propagate(False)

        self.status = tk.Label(info, bg=CARD, fg=GREEN, anchor="w",
                               font=("Segoe UI", 8, "bold"))
        self.title_lbl = tk.Label(info, bg=CARD, fg=FG, anchor="w",
                                  font=("Segoe UI", 12, "bold"))
        self.artist_lbl = tk.Label(info, bg=CARD, fg=MUTED, anchor="w",
                                   font=("Segoe UI", 10))
        self.status.pack(fill="x")
        self.title_lbl.pack(fill="x")
        self.artist_lbl.pack(fill="x")

        controls = tk.Frame(info, bg=CARD)
        controls.pack(side="bottom", anchor="w")
        IconButton(controls, "\u23EE",
                   lambda: media.send("try_skip_previous_async"), 14,
                   padx=self.px(8)).pack(side="left")
        self.play_btn = IconButton(
            controls, "\u25B6",
            lambda: media.send("try_toggle_play_pause_async"), 18,
            padx=self.px(8))
        self.play_btn.pack(side="left")
        IconButton(controls, "\u23ED",
                   lambda: media.send("try_skip_next_async"), 14,
                   padx=self.px(8)).pack(side="left")

        # Progress bar
        bottom = tk.Frame(outer, bg=CARD)
        bottom.pack(fill="x", pady=(self.px(10), 0))
        self.elapsed_lbl = tk.Label(bottom, text="0:00", bg=CARD, fg=MUTED,
                                    font=("Segoe UI", 8), width=5, anchor="e")
        self.total_lbl = tk.Label(bottom, text="0:00", bg=CARD, fg=MUTED,
                                  font=("Segoe UI", 8), width=5, anchor="w")
        self.bar = tk.Canvas(bottom, height=self.px(14), bg=CARD,
                             highlightthickness=0, cursor="hand2")
        self.elapsed_lbl.pack(side="left")
        self.bar.pack(side="left", fill="x", expand=True)
        self.total_lbl.pack(side="left")
        self.bar.bind("<Button-1>", self.on_seek)

        # Close button (top-right corner)
        close = tk.Label(outer, text="\u2715", bg=CARD, fg=MUTED,
                         font=("Segoe UI", 9), cursor="hand2")
        close.place(relx=1.0, x=-self.px(6), y=self.px(2), anchor="ne")
        close.bind("<Button-1>", lambda e: self.destroy())
        close.bind("<Enter>", lambda e: close.config(fg="#ff5555"))
        close.bind("<Leave>", lambda e: close.config(fg=MUTED))

        # Drag anywhere that isn't a control; right-click for the menu
        for w in (self, outer, top, info, bottom, self.art_label, self.status,
                  self.title_lbl, self.artist_lbl, self.elapsed_lbl,
                  self.total_lbl):
            w.bind("<ButtonPress-1>", self.drag_start, add="+")
            w.bind("<B1-Motion>", self.drag_move, add="+")
            w.bind("<Button-3>", self.show_menu, add="+")

        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_checkbutton(label="Always on top",
                                  variable=self.topmost,
                                  command=self.toggle_topmost)
        self.menu.add_separator()
        self.menu.add_command(label="Quit", command=self.destroy)

        self._drag = (0, 0)
        self._art_key = object()
        self._photo = None

        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = self.winfo_screenwidth() - w - self.px(24)
        y = self.winfo_screenheight() - h - self.px(64)
        self.geometry(f"+{x}+{y}")

        self.refresh()

    def px(self, n):
        return int(round(n * self.k))

    # -- window behaviour
    def drag_start(self, e):
        self._drag = (e.x_root - self.winfo_x(), e.y_root - self.winfo_y())

    def drag_move(self, e):
        self.geometry(f"+{e.x_root - self._drag[0]}+{e.y_root - self._drag[1]}")

    def show_menu(self, e):
        self.menu.tk_popup(e.x_root, e.y_root)

    def toggle_topmost(self):
        self.attributes("-topmost", self.topmost.get())

    # -- album art
    def set_art(self, data):
        size = self.art_size
        try:
            img = Image.open(io.BytesIO(data)).convert("RGB") if data else None
        except Exception:
            img = None
        if img is None:
            img = Image.new("RGB", (size, size), "#282828")
        img = img.resize((size, size), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)
        self.art_label.configure(image=self._photo)

    # -- seeking
    def on_seek(self, e):
        s = media.snapshot()
        if not s["running"] or s["duration"] <= 0:
            return
        width = max(1, self.bar.winfo_width())
        target = min(max(e.x / width, 0), 1) * s["duration"]
        media.send("try_change_playback_position_async",
                   int(target * 10_000_000))
        media.set_position(target)  # jump the bar immediately

    # -- drawing
    def draw_bar(self, fraction):
        self.bar.delete("all")
        w = max(1, self.bar.winfo_width())
        y = self.px(7)
        m = self.px(4)
        thick = self.px(4)
        self.bar.create_line(m, y, w - m, y, fill=TRACK, width=thick,
                             capstyle="round")
        if fraction > 0:
            x = m + (w - 2 * m) * fraction
            self.bar.create_line(m, y, x, y, fill=GREEN, width=thick,
                                 capstyle="round")
            r = self.px(5)
            self.bar.create_oval(x - r, y - r, x + r, y + r, fill=FG,
                                 outline="")

    def refresh(self):
        s = media.snapshot()

        if not s["running"]:
            self.status.config(text="SPOTIFY NOT RUNNING")
            self.title_lbl.config(text="Open Spotify to begin")
            self.artist_lbl.config(text="")
            self.play_btn.config(text="\u25B6")
            self.elapsed_lbl.config(text="0:00")
            self.total_lbl.config(text="0:00")
            self.draw_bar(0)
            if self._art_key != "none":
                self.set_art(None)
                self._art_key = "none"
        else:
            self.status.config(text="NOW PLAYING" if s["playing"] else "PAUSED")
            self.title_lbl.config(text=clip(s["title"] or "Nothing playing", 30))
            self.artist_lbl.config(text=clip(s["artist"], 36))
            self.play_btn.config(text="\u23F8" if s["playing"] else "\u25B6")

            pos = s["pos"]
            if s["playing"]:
                pos += time.time() - s["stamp"]
            if s["duration"] > 0:
                pos = min(max(pos, 0), s["duration"])
            fraction = pos / s["duration"] if s["duration"] > 0 else 0
            self.elapsed_lbl.config(text=fmt(pos))
            self.total_lbl.config(text=fmt(s["duration"]))
            self.draw_bar(fraction)

            if self._art_key != s["key"]:
                self.set_art(s["art"])
                self._art_key = s["key"]

        self.after(250, self.refresh)