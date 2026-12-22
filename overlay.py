"""overlay.py — A small always-on-top card over FastCAD while reviewing.

Shows what is being looked for - the designator, where it is in its row
(2 / 4), the description and the manufacturer P/N - in the upper-left
middle of the FastCAD window, away from the centre where FastCAD zooms
to the part.

It never takes the focus: the reviewer types into FastCAD, and a card
that became the active window would swallow those keys. The window is
borderless, a tool window (no taskbar button) and WS_EX_NOACTIVATE.
"""

import ctypes
import tkinter as tk
from typing import Optional, Tuple

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008

BG = "#1F1F1F"
EDGE = "#F12315"
FG = "#EEEEEE"
ACCENT = "#6FC0FE"
MUTED = "#a1a1a1"
WARN_BG = "#8B0000"


class ReviewPopup:
    """The card. `show(...)` places and fills it; `hide()` takes it away."""

    WIDTH = 460

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.win: Optional[tk.Toplevel] = None
        self._styled = False

    def _build(self) -> None:
        win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=EDGE)
        body = tk.Frame(win, bg=BG, padx=14, pady=10)
        body.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        top = tk.Frame(body, bg=BG)
        top.pack(fill=tk.X)
        self.comp = tk.Label(top, text="", bg=BG, fg=ACCENT,
                             font=("Consolas", 30, "bold"), anchor="w")
        self.comp.pack(side=tk.LEFT)
        self.count = tk.Label(top, text="", bg=BG, fg=FG,
                              font=("Consolas", 16, "bold"), anchor="e", padx=6)
        self.count.pack(side=tk.RIGHT, anchor="n", pady=(6, 0))

        self.desc = tk.Label(body, text="", bg=BG, fg=FG, font=("Consolas", 14),
                             anchor="w", justify=tk.LEFT,
                             wraplength=self.WIDTH - 40)
        self.desc.pack(fill=tk.X, pady=(4, 0))
        self.manuf = tk.Label(body, text="", bg=BG, fg=ACCENT,
                              font=("Consolas", 14, "bold"), anchor="w",
                              justify=tk.LEFT, wraplength=self.WIDTH - 40)
        self.manuf.pack(fill=tk.X, pady=(2, 0))
        self.total = tk.Label(body, text="", bg=BG, fg=MUTED,
                              font=("Consolas", 10), anchor="w")
        self.total.pack(fill=tk.X, pady=(4, 0))
        self.win = win

    def _no_activate(self) -> None:
        """Tool window + never activated, set once the window exists."""
        if self._styled or self.win is None:
            return
        try:
            self.win.update_idletasks()
            hwnd = int(self.win.wm_frame(), 16)
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW
                                  | WS_EX_NOACTIVATE | WS_EX_TOPMOST)
            self._styled = True
        except Exception:
            pass

    def show(self, rect: Optional[Tuple[int, int, int, int]], comp: str,
             within: int, of: int, index: int, total: int, desc: str,
             manuf: str, mismatch: bool = False) -> None:
        """rect = FastCAD's (left, top, width, height), or None to keep the
        card where it was (the window could not be found this time)."""
        if self.win is None:
            self._build()
        self.comp.config(text=comp)
        self.count.config(text=f"{within} / {of}",
                          bg=WARN_BG if mismatch else BG)
        self.desc.config(text=desc or "")
        self.manuf.config(text=manuf or "")
        self.total.config(text=f"Total {index} / {total}"
                               + ("   QTY on the parts list does not match"
                                  if mismatch else ""))
        if rect:
            left, top, width, height = rect
            # Upper left, in towards the middle: the card's centre sits a
            # quarter of the way across and a fifth of the way down.
            x = left + int(width * 0.25) - self.WIDTH // 2
            y = top + int(height * 0.18)
            x = max(left + 8, x)
            self.win.geometry(f"{self.WIDTH}x{self._height()}+{x}+{y}")
        if not self.win.winfo_viewable():
            self.win.deiconify()
            self._no_activate()
        self.win.lift()

    def _height(self) -> int:
        self.win.update_idletasks()
        return max(120, self.win.winfo_reqheight())

    def hide(self) -> None:
        if self.win is not None and self.win.winfo_viewable():
            self.win.withdraw()

    def destroy(self) -> None:
        if self.win is not None:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
            self.win = None
