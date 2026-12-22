#!/usr/bin/env bash
set -euo pipefail

command -v btrfs >/dev/null || { echo "The btrfs command is missing." >&2; exit 1; }
[[ $(findmnt -n -T "$HOME" -o FSTYPE) == btrfs ]] || {
    echo "The home directory is not on Btrfs." >&2
    exit 1
}

# Recent versions of btrfs-progs allow setting the level with -L.
# On older versions, the default ZSTD level is 3 unless the mount options override it.
level=()
help=$(btrfs filesystem defragment --help 2>&1 || true)
kernel=$(uname -r)
if [[ $help == *"--level"* && $(printf '%s\n' 6.15 "$kernel" | sort -V | head -n 1) == 6.15 ]]; then
    level=(-L 3)
else
    options=$(findmnt -n -T "$HOME" -o OPTIONS)
    if [[ $options =~ (compress|compress-force)=zstd:([0-9]+) ]] && [[ ${BASH_REMATCH[2]} != 3 ]]; then
        echo "The mount uses another ZSTD level and this version does not support -L." >&2
        exit 1
    fi
fi

exec python3 "$(dirname "$0")/home-zstd3-check.py" "${level[@]}"
