"""Archive engine: thin wrappers over the `7z`, `rar` and `tar` command-line tools."""
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import rarfetch
from .i18n import t

SEVENZ = shutil.which("7z") or shutil.which("7zz")

# Formats Linrar can create. key -> (label, extension)
CREATE_FORMATS = {
    "rar": ("RAR", ".rar"),
    "7z": ("7Z", ".7z"),
    "zip": ("ZIP", ".zip"),
    "tar.gz": ("TAR.GZ", ".tar.gz"),
    "tar.xz": ("TAR.XZ", ".tar.xz"),
    "tar.zst": ("TAR.ZST", ".tar.zst"),
}

ARCHIVE_EXTS = (
    ".rar", ".zip", ".7z", ".tar", ".gz", ".tgz", ".bz2", ".tbz2", ".xz", ".txz", ".zst",
    ".tzst", ".lz", ".lzma", ".lzh", ".lha", ".arj", ".cab", ".iso", ".jar", ".uue", ".z",
    ".zipx", ".001", ".sfx", ".wim", ".cpio", ".rpm", ".deb", ".apk", ".xpi", ".dmg", ".vhd",
)


class ArchiveError(Exception):
    pass


class PasswordError(ArchiveError):
    """Archive (or a member) is encrypted and the password is missing or wrong."""


class Cancelled(ArchiveError):
    pass


class NothingToDo(ArchiveError):
    """rar found no files matching the mask/time/update criteria."""


@dataclass
class Entry:
    path: str
    is_dir: bool
    size: int = 0
    packed: int = 0
    mtime: str = ""
    encrypted: bool = False

    @property
    def name(self):
        return self.path.rstrip("/").rsplit("/", 1)[-1]


@dataclass
class ArchiveInfo:
    path: str
    type: str = ""
    physical_size: int = 0
    solid: bool = False
    comment: str = ""
    headers_encrypted: bool = False
    entries: list = field(default_factory=list)

    @property
    def encrypted(self):
        return self.headers_encrypted or any(e.encrypted for e in self.entries)

    @property
    def is_rar(self):
        return self.type.lower().startswith("rar")


class Job:
    """Handle for a running command; lets the UI cancel it."""

    def __init__(self):
        self.proc = None
        self.cancelled = False

    def cancel(self):
        self.cancelled = True
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()


def is_archive(path):
    p = str(path).lower()
    return p.endswith(ARCHIVE_EXTS) or bool(re.search(r"\.(r\d\d|part\d+\.rar|\d{3})$", p))


def _need_7z():
    if not SEVENZ:
        raise ArchiveError(t("e_no7z"))
    return SEVENZ


def _need_rar():
    rar = rarfetch.find_rar()
    if not rar:
        raise ArchiveError(t("e_norar"))
    return rar


_PCT = re.compile(rb"(\d{1,3})%")


def _run(cmd, cwd=None, progress=None, job=None):
    """Run a command, report percentages from its output, raise on failure."""
    env = dict(os.environ, LC_ALL="C.UTF-8")  # English messages to parse, UTF-8 file names (plain C breaks rar on ö, ş…)
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, env=env)
    if job:
        job.proc = proc
    out = bytearray()
    with proc:
        while chunk := proc.stdout.read1(4096):
            out += chunk
            if progress:
                pcts = _PCT.findall(chunk)
                if pcts:
                    progress(min(int(pcts[-1]), 100) / 100)
    rc = proc.returncode
    text = out.decode("utf-8", "replace")
    if job and job.cancelled:
        raise Cancelled(t("cancelled"))
    if rc not in (0, 1):  # 1 = warnings (7z and rar)
        low = text.lower()
        if "password" in low or "encrypted archive" in low:
            raise PasswordError(t("e_password"))
        if "warning: no files" in low:
            raise NothingToDo(t("e_nothing"))
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        errs = [l for l in lines if "error" in l.lower()] or lines[-3:]
        raise ArchiveError("\n".join(errs[-5:]) or t("e_failed", c=rc))
    return text


def _pw(password):
    # Always pass -p so 7z never blocks waiting for a password on stdin.
    return f"-p{password or ''}"


def _pw_update(password, rar=False):
    """For modifying commands an empty -p makes 7z prompt, so omit it; rar uses -p- for 'none'."""
    if password:
        return [f"-p{password}"]
    return ["-p-"] if rar else []


_TAR_RE = re.compile(r"\.(tar\.(gz|bz2|xz|zst|lz|lzma|lz4)|tgz|tbz2?|txz|tzst)$", re.I)


def is_compressed_tar(path):
    return bool(_TAR_RE.search(str(path)))


def _need_bsdtar():
    tool = shutil.which("bsdtar")
    if not tool:
        raise ArchiveError(t("e_nobsdtar"))
    return tool


