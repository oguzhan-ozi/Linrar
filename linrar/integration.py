"""Desktop integration: launcher, menu entry, MIME associations, file-manager context menus.
Works from a source checkout, a .deb/.rpm install (/usr/lib/linrar) and an AppImage ($APPIMAGE)."""
import configparser
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import APP_ID, ICON as ICON_NAME, i18n
from .i18n import t

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
ROOT = Path(__file__).resolve().parent.parent  # repo checkout, or /usr/lib/linrar in a package
WRAPPER = HOME / ".local/bin/linrar"
DESKTOP_ID = f"{APP_ID}.desktop"
APP_DESKTOP = DATA / "applications" / DESKTOP_ID
SYSTEM_DESKTOP = Path("/usr/share/applications") / DESKTOP_ID  # installed by the .deb / .rpm
USER_ICON = DATA / f"icons/hicolor/scalable/apps/{ICON_NAME}.svg"
MIMEAPPS = CONFIG / "mimeapps.list"
SETTINGS = CONFIG / "linrar/settings.json"
NAUTILUS = DATA / "nautilus/scripts"
DOLPHIN = DATA / "kio/servicemenus/linrar.desktop"

# Setup-dialog extensions -> MIME types they cover
ASSOC = {
    "RAR": ["application/vnd.rar", "application/x-rar", "application/x-rar-compressed"],
    "ZIP": ["application/zip", "application/x-zip-compressed"],
    "7Z": ["application/x-7z-compressed"],
    "ARJ": ["application/x-arj"],
    "BZ2": ["application/x-bzip2", "application/x-bzip2-compressed-tar", "application/x-bzip"],
    "CAB": ["application/vnd.ms-cab-compressed"],
    "GZ": ["application/gzip", "application/x-compressed-tar"],
    "ISO": ["application/x-cd-image", "application/x-iso9660-image"],
    "JAR": ["application/java-archive", "application/x-java-archive"],
    "LZ": ["application/x-lzip", "application/x-lzip-compressed-tar"],
    "LZH": ["application/x-lha", "application/x-lzh-compressed"],
    "TAR": ["application/x-tar"],
    "UUE": ["text/x-uuencode"],
    "XZ": ["application/x-xz", "application/x-xz-compressed-tar"],
    "Z": ["application/x-compress", "application/x-tarz"],
    "ZIPX": ["application/x-linrar-zipx"],
    "ZST": ["application/zstd", "application/x-zstd-compressed-tar"],
    "001": ["application/x-linrar-split"],
}
# zipx and .001 have no freedesktop MIME type; Linrar registers its own.
MIME_XML = """<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-linrar-zipx"><comment>ZIPX archive</comment><glob pattern="*.zipx"/></mime-type>
  <mime-type type="application/x-linrar-split"><comment>Split archive volume</comment><glob pattern="*.001"/></mime-type>
</mime-info>
"""
ALL_MIMES = [m for ms in ASSOC.values() for m in ms]

DEFAULTS = {"default_format": "rar", "level": 3, "cascaded": True, "language": "auto"}


# ---------- settings ----------
def load_settings():
    try:
        data = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        data = {}
    return {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}


def save_settings(s):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(s, indent=2))


# ---------- launcher + menu entry ----------
def icon_file():
    """The bundled SVG icon: repo data/, or <prefix>/share/icons in a package or AppImage."""
    for p in (ROOT / "data" / f"{ICON_NAME}.svg",
              ROOT.parent.parent / f"share/icons/hicolor/scalable/apps/{ICON_NAME}.svg"):
        if p.is_file():
            return p
    return None


def launcher():
    """Command that starts this Linrar: the AppImage, the packaged /usr/bin/linrar, or a wrapper script
    in ~/.local/bin for a source checkout."""
    if os.environ.get("APPIMAGE"):
        return os.environ["APPIMAGE"]
    packaged = ROOT.parent.parent / "bin/linrar"  # /usr/lib/linrar -> /usr/bin/linrar
    if packaged.is_file() and ROOT.name == "linrar" and ROOT.parent.name == "lib":
        return str(packaged)
    WRAPPER.parent.mkdir(parents=True, exist_ok=True)
    WRAPPER.write_text(f'#!/bin/sh\nPYTHONPATH="{ROOT}${{PYTHONPATH:+:$PYTHONPATH}}" '
                       f'exec "{sys.executable}" -m linrar "$@"\n')
    WRAPPER.chmod(0o755)
    return str(WRAPPER)


def desktop_entry(exec_cmd):
    """The .desktop file, translated into every interface language."""
    lines = ["[Desktop Entry]", "Type=Application", "Name=Linrar",
             f"GenericName={i18n.value('generic_name', 'en')}"]
    lines += [f"GenericName[{l}]={i18n.value('generic_name', l)}" for l in i18n.LANGS if l != "en"]
    lines.append(f"Comment={i18n.value('desktop_comment', 'en')}")
    lines += [f"Comment[{l}]={i18n.value('desktop_comment', l)}" for l in i18n.LANGS if l != "en"]
    exe = exec_cmd if exec_cmd.replace("/", "").replace("-", "").replace("_", "").replace(".", "").isalnum() \
        else '"' + exec_cmd.replace("\\", "\\\\").replace('"', '\\"') + '"'  # desktop-entry quoting rules
    lines += [f"Exec={exe} %F", f"Icon={ICON_NAME}", "Terminal=false", "StartupNotify=true",
              "Categories=Utility;Archiving;Compression;GTK;",
              "Keywords=archive;rar;zip;7z;tar;extract;compress;winrar;",
              f"MimeType={';'.join(ALL_MIMES)};", f"StartupWMClass={APP_ID}"]
    return "\n".join(lines) + "\n"


