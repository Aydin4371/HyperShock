"""A one-way, two-channel pulse approximation followed by neutral kinetics."""
from math import expm1, isfinite

import cantera as ct

PLASMA = "example_data/methane-plasma-pavan-2023.yaml"
PULSE_S = 10e-9
ELECTRONS_M3 = 1e18  # imposed, constant during the pulse, zero in the control
RISE_K = 400
LIMIT_S = 0.05
INPUTS = ("pressure_bar", "temperature_K", "phi", "field_Td")
TARGETS = ("delay_us", "O_ppm", "H_ppm", "OH_ppm")


class Experiment:
    """Reuse mechanism data within a worker. Each run resets the mixture."""

    def __init__(self):
        self.neutral = ct.Solution("gri30.yaml")
        self.plasma = ct.Solution(PLASMA)
        equations = self.plasma.reaction_equations()
        self.o2 = [i for i, eq in enumerate(equations) if eq == "O2 + e => 2 O + e"]
        self.ch4 = [i for i, eq in enumerate(equations) if eq == "CH4 + e => CH3 + H + e"]
        if len(self.o2) != 3 or len(self.ch4) != 1:
            raise RuntimeError("Unexpected electron-impact mechanism. Check Cantera version.")
        self.radicals = [self.neutral.species_index(s) for s in ("O", "H", "OH")]

    def prepare(self, pressure_bar, temperature_K, phi, field_Td):
        """Set post-pulse T, density and composition. Return mean electron energy in eV."""
        if (not all(map(isfinite, (pressure_bar, temperature_K, phi, field_Td)))
                or min(pressure_bar, temperature_K, phi) <= 0 or field_Td < 0):
            raise ValueError("Invalid reactor inputs")
        mix = {"CH4": phi, "O2": 2.0, "N2": 7.52}
        gas = self.neutral
        gas.TPX = temperature_K, pressure_bar * 1e5, mix
        if field_Td == 0:
            return None

        plasma = self.plasma
        plasma.TPX = gas.T, gas.P, mix
        plasma.reduced_electric_field = field_Td * 1e-21  # Townsend to V m²
        plasma.update_electron_energy_distribution()
        energy = plasma.mean_electron_energy
        # Cantera bimolecular rates are in m³/(kmol s). Convert to m³/(particle s).
        k = plasma.forward_rate_constants / ct.avogadro
        rates = [k[self.o2].sum(), k[self.ch4].sum()]
        if not (0 < energy < 40 and all(0 < rate < 1e-12 for rate in rates)):
            raise ArithmeticError("Invalid electron solution")
        # First-order depletion at prescribed electron density and frozen EEDF.
        oxygen, methane = [-n * expm1(-rate * ELECTRONS_M3 * PULSE_S)
                           for n, rate in zip((2.0, phi), rates)]
        mix.update(O2=2.0-oxygen, O=2*oxygen, CH4=phi-methane, CH3=methane, H=methane)
        gas.TDX = temperature_K, gas.density, mix
        return energy

    def run(self, pressure_bar, temperature_K, phi, field_Td):
        """Interpolate the first +400 K crossing between CVODE steps."""
        energy = self.prepare(pressure_bar, temperature_K, phi, field_Td)
        gas = self.neutral
        initial = gas.X[self.radicals] * 1e6
        reactor = ct.IdealGasReactor(gas, clone=False)
        net = ct.ReactorNet([reactor])
        threshold = temperature_K + RISE_K
        t = 0.0
        # Use the reactor state vector for both sides of the crossing.
        while t < LIMIT_S:
            t0, T0 = t, reactor.T
            y0 = reactor.get_state()
            t = net.step()
            if reactor.T >= threshold:
                frac = (threshold - T0) / (reactor.T - T0)
                delay = t0 + frac * (t - t0)
                if delay > LIMIT_S:
                    break
                state = y0 + frac * (reactor.get_state() - y0)
                # IdealGasReactor stores mass fractions starting at component 3.
                moles = state[3:] / gas.molecular_weights
                ppm = moles[self.radicals] / moles.sum() * 1e6
                return (delay * 1e6, *ppm, energy, *initial)
        return (None, None, None, None, energy, *initial)
