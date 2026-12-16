# Source in bash from infrastructure/. All paths below are WSL paths.
infra="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PLAYWRIGHT_BROWSERS_PATH="$infra/.local/browsers"
export PYTHONDONTWRITEBYTECODE=1
# WSL DrvFS cannot truncate pytest's unlinked file descriptors. Use Linux
# anonymous temporary files during tests, keeping reports in .local.
unset TMPDIR
export LD_LIBRARY_PATH="$infra/.local/libs/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
source "$infra/.local/venv/bin/activate"
if [[ ! -S /var/run/docker.sock ]] && command -v docker.exe >/dev/null; then
    export PATH="$infra/bin:$PATH"
fi
