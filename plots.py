"""On-demand engineering plots. The caller controls display and file output."""

import replay

BLUE, INK, RUST = "#005e91", "#232932", "#a44115"
AXES = {
    "PRES": ("Initial pressure [bar]", "P = {:g} bar"),
    "TEMP": ("Initial temperature [K]", "T = {:g} K"),
    "PHI": ("Equivalence ratio [-]", "phi = {:g}"),
    "EN": ("Reduced field E/N [Td]", "E/N = {:g} Td"),
}


def _panels(title, details, *, shared=False, figure=None):
    if figure is None:
        import matplotlib.pyplot as plt
        fig = plt.figure(figsize=(9, 6.6), layout="constrained", facecolor="white")
        fig.canvas.manager.set_window_title("HyperShock | " + title)
    else:
        fig = figure
        fig.clear()
    axes = fig.subplots(2, 1, sharex=shared)
    fig.suptitle(f"HYPERSHOCK    {title}\n{details}", family="monospace",
                 fontsize=10, color=INK, linespacing=1.45)
    for ax in axes:
        ax.set_facecolor("white")
        ax.set_axisbelow(True)
        ax.grid(color="#d7dde1", linewidth=.65)
        ax.tick_params(direction="in", top=True, right=True, colors=INK)
        ax.margins(x=.02, y=.1)
        ax.ticklabel_format(useOffset=False)
        for spine in ax.spines.values():
            spine.set_color(INK)
    return fig, axes


def _label(ax, ylabel, title):
    ax.set_ylabel(ylabel, color=INK)
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold", color=INK, pad=8)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), borderaxespad=0, ncols=3,
              frameon=False, fontsize=9, handlelength=3, labelcolor=INK)


def sweep_figure(axis, rows, conditions, *, figure=None):
    """Compare predicted ignition delays and radical concentrations along one axis."""
    fixed = "    ".join(label.format(value)
                        for (name, (_, label)), value in zip(AXES.items(), conditions)
                        if name != axis)
    columns = list(zip(*rows))
    if not columns:
        raise ValueError("The sweep has no data to plot.")
    x = columns[list(AXES).index(axis)]
    delay, oxygen, hydrogen, hydroxyl, off = columns[4:]
    # The field-off control is separate from the 80–200 Td pulsed domain.
    if axis == "EN" and 0 in x:
        raise ValueError("Sweep E/N over 80–200 Td. The plot includes the 0 Td control.")
    fig, (top, bottom) = _panels("CH4 / AIR     TABLE SWEEP", fixed, shared=True, figure=figure)
    point = "o" if len(x) == 1 else None
    if any(columns[3]):
        top.plot(x, delay, color=BLUE, marker=point, label="Pulse on")
    top.plot(x, off, "--", color=INK, marker=point, label="Thermal control")
    if max(off) / min(delay) > 20:
        top.set_yscale("log")
    _label(top, "Delay [µs]", "IGNITION   /   +400 K")
    for values, species, color, style in [
        (oxygen, "O", BLUE, "-"), (hydrogen, "H", RUST, "--"),
        (hydroxyl, "OH", INK, "-."),
    ]:
        bottom.plot(x, values, style, color=color, marker=point, label=species)
    _label(bottom, "Mole fraction [ppm]", "RADICALS AT IGNITION")
    bottom.set_xlabel(AXES[axis][0], color=INK)
    active = conditions[list(AXES).index(axis)]
    if x[0] <= active <= x[-1]:
        for ax in (top, bottom):
            ax.axvline(active, color="#677b89", linewidth=.9, linestyle=":", zorder=1)
    fig.align_ylabels()
    return fig


def replay_figure(seconds, *, figure=None):
    """Show a synthetic pressure record and the electrical pulse at one sample."""
    selected = replay.sample(seconds)
    samples = list(replay.frames())
    ns, volts, amps = replay.waveform(selected.seconds)
    details = (f"t = {selected.seconds:.2f} s    P = {selected.pressure_bar:.3f} bar"
               f"    Electrical energy = {selected.energy_uj:.1f} µJ")
    fig, (top, bottom) = _panels("SYNTHETIC TEST-STAND REPLAY", details, figure=figure)
    top.plot([s.seconds for s in samples], [s.pressure_bar for s in samples], color=BLUE)
    top.axhline(replay.WARNING_BAR, color=RUST, linestyle="--", label="Demo threshold")
    top.axvline(selected.seconds, color=INK, linewidth=1, linestyle=":")
    top.plot(selected.seconds, selected.pressure_bar, "o", color=INK, label="Selected")
    top.set_xlabel("Replay time [s]", color=INK)
    _label(top, "Pressure [bar]", "SIMULATED WARNING" if selected.warning else "PRESSURE")
    bottom.plot(ns, volts, color=BLUE, label="Voltage [kV]")
    bottom.plot(ns, amps, "--", color=INK, label="Current [A]")
    bottom.set_ylim(-0.3, 9.5)
    bottom.set_xlabel("Pulse time [ns]", color=INK)
    _label(bottom, "Voltage [kV] / Current [A]", "ELECTRICAL PULSE")
    fig.align_ylabels()
    return fig


def update_replay(fig, frame):
    """Move the time cursor and waveform without rebuilding the axes."""
    top, bottom = fig.axes
    ns, volts, amps = replay.waveform(frame.seconds)
    top.lines[2].set_xdata([frame.seconds, frame.seconds])
    top.lines[3].set_data([frame.seconds], [frame.pressure_bar])
    top.set_title("SIMULATED WARNING" if frame.warning else "PRESSURE", loc="left")
    for line, values in zip(bottom.lines, (volts, amps)):
        line.set_data(ns, values)
    fig.suptitle("HYPERSHOCK    SYNTHETIC TEST-STAND REPLAY\n"
                 f"t = {frame.seconds:.2f} s    P = {frame.pressure_bar:.3f} bar"
                 f"    Electrical energy = {frame.energy_uj:.1f} µJ",
                 family="monospace", fontsize=10, color=INK, linespacing=1.45)
