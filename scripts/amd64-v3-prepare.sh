#!/bin/sh
set -eu
if command -v lpkg >/dev/null 2>&1; then lpkg --unlock; fi
# Enable matching source repositories without changing the runtime image.
for f in /etc/apt/sources.list /etc/apt/sources.list.d/*.list; do
    [ -f "$f" ] || continue
    sed -n 's/^deb /deb-src /p' "$f" >> "$f.sources-tmp"
    cat "$f.sources-tmp" >> "$f"
    rm "$f.sources-tmp"
done
for f in /etc/apt/sources.list.d/*.sources; do
    [ -f "$f" ] || continue
    sed -i '/^Types: / { /deb-src/! s/\bdeb\b/deb deb-src/; }' "$f"
done
apt-get update
apt-get install -y --no-install-recommends build-essential dpkg-dev fakeroot python3 ca-certificates
exec python3 /config/scripts/amd64-v3-build.py
