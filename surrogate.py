"""Fit, evaluate or query the HyperShock log-linear interpolation table."""
import argparse
import csv
import itertools
import json
import math
import time
from bisect import bisect_right
from pathlib import Path


DATA = Path(__file__).resolve().parent / "data"
MODEL = DATA / "model.json"
NAMES = ("delay_us", "O_ppm", "H_ppm", "OH_ppm")


def rows(path):
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            point = tuple(float(row[key]) for key in ("pressure_bar", "temperature_K", "phi", "field_Td"))
            if any(not row[key] or not 0 < float(row[key]) < math.inf for key in NAMES):
                raise ValueError(f"Missing or invalid targets at {point}. Check ignition horizon.")
            yield point, [float(row[key]) for key in NAMES]


def fit(path):
    samples = dict(rows(path))
    axes = [sorted(set(x)) for x in zip(*samples)]
    if len(axes) != 4 or min(map(len, axes)) < 2 or len(axes[3]) < 3 or axes[3][0] != 0:
        raise ValueError("Need four axes and separate field-off and pulsed samples")
    if math.prod(map(len, axes)) != len(samples):
        raise ValueError("Incomplete training grid")
    values = [[math.log(y) for y in samples[key]] for key in itertools.product(*axes)]
    return {"axes": axes, "log_values": values}


def predict(model, p, t, phi, field):
    """Return ignition delay in µs and O, H, OH mole fractions in ppm."""
    # Compress axes into a flat row index, carrying only nonzero weights.
    terms = [(0, 1.0)]
    for dim, (x, axis) in enumerate(zip((p, t, phi, field), model["axes"])):
        if not axis[0] <= x <= axis[-1] or (dim == 3 and 0 < x < axis[1]):
            raise ValueError("Outside the model domain. Use the grid limits or 0 Td for off.")
        i = min(bisect_right(axis, x) - 1, len(axis) - 2)
        a, b = axis[i:i+2]
        if dim == 0:
            w = math.log(x / a) / math.log(b / a)
        elif dim == 1:
            w = (1 / x - 1 / a) / (1 / b - 1 / a)
        else:
            w = (x - a) / (b - a)
        terms = [(base * len(axis) + j, weight * part)
                 for base, weight in terms for j, part in ((i, 1-w), (i+1, w)) if part]
    result = [0.0] * 4
    for index, weight in terms:
        for j, log_y in enumerate(model["log_values"][index]):
            result[j] += weight * log_y
    return tuple(map(math.exp, result))


def evaluate(model, path):
    import numpy as np

    cases = list(rows(path))
    predicted = np.array([predict(model, *x) for x, _ in cases])
    actual = np.array([y for _, y in cases])
    errors = 100 * np.abs(predicted / actual - 1)
    times = []
    for _ in range(20):
        for x, _ in cases:
            start = time.perf_counter_ns()
            predict(model, *x)
            times.append((time.perf_counter_ns() - start) / 1000)
    return {
        "training_cases": len(model["log_values"]), "holdout_cases": len(cases),
        "median_abs_pct": dict(zip(NAMES, np.median(errors, axis=0))),
        "p95_abs_pct": dict(zip(NAMES, np.percentile(errors, 95, axis=0))),
        "max_abs_pct": dict(zip(NAMES, errors.max(axis=0))),
        "calls": len(times), "median_us": float(np.median(times)),
        "p95_us": float(np.percentile(times, 95)),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fit", action="store_true", help="Build table and benchmark holdout")
    cli.add_argument("--predict", type=float, nargs=4, metavar=("BAR", "K", "PHI", "TD"))
    args = cli.parse_args()
    if args.fit:
        model = fit(DATA / "grid.csv")
        stats = evaluate(model, DATA / "holdout.csv")
        MODEL.write_text(json.dumps(model, separators=(",", ":")))
        report = json.dumps(stats, indent=2)
        (DATA / "metrics.json").write_text(report + "\n")
        print(report)
    if args.predict:
        try:
            result = predict(json.loads(MODEL.read_text()), *args.predict)
        except ValueError as exc:
            cli.error(str(exc))
        print(json.dumps(dict(zip(NAMES, result)), indent=2))
    if not args.predict and not args.fit:
        cli.print_help()
