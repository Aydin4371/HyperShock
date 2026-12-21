"""HyperShock command interpreter for interactive, one-shot and batch runs."""
import argparse
import csv
import json
import shlex
import sys
from pathlib import Path

import cases
import replay
import surrogate

HELP = """
  CONDITIONS                                  RANGE
    PRES bar      Initial absolute pressure     1 .. 8
    TEMP K        Initial temperature        1250 .. 1700
    PHI ratio     Equivalence ratio           0.7 .. 1.2
    EN Td         Reduced electric field       80 .. 200  or 0 (off)
    CASE bar K phi Td     Set all four       SHOW    Inspect    RESET    Defaults
    SAVE file.hs          Save conditions    LOAD file.hs       Restore

  CALCULATIONS
    RUN   [bar K phi Td]  Interpolate case and field-off control
    SOLVE [bar K phi Td]  Integrate both reactors in Cantera
    SWEEP axis [a b dx]   Table sweep over PRES, TEMP, PHI or EN
    CHECK                 Show recorded holdout errors and timing

  SYNTHETIC REPLAY
    REPLAY [seconds]      Inspect a frame from 0 to 12 s (default 8)
    PLAY [speed]          Stream all frames at a speed multiplier
    WAVE file.csv         Export selected voltage and current trace

  OUTPUT
    WRITE file.csv        Export case pair, sweep or replay history
    PLOT [axis] [file]    Show sweep or replay, or save .png, .pdf or .svg
    ?    Help             QUIT    Exit        Ctrl+C    Interrupt

  Example    SWEEP EN 80 200 10    then    PLOT    or    PLOT output/en.pdf
"""
BANNER = """
  H Y P E R S H O C K    0.3                          CH4 / AIR
  --------------------------------------------------------------
  0-D   Constant volume   +400 K ignition   10 ns pulse model
  Simulation only.  Type ? for commands, RUN for a case, Q to quit.
"""
USAGE = {
    "CASE": "bar K phi Td", "RUN": "[bar K phi Td]", "SOLVE": "[bar K phi Td]",
    "PRES": "bar", "TEMP": "K", "PHI": "ratio", "EN": "Td", "SWEEP": "axis [a b dx]",
    "WRITE": "file.csv", "SAVE": "file.hs", "LOAD": "file.hs", "WAVE": "file.csv",
    "PLAY": "[speed]", "REPLAY": "[seconds]", "PLOT": "[axis] [file.png|pdf|svg]",
    "SHOW": "", "RESET": "", "CHECK": "", "HELP": "", "QUIT": "",
}


def parse(line):
    # Preserve Windows backslashes while supporting quoted paths and # comments.
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.escape = ""
    return list(lexer)


def updated(point, cmd, args):
    if cmd == "CASE" and len(args) == 4:
        return cases.validate(tuple(map(float, args)))
    if cmd in cases.AXES and len(args) == 1:
        new = list(point)
        new[cases.AXES.index(cmd)] = float(args[0])
        return cases.validate(new)
    raise ValueError("Use CASE bar K phi Td or a single condition and value")


def load_case(filename):
    point = cases.DEFAULT
    seen = set()
    for n, line in enumerate(Path(filename).expanduser().read_text(encoding="utf-8-sig").splitlines(), 1):
        parts = parse(line)
        if not parts:
            continue
        cmd = parts[0].upper()
        if cmd not in cases.AXES and cmd != "CASE":
            raise ValueError(f"{filename}:{n}  LOAD accepts conditions only. Use -f for scripts.")
        point = updated(point, cmd, parts[1:])
        seen.update(cases.AXES if cmd == "CASE" else [cmd])
    if len(seen) != 4:
        raise ValueError("Missing " + ", ".join(axis for axis in cases.AXES if axis not in seen))
    return point


def destination(name, extensions):
    path = Path(name).expanduser()
    if path.suffix.lower() not in extensions:
        raise ValueError("Choose an output ending in " + ", ".join(extensions))
    if path.resolve().is_relative_to(surrogate.DATA):
        raise ValueError("The data directory is reserved for training. Use output/ instead.")
    path.parent.mkdir(exist_ok=True, parents=True)
    return path


def write_csv(name, header, rows):
    path = destination(name, (".csv",))
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"  Wrote {path}")


def report(rows, source):
    print(f"\n  {source}    CH4 / AIR    Ignition at +400 K")
    print("  " + cases.describe(rows[0][:4]))
    print("  " + "-" * 65)
    print(f"  {'Quantity':<18}{'Selected':>16}{'Field off':>16}    Units")
    for i, (label, unit) in enumerate(zip(("Ignition delay", "O", "H", "OH"),
                                          ("us", "ppm", "ppm", "ppm")), 4):
        print(f"  {label:<18}{rows[0][i]:16.4f}{rows[1][i]:16.4f}    {unit}")
    print("  " + "-" * 65)
    print(f"  Delay change relative to field off   {(rows[0][4]/rows[1][4]-1)*100:+.3f}%\n")


