#!/usr/bin/env bash
# Optional WSL Ubuntu fallback without a global install. Apt verifies the packages.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .local/libs .local/apt/lists/partial
apt_options=(-o "Dir::State::lists=$PWD/.local/apt/lists" -o "Dir::Cache=$PWD/.local/apt"
             -o Acquire::Languages=none)
apt-get "${apt_options[@]}" update
cd .local/libs
packages=(libnss3 libnspr4 libasound2t64 libcups2t64 libxcomposite1 libxdamage1
          libxrandr2 libgbm1 libxkbcommon0 libxfixes3 libdrm2)
apt-get "${apt_options[@]}" download "${packages[@]}"
for file in ./*.deb; do dpkg-deb -x "$file" .; done
