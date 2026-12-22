#!/usr/bin/env bash
set -euo pipefail

command -v btrfs >/dev/null || { echo "Falta o comando btrfs." >&2; exit 1; }
[[ $(findmnt -n -T "$HOME" -o FSTYPE) == btrfs ]] || {
    echo "A pasta pessoal não está em Btrfs." >&2
    exit 1
}

# Versões recentes de btrfs-progs permitem indicar o nível com -L.
# Nas anteriores, o nível ZSTD predefinido é 3 se a montagem não o alterar.
level=()
help=$(btrfs filesystem defragment --help 2>&1 || true)
kernel=$(uname -r)
if [[ $help == *"--level"* && $(printf '%s\n' 6.15 "$kernel" | sort -V | head -n 1) == 6.15 ]]; then
    level=(-L 3)
else
    options=$(findmnt -n -T "$HOME" -o OPTIONS)
    if [[ $options =~ (compress|compress-force)=zstd:([0-9]+) ]] && [[ ${BASH_REMATCH[2]} != 3 ]]; then
        echo "A montagem usa outro nível ZSTD e esta versão não suporta -L." >&2
        exit 1
    fi
fi

exec python3 "$(dirname "$0")/home-zstd3-check.py" "${level[@]}"
