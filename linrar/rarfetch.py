"""Fetch RARLAB's official `rar` for Linux into the user's data dir.

The RAR license forbids redistributing `rar` inside another package, so Linrar downloads
the unmodified official tarball on the user's request instead of shipping it.
"""
import io
import os
import platform
import re
import shutil
import tarfile
import urllib.request
from pathlib import Path

from .i18n import t

DATA_DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "linrar"
BIN_DIR = DATA_DIR / "bin"
DOWNLOAD_PAGE = "https://www.rarlab.com/download.htm"
BASE = "https://www.rarlab.com/"
FALLBACK = "rar/rarlinux-x64-730.tar.gz"
UA = {"User-Agent": "Linrar"}


def find_rar():
    """Path to a usable `rar`: our own copy first, then PATH."""
    ours = BIN_DIR / "rar"
    if ours.is_file() and os.access(ours, os.X_OK):
        return str(ours)
    return shutil.which("rar")


def _arch():
    m = platform.machine().lower()
    if m in ("x86_64", "amd64"):
        return "x64"
    if m in ("aarch64", "arm64"):
        return "arm"
    raise RuntimeError(t("e_arch", m=m))


def latest_url():
    arch = _arch()
    try:
        req = urllib.request.Request(DOWNLOAD_PAGE, headers=UA)
        html = urllib.request.urlopen(req, timeout=20).read().decode("latin-1")
        m = re.search(rf'rar/rarlinux-{arch}-[0-9a-z]+\.tar\.gz', html)
        if m:
            return BASE + m.group(0)
    except OSError:
        pass
    return BASE + FALLBACK.replace("x64", arch)


def install(progress=None):
    """Download and unpack rar + its license into BIN_DIR. Returns the rar path."""
    url = latest_url()
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        total = int(r.headers.get("Content-Length") or 0)
        buf = bytearray()
        while chunk := r.read(65536):
            buf += chunk
            if progress and total:
                progress(len(buf) / total)
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    wanted = {"rar/rar": "rar", "rar/license.txt": "license.txt", "rar/rarfiles.lst": "rarfiles.lst",
              "rar/default.sfx": "default.sfx"}
    with tarfile.open(fileobj=io.BytesIO(buf), mode="r:gz") as tf:
        for m in tf.getmembers():
            dst = wanted.get(m.name)
            if dst and m.isfile():
                (BIN_DIR / dst).write_bytes(tf.extractfile(m).read())
    rar = BIN_DIR / "rar"
    if not rar.exists():
        raise RuntimeError(t("e_norar_pkg"))
    rar.chmod(0o755)
    return str(rar)


def version():
    import subprocess
    rar = find_rar()
    if not rar:
        return None
    out = subprocess.run([rar], capture_output=True, text=True).stdout
    m = re.search(r"RAR ([\d.]+)", out)
    return m.group(1) if m else "?"


def license_text():
    p = BIN_DIR / "license.txt"
    return p.read_text(errors="replace") if p.exists() else ""
