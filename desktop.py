"""Tk workbench for the same case and command interpreter as the terminal."""
import io
import math
import time
import tkinter as tk
from contextlib import redirect_stdout
from tkinter import filedialog, ttk
from tkinter.font import Font, families, nametofont

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

import cases
import hypershock as hs
import plots
import replay

PAPER = "#f1f4f6"
INK = "#172838"
MUTED = "#465d6d"
BLUE = "#005e91"
DARK = "#101e2b"
AQUA = "#70e4ce"
EDGE = "#cad3db"
LABELS = ("Pressure", "Temperature", "Mixture, φ", "Field, E/N")


def launch(session):
    try:
        window = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError(f"Unable to open Tk ({exc}). Use a graphical desktop or run without --gui.") from exc
    Workbench(window, session)
    window.mainloop()
    return 0


class Workbench:
    def __init__(self, root, session):
        self.root, self.session = root, session
        self.history = []
        self.position = 0
        self.timer = None
        self.fields = {key: tk.StringVar(root) for key in cases.AXES}
        self.mono = nametofont("TkFixedFont").actual("family")
        self.sans = nametofont("TkDefaultFont").actual("family")
        if "DejaVu Sans Mono" in families(root):
            self.mono, self.sans = "DejaVu Sans Mono", "DejaVu Sans"
        self.small = (self.sans, 9, "bold")
        self.fixed = (self.mono, 10)
        root.title("HyperShock   |   Ignition workbench")
        root.geometry(f"{min(1240, root.winfo_screenwidth()-40)}x{min(860, root.winfo_screenheight()-80)}")
        root.minsize(940, 650)
        root.configure(bg=EDGE)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)
        self.styles()
        self.menus()
        self.header()
        self.sidebar()
        self.plot_area()
        self.console()
        self.bind_keys()
        self.sync_fields()
        # A regular PLOT is drawn in the existing pane after dispatch.
        session.display = lambda *args: True
        self.command("RUN")
        self.echo("  Set Temperature to 1500 K and press Run (F5). Compare both delays in microseconds (µs).", "input")
        self.echo("  Run uses a table. Solve (F6) runs Cantera. See Help > Getting started for units and results.")
        self.entry.focus_set()
        self.line_height = Font(root, font=self.fixed).metrics("linespace")
        root.bind("<Configure>", self.resize_log, add="+")

    def resize_log(self, event):
        if event.widget is self.root:
            free = event.height - self.side.winfo_reqheight() - self.head.winfo_reqheight() - 62
            height = min(10, max(2, free // self.line_height))
            if height != int(self.log["height"]):
                self.log.configure(height=height)
                self.log.see("end")

    def styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=PAPER, foreground=INK, font=(self.sans, 10))
        style.configure("TButton", padding=(7, 4), background="#ffffff",
                        bordercolor=EDGE, lightcolor="white", darkcolor="white")
        style.map("TButton", background=[("active", "#dceaf2")])
        style.configure("Primary.TButton", background=BLUE, foreground="white",
                        lightcolor=BLUE, darkcolor=BLUE, bordercolor=BLUE, font=self.small)
        style.map("Primary.TButton", background=[("active", "#00416b")])
        style.configure("TEntry", padding=4, bordercolor=EDGE, fieldbackground="white")
        style.map("TEntry", bordercolor=[("focus", BLUE)])

    def menus(self):
        bar = tk.Menu(self.root)
        self.root.config(menu=bar)

        def menu(name, items):
            sub = tk.Menu(bar, tearoff=False)
            bar.add_cascade(label=name, menu=sub)
            for label, action in items:
                sub.add_command(label=label, command=action)

        menu("File", [("Load conditions…", lambda: self.file("LOAD")),
                      ("Save conditions…", lambda: self.file("SAVE")),
                      ("Export results…", lambda: self.file("WRITE")),
                      ("Export pulse…", lambda: self.file("WAVE")),
                      ("Save figure…", self.save_figure), ("Quit", self.root.destroy)])
        menu("Case", [("Run table    F5", self.run), ("Solve in Cantera    F6", lambda: self.run("SOLVE")),
                      ("Reset conditions", lambda: self.command("RESET")),
                      ("Check model errors", lambda: self.command("CHECK"))])
        menu("Sweep", [(name, lambda k=k: self.sweep(k)) for k, name in zip(cases.AXES, LABELS)])
        menu("Replay", [("Play synthetic run", lambda: self.command("PLAY")),
                        ("Jump to pressure dip", lambda: self.command("REPLAY 8")),
                        ("Stop playback", self.stop)])
        menu("Help", [("Getting started", self.getting_started),
                      ("Command reference    F1", self.reference),
                      ("Operating ranges", lambda: self.command("?"))])

    def header(self):
        self.head = head = tk.Frame(self.root, bg=INK, padx=16, pady=9)
        head.grid(row=0, columnspan=2, sticky="ew")
        tk.Label(head, text="HYPERSHOCK", font=(self.mono, 14, "bold"),
                 bg=INK, fg="white").pack(side="left")
        tk.Label(head, text=" /  0.3", font=self.fixed, bg=INK, fg=AQUA).pack(side="left")
        tk.Label(head, text="Compare methane–air ignition with and without a plasma pulse",
                 bg=INK, fg="#cfdeea", font=self.small).pack(side="left", padx=20)
        tk.Label(head, text="UNVALIDATED SIMULATION", font=self.small, bg=INK,
                 fg="#f4c379").pack(side="right")

    def sidebar(self):
        self.side = panel = tk.Frame(self.root, bg=PAPER, padx=15, pady=6)
        panel.grid(row=1, column=0, sticky="ns")
        panel.columnconfigure(1, weight=1)
        def label(text, row, col=0, **kw):
            item = tk.Label(panel, text=text, fg=INK, bg=PAPER, **kw)
            item.grid(row=row, column=col, sticky="w", pady=2)
            return item

        label("CONDITIONS", 0, font=self.small)
        ttk.Button(panel, text="Reset", width=6, command=lambda: self.command("RESET")).grid(
            row=0, column=1, columnspan=2, sticky="e")
        for i, (key, title, unit) in enumerate(zip(cases.AXES, LABELS, cases.UNITS), 1):
            label(title, i, font=(self.sans, 10))
            field = ttk.Entry(panel, width=11, textvariable=self.fields[key], font=self.fixed, justify="right")
            field.grid(row=i, column=1, padx=(12, 7), pady=2, sticky="ew")
            field.bind("<Return>", lambda event: self.run())
            label(unit or "–", i, 2, font=self.fixed)
        tools = ttk.Frame(panel)
        tools.grid(row=5, columnspan=3, sticky="ew", pady=(6, 7))
        ttk.Button(tools, text="Run   F5", command=self.run, style="Primary.TButton").pack(
            side="left", fill="x", expand=True)
        ttk.Button(tools, text="Solve   F6", command=lambda: self.run("SOLVE")).pack(
            side="left", fill="x", expand=True, padx=(6, 0))

        self.result_title = label("CASE RESULTS", 6, font=self.small)
        self.result_title.grid(columnspan=3)
        table = tk.Frame(panel, bg="white", highlightthickness=1, highlightbackground=EDGE)
        table.grid(row=7, columnspan=3, sticky="ew", pady=(3, 6))
        self.numbers = []
        for row, name in enumerate(("Result", "Delay µs", "O ppm", "H ppm", "OH ppm")):
            group = []
            for col, text in enumerate((name, "Selected", "Pulse off")):
                item = tk.Label(table, text=text, font=self.small if not row else self.fixed,
                                bg="#e2e9ee" if not row else "white", fg=BLUE if col == 1 else INK,
                                anchor="e" if col else "w", width=9, padx=5, pady=3)
                item.grid(row=row, column=col, sticky="ew")
                table.columnconfigure(col, weight=1)
                if row and col:
                    group.append(item)
            if row:
                self.numbers.append(group)
        label("TABLE SWEEP", 8, font=self.small)
        strip = ttk.Frame(panel)
        strip.grid(row=9, columnspan=3, sticky="ew", pady=(3, 6))
        self.axes = {}
        for key in cases.AXES:
            self.axes[key] = ttk.Button(strip, width=5, text=key, command=lambda k=key: self.sweep(k))
            self.axes[key].pack(side="left", expand=True, fill="x")
        label("SYNTHETIC REPLAY", 10, font=self.small).grid(columnspan=3)
        lower = ttk.Frame(panel)
        lower.grid(row=11, columnspan=3, sticky="ew", pady=3)
        self.player = ttk.Button(lower, text="Play", command=self.toggle_play)
        self.player.pack(side="left", expand=True, fill="x")
        ttk.Button(lower, text="Jump to dip", command=lambda: self.command("REPLAY 8")).pack(
            side="left", padx=(6, 0), expand=True, fill="x")
        self.info = label("", 12, font=(self.mono, 9))
        self.info.grid(columnspan=3)

    def plot_area(self):
        panel = tk.Frame(self.root, bg="white")
        panel.grid(row=1, column=1, sticky="nsew", padx=(1, 0))
        self.figure = Figure(figsize=(8, 5), layout="constrained", dpi=96)
        self.canvas = FigureCanvasTkAgg(self.figure, master=panel)
        self.toolbar = NavigationToolbar2Tk(self.canvas, panel, pack_toolbar=False)
        self.toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        # Tk applies screen scaling on first map, after the initial size event.
        widget = self.canvas.get_tk_widget()
        widget.bind("<Map>", lambda e: widget.after_idle(
            lambda: widget.event_generate("<Configure>", width=widget.winfo_width(),
                                          height=widget.winfo_height())), add="+")
        self.canvas.mpl_connect("button_press_event", self.pick)

    def console(self):
        console = tk.Frame(self.root, bg=DARK, padx=12, pady=7)
        console.grid(row=2, columnspan=2, sticky="ew")
        history = tk.Frame(console, bg=DARK)
        history.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        self.log = tk.Text(history, height=8, font=self.fixed, fg="#dce7ef", bg=DARK, bd=0,
                           highlightthickness=0, state="disabled", wrap="none", width=70)
        self.log.tag_configure("input", foreground=AQUA)
        self.log.tag_configure("error", foreground="#ffab83")
        bar = ttk.Scrollbar(history, command=self.log.yview)
        self.log.configure(yscrollcommand=bar.set)
        self.log.bind("<Configure>", lambda event: self.log.yview_moveto(1))
        console.columnconfigure(1, weight=1)
        self.log.pack(side="left", expand=True, fill="x")
        bar.pack(side="right", fill="y")
        tk.Label(console, text="HS>", bg=DARK, fg=AQUA, font=(self.mono, 11, "bold")).grid(row=1, column=0)
        self.entry = tk.Entry(console, fg="white", bg="#213445", insertbackground=AQUA,
                              font=(self.mono, 11), highlightthickness=0, relief="flat")
        self.entry.grid(row=1, column=1, sticky="ew", padx=8, ipady=5)
        for i, (name, callback) in enumerate((("Execute", self.submit), ("Commands   F1", self.reference)), 2):
            ttk.Button(console, text=name, command=callback).grid(row=1, column=i, padx=2)

    def bind_keys(self):
        self.entry.bind("<Return>", lambda event: self.submit())
        self.entry.bind("<Up>", lambda event: self.recall(-1))
        self.entry.bind("<Down>", lambda event: self.recall(1))
        self.root.bind("<F1>", lambda event: self.reference())
        self.root.bind("<F5>", lambda event: self.run())
        self.root.bind("<F6>", lambda event: self.run("SOLVE"))
        self.root.bind("<Escape>", lambda event: self.stop())
        self.root.bind("<Control-l>", lambda event: self.entry.focus_set())

    def recall(self, offset):
        self.position = max(0, min(len(self.history), self.position + offset))
        self.entry.delete(0, "end")
        if self.position < len(self.history):
            self.entry.insert(0, self.history[self.position])

    def submit(self):
        line = self.entry.get()
        self.entry.delete(0, "end")
        if line.strip():
            self.history.append(line)
            self.position = len(self.history)
            self.command(line)

    def echo(self, text, tag=None):
        if not text.strip():
            return
        self.log.configure(state="normal")
        prefix = "" if self.log.index("end-1c") == "1.0" else "\n"
        self.log.insert("end", prefix + text.strip("\n"), tag or "")
        # Limit scrollback during large sweeps.
        if int(self.log.index("end-1c").split(".")[0]) > 15000:
            self.log.delete("1.0", "end-12000lines")
        self.log.configure(state="disabled")
        self.log.see("end")

    def file(self, cmd):
        ext = ".hs" if cmd in ("LOAD", "SAVE") else ".csv"
        chooser = filedialog.askopenfilename if cmd == "LOAD" else filedialog.asksaveasfilename
        name = chooser(parent=self.root, defaultextension=ext, filetypes=[(ext[1:].upper(), "*" + ext)])
        if name and cmd == "SAVE":
            try:
                edited = self.field_point()
            except hs.ERRORS as exc:
                self.echo(hs.explain(exc), "error")
                return
            if edited != self.session.point:
                self.run()
        if name and cmd == "WRITE" and not self.session.rows and self.session.seconds is None:
            self.command("RUN")
        if name:
            self.command(f'{cmd} "{name}"')

    def save_figure(self):
        self.toolbar.save_figure()

    def getting_started(self):
        window = tk.Toplevel(self.root, bg=PAPER, padx=18, pady=12)
        window.title("HyperShock  |  Getting started")
        sections = (
            ("METHANE–AIR IGNITION",
             "HyperShock estimates how one 10 ns plasma pulse changes the time it takes methane and air "
             "to ignite in a closed chamber of fixed volume."),
            ("TRY ONE CHANGE",
             "Press Reset. Change only Temperature from 1450 to 1500 K and press Run (F5). "
             "The delay should be about 620 µs with the pulse and 652 µs without it. "
             "A shorter delay means earlier ignition."),
            ("READ THE RESULTS",
             "Selected uses your field setting. Pulse off keeps the same gas conditions and removes the pulse. "
             "Delay is the time in microseconds (µs) for the gas to warm by 400 K. "
             "O, H and OH are the amounts of atomic oxygen, atomic hydrogen and hydroxyl at ignition, "
             "in parts per million (ppm) by mole."),
            ("CHANGE THE CONDITIONS",
             "Pressure is absolute in bar. Temperature is in kelvin (K). A mixture ratio φ below 1 "
             "means less fuel than needed to consume all the oxygen. Above 1 means extra fuel. "
             "E/N is the electric field divided by gas number density, in townsend (Td). "
             "Use 80–200 Td for a pulse or 0 for no pulse."),
            ("RUN OR SOLVE",
             "Run (F5) estimates results from a table of earlier simulations. Solve (F6) calculates "
             "the selected case and its comparison directly in Cantera. Both use the same simplified "
             "model, which has no experimental validation."),
            ("EXPLORE THE GRAPHS",
             "Choose TEMP under Table sweep to vary temperature. Click a curve to select a case. "
             "Graphs always use the table. Replay shows separate synthetic signals."),
        )
        for heading, body in sections:
            tk.Label(window, text=heading, font=self.small, bg=PAPER, fg=BLUE).pack(
                anchor="w", pady=(6, 0))
            tk.Label(window, text=body, justify="left", font=(self.sans, 10),
                     bg=PAPER, fg=INK, wraplength=600).pack(anchor="w")
        ttk.Button(window, text="Close", command=window.destroy).pack(anchor="e", pady=(8, 0))
        window.bind("<Escape>", lambda event: window.destroy())
        window.focus_set()

    def reference(self):
        window = tk.Toplevel(self.root)
        window.title("HyperShock  |  Command reference")
        tk.Label(window, text=hs.HELP.strip("\n"), font=self.fixed, justify="left",
                 bg=DARK, fg="white", padx=16, pady=12).pack()
        window.bind("<Escape>", lambda event: window.destroy())
        window.focus_set()

    def sync_fields(self):
        for name, value in zip(cases.AXES, self.session.point):
            self.fields[name].set(f"{value:g}" if float(f"{value:g}") == value else str(value))

    def field_point(self):
        return cases.validate(tuple(float(self.fields[k].get()) for k in cases.AXES))

    def run(self, name="RUN"):
        try:
            values = self.field_point()
        except hs.ERRORS as exc:
            self.echo(hs.explain(exc), "error")
            return
        self.command(name + " " + " ".join(map(str, values)))

    def sweep(self, key):
        try:
            point = self.field_point()
        except hs.ERRORS as exc:
            self.echo(hs.explain(exc), "error")
            return
        if point != self.session.point:
            self.session.set_point(point)
        self.command(f"SWEEP {key}")

    def command(self, line):
        self.echo("HS> " + line, "input")
        result = io.StringIO()
        try:
            parts = hs.parse(line)
            if not parts:
                return
            cmd = parts[0].upper()
            self.stop()
            if cmd == "PLAY":
                if len(parts) > 2:
                    raise ValueError("PLAY [speed]")
                self.play(float(parts[1]) if len(parts) == 2 else 1)
                return
            if cmd == "STOP":
                return
            if cmd == "SOLVE":
                self.root.configure(cursor="watch")
                self.root.update_idletasks()
            with redirect_stdout(result):
                keep = self.session.execute(parts)
            if not keep:
                self.root.destroy()
                return
            self.root.configure(cursor="")
            self.echo(result.getvalue())
            if cmd in (*cases.AXES, "LOAD", "RESET", "CASE", "RUN", "SOLVE", "SWEEP", "PLOT", "REPLAY"):
                self.sync_fields()
                self.redraw()
        except hs.ERRORS as exc:
            self.root.configure(cursor="")
            self.echo("ERROR   " + hs.explain(exc), "error")

    def redraw(self):
        s = self.session
        for key, btn in self.axes.items():
            chosen = key == s.plot_axis and s.seconds is None
            btn.configure(style="Primary.TButton" if chosen else "TButton")
        if s.seconds is not None:
            plots.replay_figure(s.seconds, figure=self.figure)
            self.replay_status(replay.sample(s.seconds))
        else:
            axis, rows, point, _ = s.plot_data()
            plots.sweep_figure(axis, rows, point, figure=self.figure)
            result = s.rows if s.rows and not s.axis else cases.compare(point)
            self.result_title.configure(text="CASE   /   " + (
                "CANTERA SOLVE" if s.method == "CANTERA" else "TABLE ESTIMATE"))
            for i, pair in enumerate(self.numbers, 4):
                for label, row in zip(pair, result):
                    label.configure(text=f"{row[i]:.2f}")
            self.info.configure(text="Click graph to select a case", fg=MUTED)
        self.toolbar.update()
        self.canvas.draw_idle()

    def pick(self, event):
        if not event.inaxes or self.toolbar.mode or event.button != 1 or event.xdata is None:
            return
        if self.session.seconds is not None:
            if event.inaxes is self.figure.axes[0]:
                self.command(f"REPLAY {min(12, max(0, event.xdata)):.3f}")
        else:
            lo, hi = cases.limits(self.session.plot_axis)
            x = min(hi, max(lo, event.xdata))
            self.fields[self.session.plot_axis].set(f"{x:.6g}")
            self.run()

    def replay_status(self, frame):
        self.result_title.configure(text="CASE   /   INACTIVE")
        for pair in self.numbers:
            for label in pair:
                label.configure(text="—")
        label = "SIMULATED WARNING" if frame.warning else "SYNTHETIC"
        self.info.configure(text=f"{frame.seconds:5.2f} s   {label}", fg="#ab361c" if frame.warning else INK)

    def toggle_play(self):
        if self.timer is None:
            self.command("PLAY")
        else:
            self.stop()

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.player.configure(text="Play")

    def play(self, speed):
        if not math.isfinite(speed) or speed <= 0:
            raise ValueError("Use a positive, finite playback speed.")
        self.session.set_point(self.session.point)
        self.session.seconds = 0.0
        self.redraw()
        self.player.configure(text="Stop")
        started = time.monotonic()

        def tick():
            elapsed = min(replay.DURATION_S, (time.monotonic() - started) * speed)
            frame = replay.sample(elapsed)
            self.session.seconds = frame.seconds
            plots.update_replay(self.figure, frame)
            self.replay_status(frame)
            self.canvas.draw_idle()
            if elapsed < replay.DURATION_S:
                self.timer = self.root.after(50, tick)
            else:
                self.stop()

        self.timer = self.root.after(50, tick)
