# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

A modern WinRAR alternative for Linux. **Linrar** is a native Python/GTK4 + libadwaita archive manager: create, open, test, repair and extract RAR, ZIP, 7Z, TAR and many other formats from one clean window.

> Independent project, not affiliated with or endorsed by RARLAB or win.rar GmbH. RAR and WinRAR are trademarks of their respective owners. Linrar contains no WinRAR code: creating RAR archives uses RARLAB's official `rar` command-line tool, which Linrar downloads from rarlab.com when you ask for it (it is not bundled).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Linrar main window: the contents of a RAR archive">
  <img src="docs/screenshot-add.png" width="300" alt="Linrar “Add to archive” dialog: archive name and parameters">
</p>

## Features

- Open and extract RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, split volumes (`.001`, `.partN.rar`) and more
- Create RAR, 7Z, ZIP, TAR.GZ, TAR.XZ and TAR.ZST archives
- Browse archives like folders, drag and drop files in, search by name across every folder of an archive
- “Archive name and parameters” dialog with General, Advanced, Files, Time and Comment tabs: compression method, dictionary size, update mode, split into volumes, solid archive, self-extracting archive (SFX), recovery record, lock, test after archiving, delete files after archiving, file and time filters, archive comment
- Passwords, with optional encryption of file names; encrypted archives ask for the password automatically
- Test, repair, lock, add a recovery record, edit the comment, rename and delete files inside archives
- One-click RAR support: no terminal, nothing else to install
- File associations, desktop and application-menu shortcuts, Nautilus and Dolphin right-click menus
- 9 interface languages (follows the system language, selectable in the app)
- Packages: `.deb`, `.rpm` and AppImage

## Requirements

- Python 3.12 or newer, PyGObject, GTK 4 and libadwaita 1.5 or newer
- 7-Zip (`7z`) and bsdtar (libarchive)
- Optional: RARLAB's `rar`, only for creating RAR archives (Linrar downloads it for you)

## Installation

Download the package for your distribution from the [Releases](https://github.com/oguzhan-ozi/Linrar/releases) page.

**Debian / Ubuntu / Mint**

```bash
sudo apt install ./linrar_1.0.0_all.deb
```

**Fedora / openSUSE / RHEL**

```bash
sudo dnf install ./linrar-1.0.0-1.noarch.rpm
```

**AppImage**

```bash
chmod +x Linrar-x86_64.AppImage
./Linrar-x86_64.AppImage   # uses python3, PyGObject, GTK 4, libadwaita, 7z and bsdtar from the system
```

**Arch Linux** (dependencies for the AppImage or the source)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Run from source**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Usage

1. Open **Linrar** from the application menu (or run `linrar`). Browse your folders; double-click an archive to open it like a folder.
2. Select files and click **Add** (Alt+A). Choose the format, the compression and the other options in the tabs, then click **Create**.
3. Select an archive, or files inside one, and click **Extract** (Alt+E). **Test** (Alt+T) checks an archive for errors.
4. Change the interface language in ☰ → **Settings** → **Language**.

`linrar --help` lists the command-line options: `--extract-here`, `--extract-to-folder`, `--add` (used by the right-click menus) and `--install` (adds Linrar to the application menu when it runs from the source or the AppImage).

## RAR support

Opening, testing and extracting RAR archives always works. Creating RAR archives needs RARLAB's official `rar` tool, whose license does not allow it to be bundled into other packages. Linrar therefore downloads it from rarlab.com with one click (**Settings → General → RAR support**, or **Enable** in the “Add to archive” dialog) into `~/.local/share/linrar/bin`: no root password, no terminal. If `rar` is already installed on the system, Linrar uses it. `rar` is shareware: a license can be bought from [rarlab.com](https://www.rarlab.com).

## File manager integration

**Settings → Integration** is the counterpart of WinRAR's Setup dialog:

- **Associate with Linrar**: RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Interface**: desktop shortcut and application-menu entry
- **Shell integration**: *Extract here*, *Extract to folder* and *Add to archive* in the Nautilus and Dolphin right-click menu, optionally grouped in a “Linrar” submenu

## Limitations

- Only RAR, 7Z and ZIP archives can be modified (add, delete, rename); the other formats are read-only.
- Recovery records, locking, repairing and archive comments are RAR features; self-extracting archives can be made in RAR and 7Z.
- WinRAR's virus scan, benchmark, themes and favorites are not implemented.
- The AppImage uses the system's Python, GTK 4, libadwaita, 7-Zip and bsdtar (it does not carry them).

## License

MIT, see the `LICENSE` file.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
