#!/usr/bin/env bash
# Every readability check CI runs. Usage: tools/lint.sh
set -uo pipefail
cd "$(dirname "$0")/.."
bin=""
[ -x .venv/bin/ruff ] && bin=".venv/bin/"
python=python3
[ -x .venv/bin/python ] && python=.venv/bin/python
status=0
"${bin}ruff" check . || status=1
"${bin}complexipy" --failed || status=1
"$python" tools/check_file_length.py || status=1
exit $status
