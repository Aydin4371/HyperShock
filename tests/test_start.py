"""Exercise the desktop launcher without downloads or a graphical display."""
import contextlib
import io
import unittest
from unittest.mock import patch

import start


class StartTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.log = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.exists = stack.enter_context(patch.object(start.Path, "exists", return_value=True))
        stack.enter_context(patch.object(start.Path, "is_symlink", return_value=False))
        self.answer = stack.enter_context(patch("builtins.input", return_value="yes"))
        self.probe = stack.enter_context(patch.object(start, "probe", return_value=True))
        self.run = stack.enter_context(patch.object(start.subprocess, "run"))
        self.run.return_value.returncode = 0

    def test_ready_offline(self):
        self.assertEqual(start.main(), 0)
        self.answer.assert_not_called()
        self.run.assert_called_once_with([start.PYTHON, "hypershock.py", "--gui"], cwd=start.ROOT)

    def test_new_install(self):
        self.exists.return_value = False
        self.assertEqual(start.main(), 0)
        self.answer.assert_called_once()
        create, install, launch = [call.args[0] for call in self.run.call_args_list]
        self.assertEqual(create[-3:], ["-m", "venv", start.ENV])
        self.assertEqual(install[:3], [start.PYTHON, "-m", "pip"])
        self.assertEqual(install[-2:], ["-r", "requirements.txt"])
        self.assertEqual(launch[-1], "--gui")

    def test_changed_requirements(self):
        self.probe.side_effect = [True, False, True]
        self.assertEqual(start.main(), 0)
        self.answer.assert_called_once()
        self.assertEqual(self.run.call_count, 2)
        self.assertIn("pip", self.run.call_args_list[0].args[0])

    def test_decline_leaves_folder_untouched(self):
        self.exists.return_value = False
        self.answer.return_value = ""
        self.assertEqual(start.main(), 1)
        self.run.assert_not_called()
        self.assertIn("HyperShock.html", self.log.getvalue())

    def test_no_compatible_python_or_broken_environment(self):
        self.probe.return_value = False
        for existing in (True, False):
            self.exists.return_value = existing
            self.assertEqual(start.main(), 1)
            self.assertIn("Tk", self.log.getvalue())
        self.run.assert_not_called()
        self.answer.assert_not_called()

    def test_failed_download_skips_desktop(self):
        self.probe.side_effect = [True, False]
        self.run.return_value.returncode = 1
        self.assertEqual(start.main(), 1)
        self.assertEqual(self.run.call_count, 1)
        self.assertIn("HyperShock.html", self.log.getvalue())
