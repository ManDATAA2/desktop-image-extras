"""Rebuild selected installed Debian sources in a disposable builder."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp

config = json.loads(Path("/config/recipes/amd64-v3.json").read_text())
out = Path("/out")
out.mkdir(exist_ok=True)
work = Path("/var/tmp/v3-build")
work.mkdir(exist_ok=True)

def run(args, **kw):
    return sp.run(args, check=True, **kw)

def capture(args):
    return sp.check_output(args, text=True).strip()

inventory = {}
for line in Path("/config/work-inventory.tsv").read_text().splitlines():
    status, binary, version, arch, source, source_version = line.split("\t")
    if status == "installed" and arch == "amd64":
        inventory.setdefault((source, source_version), {})[binary.split(":")[0]] = version

for (source, version), binaries in sorted(inventory.items()):
    if source not in config["sources"] or source != os.environ.get("V3_SOURCE", source):
        continue
    print(f"Building {source}={version}", flush=True)
    directory = work / source
    directory.mkdir()
    try:
        run(["apt-get", "build-dep", "-y", "--no-install-recommends", f"{source}={version}"])
        run(["apt-get", "source", f"{source}={version}"], cwd=directory)
        roots = [p for p in directory.iterdir() if (p / "debian/control").is_file()]
        if len(roots) != 1:
            raise RuntimeError(f"Cannot locate source tree for {source}")
        root = roots[0]
        flags = f'-march={config["architecture"]}'
        if config["lto"]:
            flags += " -flto=auto"
        env = os.environ.copy()
        env.update(DEB_CFLAGS_APPEND=flags, DEB_CXXFLAGS_APPEND=flags,
                   DEB_LDFLAGS_APPEND="-flto=auto" if config["lto"] else "",
                   DEB_BUILD_OPTIONS=f'parallel={config["jobs"]}')
        profile = config["profiles"].get(source, {})
        # Training commands run from the source tree after an instrumented build.
        train = profile.get("pgo_train")
        if train:
            pdata = directory / "profiles"
            pdata.mkdir()
            instrument = env.copy()
            for key in ("DEB_CFLAGS_APPEND", "DEB_CXXFLAGS_APPEND", "DEB_LDFLAGS_APPEND"):
                instrument[key] = instrument.get(key, "") + f" -fprofile-generate={pdata}"
            run(["dpkg-buildpackage", "-b", "-us", "-uc"], cwd=root, env=instrument)
            run(["/bin/sh", "-ec", train], cwd=root, env=instrument)
            if not any(pdata.rglob("*.gcda")):
                raise RuntimeError(f"No PGO data generated for {source}")
            run(["debian/rules", "clean"], cwd=root, env=env)
            for key in ("DEB_CFLAGS_APPEND", "DEB_CXXFLAGS_APPEND", "DEB_LDFLAGS_APPEND"):
                env[key] = env.get(key, "") + f" -fprofile-use={pdata} -fprofile-correction"
            for deb in directory.glob("*.deb"):
                deb.unlink()
        run(["dpkg-buildpackage", "-b", "-us", "-uc"], cwd=root, env=env)
        copied = set()
        for deb in directory.glob("*.deb"):
            name = capture(["dpkg-deb", "-f", str(deb), "Package"])
            ver = capture(["dpkg-deb", "-f", str(deb), "Version"])
            arch = capture(["dpkg-deb", "-f", str(deb), "Architecture"])
            if binaries.get(name) != ver or arch != "amd64":
                continue
            # Optional BOLT hook must modify the package in place and use a
            # profile collected from this exact linked binary.
            bolt = profile.get("bolt_package")
            if bolt:
                run(["/bin/sh", "-ec", bolt, "bolt", str(deb)], cwd=root, env=env)
            shutil.copy2(deb, out / deb.name)
            copied.add(name)
        missing = sorted(set(binaries) - copied)
        if missing:
            print(f"Not replaced from {source}: {', '.join(missing)}", flush=True)
        if not copied:
            raise RuntimeError(f"No matching installed binaries rebuilt for {source}")
    finally:
        shutil.rmtree(directory)
