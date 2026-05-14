"""
main.py — CyberPanel: Cyberpunk system information dashboard.

A frameless, draggable desktop widget that shows live system metrics
in a neon-on-black cyberpunk aesthetic.

Run:   python main.py
Build: pyinstaller --onefile --windowed --name CyberPanel main.py
"""

import tkinter as tk
from datetime import datetime

from sysinfo import SystemInfo, human_bytes, format_uptime, perf_status

# ── Color palette ──────────────────────────────────────────────────────────────
BG    = "#080810"   # Near-black (main background)
PANEL = "#0c0e1c"   # Slightly lighter (section background)
NEON  = "#00ff9f"   # Neon green  — primary accent, borders, key text
CYAN  = "#00d4ff"   # Cyan        — section headers, labels
PINK  = "#ff0066"   # Hot pink    — close button, critical indicator
GOLD  = "#ffd700"   # Gold        — minimize, warnings
DIM   = "#1a2830"   # Dark teal   — inactive bar fill, dividers
GRAY  = "#3a3a55"   # Gray-blue   — secondary / dim text
WHITE = "#b8c8e0"   # Soft white  — data values

# ── Fonts (all Consolas — standard on every Windows install) ─────────────────
FT = ("Consolas", 13, "bold")   # Title bar
FH = ("Consolas",  9, "bold")   # Section header
FN = ("Consolas", 10)           # Normal body
FB = ("Consolas", 10, "bold")   # Bold body
FL = ("Consolas", 19, "bold")   # Large (uptime counter)
FS = ("Consolas",  8)           # Small / footer

REFRESH_MS = 4000   # Full data refresh every 4 s
BLINK_MS   = 550    # Blinking cursor period
W, H       = 490, 648  # Window dimensions


