"""Synthetic test-stand signals, independent of the ignition model and hardware."""

import math
import sys
import time
from collections.abc import Iterator
from typing import NamedTuple

DURATION_S = 12
RATE_HZ = 20
WARNING_BAR = 2.0
STEP_NS = 0.25


class Sample(NamedTuple):
    seconds: float
    pressure_bar: float
    energy_uj: float
    warning: bool


def _frame_time(seconds: float) -> float:
    if not math.isfinite(seconds) or not 0 <= seconds <= DURATION_S:
        raise ValueError(f"Replay time must be between 0 and {DURATION_S} seconds.")
    # Halfway points select the later frame, as in the browser slider.
    return math.floor(seconds * RATE_HZ + 0.5) / RATE_HZ


def _dip(t: float) -> float:
    """A programmed drop and recovery shared by all synthetic signals."""
    return 1 / (1 + math.exp(4 * (7.2 - t))) - 1 / (1 + math.exp(4 * (9.8 - t)))


def waveform(seconds: float) -> tuple[list[float], list[float], list[float]]:
    """Return pulse times (ns), voltages (kV) and currents (A) for the nearest frame."""
    t = _frame_time(seconds)
    dip = _dip(t)
    v_scale = 8.7 + 0.35 * math.sin(4 * t) - 2.5 * dip
    i_scale = 6.4 + 0.45 * math.cos(3 * t) - 4.2 * dip

    def bell(ns, center, width):
        return math.exp(-0.5 * ((ns - center) / width) ** 2)

    times = [i * STEP_NS for i in range(int(40 / STEP_NS) + 1)]
    volts = [v_scale * bell(ns, 14, 4.4) for ns in times]
    amps = [i_scale * (bell(ns, 17, 3.3) + 0.17 * bell(ns, 25, 4)) for ns in times]
    return times, volts, amps


def sample(seconds: float) -> Sample:
    """Return the nearest frame, including electrical energy and a demo warning."""
    t = _frame_time(seconds)
    pressure = 3.15 + 0.13 * math.sin(3 * t) + 0.05 * math.sin(15 * t) - 1.85 * _dip(t)
    _, kv, amps = waveform(t)
    # Trapezoidal integration over one pulse. kV × A × ns = µJ.
    power = [v * a for v, a in zip(kv, amps)]
    energy = sum((a + b) * STEP_NS / 2 for a, b in zip(power, power[1:]))
    return Sample(t, pressure, energy, pressure < WARNING_BAR)


def frames() -> Iterator[Sample]:
    """Yield the full replay including both endpoints."""
    for i in range(DURATION_S * RATE_HZ + 1):
        yield sample(i / RATE_HZ)


def play(speed: float = 1.0) -> None:
    """Show a timed readout. The caller handles Ctrl+C."""
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("Replay speed must be finite and positive.")
    print(f"Synthetic test run | {speed:g}x speed | Ctrl+C to stop")
    interactive = sys.stdout.isatty()
    start = time.monotonic()
    try:
        for frame in frames():
            delay = frame.seconds / speed - (time.monotonic() - start)
            if delay > 0:
                time.sleep(delay)
            status = "Simulated flameout warning" if frame.warning else "Above threshold"
            print(f"{frame.seconds:5.2f} s | {frame.pressure_bar:4.2f} bar | "
                  f"{frame.energy_uj:5.1f} µJ/pulse | {status:<26}",
                  end="\r" if interactive else "\n", flush=True)
    finally:
        if interactive:
            print()
