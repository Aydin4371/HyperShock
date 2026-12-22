#!/bin/sh
cd "$(dirname "$0")" || exit 1
for python in .venv/bin/python python3.12 python3.13 python3.11 python3; do
    if "$python" -V >/dev/null 2>&1; then
        "$python" start.py && exit 0
        exit 1
    fi
done
echo 'Install Python 3.12 with Tk from https://www.python.org/downloads/'
echo 'Or open HyperShock.html in your browser for the offline edition.'
exit 1
