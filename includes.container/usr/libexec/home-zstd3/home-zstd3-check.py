"""Processa ficheiros novos ou alterados desde a última passagem bem-sucedida."""
import fcntl
import os
import sqlite3
import stat
import struct
import subprocess
import sys
from pathlib import Path

home = Path.home()
state = home / ".local/state/home-zstd3"
state.mkdir(mode=0o700, parents=True, exist_ok=True)
db = sqlite3.connect(state / "state.sqlite3")
db.execute("CREATE TABLE IF NOT EXISTS files (path BLOB PRIMARY KEY, signature TEXT NOT NULL)")
device = home.stat().st_dev
uid = os.getuid()
processed = skipped = errors = 0


def signature(info):
    return repr((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))


def needs_compression(path):
    """Consulta os extents Btrfs; None indica dados ainda não mapeados."""
    start = 0
    header = struct.Struct("=QQIIII")
    extent = struct.Struct("=QQQQQIIII")
    with path.open("rb") as file:
        while True:
            buffer = bytearray(header.size + 128 * extent.size)
            header.pack_into(buffer, 0, start, (1 << 64) - 1 - start, 0, 0, 128, 0)
            fcntl.ioctl(file.fileno(), 0xC020660B, buffer, True)  # FS_IOC_FIEMAP
            mapped = header.unpack_from(buffer)[3]
            if not mapped:
                return False
            for index in range(mapped):
                logical, _, length, _, _, flags, _, _, _ = extent.unpack_from(
                    buffer, header.size + index * extent.size)
                if flags & (0x2 | 0x4):  # UNKNOWN ou DELALLOC
                    return None
                if not flags & (0x8 | 0x200 | 0x800):  # encoded, inline, unwritten
                    return True
                if flags & 0x1:  # LAST
                    return False
                start = logical + length
            if not start or start >= (1 << 64) - 1:
                return None


def walk_error(error):
    global errors
    errors += 1
    print(f"Erro ao percorrer: {error}", file=sys.stderr)


for root, dirs, names in os.walk(home, followlinks=False, onerror=walk_error):
    base = Path(root)
    keep = []
    for name in dirs:
        path = base / name
        try:
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode) and info.st_dev == device and path != state:
                keep.append(name)
        except OSError as error:
            walk_error(error)
    dirs[:] = keep
    for name in names:
        path = base / name
        try:
            before = path.lstat()
            if (not stat.S_ISREG(before.st_mode) or before.st_dev != device
                    or before.st_uid != uid or not before.st_size
                    or not os.access(path, os.W_OK)):
                continue
            key = os.fsencode(path)
            row = db.execute("SELECT signature FROM files WHERE path=?", (key,)).fetchone()
            if row and row[0] == signature(before):
                skipped += 1
                continue
            needed = needs_compression(path)
            if needed is None:
                print(f"Dados ainda não mapeados: {path!s}", file=sys.stderr)
                continue
            if not needed:
                db.execute("INSERT OR REPLACE INTO files VALUES (?, ?)", (key, signature(before)))
                skipped += 1
                continue
            result = subprocess.run(
                ["btrfs", "filesystem", "defragment", "-f", "-czstd",
                 *sys.argv[1:], "--", str(path)], check=False
            )
            if result.returncode:
                errors += 1
                print(f"Falha: {path!s}", file=sys.stderr)
                continue
            after = path.lstat()
            if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                    after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
                print(f"Alterado durante a passagem: {path!s}", file=sys.stderr)
                continue
            db.execute("INSERT OR REPLACE INTO files VALUES (?, ?)", (key, signature(after)))
            processed += 1
            if processed % 100 == 0:
                db.commit()
        except OSError as error:
            errors += 1
            print(f"Erro em {path!s}: {error}", file=sys.stderr)

db.commit()
db.close()
print(f"Processados: {processed}; sem alterações: {skipped}; erros: {errors}")
sys.exit(1 if errors else 0)
