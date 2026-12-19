"""Linrar entry point.

  linrar [PATH...]                    open a folder or archive
  linrar --extract-here FILE...       file-manager actions
  linrar --extract-to-folder FILE...
  linrar --add FILE...
  linrar --install                    add the app-menu entry (source checkout / AppImage)
  linrar --version
"""
import sys
from pathlib import Path

from . import APP_ID, NAME, __version__, i18n, integration

HERE = Path(__file__).resolve().parent


def icon_search_paths():
    """Where the SVG icon lives: repo data/ (source) or <prefix>/share/icons (package, AppImage)."""
    return [p for p in (HERE.parent / "data", HERE.parent.parent.parent / "share/icons") if p.is_dir()]


def create_app(mode, paths):
    """mode: None, "extract-here", "extract-to-folder" or "add"."""
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gio, GLib, Gtk

    paths = [str(Path(p).resolve()) for p in paths]

    class App(Adw.Application):
        def __init__(self):
            super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.NON_UNIQUE)
            GLib.set_application_name(NAME)
            self.win = None

        def do_startup(self):
            Adw.Application.do_startup(self)
            theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
            for p in icon_search_paths():
                theme.add_search_path(str(p))
            Gtk.Window.set_default_icon_name(integration.ICON_NAME)

        def new_window(self):
            from .window import Window
            return Window(self)

        def rebuild(self):
            """Recreate the window in the newly chosen language, showing the same place."""
            old = self.win
            self.win = self.new_window()
            self.win.set_default_size(old.get_width(), old.get_height())
            self.win.passwords = old.passwords
            if old.mode == "archive":
                self.win.browse(old.apath.parent, select=old.apath.name)
                self.win.open_archive(old.apath, old.inner)
            else:
                self.win.browse(old.cwd)
            self.win.present()
            old.close()

        def do_activate(self):
            win = self.win = self.new_window()
            first = Path(paths[0]) if paths else None
            if mode:
                win.oneshot = True
                win.browse(first.parent if first else Path.cwd())
                win.set_default_size(820, 520)
                win.present()
                if mode == "add":
                    win.on_add(paths)
                else:
                    from . import backend
                    arcs = [Path(p) for p in paths if backend.is_archive(p)]
                    if not arcs:
                        win.close()
                        return
                    to_folder = mode == "extract-to-folder"
                    win._extract([(a, win._default_dest(a) if to_folder else a.parent, []) for a in arcs], "t")
                return
            if first:
                win.browse(first if first.is_dir() else first.parent, select=first.name)
                if not first.is_dir():
                    win.open_path(first)
            else:
                win.browse(Path.home())
            win.present()

    return App()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] in (["--version"], ["-v"]):
        print(f"{NAME} {__version__}")
        return 0
    if argv[:1] in (["--help"], ["-h"]):
        print(__doc__.strip())
        return 0
    i18n.set_language(integration.load_settings().get("language"))
    if argv[:1] == ["--install"]:
        integration.set_menu_entry(True)
        print(f"{NAME}: {integration.launcher()}")
        return 0
    mode = None
    if argv and argv[0] in ("--extract-here", "--extract-to-folder", "--add"):
        mode = argv.pop(0)[2:]
    return create_app(mode, argv).run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())
