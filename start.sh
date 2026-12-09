#!/usr/bin/env sh
# Start the web version. Installs the web packages first, because the
# repository's requirements.txt installs nothing for the desktop app.
set -e

if [ -x /opt/venv/bin/python ]; then
  PY=/opt/venv/bin/python
else
  PY=$(command -v python3 || command -v python)
fi

if ! "$PY" -c "import fastapi, uvicorn" 2>/dev/null; then
  "$PY" -m pip install -q --disable-pip-version-check -r requirements-web.txt \
    || "$PY" -m pip install -q --disable-pip-version-check --break-system-packages -r requirements-web.txt
fi

exec "$PY" -m uvicorn web.app:app --host 0.0.0.0 --port "${PORT:-8000}"
