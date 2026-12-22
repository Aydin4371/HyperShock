"""Start the desktop with pinned packages in the project's own virtual environment."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
OFFLINE = "You can also open HyperShock.html in your browser for the offline edition."
CHECK_PYTHON = """
import sys
if not (3, 11) <= sys.version_info[:2] <= (3, 13):
    sys.exit(1)
import tkinter, venv
"""
CHECK_LOCAL = CHECK_PYTHON + """
from pathlib import Path
if sys.prefix == sys.base_prefix or Path(sys.prefix).resolve() != Path('.venv').resolve():
    sys.exit(1)
"""
CHECK_PACKAGES = """
from importlib.metadata import version
from pathlib import Path
for line in Path('requirements.txt').read_text().splitlines():
    if line.strip() and not line.startswith('#'):
        name, pin = line.strip().split('==')
        if version(name) != pin:
            raise SystemExit(1)
"""


def probe(command, code):
    try:
        result = subprocess.run([*command, "-I", "-c", code], cwd=ROOT,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return result.returncode == 0
    except OSError:
        return False


def find_python():
    choices = [[sys.executable]]
    for version in ("3.12", "3.13", "3.11"):
        if os.name == "nt":
            choices.append(["py", "-" + version])
        choices.append(["python" + version])
    for command in choices:
        if probe(command, CHECK_PYTHON):
            return command
    raise RuntimeError("Install Python 3.11 to 3.13 with Tk and venv. "
                       "Python 3.12 from python.org is recommended.\n"
                       "On Linux check the matching python3-tk and python3-venv packages.")


def prepare():
    if ENV.exists():
        if ENV.is_symlink() or not probe([PYTHON], CHECK_LOCAL):
            raise RuntimeError("The existing .venv needs Python 3.11 to 3.13 with Tk. "
                               "Rename .venv to keep a backup, then try again.")
        if probe([PYTHON], CHECK_PACKAGES):
            return
        creator = None
    else:
        creator = find_python()

    print("HyperShock needs Cantera, NumPy, Matplotlib and their dependencies.\n"
          "Setup downloads these packages into this folder's .venv. Later starts work offline.")
    if input("Continue with setup? [y/N] ").strip().lower() not in ("y", "yes"):
        raise RuntimeError("Setup cancelled.")
    if creator:
        print("Creating the project environment...", flush=True)
        if subprocess.run([*creator, "-m", "venv", ENV], cwd=ROOT).returncode:
            raise RuntimeError("Could not create .venv. Check that this folder is writable "
                               "and Python includes venv and ensurepip.")
    print("Installing packages. This can take a few minutes...", flush=True)
    install = [PYTHON, "-m", "pip", "--require-virtualenv", "--disable-pip-version-check",
               "install", "--only-binary=:all:", "-r", "requirements.txt"]
    if subprocess.run(install, cwd=ROOT).returncode or not probe([PYTHON], CHECK_PACKAGES):
        raise RuntimeError("Setup failed. Check your internet connection and retry. "
                           "Use a 64-bit Python installation.")


def main():
    try:
        prepare()
        print("Opening HyperShock...", flush=True)
        if subprocess.run([PYTHON, "hypershock.py", "--gui"], cwd=ROOT).returncode:
            raise RuntimeError("The desktop could not open. Check the message above.")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nSetup or launch cancelled.")
    except (OSError, RuntimeError) as exc:
        print(exc)
    print(OFFLINE)
    return 1


if __name__ == "__main__":
    sys.exit(main())