def _install_icon():
    src = icon_file()
    if src and src.resolve() != USER_ICON.resolve():
        USER_ICON.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, USER_ICON)


def menu_entry_installed():
    return APP_DESKTOP.exists() or SYSTEM_DESKTOP.exists()


def set_menu_entry(on):
    if on:
        if not SYSTEM_DESKTOP.exists():  # a package already provides it
            APP_DESKTOP.parent.mkdir(parents=True, exist_ok=True)
            APP_DESKTOP.write_text(desktop_entry(launcher()))
            _install_icon()
        pkg = DATA / "mime/packages/linrar.xml"
        pkg.parent.mkdir(parents=True, exist_ok=True)
        pkg.write_text(MIME_XML)
        _quiet(["update-mime-database", str(DATA / "mime")])
    else:
        APP_DESKTOP.unlink(missing_ok=True)
    _quiet(["update-desktop-database", str(APP_DESKTOP.parent)])


def desktop_dir():
    try:
        out = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True).stdout.strip()
        if out:
            return Path(out)
    except OSError:
        pass
    return HOME / "Desktop"


def desktop_shortcut_installed():
    return (desktop_dir() / DESKTOP_ID).exists()


def set_desktop_shortcut(on):
    f = desktop_dir() / DESKTOP_ID
    if on:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(desktop_entry(launcher()))
        f.chmod(0o755)
        _install_icon()
        _quiet(["gio", "set", str(f), "metadata::trusted", "true"])
    else:
        f.unlink(missing_ok=True)


# ---------- MIME associations (~/.config/mimeapps.list) ----------
def _read_mimeapps(must_parse=False):
    cp = configparser.ConfigParser(strict=False, interpolation=None, delimiters=("=",))
    cp.optionxform = str
    try:
        cp.read(MIMEAPPS, encoding="utf-8")
    except configparser.Error:
        if must_parse:  # never rewrite a file we could not read: we would drop the user's other defaults
            raise
    return cp


def associated(ext):
    cp = _read_mimeapps()
    if not cp.has_section("Default Applications"):
        return False
    return cp.get("Default Applications", ASSOC[ext][0], fallback="").split(";")[0] == DESKTOP_ID


def set_associations(exts_on):
    """exts_on: {ext: bool}. Only touches entries Linrar owns or is asked to own."""
    if any(exts_on.values()) and not menu_entry_installed():
        set_menu_entry(True)  # the default app must exist as a .desktop file
    cp = _read_mimeapps(must_parse=True)
    for sec in ("Default Applications", "Added Associations"):
        if not cp.has_section(sec):
            cp.add_section(sec)
    for ext, on in exts_on.items():
        for mime in ASSOC[ext]:
            if on:
                cp.set("Default Applications", mime, DESKTOP_ID)
                added = [a for a in cp.get("Added Associations", mime, fallback="").split(";") if a and a != DESKTOP_ID]
                cp.set("Added Associations", mime, ";".join([DESKTOP_ID, *added]) + ";")
            else:
                if cp.get("Default Applications", mime, fallback="").split(";")[0] == DESKTOP_ID:
                    cp.remove_option("Default Applications", mime)
                added = [a for a in cp.get("Added Associations", mime, fallback="").split(";") if a and a != DESKTOP_ID]
                if added:
                    cp.set("Added Associations", mime, ";".join(added) + ";")
                else:
                    cp.remove_option("Added Associations", mime)
    MIMEAPPS.parent.mkdir(parents=True, exist_ok=True)
    with open(MIMEAPPS, "w", encoding="utf-8") as f:
        cp.write(f, space_around_delimiters=False)


# ---------- file-manager context menus ----------
def _items():  # (label, linrar args), in the current interface language
    return [(t("c_extract_here"), "--extract-here"), (t("ctx_extract_folder"), "--extract-to-folder"),
            (t("c_add"), "--add")]


def context_menu_installed():
    return DOLPHIN.exists() or any(NAUTILUS.glob("Linrar*"))


def set_context_menu(on, cascaded=True):
    # remove old copies first so toggling "cascaded" (or the language) works
    for p in NAUTILUS.glob("Linrar*"):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    DOLPHIN.unlink(missing_ok=True)
    if not on:
        return
    cmd = launcher()
    items = _items()
    # Nautilus: each script is a menu item; a folder becomes a submenu.
    base = NAUTILUS / "Linrar" if cascaded else NAUTILUS
    base.mkdir(parents=True, exist_ok=True)
    for label, arg in items:
        f = base / (label if cascaded else f"Linrar - {label}").replace("/", "-")
        f.write_text(f'#!/bin/sh\nexec "{cmd}" {arg} "$@"\n')
        f.chmod(0o755)
    # Dolphin / KDE
    DOLPHIN.parent.mkdir(parents=True, exist_ok=True)
    actions = ";".join(f"linrar{i}" for i in range(len(items)))
    body = ["[Desktop Entry]", "Type=Service", "MimeType=all/allfiles;inode/directory;",
            f"Actions={actions}", f"Icon={ICON_NAME}"]
    if cascaded:
        body.append("X-KDE-Submenu=Linrar")
    for i, (label, arg) in enumerate(items):
        body += ["", f"[Desktop Action linrar{i}]", f"Name={label}", f"Icon={ICON_NAME}", f'Exec="{cmd}" {arg} %F']
    DOLPHIN.write_text("\n".join(body) + "\n")
    DOLPHIN.chmod(0o755)


def _quiet(cmd):
    try:
        subprocess.run(cmd, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass
