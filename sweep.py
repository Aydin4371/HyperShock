"""Run the training grid and a separate random set for testing interpolation."""
import argparse
import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from reactor import Experiment, INPUTS, TARGETS

DATA = Path(__file__).resolve().parent / "data"
AXES = [
    [1, 1.4, 2, 2.8, 4, 5.6, 8],
    list(range(1250, 1701, 50)),
    [0.7, 0.8, 0.9, 1, 1.1, 1.2],
    [0, 80, 110, 140, 170, 200],
]
COLUMNS = (*INPUTS, *TARGETS, "mean_eV", "initial_O_ppm", "initial_H_ppm", "initial_OH_ppm")


def holdout(n=150):
    rng = np.random.default_rng(42)
    for i in range(n):
        p, t, phi, field = [rng.uniform(a[0], a[-1]) for a in AXES[:3] + [AXES[3][1:]]]
        yield p, t, phi, (field if i % 5 else 0)


def initialize():
    global experiment
    experiment = Experiment()


def run_case(point):
    return (*point, *experiment.run(*point))


def write_cases(pool, cases, path):
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        for n, row in enumerate(pool.map(run_case, cases, chunksize=6), 1):
            writer.writerow(row)
            if n % 200 == 0:
                f.flush()
                print(path.name, n, flush=True)
    temporary.replace(path)
    print(f"Wrote {n} rows to {path}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    with ProcessPoolExecutor(args.workers, initializer=initialize) as pool:
        write_cases(pool, itertools.product(*AXES), DATA / "grid.csv")
        write_cases(pool, holdout(), DATA / "holdout.csv")
