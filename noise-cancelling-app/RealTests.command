#!/bin/sh
# Double-click on the main Mac for the one sitting of real tests: docs/real-tests.md.
cd "$(dirname "$0")" || exit 1
git pull --ff-only --quiet || echo "could not update the code, so running what is here"
./.venv/bin/pip install --quiet -r requirements.txt -r requirements-camera.txt -r requirements-hosted.txt ||
    echo "could not install the requirements, so going on with what is installed"
exec ./.venv/bin/python scripts/real_tests.py "$@"
