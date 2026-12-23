#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
if ! command -v python3 >/dev/null; then
 echo "Install Python on Arch with sudo pacman -Syu --needed python"
 exit 1
fi
exec python3 glass.py "$@"
