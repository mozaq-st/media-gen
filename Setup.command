#!/bin/sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 tools/setup_server.py; fi
echo "Python 3 is not installed. Get it from https://www.python.org/downloads/"
