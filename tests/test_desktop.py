"""Run with a display or xvfb-run. Skip cleanly on headless machines."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cases
import hypershock


class DesktopTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
            from desktop import Workbench
        except ImportError as exc:
            self.skipTest(str(exc))
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.app = Workbench(self.root, hypershock.Session())
        self.root.update()
        self.figure = self.app.figure

    def assert_fields(self, expected):
        self.assertEqual(self.app.session.point, expected)
        self.assertEqual(tuple(float(self.app.fields[k].get()) for k in cases.AXES), expected)

    def assert_panels(self):
        self.root.update()
        self.assertIs(self.app.figure, self.figure)
        self.assertEqual(len(self.figure.axes), 2)
        for ax in self.figure.axes:
            self.assertGreater(len(ax.lines), 0)

    def test_command_entry_and_form(self):
        self.app.command("CASE 3 1500 0.9 170")
        self.assert_fields((3, 1500, 0.9, 170))
        self.app.command("EN 30")  # Outside the pulsed range
        self.assert_fields((3, 1500, 0.9, 170))
        entry = self.app.entry
        entry.focus_force()
        self.root.update()
        entry.delete(0, "end")
        entry.insert(0, "TEMP 1550")
        entry.event_generate("<Return>")
        self.root.update()
        self.assert_fields((3, 1550, 0.9, 170))
        self.app.fields["PRES"].set("4")
        self.app.run()
        self.assert_fields((4, 1550, 0.9, 170))
        self.assertEqual(self.app.session.rows[0][:4], self.app.session.point)
        self.assert_panels()

    def test_sweep_export_and_replay(self):
        self.app.command("SWEEP EN 80 200 30")
        self.assert_panels()
        expected = [80, 110, 140, 170, 200]
        self.assertEqual(list(self.figure.axes[0].lines[0].get_xdata()), expected)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "field sweep.csv"
            self.app.command(f'WRITE "{path}"')
            with path.open(newline="") as f:
                self.assertEqual([float(row["field_Td"]) for row in csv.DictReader(f)], expected)
        self.app.command("REPLAY 8")
        self.assertEqual(self.app.session.seconds, 8)
        self.assert_panels()
        self.assertIn("Pressure", self.figure.axes[0].get_ylabel())
        self.assertIn("ns", self.figure.axes[1].get_xlabel())
        self.app.command("SWEEP TEMP")
        self.assert_panels()
        self.assertIn("temperature", self.figure.axes[1].get_xlabel().lower())
