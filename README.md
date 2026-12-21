# HyperShock

An interactive desktop and command-line workbench for methane–air ignition. Compare a simplified plasma pulse with a thermal control, sweep an input, and open a plot when needed. The included test-stand replay uses synthetic data.

**For exploration only.** The model has no experimental validation. Keep it separate from equipment control and safety decisions.

## Start on your computer

Install [Python 3.12](https://www.python.org/downloads/) if needed. Unzip the project or clone the repository. Open a terminal in the folder containing `hypershock.py` and `requirements.txt`. On Windows, right-click in the extracted folder and choose **Open in Terminal**. On macOS, type `cd ` in Terminal, drag the project folder into the terminal window, then press Return.

For a quick check without third-party packages, run `py -3.12 hypershock.py run` on Windows or `python3 hypershock.py run` on macOS or Linux. Expect about **1038.216 µs** for the selected case and **1098.013 µs** for the thermal control.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\hs.cmd --gui
```

### macOS or Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
chmod +x hs HyperShock.command
./hs --gui
```

The first install needs internet access. Subsequent runs work offline. For the desktop, double-click **HyperShock.cmd** on Windows or **HyperShock.command** on macOS, or repeat the last command above. For the terminal with a separate graphics window, run `.\hs.cmd` on Windows or `./hs` on macOS and Linux. The launchers use the project's Python environment automatically. No activation or administrator privileges are needed. To run without a launcher, use the same Python executable used to install the packages followed by `hypershock.py`.

## Desktop controls

Edit the four inputs on the left, then press **Run** (F5) for the lookup table or **Solve** (F6) for the Cantera reactor pair. The selected case and its field-off control appear side by side. Graphs always use the lookup table, including when the case values come from Cantera. The dotted vertical line marks the selected input when it falls inside the plotted range.

- Choose **PRES**, **TEMP**, **PHI** or **EN** to change the sweep axis. Click in a graph to evaluate a case at that horizontal position. Disable pan and zoom first.
- Use the toolbar to zoom, pan, return home or save a figure. The **File** menu saves conditions and exports data.
- Click **Jump to dip** to inspect a synthetic warning, or **Play** for the full replay. Click the pressure trace to seek. Press Esc to stop and **Run** to return to the ignition model.
- Press Ctrl+L to focus the command line, Up or Down for command history and F1 for the command reference. Commands and buttons share one session.

## First session

Type each line after the `HS>` prompt. Commands are case insensitive. The first two commands compare a fast interpolation with the Cantera reactor at the same conditions.

```text
RUN
SOLVE
TEMP 1500
SWEEP EN 80 200 10
PLOT
WRITE output/field.csv
PLOT output/field.pdf
REPLAY 8
PLOT
Q
```

**PLOT** draws in the desktop pane. In an interactive terminal it opens a separate window and returns you to the prompt. Subsequent commands refresh the visible window. Close the window to stop automatic refreshes, then type PLOT to reopen it. A one-shot plot command waits until you close the window. Supplying a filename saves the figure directly. Without an interactive display, HyperShock writes a PNG in `output/`. To enable windows on Linux, install the matching Tk package for your Python version, such as `python3-tk` on Debian, and run from a graphical desktop. Check that `MPLBACKEND` is not set to `Agg`.

## Command reference

| At the prompt | What happens |
| --- | --- |
| `?`, `SHOW`, `RESET`, `Q` | Show commands, inspect the case, restore defaults, or quit. Ctrl+C interrupts the current operation. |
| `PRES 2`, `TEMP 1450`, `PHI 1`, `EN 140` | Set one condition at a time. |
| `CASE 2 1450 1 140` | Set all four values together. |
| `RUN`, `SOLVE` | Compare the selected case with its field-off control using the table or Cantera. Each command also accepts four inputs in CASE order. |
| `SAVE output/mine.hs`, `LOAD output/mine.hs` | Save or restore all four conditions. LOAD accepts condition settings only. |
| `SWEEP TEMP 1250 1700 25` | Evaluate the table from start through stop in equal increments. Omit all three numbers for the default range. Select PRES, TEMP, PHI or EN. |
| `PLOT`, `PLOT PRES`, `PLOT output/figure.svg` | Plot the active sweep or replay, or choose a new sweep axis. The last sweep axis is remembered and starts at E/N. Supported formats are PNG, PDF and SVG. |
| `WRITE output/values.csv` | Write the latest case pair, sweep or full replay. A new sweep plot selects its data for WRITE. To export a single case, use WRITE immediately after RUN or SOLVE. Changing inputs clears previous results. |
| `PLAY 2`, `REPLAY 8`, `WAVE output/pulse.csv` | Play at twice normal speed, inspect the frame at 8 seconds, or save the selected pulse waveform. |
| `CHECK` | Show the recorded interpolation accuracy and speed. |

Type `SWEEP EN 80 200 10` for 13 field values. The step must divide the interval evenly. The thermal control at zero is reported separately. CSV output includes the field-off delay and method for each ignition calculation. Output commands replace files of the same name. Use `output/` for local results. Quote paths containing spaces.

## Scripts and one-shot commands

Use the command line outside the `HS>` prompt. On Windows replace `./hs` with `.\hs.cmd`.

```sh
./hs run 2 1450 1 140
./hs plot temp output/temperature.png
./hs -c "TEMP 1500" -c "RUN" -c "WRITE output/case.csv"
./hs -f examples/field.hs
./hs -f examples/replay.hs
```

Command files use one command per line. Lines can contain comments starting with `#`. Scripts and piped commands stop at the first error and return a nonzero exit status. All relative paths use the working directory. The examples assume you start in the project folder.

## Development and reproducibility

The simulation, sweep, fitting and tests also run directly from the terminal. For the commands below, use your virtual environment's Python in place of `python`. The first two commands replace the bundled grid, holdout, lookup table and metrics. They are optional. Restart any open HyperShock session to reload the new table.

```sh
python sweep.py --workers 2
python surrogate.py --fit
python -m unittest discover -s tests -v
```

| Source | Purpose |
| --- | --- |
| `hypershock.py`, `cases.py` | Input files, command interpreter, case comparison and sweeps |
| `reactor.py` | Neutral reactor and two-channel pulse calculation |
| `sweep.py`, `surrogate.py` | Generate simulations and fit the interpolation table |
| `desktop.py`, `liveplot.py` | Desktop console and separate terminal graphics window |
| `plots.py`, `replay.py` | Matplotlib figures and synthetic signals |
| `data/` | 2,520 training simulations, 150 holdouts, model and metrics |
| `examples/`, `tests/` | Reusable cases, command files and regression tests |

## Inputs and outputs

| Input in command order | Supported values |
| --- | --- |
| Initial absolute pressure | 1–8 bar |
| Initial gas temperature | 1250–1700 K |
| Equivalence ratio φ | 0.70–1.20. The relative mole amounts of CH₄, O₂ and N₂ are φ, 2 and 7.52. |
| Reduced electric field E/N | 80–200 Townsend during the pulse. Use 0 for the separate thermal control. 1 Td = 10⁻²¹ V m². |

The table returns the time in µs from the end of the pulse to the first 400 K rise and the O, H and OH mole fractions at that instant in ppm. These concentrations describe the gas at ignition. The training and holdout CSV files also report the mean electron energy in eV during the pulse and the three initial radical concentrations immediately before neutral chemistry. The off control has no electron energy value. Initial OH is zero by construction. A case without ignition by 50 ms has blank delay and ignition concentrations. Fitting stops if targets are missing.

## What the computation assumes

1. **Pulse.** Cantera 3.2 solves a two-term electron energy distribution at the initial mixture and field using its bundled `example_data/methane-plasma-pavan-2023.yaml` and default energy grid. The simplified pulse uses only direct O₂ → 2 O and CH₄ → CH₃ + H electron-impact dissociation. The assumed electron density stays at 10¹⁸ m⁻³ for 10 ns. Each parent loses a fraction `1 − exp(−k nₑ Δt)` with rates frozen during the pulse. Mass density and gas temperature stay fixed. The pulse neglects electron growth, ion chemistry, excited-state pathways, gas heating, and a self-consistent discharge energy balance.
2. **Ignition.** A closed, adiabatic, constant-volume Cantera reactor evolves the neutral mixture with GRI-Mech 3.0. The solver interpolates the temperature crossing between adaptive steps. The control skips the pulse and starts with the original mixture.
3. **Fast lookup.** Multilinear interpolation operates on log outputs using log pressure, inverse temperature, φ and field. The model refuses extrapolation and fields between 0 and 80 Td. Predictions depend on the prescribed pulse assumptions. Changing those assumptions requires a new sweep. Keep the UI ranges and test cases synchronized with any changes to the grid.
4. **Verification.** The bundled run measured about 0.13% median absolute percentage error in delay on 150 held-out solver cases. Median Python lookup time was about 10 µs over 3,000 warm calls, excluding model loading, plotting and solver time. See `data/metrics.json` for all outputs. This comparison checks interpolation only. The underlying physical model could have much larger errors.

## Synthetic replay

The replay represents 12 seconds of generated pressure samples at 20 Hz. Each frame includes a separate illustrative voltage and current trace over a 40 ns window. Trapezoidal integration of V × I at 0.25 ns spacing gives electrical energy in µJ per pulse. The fraction deposited in the gas is unknown. The warning uses an arbitrary 2 bar threshold to demonstrate the interface. No sensor data, hardware connection or ignition prediction drives the replay.

## References and next validation step

- [Cantera plasma API](https://cantera.org/3.2/python/thermo.html) and [Pavan methane mechanism](https://github.com/Cantera/cantera/blob/v3.2.0/data/example_data/methane-plasma-pavan-2023.yaml). The mechanism file lists the underlying references.
- [ChemPlasKin](https://github.com/ShaoX96/ChemPlasKin/tree/c8a0153561ecbe26177dd4f905a87356fd77af06) is a separate coupled solver. HyperShock uses the Cantera mechanisms directly.
- [PACMIND-SA](https://doi.org/10.1016/j.combustflame.2025.114528) estimates how discharge energy splits among chemical, thermal and vibrational channels for ammonia–hydrogen–air. Those published errors do not apply to this methane model.

For a physical benchmark, first match the fuel, temperature, pressure, pulse description and ignition definition of a published experiment. Compare its thermal and pulsed cases separately with the solver before assessing how accurately a lookup table reproduces the solver.
