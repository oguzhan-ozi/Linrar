# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Eine moderne WinRAR-Alternative für Linux. **Linrar** ist eine native Archivverwaltung in Python/GTK4 + libadwaita: Erstellen, öffnen, testen, reparieren und entpacken Sie RAR, ZIP, 7Z, TAR und viele weitere Formate in einem einzigen, aufgeräumten Fenster.

> Unabhängiges Projekt, weder mit RARLAB oder der win.rar GmbH verbunden noch von ihnen unterstützt. RAR und WinRAR sind Marken ihrer jeweiligen Inhaber. Linrar enthält keinen WinRAR-Code: Zum Erstellen von RAR-Archiven nutzt es das offizielle Kommandozeilenwerkzeug `rar` von RARLAB, das Linrar auf Wunsch von rarlab.com herunterlädt (es ist nicht enthalten).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Linrar-Hauptfenster: der Inhalt eines RAR-Archivs">
  <img src="docs/screenshot-add.png" width="300" alt="Linrar-Dialog „Zum Archiv hinzufügen“: Archivname und Parameter">
</p>

## Funktionen

- Öffnen und Entpacken von RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, geteilten Archiven (`.001`, `.partN.rar`) und mehr
- Erstellen von RAR-, 7Z-, ZIP-, TAR.GZ-, TAR.XZ- und TAR.ZST-Archiven
- Archive wie Ordner durchsuchen, Dateien per Drag-and-drop hinzufügen, in allen Ordnern eines Archivs nach Namen suchen
- Dialog „Archivname und Parameter“ mit den Reitern Allgemein, Erweitert, Dateien, Zeit und Kommentar: Komprimierungsmethode, Wörterbuchgröße, Aktualisierungsmodus, Aufteilen in Teile, solides Archiv, selbstentpackendes Archiv (SFX), Wiederherstellungsdaten, Sperren, Testen nach dem Archivieren, Löschen der Dateien nach dem Archivieren, Datei- und Zeitfilter, Archivkommentar
- Passwörter, wahlweise mit Verschlüsselung der Dateinamen; verschlüsselte Archive fragen automatisch nach dem Passwort
- Testen, Reparieren, Sperren, Wiederherstellungsdaten hinzufügen, Kommentar bearbeiten, Dateien im Archiv umbenennen und löschen
- RAR-Unterstützung mit einem Klick: kein Terminal, nichts weiter zu installieren
- Dateizuordnungen, Verknüpfungen auf dem Schreibtisch und im Anwendungsmenü, Kontextmenüs für Nautilus und Dolphin
- 9 Oberflächensprachen (folgt der Systemsprache, in der App wählbar)
- Pakete: `.deb`, `.rpm` und AppImage

## Voraussetzungen

- Python 3.12 oder neuer, PyGObject, GTK 4 und libadwaita 1.5 oder neuer
- 7-Zip (`7z`) und bsdtar (libarchive)
- Optional: das Werkzeug `rar` von RARLAB, nur zum Erstellen von RAR-Archiven (Linrar lädt es für Sie herunter)

## Installation

Laden Sie das Paket für Ihre Distribution von der Seite [Releases](https://github.com/oguzhan-ozi/Linrar/releases) herunter.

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
./Linrar-x86_64.AppImage   # nutzt python3, PyGObject, GTK 4, libadwaita, 7z und bsdtar des Systems
```

**Arch Linux** (Abhängigkeiten für das AppImage oder den Quellcode)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Aus dem Quellcode starten**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Verwendung

1. Öffnen Sie **Linrar** über das Anwendungsmenü (oder führen Sie `linrar` aus). Durchsuchen Sie Ihre Ordner; ein Doppelklick auf ein Archiv öffnet es wie einen Ordner.
2. Wählen Sie Dateien aus und klicken Sie auf **Hinzufügen** (Alt+A). Wählen Sie in den Reitern Format, Komprimierung und weitere Optionen und klicken Sie auf **Erstellen**.
3. Wählen Sie ein Archiv oder Dateien darin aus und klicken Sie auf **Entpacken** (Alt+E). **Testen** (Alt+T) prüft ein Archiv auf Fehler.
4. Die Sprache der Oberfläche ändern Sie unter ☰ → **Einstellungen** → **Sprache**.

`linrar --help` zeigt die Kommandozeilenoptionen: `--extract-here`, `--extract-to-folder`, `--add` (von den Kontextmenüs verwendet) und `--install` (fügt Linrar dem Anwendungsmenü hinzu, wenn es aus dem Quellcode oder als AppImage läuft).

## RAR-Unterstützung

Öffnen, Testen und Entpacken von RAR-Archiven funktioniert immer. Zum Erstellen von RAR-Archiven wird das offizielle Werkzeug `rar` von RARLAB benötigt, dessen Lizenz die Weitergabe in anderen Paketen nicht erlaubt. Deshalb lädt Linrar es mit einem Klick von rarlab.com nach `~/.local/share/linrar/bin` herunter (**Einstellungen → Allgemein → RAR-Unterstützung** oder **Aktivieren** im Dialog „Zum Archiv hinzufügen“): kein Root-Passwort, kein Terminal. Ist `rar` bereits auf dem System installiert, verwendet Linrar dieses. `rar` ist Shareware: Eine Lizenz kann auf [rarlab.com](https://www.rarlab.com) gekauft werden.

## Dateimanager-Integration

**Einstellungen → Integration** entspricht dem Setup-Dialog von WinRAR:

- **Mit Linrar verknüpfen**: RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Oberfläche**: Verknüpfung auf dem Schreibtisch und Eintrag im Anwendungsmenü
- **Shell-Integration**: *Hier entpacken*, *In Ordner entpacken* und *Zum Archiv hinzufügen* im Kontextmenü von Nautilus und Dolphin, wahlweise in einem Untermenü „Linrar“ gruppiert

## Einschränkungen

- Nur RAR-, 7Z- und ZIP-Archive können geändert werden (hinzufügen, löschen, umbenennen); die anderen Formate sind schreibgeschützt.
- Wiederherstellungsdaten, Sperren, Reparieren und Archivkommentare sind RAR-Funktionen; selbstentpackende Archive lassen sich als RAR und 7Z erstellen.
- Virenprüfung, Benchmark, Themen und Favoriten von WinRAR sind nicht umgesetzt.
- Das AppImage nutzt Python, GTK 4, libadwaita, 7-Zip und bsdtar des Systems (es bringt sie nicht mit).

## Lizenz

MIT, siehe die Datei `LICENSE`.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
