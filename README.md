# HyperShock

A starter project for exploring methane–air ignition and trying out an offline test-stand display.

## Open the demo

Open **HyperShock.html** in a modern browser. All scripts and model data are inside that file. No installation or server is needed for the demo.

1. In **Ignition model**, try the default 2 bar, 1450 K, φ = 1 mixture. At 140 Td, the table gives about 1.038 ms to ignition. The field-off control gives 1.098 ms.
2. Drag the field slider or select a point on the blue line. The dashed line shows how long the same mixture takes to ignite without the pulse. **Save case CSV** exports both predictions in microseconds.
3. Open **Model assumptions & accuracy** to see the interpolation errors.
4. Choose **Test-stand replay** and **Jump to dip**. The synthetic pressure drops below the illustrative threshold. Press **Play** to see the recovery.

This educational model has no experimental validation. The chosen fuel, pulse assumptions, and operating range are examples. Keep the prediction and replay separate from equipment control and safety decisions.

## Work on the code

Extract the ZIP and open the **HyperShock** folder in your code editor. In VS Code, use **File → Open Folder**, then **Terminal → New Terminal**. Use Python 3.12 for the tested environment. Install dependencies once with internet access.

On macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is unavailable, use the virtual environment’s Python executable in place of `python` in subsequent commands. In the original Cloud workspace the environment is already installed. Run `cd /workspace/HyperShock` and `source .venv/bin/activate`.

Run one prediction and the tests from the project folder.

```sh
python surrogate.py --predict 2 1450 1 140
python -m unittest discover -s tests -v
```

For a first edit, change the starting temperature in the `controls` array in `web/app.js` from 1450 to 1500, run `python build.py`, and refresh HyperShock.html. Edits made directly to the generated HTML disappear on rebuild.

To regenerate the dataset and fit the table, run these commands in order. They replace the bundled results. The sweep can take a few minutes.

```sh
python sweep.py --workers 2
python surrogate.py --fit
python build.py
python -m unittest discover -s tests -v
```

## Files

| Path | Purpose |
| --- | --- |
| `reactor.py` | One Cantera experiment and the ignition criterion |
| `sweep.py` | Training grid, independently sampled test cases and CSV writer |
| `surrogate.py` | Fit, benchmark and query the lookup table |
| `data/grid.csv` | 2,520 simulations, including 420 field-off controls |
| `data/holdout.csv` | 150 separate simulations, including 30 field-off controls |
| `data/model.json`, `data/metrics.json` | Log table and measured speed and errors |
| `web/` | HTML template, styles, browser predictions and synthetic replay |
| `build.py` | Generates the standalone HTML from web files and saved results |
| `tests/` | Conservation, solver, bounds and interpolation checks |

## Inputs and outputs

| Input in command order | Supported values |
| --- | --- |
| Initial absolute pressure | 1–8 bar |
| Initial gas temperature | 1250–1700 K |
| Equivalence ratio φ | 0.70–1.20. The relative mole amounts of CH₄, O₂ and N₂ are φ, 2 and 7.52. |
| Reduced electric field E/N | 80–200 Townsend during the pulse. Use 0 for the separate thermal control. 1 Td = 10⁻²¹ V m². |

The table returns the time in µs from the end of the pulse to the first 400 K rise and the O, H and OH mole fractions at that instant in ppm. These are concentration snapshots, not cumulative yields. The CSV files also report the mean electron energy in eV during the pulse and the three initial radical concentrations immediately before neutral chemistry. The off control has no electron energy value. Initial OH is zero by construction. A case without ignition by 50 ms has blank delay and ignition concentrations. Fitting stops if targets are missing.

## What the computation assumes

1. **Pulse.** Cantera 3.2 solves a two-term electron energy distribution at the initial mixture and field using its bundled `example_data/methane-plasma-pavan-2023.yaml` and default energy grid. The simplified pulse uses only direct O₂ → 2 O and CH₄ → CH₃ + H electron-impact dissociation. The assumed electron density stays at 10¹⁸ m⁻³ for 10 ns. Each parent loses a fraction `1 − exp(−k nₑ Δt)` with rates frozen during the pulse. Mass density and gas temperature stay fixed. The pulse neglects electron growth, ion chemistry, excited-state pathways, gas heating, and a self-consistent discharge energy balance.
2. **Ignition.** A closed, adiabatic, constant-volume Cantera reactor evolves the neutral mixture with GRI-Mech 3.0. The solver interpolates the temperature crossing between adaptive steps. The control skips the pulse and starts with the original mixture.
3. **Fast lookup.** Multilinear interpolation operates on log outputs using log pressure, inverse temperature, φ and field. The model refuses extrapolation and fields between 0 and 80 Td. Predictions depend on the prescribed pulse assumptions. Changing those assumptions requires a new sweep. Keep the UI ranges and test cases synchronized with any changes to the grid.
4. **Verification.** The bundled run measured about 0.13% median absolute percentage error in delay on 150 held-out solver cases. Median Python lookup time was about 10 µs over 3,000 warm calls, excluding model loading, browser rendering and solver time. See `data/metrics.json` for all outputs. This comparison checks interpolation only. The underlying physical model could have much larger errors.

## Synthetic replay

The replay represents 12 seconds of generated pressure samples at 20 Hz. Each frame includes a separate illustrative voltage and current trace over a 40 ns window. Trapezoidal integration of V × I at 0.25 ns spacing gives electrical energy in µJ per pulse. The fraction deposited in the gas is unknown. The warning uses an arbitrary 2 bar threshold to demonstrate the interface. No sensor data, hardware connection or ignition prediction drives the replay.

## References and next validation step

- [Cantera plasma API](https://cantera.org/3.2/python/thermo.html) and [Pavan methane mechanism](https://github.com/Cantera/cantera/blob/v3.2.0/data/example_data/methane-plasma-pavan-2023.yaml). The mechanism file lists the underlying references.
- [ChemPlasKin](https://github.com/ShaoX96/ChemPlasKin/tree/c8a0153561ecbe26177dd4f905a87356fd77af06) is a separate coupled solver. An optional reference checkout is in `/workspace/references/ChemPlasKin` on the Cloud computer, outside this package. HyperShock runs entirely with Cantera and NumPy.
- [PACMIND-SA](https://doi.org/10.1016/j.combustflame.2025.114528) estimates how discharge energy splits among chemical, thermal and vibrational channels for ammonia–hydrogen–air. Those published errors do not apply to this methane model.

For a physical benchmark, first match the fuel, temperature, pressure, pulse description and ignition definition of a published experiment. Compare its thermal and pulsed cases separately with the solver before assessing how accurately a lookup table reproduces the solver.
