# Building the Windows ZIP

These steps are for maintainers. The Windows package already includes its runtime and supports offline use.

Use a Linux x64 builder with Python 3.12, pip, uv with the CPython 3.12.16 downloads, and the Zig 0.13.0 distribution on PATH. Run `python tools/windows/build.py` at the repository root. The script downloads the Windows build of CPython via uv, uses the pinned wheel hashes in `wheels.txt`, compiles the launcher, and writes `output/HyperShock-Windows-x64.zip`.

Before distribution, extract the ZIP to a new folder. Start HyperShock.exe, check the example, try Run and Solve, export a CSV and open a plot. Test the terminal separately with `hs.cmd run`. Check the runtime and wheel licenses under `runtime`, including each package's metadata. This build script does not sign the launcher.
