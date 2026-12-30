#!/usr/bin/env bash
# Set up this project on a fresh machine. MongoDB must already be running. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -x .env/bin/python ] || python3 -m venv .env
.env/bin/pip install --quiet --default-timeout 120 -r setup/requirements.txt

# Makes the packages in src/ importable, e.g. "python -m data_fetch.stock_data".
site_packages=$(.env/bin/python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
echo "$PWD/src" > "$site_packages/project-src.pth"

claude_bin="${CLAUDE_BIN:-claude}"
if command -v "$claude_bin" >/dev/null; then
    "$claude_bin" plugin install superpowers@claude-plugins-official --scope project ||
        echo "Could not install superpowers; continuing." >&2
else
    echo "Claude Code command not found; skipped superpowers (set CLAUDE_BIN to install it)." >&2
fi

.env/bin/python setup/init_db.py
