#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS="-p no:cacheprovider"
export PIP_CACHE_DIR="$PWD/.local/pip-cache" PLAYWRIGHT_BROWSERS_PATH="$PWD/.local/browsers"
export TMPDIR="$PWD/.local/tmp"
mkdir -p "$TMPDIR"
python3 -c 'import sys; assert sys.version_info >= (3, 12), "Need Python 3.12+"'
python3 bootstrap.py
if [[ ! -f .local/venv/bin/activate ]]; then
    python3 -m venv --copies .local/venv
fi
source ./env.sh
cd .local/starfield-buildathon-2026
python -m pip install --disable-pip-version-check -r harness/requirements.txt
python -m pip check
python -m harness --help
python -m playwright install chromium
python - <<'PY'
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<title>Toy readiness</title>")
    assert page.title() == "Toy readiness"
    print("Chromium", browser.version, "launch and DOM OK")
    browser.close()
PY
git --version
docker version --format '{{.Server.Os}} {{.Server.Version}}'
