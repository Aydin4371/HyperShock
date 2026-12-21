import io
import math
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import replay


class ReplayTests(unittest.TestCase):
    def test_reference_frames(self):
        # Full-precision results from the original synthetic browser replay.
        for t, pressure, energy, alert in [
            (0, 3.1499999999994253, 353.43954196662645, False),
            (8, 1.2851421126663662, 98.51968552625395, True),
            (12, 2.980732311589579, 317.0896795832582, False),
        ]:
            frame = replay.sample(t)
            self.assertEqual(frame.seconds, t)
            self.assertAlmostEqual(frame.pressure_bar, pressure)
            self.assertAlmostEqual(frame.energy_uj, energy)
            self.assertIs(frame.warning, alert)

    def test_all_frames_and_warning_window(self):
        frames = list(replay.frames())
        self.assertEqual([f.seconds for f in frames], [i / 20 for i in range(241)])
        self.assertEqual([f.seconds for f in frames if f.warning],
                         [i / 20 for i in range(147, 195)])
        for f in frames:
            self.assertEqual(f.warning, f.pressure_bar < 2)
            self.assertGreater(f.energy_uj, 0)

    def test_waveform_and_integral(self):
        ns, kv, amps = replay.waveform(8)
        self.assertEqual(ns, [i / 4 for i in range(161)])
        self.assertEqual(len(kv), len(ns))
        self.assertEqual(len(amps), len(ns))
        self.assertAlmostEqual(kv[56], 6.492778717511093)
        self.assertAlmostEqual(amps[70], 2.604304375154478)
        power = [v * a for v, a in zip(kv, amps)]
        energy = 0.25 * (sum(power) - 0.5 * (power[0] + power[-1]))
        self.assertAlmostEqual(energy, replay.sample(8).energy_uj)

    def test_nearest_frame_and_limits(self):
        for read in (replay.sample, replay.waveform):
            for t, rounded in [(0.024, 0), (0.025, 0.05), (7.99, 8), (11.99, 12)]:
                self.assertEqual(read(t), read(rounded))
            for t in (-0.001, 12.001, math.inf, -math.inf, math.nan):
                with self.assertRaises(ValueError):
                    read(t)
        for speed in (-1, 0, math.inf, -math.inf, math.nan):
            with self.assertRaises(ValueError):
                replay.play(speed)

    def test_play_and_interrupt(self):
        output = io.StringIO()
        with redirect_stdout(output), patch("replay.time.monotonic", return_value=0):
            with patch("replay.time.sleep") as sleep:
                replay.play(speed=2)
                sleep.assert_called_with(6)
            with patch("replay.time.sleep", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    replay.play()
        self.assertIn("Simulated flameout warning", output.getvalue())
        self.assertIn("12.00 s", output.getvalue())


if __name__ == "__main__":
    unittest.main()
