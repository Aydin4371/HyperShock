#!/bin/sh
# Keep the caller's working directory for relative batch and export paths.
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd) || exit 1
if [ -x "$base/.venv/bin/python" ]; then
    exec "$base/.venv/bin/python" "$base/hypershock.py" "$@"
fi
exec python3 "$base/hypershock.py" "$@"
