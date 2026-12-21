"""Exercise the CLI as both a command interpreter and a standalone program."""
import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

import cases
import hypershock as hs

MAIN = Path(hs.__file__).resolve()


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.session = hs.Session()
        self.out = io.StringIO()
        printer = redirect_stdout(self.out)
        printer.__enter__()
        self.addCleanup(printer.__exit__, None, None, None)

    def command(self, line):
        return self.session.execute(hs.parse(line))

    def cli(self, *args, stdin=None, packages=False):
        return subprocess.run([sys.executable, *([] if packages else ["-S"]), MAIN, *args],
                              input=stdin, text=True, capture_output=True, cwd=self.root,
                              env=dict(os.environ, MPLBACKEND="Agg"), timeout=30)

    def test_console_without_dependencies(self):
        cli = self.cli("run", "2", "1450", "1", "140")
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("1038.2160", cli.stdout)
        self.assertIn("1098.0125", cli.stdout)
        self.assertNotIn("HS>", cli.stdout)
        self.assertEqual(self.cli("solve").returncode, 2)
        self.assertIn("requirements.txt", self.cli("plot").stderr)

    def test_stdin_and_quit(self):
        cli = self.cli(stdin="# comment\nTEMP 1350\nEN 0\nrun\nq\ninvalid\n")
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("T = 1350 K", cli.stdout)
        self.assertIn("+0.000%", cli.stdout)

    def test_file_reports_bad_line(self):
        path = self.root / "bad.hs"
        path.write_text("RUN\nEN 60\nWRITE unintended.csv\n")
        cli = self.cli("-f", path)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("bad.hs:2", cli.stderr)
        self.assertFalse((self.root / "unintended.csv").exists())

    def test_case_round_trip(self):
        path = self.root / "my case.hs"
        self.command("cASe 2.5 1510 1.07 110 # run this later")
        self.command(f'SAVE "{path}"')
        self.command("RESET")
        self.command(f'LOAD "{path}"')
        self.assertEqual(self.session.point, (2.5, 1510, 1.07, 110))
        path.write_text("EN 184\nRUN\n")
        with self.assertRaises(ValueError):
            self.command(f'LOAD "{path}"')
        self.assertEqual(self.session.point, (2.5, 1510, 1.07, 110))

    def test_invalid_commands_do_not_change_case(self):
        self.command("RUN")
        original = self.session.rows
        for command in ["EN nan", "EN 75", "TEMP inf", "CASE 4 1450 1", "bad",
                        "sweep PHI 0.7 1.2 0", "sweep PHI 0.7 1.2 0.3", "SWEEP EN 0 200 10",
                        "SWEEP TEMP 1250 1700 0.0001", "SAVE notes.py", "WRITE data.txt"]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                self.command(command)
            self.assertEqual(self.session.point, cases.DEFAULT)
            self.assertIs(self.session.rows, original)
        self.command("TEMP 1500")
        with self.assertRaises(ValueError):
            self.command(f'WRITE "{self.root / "stale.csv"}"')

    def test_direct_and_table(self):
        self.command("SOLVE 3.5 1522 0.95 122")
        actual = self.session.rows
        self.command("run")
        for observed, pred in zip(actual, self.session.rows):
            for direct, approx in zip(observed[4:], pred[4:]):
                self.assertLess(abs(approx / direct - 1), 0.01)

    def test_sweep_ranges_and_export(self):
        for i, axis in enumerate(cases.AXES):
            rows = cases.sweep(cases.DEFAULT, axis)
            self.assertEqual((rows[0][i], rows[-1][i]), cases.limits(axis))
            for row in rows:
                self.assertEqual(row[-1], cases.outputs((*row[:3], 0), False)[0])
        cli = self.cli("-c", "sweep PHI 0.7 1.2 0.1", "-c", 'write "phi sweep.csv"')
        self.assertEqual(cli.returncode, 0, cli.stderr)
        with (self.root / "phi sweep.csv").open() as f:
            self.assertEqual([float(x["phi"]) for x in csv.DictReader(f)], [.7,.8,.9,1,1.1,1.2])

    def test_replay_export(self):
        cli = self.cli(stdin="REPLAY 8\nWRITE p.csv\nWAVE v.csv\n")
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("Simulated flameout warning", cli.stdout)
        self.assertEqual(len((self.root / "p.csv").read_text().splitlines()), 242)
        self.assertEqual(len((self.root / "v.csv").read_text().splitlines()), 162)

    def test_plot_files_and_headless_fallback(self):
        cli = self.cli(stdin="plot\nsweep temp 1300 1700 20\nplot chart.pdf\nreplay 8\nplot pulse.svg\n"
                             "plot EN field.png\nwrite selected.csv\n",
                       packages=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        with (self.root / "selected.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([float(r["field_Td"]) for r in rows], list(range(80, 201, 5)))
        self.assertTrue(all(r["method"] == "TABLE" for r in rows))
        for name, signature in [("output/en.png", b"\x89PNG"), ("chart.pdf", b"%PDF"), ("pulse.svg", b"<svg")]:
            self.assertIn(signature, (self.root / name).read_bytes()[:500])