def show_sweep(axis, rows, point):
    i = cases.AXES.index(axis)
    print(f"\n  TABLE   {axis} sweep   {len(rows)} points   (other inputs fixed)")
    print("  " + "    ".join(f"{name} = {point[j]:g} {cases.UNITS[j]}"
                              for j, name in enumerate(cases.AXES) if j != i))
    label = f"{axis} {cases.UNITS[i]}".rstrip()
    print(f"  {label:>10} {'delay/us':>12} {'off/us':>12} {'O/ppm':>11} {'H/ppm':>11} {'OH/ppm':>11}")
    for row in rows:
        print(f"  {row[i]:10g} {row[4]:12.3f} {row[8]:12.3f} "
              f"{row[5]:11.3f} {row[6]:11.3f} {row[7]:11.3f}")
    print()


def metrics():
    data = json.loads((surrogate.DATA / "metrics.json").read_text())
    print(f"  Saved benchmark   {data['training_cases']} grid points   {data['holdout_cases']} holdouts")
    print("  Absolute errors (%) relative to the same simulation")
    print("  Output          Median       P95       Max")
    for key in surrogate.NAMES:
        print(f"  {key:<14}" + "".join(f"{data[k+'_abs_pct'][key]:10.3f}" for k in ('median', 'p95', 'max')))
    print(f"  Python lookup    median {data['median_us']:.2f} us    P95 {data['p95_us']:.2f} us")
    print("  Interpolation check only. No experimental validation.")


class Session:
    def __init__(self):
        self.display = None
        self.plot_axis = "EN"
        self.set_point(cases.DEFAULT)

    def set_point(self, point):
        self.point = point
        self.rows = None
        self.axis = None
        self.seconds = None
        self.method = None

    def select_sweep(self, axis, rows):
        self.axis, self.rows = axis, rows
        self.plot_axis = axis
        self.seconds = None
        self.method = "TABLE"

    def calculate(self, point, direct):
        rows = cases.compare(point, direct)
        self.set_point(point)
        self.rows = rows
        self.method = "CANTERA" if direct else "TABLE"
        report(rows, self.method)

    def plot_data(self, axis=None):
        """Return a plot snapshot without changing the active result for WRITE."""
        if self.seconds is not None and axis is None:
            return None, None, self.point, self.seconds
        selected = axis or self.plot_axis
        rows = self.rows if selected == self.axis else cases.sweep(self.point, selected)
        return selected, rows, self.point, None

    def plot(self, args):
        axis = args[0].upper() if args and args[0].upper() in cases.AXES else None
        names = args[1:] if axis else args
        if len(names) > 1:
            raise ValueError("PLOT " + USAGE["PLOT"])
        path = destination(names[0], (".png", ".pdf", ".svg")) if names else None
        selected, rows, point, seconds = self.plot_data(axis)
        if selected:
            print(f"  TABLE   {selected} sweep   {len(rows)} points")
        if path or not self.display or not self.display(selected, rows, point, seconds):
            import plots
            import matplotlib.pyplot as plt
            fig = (plots.sweep_figure(selected, rows, point) if selected
                   else plots.replay_figure(seconds))
            try:
                if not path and not fig.canvas.required_interactive_framework:
                    stem = (selected or "replay").lower()
                    path = destination(f"output/{stem}.png", (".png",))
                    print("  No interactive display available. Saving PNG.")
                if path:
                    fig.savefig(path, dpi=160)
                    print(f"  Wrote {path}")
                else:
                    plt.show(block=True)
            finally:
                plt.close(fig)
        if selected:
            self.select_sweep(selected, rows)

    def execute(self, parts):
        """Dispatch one command. Return False only for an explicit exit."""
        if not parts:
            return True
        token, *args = parts
        cmd = token.upper()
        cmd = {"?": "HELP", "Q": "QUIT", "EXIT": "QUIT", "EXPORT": "WRITE"}.get(cmd, cmd)
        if cmd not in USAGE:
            raise ValueError(f"Unknown command {token!r}. Type ? for help.")
        counts = {"CASE": (4,), "SWEEP": (1, 4), "RUN": (0, 4), "SOLVE": (0, 4),
                  "PLAY": (0, 1), "REPLAY": (0, 1), "PLOT": (0, 1, 2)}
        if len(args) not in counts.get(cmd, (int(bool(USAGE[cmd])),)):
            raise ValueError(f"Usage   {cmd} {USAGE[cmd]}")
        if cmd == "QUIT":
            return False
        if cmd == "HELP":
            print(HELP)
        elif cmd in (*cases.AXES, "CASE", "LOAD", "RESET", "SHOW"):
            if cmd == "LOAD":
                self.set_point(load_case(args[0]))
            elif cmd == "RESET":
                self.set_point(cases.DEFAULT)
            elif cmd != "SHOW":
                self.set_point(updated(self.point, cmd, args))
            print("  " + cases.describe(self.point))
        elif cmd == "SAVE":
            path = destination(args[0], (".hs",))
            path.write_text("".join(f"{k} {v}\n" for k, v in zip(cases.AXES, self.point)), encoding="utf-8")
            print(f"  Wrote {path}")
        elif cmd in ("RUN", "SOLVE"):
            point = updated(self.point, "CASE", args) if args else self.point
            self.calculate(point, cmd == "SOLVE")
        elif cmd == "SWEEP":
            axis = args[0].upper()
            rows = cases.sweep(self.point, axis, args[1:])
            self.select_sweep(axis, rows)
            show_sweep(axis, rows, self.point)
        elif cmd == "CHECK":
            metrics()
        elif cmd in ("REPLAY", "PLAY"):
            if cmd == "PLAY":
                replay.play(float(args[0]) if args else 1)
                frame = replay.sample(replay.DURATION_S)
            else:
                frame = replay.sample(float(args[0]) if args else 8)
            self.set_point(self.point)
            self.seconds = frame.seconds
            print(f"  SYNTHETIC   t = {frame.seconds:.2f} s   {frame.pressure_bar:.3f} bar"
                  f"   {frame.energy_uj:.2f} uJ/pulse")
            print("  Simulated flameout warning" if frame.warning else "  Above demo threshold")
        elif cmd == "WAVE":
            if self.seconds is None:
                raise ValueError("Select a replay frame first, e.g. REPLAY 8")
            write_csv(args[0], ("time_ns", "voltage_kV", "current_A"), zip(*replay.waveform(self.seconds)))
        elif cmd == "WRITE":
            if self.seconds is not None:
                write_csv(args[0], replay.Sample._fields, replay.frames())
            elif self.rows is not None:
                write_csv(args[0], (*cases.HEADER, "method"), ((*row, self.method) for row in self.rows))
            else:
                raise ValueError("Run RUN, SOLVE, SWEEP or REPLAY before WRITE")
        elif cmd == "PLOT":
            self.plot(args)
        return True