class CyberPanel(tk.Tk):
    """Frameless cyberpunk dashboard window."""

    def __init__(self):
        super().__init__()
        self._si      = SystemInfo()
        self._d       = {}          # Current data snapshot
        self._blink   = True        # Blink toggle state
        self._bars: dict[str, tk.Canvas] = {}          # Canvas refs for bars
        self._vars: dict[str, tk.StringVar] = {}       # StringVar refs for labels

        self._init_window()
        self._build_ui()
        self._refresh()       # Load data immediately, then schedule loop
        self._blink_tick()    # Start blink loop

        self.mainloop()

    # ── Window setup ──────────────────────────────────────────────────────────

    def _init_window(self):
        self.overrideredirect(True)          # Remove OS title bar / chrome
        self.configure(bg=NEON)              # 1 px neon border via bg colour
        self.resizable(False, False)
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")
        self.attributes("-topmost", False)

    def _drag_start(self, e):
        self._ox, self._oy = e.x, e.y

    def _drag_move(self, e):
        x = self.winfo_x() + e.x - self._ox
        y = self.winfo_y() + e.y - self._oy
        self.geometry(f"+{x}+{y}")

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # 1-px neon border is the Tk root's bg. Inner frame is the real bg.
        inner = tk.Frame(self, bg=BG, padx=0, pady=0)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        self._build_titlebar(inner)
        self._sep(inner)
        self._build_identity(inner)
        self._build_uptime(inner)
        self._build_performance(inner)
        self._build_specs(inner)
        self._sep(inner, color=DIM)
        self._build_footer(inner)

    def _sep(self, parent, color=NEON, height=1):
        """Thin horizontal separator line."""
        c = tk.Canvas(parent, bg=BG, height=height, bd=0, highlightthickness=0)
        c.pack(fill="x")
        c.create_line(0, 0, W, 0, fill=color)

    # ── Title bar ─────────────────────────────────────────────────────────────

    def _build_titlebar(self, parent):
        TBAR_BG = "#05050f"
        bar = tk.Frame(parent, bg=TBAR_BG, height=36)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        lbl = tk.Label(
            bar, text="◢◤ CYBER/PANEL  v1.0 ◤◢",
            font=FT, fg=NEON, bg=TBAR_BG, padx=10,
        )
        lbl.pack(side="left", pady=5)

        tk.Button(
            bar, text=" × ", font=("Consolas", 13, "bold"),
            fg=PINK, bg=TBAR_BG, activebackground=PINK,
            activeforeground=BG, relief="flat", bd=0,
            cursor="hand2", command=self.destroy,
        ).pack(side="right", padx=4, pady=4)

        tk.Button(
            bar, text=" − ", font=("Consolas", 13, "bold"),
            fg=GOLD, bg=TBAR_BG, activebackground=GOLD,
            activeforeground=BG, relief="flat", bd=0,
            cursor="hand2", command=self.iconify,
        ).pack(side="right", padx=2, pady=4)

        for w in (bar, lbl):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>",     self._drag_move)

    # ── Reusable section builder ───────────────────────────────────────────────

    def _section(self, parent, title: str) -> tk.Frame:
        """Creates a labeled section and returns its inner content frame."""
        wrap = tk.Frame(parent, bg=BG, padx=12, pady=3)
        wrap.pack(fill="x")

        # Header row: arrow + title + dim fill line
        hdr = tk.Frame(wrap, bg=BG)
        hdr.pack(fill="x", pady=(2, 0))
        tk.Label(hdr, text="▶", fg=PINK, bg=BG, font=FH).pack(side="left")
        tk.Label(hdr, text=f" {title} ", fg=CYAN, bg=BG, font=FH).pack(side="left")
        fill = tk.Canvas(hdr, bg=BG, height=10, bd=0, highlightthickness=0)
        fill.pack(side="left", fill="x", expand=True)
        fill.bind("<Configure>", lambda e, c=fill: c.create_line(
            0, 9, e.width, 9, fill=DIM, width=1))

        # Content box with subtle inner border
        box = tk.Frame(
            wrap, bg=PANEL, padx=10, pady=6,
            highlightthickness=1, highlightbackground=DIM,
        )
        box.pack(fill="x", pady=(2, 4))
        return box

    def _var(self, key: str, default: str = "") -> tk.StringVar:
        """Returns (or creates) a StringVar for the given key."""
        if key not in self._vars:
            self._vars[key] = tk.StringVar(value=default)
        return self._vars[key]

    def _copy_btn(self, parent, var: tk.StringVar) -> tk.Button:
        """
        Small cyberpunk copy button bound to *var*.
        Flashes neon green with a ✓ for 1.2 s after a successful copy,
        then reverts to the default dim state.
        """
        btn = tk.Button(
            parent, text="⎘", font=("Consolas", 9), fg=GRAY,
            bg=PANEL, activeforeground=NEON, activebackground=PANEL,
            relief="flat", bd=0, cursor="hand2", padx=3, pady=0,
        )

        def _do_copy(v=var, b=btn):
            value = v.get().strip()
            if not value or value in ("N/A", "…"):
                return
            self.clipboard_clear()
            self.clipboard_append(value)
            b.configure(text="✓", fg=NEON)
            self.after(1200, lambda: b.configure(text="⎘", fg=GRAY))

        btn.configure(command=_do_copy)
        return btn

    def _row(self, parent, label: str, key: str,
             lcolor=GRAY, vcolor=WHITE, width=8):
        """Label + separator + live StringVar value + copy button in one row."""
        f = tk.Frame(parent, bg=PANEL)
        f.pack(fill="x", pady=1)
        tk.Label(f, text=f"{label:<{width}}", fg=lcolor,
                 bg=PANEL, font=FN, anchor="w").pack(side="left")
        tk.Label(f, text=" » ", fg=DIM, bg=PANEL, font=FN).pack(side="left")
        tk.Label(f, textvariable=self._var(key), fg=vcolor,
                 bg=PANEL, font=FN, anchor="w").pack(side="left", fill="x", expand=True)
        self._copy_btn(f, self._var(key)).pack(side="right", padx=(0, 2))

    def _bar_widget(self, parent, key: str) -> tk.Canvas:
        """Creates and registers a Canvas progress bar."""
        c = tk.Canvas(
            parent, bg=DIM, height=13, bd=0,
            highlightthickness=1, highlightbackground=GRAY,
        )
        c.pack(fill="x", pady=(3, 1))
        self._bars[key] = c
        return c

    def _draw_bar(self, key: str, pct: float, color=NEON):
        """Redraws the fill of the named bar to reflect *pct* percent."""
        c = self._bars.get(key)
        if not c:
            return
        c.update_idletasks()
        w, h = c.winfo_width(), c.winfo_height()
        if w <= 1:
            return
        filled = max(0, int(w * max(0, min(pct, 100)) / 100))
        c.delete("all")
        if filled:
            c.create_rectangle(0, 0, filled, h, fill=color, outline="")

    # ── Sections ──────────────────────────────────────────────────────────────

    def _build_identity(self, parent):
        box = self._section(parent, "SYSTEM IDENTITY")
        self._row(box, "HOSTNAME", "hostname", lcolor=CYAN, vcolor=NEON)
        self._row(box, "SERIAL",   "serial")
        self._row(box, "IP ADDR",  "ip")
        self._row(box, "OS",       "os")

    def _build_uptime(self, parent):
        box = self._section(parent, "UPTIME")
        f = tk.Frame(box, bg=PANEL)
        f.pack(fill="x")
        tk.Label(
            f, textvariable=self._var("uptime"),
            font=FL, fg=NEON, bg=PANEL, anchor="w",
        ).pack(side="left")
        self._vars["blink_cursor"] = tk.StringVar(value=" █")
        tk.Label(
            f, textvariable=self._vars["blink_cursor"],
            font=FL, fg=PINK, bg=PANEL,
        ).pack(side="left")
        self._copy_btn(f, self._var("uptime")).pack(side="right", padx=(0, 2))

    def _build_performance(self, parent):
        box = self._section(parent, "PERFORMANCE INDEX")

        # Score bar
        sf = tk.Frame(box, bg=PANEL)
        sf.pack(fill="x", pady=(0, 2))
        tk.Label(sf, text="SCORE ", fg=CYAN, bg=PANEL, font=FB).pack(side="left")
        tk.Label(sf, textvariable=self._var("perf_pct"),
                 fg=NEON, bg=PANEL, font=FB).pack(side="left")
        self._bar_widget(box, "perf")

        # Status indicator
        tk.Label(
            box, textvariable=self._var("status"),
            fg=NEON, bg=PANEL, font=FB, anchor="w",
        ).pack(fill="x", pady=(4, 4))

        # RAM
        rf = tk.Frame(box, bg=PANEL)
        rf.pack(fill="x")
        tk.Label(rf, text="RAM  ", fg=CYAN, bg=PANEL, font=FH).pack(side="left")
        tk.Label(rf, textvariable=self._var("ram_label"),
                 fg=WHITE, bg=PANEL, font=FH).pack(side="left", fill="x", expand=True)
        self._copy_btn(rf, self._var("ram_label")).pack(side="right", padx=(0, 2))
        self._bar_widget(box, "ram")

        # Disk
        df_ = tk.Frame(box, bg=PANEL)
        df_.pack(fill="x", pady=(6, 0))
        tk.Label(df_, text="DISK ", fg=CYAN, bg=PANEL, font=FH).pack(side="left")
        tk.Label(df_, textvariable=self._var("disk_label"),
                 fg=WHITE, bg=PANEL, font=FH).pack(side="left", fill="x", expand=True)
        self._copy_btn(df_, self._var("disk_label")).pack(side="right", padx=(0, 2))
        self._bar_widget(box, "disk")

    def _build_specs(self, parent):
        box = self._section(parent, "HARDWARE SPECS")
        self._row(box, "CPU",   "cpu",   vcolor=WHITE, width=6)
        self._row(box, "CORES", "cores", vcolor=WHITE, width=6)
        self._row(box, "RAM",   "ram_total_label", vcolor=WHITE, width=6)
        self._row(box, "GPU",   "gpu",   vcolor=WHITE, width=6)

    def _build_footer(self, parent):
        f = tk.Frame(parent, bg=BG, padx=12, pady=6)
        f.pack(fill="x")
        tk.Label(
            f, textvariable=self._var("scan_time"),
            fg=GRAY, bg=BG, font=FS, anchor="w",
        ).pack(side="left")
        tk.Label(
            f, text="■ ONLINE", fg=NEON, bg=BG, font=FS,
        ).pack(side="right")

    # ── Data refresh ──────────────────────────────────────────────────────────

    def _refresh(self):
        """Queries all system info and updates every StringVar and bar."""
        try:
            d = self._si.collect()
            self._d = d

            # Identity
            self._vars["hostname"].set(d["hostname"])
            self._vars["serial"].set(d["serial"])
            self._vars["ip"].set(d["ip"])
            self._vars["os"].set(d["os"])

            # Performance
            perf = d["perf"]
            s_text, s_color = perf_status(perf)
            self._vars["perf_pct"].set(f"{perf}%")
            self._vars["status"].set(s_text)

            # Update status label color dynamically
            for w in self.winfo_children():
                self._recolor_status(w, s_text, s_color)

            ram_free_gb  = d["ram_free"]  / (1024**3)
            ram_total_gb = d["ram_total"] / (1024**3)
            disk_free_gb = d["disk_free"] / (1024**3)
            disk_total_gb= d["disk_total"]/ (1024**3)

            self._vars["ram_label"].set(
                f"{ram_free_gb:.1f} GB free / {ram_total_gb:.0f} GB total"
            )
            self._vars["disk_label"].set(
                f"{disk_free_gb:.0f} GB free / {disk_total_gb:.0f} GB total"
            )

            self.after(100, lambda: self._draw_bar("perf", perf, NEON))
            self.after(100, lambda: self._draw_bar("ram",  d["ram_pct"], CYAN))
            self.after(100, lambda: self._draw_bar("disk", d["disk_pct"], GOLD))

            # Specs
            cpu = d["cpu"]
            # Trim very long CPU names to fit the window width.
            if len(cpu) > 38:
                cpu = cpu[:36] + "…"
            gpu = d["gpu"]
            if len(gpu) > 38:
                gpu = gpu[:36] + "…"
            self._vars["cpu"].set(cpu)
            self._vars["cores"].set(d["cpu_cores"])
            self._vars["ram_total_label"].set(d["ram_label"])
            self._vars["gpu"].set(gpu)

            self._vars["scan_time"].set(
                f"LAST SCAN: {datetime.now().strftime('%H:%M:%S')}"
            )
        except Exception as exc:
            self._vars.get("scan_time", tk.StringVar()).set(f"ERROR: {exc}")

        self.after(REFRESH_MS, self._refresh)

    def _recolor_status(self, widget, text: str, color: str):
        """Recursively finds the status label and updates its foreground color."""
        try:
            if isinstance(widget, tk.Label):
                sv = widget.cget("textvariable")
                if sv and self._vars.get("status") and str(self._vars["status"]) == sv:
                    widget.configure(fg=color)
        except Exception:
            pass
        for child in widget.winfo_children():
            self._recolor_status(child, text, color)

    # ── Uptime & blink timers ─────────────────────────────────────────────────

    def _blink_tick(self):
        """Updates the uptime counter every second and blinks the cursor."""
        boot = self._d.get("boot_time")
        if boot:
            self._vars["uptime"].set(format_uptime(boot))

        # Toggle cursor visibility
        self._blink = not self._blink
        self._vars["blink_cursor"].set(" █" if self._blink else "  ")

        self.after(BLINK_MS, self._blink_tick)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    CyberPanel()