def _list_tar(path):
    """7z only sees the inner .tar of compressed tars, so read them with Python's tarfile. Its built-in
    codecs cover gz/bz2/xz (and zstd from Python 3.14); anything else is streamed through bsdtar."""
    import tarfile
    info = ArchiveInfo(path=str(path), physical_size=os.path.getsize(path),
                       type="TAR." + Path(path).suffix.lstrip(".").upper())
    try:
        try:
            with tarfile.open(path) as tf:
                members = list(tf)
        except (tarfile.CompressionError, tarfile.ReadError):
            # bsdtar re-emits any archive as a plain tar stream on stdout
            with subprocess.Popen([_need_bsdtar(), "-cf", "-", "--format", "pax", f"@{path}"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
                with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
                    members = list(tf)
                proc.stdout.read()
            if proc.returncode:
                raise tarfile.ReadError(f"bsdtar exit {proc.returncode}")
    except (tarfile.TarError, OSError, EOFError) as e:
        raise ArchiveError(t("e_read", e=e)) from e
    for m in members:
        name = m.name.removeprefix("./")
        if name in ("", "."):
            continue
        info.entries.append(Entry(path=name, is_dir=m.isdir(), size=m.size, packed=0,
                                  mtime=datetime.fromtimestamp(m.mtime).strftime("%Y-%m-%d %H:%M")))
    return info


def list_archive(path, password=None):
    if is_compressed_tar(path):
        return _list_tar(path)
    text = _run([_need_7z(), "l", "-slt", "-sccUTF-8", _pw(password), "--", str(path)])
    info = ArchiveInfo(path=str(path))
    head, _, body = text.partition("\n----------\n")
    hdr = _kv(head.rsplit("\n--\n", 1)[-1])
    info.type = hdr.get("Type", "")
    info.physical_size = int(hdr.get("Physical Size") or 0)
    info.solid = hdr.get("Solid") == "+"
    info.headers_encrypted = hdr.get("Encrypted") == "+"
    info.comment = hdr.get("Comment", "")
    for block in body.split("\n\n"):
        d = _kv(block)
        if "Path" not in d:
            continue
        info.entries.append(Entry(
            path=d["Path"],
            is_dir=d.get("Folder") == "+" or d.get("Attributes", "").startswith("D"),
            size=int(d.get("Size") or 0),
            packed=int(d.get("Packed Size") or 0),
            mtime=d.get("Modified", "")[:16],
            encrypted=d.get("Encrypted") == "+",
        ))
    return info


def tree(entries):
    """Group entries into virtual folders: {"dir/sub": [Entry, ...]}, root is "".
    Folders missing from the listing are synthesized; folder sizes are summed."""
    dirs = {"": {}}
    for e in entries:
        parts = e.path.strip("/").split("/")
        for i in range(len(parts) - 1):
            parent, name = "/".join(parts[:i]), parts[i]
            d = dirs.setdefault(parent, {})
            if name not in d:
                d[name] = Entry(path="/".join(parts[:i + 1]), is_dir=True)
            dirs.setdefault(d[name].path, {})
            if not e.is_dir:
                d[name].size += e.size
                d[name].packed += e.packed
        parent, name = "/".join(parts[:-1]), parts[-1]
        d = dirs.setdefault(parent, {})
        if e.is_dir:
            dirs.setdefault(e.path.strip("/"), {})
            if name in d:  # keep the summed size, take real metadata
                d[name].mtime = e.mtime
                continue
            e = Entry(path=e.path.strip("/"), is_dir=True, mtime=e.mtime)
        d[name] = e
    return {k: list(v.values()) for k, v in dirs.items()}


def _kv(block):
    d = {}
    for line in block.splitlines():
        k, sep, v = line.partition(" = ")
        if sep:
            d[k.strip()] = v.strip()
    return d


def extract(path, dest, members=(), password=None, overwrite="a", progress=None, job=None):
    """overwrite: a=all, s=skip, t=rename new, u=rename existing."""
    os.makedirs(dest, exist_ok=True)
    if is_compressed_tar(path):
        cmd = [_need_bsdtar(), "-xf", str(path), "-C", str(dest)] + (["-k"] if overwrite == "s" else [])
        return _run(cmd + list(members), job=job)
    # -spd: member names are literal, not wildcards
    cmd = [_need_7z(), "x", "-y", "-bsp1", "-spd", f"-ao{overwrite}", _pw(password), f"-o{dest}", "--",
           str(path), *members]
    return _run(cmd, progress=progress, job=job)


def test(path, password=None, progress=None, job=None):
    if is_compressed_tar(path):
        return _run([_need_bsdtar(), "-tf", str(path)], job=job)
    return _run([_need_7z(), "t", "-bsp1", _pw(password), "--", str(path)], progress=progress, job=job)


def default_ext(fmt):
    return CREATE_FORMATS[fmt][1]


# Which add() options each format honours; the Add dialog greys out the rest.
_ALL = {"rar", "7z", "zip", "tar.gz", "tar.xz", "tar.zst"}
SUPPORT = {
    "password": {"rar", "7z", "zip"}, "encrypt_names": {"rar", "7z"}, "level": {"rar", "7z", "zip"},
    "volume_mb": {"rar", "7z", "zip"}, "update_mode": {"rar", "7z", "zip"}, "dictionary_mb": {"rar", "7z"},
    "solid": {"rar", "7z"}, "sfx": {"rar", "7z"}, "test_after": _ALL, "lock": {"rar"},
    "recovery": {"rar"}, "recovery_volumes": {"rar"}, "symlinks": {"rar", "7z"}, "hardlinks": {"rar", "7z"},
    "owner": {"rar"}, "quick_open": {"rar"}, "blake2": {"rar"}, "dedup": {"rar"}, "save_name_time": {"rar"},
    "exclude": _ALL, "store_masks": {"rar"}, "no_paths": {"rar"}, "name_by_date": {"rar"},
    "keep_versions": {"rar"}, "store_mtime": {"rar"}, "store_ctime": {"rar", "7z"}, "store_atime": {"rar", "7z"},
    "high_precision": {"rar"}, "preserve_atime": {"rar"}, "newer_than": {"rar"}, "older_than": {"rar"},
    "archive_time": {"rar"}, "comment": {"rar"}, "extra_args": _ALL, "delete_after": _ALL,
}
UPDATE_MODES = ("add", "update", "fresh", "sync")  # labels: i18n "um_<mode>"
SFX_7Z = next((p for p in ("/usr/lib/7zip/7zCon.sfx", "/usr/lib/p7zip/7zCon.sfx", "/usr/libexec/p7zip/7zCon.sfx")
               if os.path.exists(p)), None)


def add(archive, files, fmt="7z", level=5, password=None, encrypt_names=False, volume_mb=0,
        recovery=0, delete_after=False, progress=None, job=None, *, update_mode="add", dictionary_mb=0,
        solid=False, sfx=False, test_after=False, lock=False, recovery_volumes=0, symlinks=False,
        hardlinks=False, owner=False, quick_open="", blake2=False, dedup=False, save_name_time=False,
        exclude=(), store_masks=(), no_paths=False, name_by_date="", keep_versions=False, store_mtime=True,
        store_ctime=False, store_atime=False, high_precision=True, preserve_atime=False, newer_than="",
        older_than="", archive_time="now", comment="", extra_args=""):
    """Create or update `archive` with `files` (absolute paths), stored relative to their parent.
    recovery: recovery-record percent (0 = none, True = 3). newer_than/older_than: rar time like '7d'."""
    import shlex
    import tempfile
    files = [Path(f).resolve() for f in files]
    parent = Path(os.path.commonpath([f.parent for f in files]))
    names = [str(f.relative_to(parent)) for f in files]
    archive = str(Path(archive).resolve())
    extra = shlex.split(extra_args) if extra_args else []
    comment_file = None

    if fmt == "rar":
        verb = {"add": "a", "update": "u", "fresh": "f", "sync": "a"}[update_mode]
        cmd = [_need_rar(), verb, "-y", f"-m{min(level, 5)}", "-r"]
        if update_mode == "sync":
            cmd.append("-as")
        if password:
            cmd.append(f"-hp{password}" if encrypt_names else f"-p{password}")
        if volume_mb:
            cmd.append(f"-v{volume_mb}m")
        if dictionary_mb:
            cmd.append(f"-md{dictionary_mb}m")
        if solid:
            cmd.append("-s")
        if sfx:
            mod = rarfetch.BIN_DIR / "default.sfx"
            cmd.append(f"-sfx{mod}" if mod.exists() else "-sfx")
        if recovery:
            cmd.append(f"-rr{3 if recovery is True else int(recovery)}%")
        if recovery_volumes and volume_mb:
            cmd.append(f"-rv{recovery_volumes}")
        if delete_after:
            cmd.append("-df")
        if test_after:
            cmd.append("-t")
        if lock:
            cmd.append("-k")
        cmd += [f for f, on in (("-ol", symlinks), ("-oh", hardlinks), ("-ow", owner), ("-htb", blake2),
                                ("-oi", dedup), ("-ams", save_name_time), ("-ep", no_paths),
                                ("-ver", keep_versions), ("-tl", archive_time == "latest"),
                                ("-tk", archive_time == "keep"), ("-tsm-", not store_mtime),
                                ("-tsc", store_ctime), ("-tsa", store_atime), ("-tsp", preserve_atime),
                                ("-tsm1", store_mtime and not high_precision)) if on]
        if quick_open in ("-", "+"):
            cmd.append(f"-qo{quick_open}")
        if name_by_date:
            cmd.append(f"-ag{name_by_date}")
        if newer_than:
            cmd.append(f"-tn{newer_than}")
        if older_than:
            cmd.append(f"-to{older_than}")
        if store_masks:
            cmd.append("-ms" + ";".join(m.lstrip("*.") for m in store_masks))
        cmd += [f"-x{m}" for m in exclude]
        if comment:
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
                f.write(comment)
            comment_file = f.name
            cmd.append(f"-z{comment_file}")
        cmd += [*extra, "--", archive, *names]
    elif fmt in ("7z", "zip"):
        verb = "u" if update_mode in ("update", "fresh", "sync") else "a"
        cmd = [_need_7z(), verb, "-y", "-bsp1", f"-t{fmt}", f"-mx={_7z_level(level)}"]
        if password:
            cmd.append(f"-p{password}")
            if fmt == "7z" and encrypt_names:
                cmd.append("-mhe=on")
            if fmt == "zip":
                cmd.append("-mem=AES256")
        if volume_mb:
            cmd.append(f"-v{volume_mb}m")
        if delete_after:
            cmd.append("-sdel")
        if fmt == "7z":
            cmd.append(f"-ms={'on' if solid else 'off'}")
            if dictionary_mb:
                cmd.append(f"-md={dictionary_mb}m")
            if store_ctime:
                cmd.append("-mtc=on")
            if store_atime:
                cmd.append("-mta=on")
            if sfx and SFX_7Z:
                cmd.append(f"-sfx{SFX_7Z}")
        if update_mode == "fresh":
            cmd.append("-up1q1r0x1y2z1w2")  # 7-Zip docs: "freshen" update actions
        elif update_mode == "sync":
            cmd.append("-up0q0r2x1y2z1w2")  # 7-Zip docs: "synchronize" update actions
        cmd += [f for f, on in (("-snl", symlinks), ("-snh", hardlinks)) if on]
        cmd += [f"-xr!{m}" for m in exclude]
        cmd += [*extra, "--", archive, *names]
    elif fmt.startswith("tar."):
        # tar has no password/volumes/progress; those rows are disabled in the dialog.
        cmd = ["tar", "-caf", archive, *[f"--exclude={m}" for m in exclude], *extra, "--", *names]
    else:
        raise ArchiveError(t("e_format", f=fmt))
    try:
        out = _run(cmd, cwd=parent, progress=progress, job=job)
    except NothingToDo:
        if update_mode == "add":
            raise
        out = ""  # update/freshen/sync with nothing changed is success
    finally:
        if comment_file:
            os.unlink(comment_file)
    if fmt.startswith("tar.") and delete_after:
        for f in files:
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    if sfx:
        made = archive if os.path.exists(archive) else os.path.splitext(archive)[0] + ".sfx"
        if os.path.exists(made):
            os.chmod(made, 0o755)
    if test_after and fmt != "rar":  # rar tests itself with -t
        test(archive, password, job=job)
    return out


def _7z_level(level):
    """Map a 0..5 'RAR-style' level to 7z's 0..9."""
    return [0, 1, 3, 5, 7, 9][max(0, min(level, 5))]


def delete(path, members, password=None, is_rar=False):
    if is_rar:
        return _run([_need_rar(), "d", "-y", *_pw_update(password, True), "--", str(path), *members])
    return _run([_need_7z(), "d", "-y", *_pw_update(password), "--", str(path), *members])


def rename(path, old, new, password=None, is_rar=False):
    if is_rar:
        return _run([_need_rar(), "rn", "-y", *_pw_update(password, True), "--", str(path), old, new])
    return _run([_need_7z(), "rn", "-y", *_pw_update(password), "--", str(path), old, new])


def set_comment(path, text, password=None):
    """RAR only."""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(text)
    try:
        return _run([_need_rar(), "c", "-y", *_pw_update(password, True), f"-z{f.name}", "--", str(path)])
    finally:
        os.unlink(f.name)


def lock(path, password=None):
    """RAR only: forbid further changes."""
    return _run([_need_rar(), "k", "-y", *_pw_update(password, True), "--", str(path)])


def add_recovery(path, password=None):
    """RAR only: add a 5% recovery record."""
    return _run([_need_rar(), "rr5%", "-y", *_pw_update(password, True), "--", str(path)])


def repair(path, progress=None, job=None):
    """RAR only. rar writes the repaired copy (fixed.*/rebuilt.*) next to the original."""
    p = Path(path).resolve()
    before = set(p.parent.iterdir())
    _run([_need_rar(), "r", "-y", "-p-", "--", str(p)], cwd=p.parent, progress=progress, job=job)
    new = [f for f in set(p.parent.iterdir()) - before]
    return str(new[0]) if new else None
