"""Build a portable Windows x64 archive on Linux with uv, Zig and pip."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = "cpython-3.12.16-windows-x86_64-none"
APP = ("cases.py", "desktop.py", "hypershock.py", "liveplot.py", "plots.py",
       "reactor.py", "replay.py", "surrogate.py")
OUTPUT = ROOT / "output"
ZIP = OUTPUT / "HyperShock-Windows-x64.zip"


def run(*args):
    subprocess.run(args, check=True, cwd=ROOT)


def assemble(tmp):
    out = tmp / "HyperShock"
    out.mkdir()
    run("uv", "python", "install", "--no-bin", "--no-registry", "--install-dir", tmp / "uv", RUNTIME)
    src = tmp / "uv" / RUNTIME
    runtime = out / "runtime"
    # Exclude host symlinks, development tools and pip. Keep Python and dependency licenses.
    runtime.mkdir()
    for pattern in ("*.dll", "*.exe", "*.txt", "BUILD"):
        for file in src.glob(pattern):
            shutil.copy2(file, runtime)
    for name in ("Lib", "DLLs", "tcl"):
        shutil.copytree(src / name, runtime / name,
                        ignore=shutil.ignore_patterns("__pycache__", "site-packages", "ensurepip"))
    target = runtime / "Lib" / "site-packages"
    run(sys.executable, "-m", "pip", "install", "--no-compile", "--require-hashes",
        "--platform", "win_amd64", "--python-version", "3.12", "--implementation", "cp",
        "--abi", "cp312", "--only-binary=:all:", "--target", target, "-r", HERE / "wheels.txt")

    zig = Path(shutil.which("zig") or "zig").resolve()
    run(zig, "cc", "-target", "x86_64-windows-gnu", "-O2", "-s",
        "-Wl,--subsystem,windows", "-municode", HERE / "launcher.c", "-luser32", "-o", out / "HyperShock.exe")
    shutil.copyfile(zig.parent / "lib/libc/mingw/COPYING", runtime / "MinGW-license.txt")
    shutil.copyfile(zig.parent / "LICENSE", runtime / "Zig-license.txt")

    app = out / "app"
    app.mkdir()
    for name in APP:
        shutil.copyfile(ROOT / name, app / name)
    shutil.copytree(ROOT / "data", app / "data", ignore=shutil.ignore_patterns("*.tmp"))
    shutil.copytree(ROOT / "examples", out / "examples")
    for name in ("Start here.txt", "hs.cmd"):
        (out / name).write_text((HERE / name).read_text(), newline="\r\n")
    run(sys.executable, "tools/preview.py")
    shutil.copyfile(ROOT / "HyperShock.html", out / "HyperShock.html")
    for name in ("python.exe", "pythonw.exe", "Lib/site-packages/cantera", "DLLs/_tkinter.pyd",
                 "tcl/tk8.6/tk.tcl"):
        if not (runtime / name).exists():
            raise RuntimeError(f"Runtime is missing {name}")
    return out


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as work:
        package = assemble(Path(work))
        trial = Path(work) / "release.zip"
        with ZipFile(trial, "w", ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(package.rglob("*")):
                if not path.is_file() or path.is_symlink():
                    continue
                if "bin" in path.relative_to(package).parts or path.name == "direct_url.json":
                    continue
                archive.write(path, path.relative_to(package.parent))
        with ZipFile(trial) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("Archive integrity check failed")
        os.replace(trial, ZIP)
        print(f"Built {ZIP}")
