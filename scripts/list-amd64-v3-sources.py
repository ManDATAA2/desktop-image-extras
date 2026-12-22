"""List selected source packages present in the completed reference image."""
import json
from pathlib import Path

selected = set(json.loads(Path("recipes/amd64-v3.json").read_text())["sources"])
installed = set()
for line in Path("work-inventory.tsv").read_text().splitlines():
    status, binary, version, arch, source, source_version = line.split("\t")
    if status == "installed" and arch == "amd64":
        installed.add(source)
for source in sorted(selected & installed):
    print(source)