def explain(error):
    if isinstance(error, ImportError):
        return f"{error}. Install dependencies with python -m pip install -r requirements.txt"
    return str(error)


ERRORS = (ValueError, ArithmeticError, OSError, ImportError, RuntimeError)


def batch(session, lines, source):
    for n, line in enumerate(lines, 1):
        try:
            if not session.execute(parse(line)):
                return 0
        except ERRORS as exc:
            print(f"{source}:{n}  {explain(exc)}", file=sys.stderr)
            return 2
    return 0


def interactive(session):
    try:
        import readline
    except ImportError:  # Windows provides native console line editing.
        pass
    else:
        options = list(USAGE)
        def complete(prefix, state):
            hits = [k + " " for k in options if k.startswith(prefix.upper())]
            return hits[state] if state < len(hits) else None
        readline.set_completer(complete)
        readline.parse_and_bind("bind ^I rl_complete" if "libedit" in (readline.__doc__ or "")
                                else "tab: complete")
    print(BANNER)
    print("  " + cases.describe(session.point))
    from liveplot import LivePlot
    view = LivePlot()
    session.display = view.show
    try:
        return prompt(session, view)
    finally:
        view.close()


def prompt(session, view):
    while True:
        try:
            parts = parse(input("\nHS> "))
            before = (session.point, session.seconds, session.rows)
            if not session.execute(parts):
                return 0
            if (parts and parts[0].upper() != "PLOT" and view.visible
                    and before != (session.point, session.seconds, session.rows)):
                view.show(*session.plot_data(), refresh=True)
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print("\n  Interrupted")
        except ERRORS as exc:
            print(f"  ERROR   {explain(exc)}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="Examples: run 2 1450 1 140  |  -f examples/field.hs  |  help")
    parser.add_argument("--gui", action="store_true", help="Open the desktop console and plot pane")
    parser.add_argument("-f", "--file", type=Path, help="Read a command file")
    parser.add_argument("-c", "--command", action="append", help="Execute a line (repeatable)")
    parser.add_argument("words", nargs="*", help="One command with its arguments")
    args = parser.parse_args()
    if sum(map(bool, (args.gui, args.file, args.command, args.words))) > 1:
        parser.error("Choose one of --gui, -f, -c or a single command")
    session = Session()
    try:
        if args.gui or [w.lower() for w in args.words] == ["gui"]:
            from desktop import launch
            return launch(session)
        if args.file:
            with args.file.expanduser().open(encoding="utf-8-sig") as f:
                return batch(session, f, args.file)
        if args.command:
            return batch(session, args.command, "-c")
        if args.words:
            session.execute(args.words)
            return 0
        if not sys.stdin.isatty():
            return batch(session, sys.stdin, "stdin")
        return interactive(session)
    except KeyboardInterrupt:
        return 130
    except ERRORS as exc:
        print(f"ERROR   {explain(exc)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
