"""Validated operating conditions and the table and Cantera calculation paths."""
import json
import math
from decimal import Decimal
from functools import lru_cache

import surrogate

AXES = ("PRES", "TEMP", "PHI", "EN")
DEFAULT = (2.0, 1450.0, 1.0, 140.0)
UNITS = ("bar", "K", "", "Td")
STEPS = (0.25, 10, 0.02, 5)
HEADER = ("pressure_bar", "temperature_K", "phi", "field_Td", *surrogate.NAMES, "off_delay_us")


@lru_cache(maxsize=1)
def table():
    return json.loads(surrogate.MODEL.read_text(encoding="utf-8"))


def limits(axis):
    values = table()["axes"][AXES.index(axis)]
    return values[1 if axis == "EN" else 0], values[-1]


def validate(point):
    if len(point) != 4:
        raise ValueError("Expected pressure_bar temperature_K phi field_Td")
    for axis, value, unit in zip(AXES, point, UNITS):
        low, high = limits(axis)
        if not low <= value <= high and not (axis == "EN" and value == 0):
            extra = " or 0 for off" if axis == "EN" else ""
            raise ValueError(f"{axis} must be {low:g} to {high:g} {unit}{extra}".strip())
    return tuple(point)


def describe(point):
    p, t, phi, field = point
    return f"P = {p:g} bar    T = {t:g} K    phi = {phi:g}    E/N = {field:g} Td"


@lru_cache(maxsize=1)
def experiment():
    from reactor import Experiment
    return Experiment()


def outputs(point, direct):
    if not direct:
        return surrogate.predict(table(), *point)
    result = experiment().run(*point)[:4]
    if result[0] is None:
        raise ValueError(f"No ignition within 50 ms at {describe(point)}")
    return result


def compare(point, direct=False):
    """Run a case and the matching field-off control, reusing it at 0 Td."""
    validate(point)
    result = outputs(point, direct)
    baseline = outputs((*point[:3], 0), direct) if point[3] else result
    return [(*point, *result, baseline[0]), (*point[:3], 0, *baseline, baseline[0])]


def sweep(point, axis, bounds=()):
    """Evaluate the surrogate on an increasing, inclusive, evenly spaced grid."""
    if axis not in AXES:
        raise ValueError("Choose PRES, TEMP, PHI or EN")
    index = AXES.index(axis)
    low, high = limits(axis)
    if not bounds:
        bounds = (low, high, STEPS[index])
    if len(bounds) != 3:
        raise ValueError("SWEEP axis [start stop step]")
    start, stop, step = map(float, bounds)
    if not low <= start < stop <= high:
        raise ValueError(f"{axis} sweep requires {low:g} <= start < stop <= {high:g}")
    if not math.isfinite(step) or step <= 0 or (stop-start)/step > 10000.0001:
        raise ValueError("Use a positive step and at most 10001 points")
    # Decimal arithmetic keeps 0.7 + 5 * 0.1 on the exact endpoint.
    a, b, delta = map(lambda v: Decimal(str(v)), (start, stop, step))
    count, remainder = divmod(b-a, delta)
    if remainder:
        raise ValueError("Step must divide the sweep interval evenly")
    rows = []
    for i in range(int(count) + 1):
        x = list(point)
        x[index] = float(a + i * delta)
        rows.append(compare(tuple(x))[0])
    return rows
