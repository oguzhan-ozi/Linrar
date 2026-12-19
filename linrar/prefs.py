"""Settings: language, RAR support, defaults, file associations, desktop/menu entries, shell integration."""
import threading

from gi.repository import Adw, GLib, Gtk

from . import backend, i18n, integration as ig, rarfetch
from .dialogs import levels
from .i18n import t


class Preferences(Adw.PreferencesDialog):
    def __init__(self, settings, on_language=None):
        super().__init__(title=t("prefs"), search_enabled=True)
        self.settings = settings
        self.on_language = on_language
        self._loading = True

        # ---- General ----
        gen = Adw.PreferencesPage(title=t("p_general"), name="general", icon_name="emblem-system-symbolic")
        self.add(gen)

        lg = Adw.PreferencesGroup()
        gen.add(lg)
        self.lang_codes = ["auto", *i18n.LANGS]
        self.lang = Adw.ComboRow(title=t("language"), icon_name="preferences-desktop-locale-symbolic",
                                 model=Gtk.StringList.new([t("auto_lang"), *i18n.LANGS.values()]))
        cur = settings.get("language", "auto")
        self.lang.set_selected(self.lang_codes.index(cur) if cur in self.lang_codes else 0)
        self.lang.connect("notify::selected", self._lang_changed)
        lg.add(self.lang)

        rar = Adw.PreferencesGroup(title=t("rar_support"), description=t("rar_desc"))
        gen.add(rar)
        self.rar_row = Adw.ActionRow(title=t("rar_tool"))
        self.rar_btn = Gtk.Button(valign=Gtk.Align.CENTER)
        self.rar_btn.connect("clicked", self._fetch_rar)
        self.rar_row.add_suffix(self.rar_btn)
        rar.add(self.rar_row)
        self._rar_status()

        arc = Adw.PreferencesGroup(title=t("defaults"))
        gen.add(arc)
        keys = list(backend.CREATE_FORMATS)
        self.fmt = Adw.ComboRow(title=t("def_format"),
                                model=Gtk.StringList.new([backend.CREATE_FORMATS[k][0] for k in keys]))
        self.fmt.set_selected(keys.index(settings["default_format"]) if settings["default_format"] in keys else 1)
        self.fmt.connect("notify::selected", lambda r, _p: self._save(default_format=keys[r.get_selected()]))
        self.level = Adw.ComboRow(title=t("def_level"), model=Gtk.StringList.new(levels()))
        self.level.set_selected(settings["level"])
        self.level.connect("notify::selected", lambda r, _p: self._save(level=r.get_selected()))
        arc.add(self.fmt)
        arc.add(self.level)

        # ---- Integration (the classic "Setup" dialog) ----
        integ = Adw.PreferencesPage(title=t("p_integration"), name="integration",
                                    icon_name="application-x-addon-symbolic")
        self.add(integ)

        assoc = Adw.PreferencesGroup(title=t("assoc"), description=t("assoc_desc"))
        toggle = Gtk.Button(label=t("toggle_all"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        toggle.connect("clicked", self._toggle_all)
        assoc.set_header_suffix(toggle)
        integ.add(assoc)
        self.assoc_rows = {}
        grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=3,
                           max_children_per_line=6, column_spacing=8, row_spacing=8)
        for ext in ig.ASSOC:
            r = Gtk.ToggleButton(label=ext, active=ig.associated(ext), css_classes=["pill"])
            r.connect("notify::active", self._assoc_changed)
            grid.append(r)
            self.assoc_rows[ext] = r
        assoc.add(grid)

        ui = Adw.PreferencesGroup(title=t("interface"))
        integ.add(ui)
        self.desk = Adw.SwitchRow(title=t("desk"), active=ig.desktop_shortcut_installed())
        self.desk.connect("notify::active", lambda r, _p: self._apply(ig.set_desktop_shortcut, r.get_active()))
        self.menu = Adw.SwitchRow(title=t("menu"), active=ig.menu_entry_installed())
        self.menu.set_sensitive(not ig.SYSTEM_DESKTOP.exists())  # a package owns the system entry
        self.menu.connect("notify::active", lambda r, _p: self._apply(ig.set_menu_entry, r.get_active()))
        ui.add(self.desk)
        ui.add(self.menu)

        shell = Adw.PreferencesGroup(title=t("fm"), description=t("fm_desc"))
        integ.add(shell)
        self.ctx = Adw.SwitchRow(title=t("ctx"), active=ig.context_menu_installed())
        self.cascade = Adw.SwitchRow(title=t("cascade"), subtitle=t("cascade_sub"), active=settings["cascaded"])
        self.ctx.connect("notify::active", self._ctx_changed)
        self.cascade.connect("notify::active", self._ctx_changed)
        shell.add(self.ctx)
        shell.add(self.cascade)
        self.cascade.set_sensitive(self.ctx.get_active())
        self._loading = False

    # --- helpers ---
    def _save(self, **kw):
        self.settings.update(kw)
        ig.save_settings(self.settings)

    def _apply(self, fn, *args):
        if self._loading:
            return
        try:
            fn(*args)
        except Exception as e:  # filesystem errors -> toast, keep window usable
            self.add_toast(Adw.Toast(title=t("apply_fail", e=e)))

    def _lang_changed(self, *_):
        if self._loading:
            return
        code = self.lang_codes[self.lang.get_selected()]
        self._save(language=code)
        i18n.set_language(code)
        if ig.context_menu_installed():  # file-manager items carry translated labels
            self._apply(ig.set_context_menu, True, self.settings["cascaded"])
        if ig.APP_DESKTOP.exists():
            self._apply(ig.set_menu_entry, True)
        self.close()
        if self.on_language:
            GLib.idle_add(self.on_language)

    def _assoc_changed(self, *_):
        if self._loading:
            return
        self._apply(ig.set_associations, {e: r.get_active() for e, r in self.assoc_rows.items()})
        self.menu.set_active(ig.menu_entry_installed())

    def _toggle_all(self, *_):
        on = not all(r.get_active() for r in self.assoc_rows.values())
        self._loading = True
        for r in self.assoc_rows.values():
            r.set_active(on)
        self._loading = False
        self._assoc_changed()

    def _ctx_changed(self, *_):
        self.cascade.set_sensitive(self.ctx.get_active())
        if self._loading:
            return
        self._save(cascaded=self.cascade.get_active())
        self._apply(ig.set_context_menu, self.ctx.get_active(), self.cascade.get_active())

    def _rar_status(self):
        path = rarfetch.find_rar()
        if path:
            self.rar_row.set_subtitle(t("rar_on", v=rarfetch.version(), p=path))
            self.rar_btn.set_label(t("update"))
            self.rar_btn.remove_css_class("suggested-action")
        else:
            self.rar_row.set_subtitle(t("rar_off"))
            self.rar_btn.set_label(t("download_enable"))
            self.rar_btn.add_css_class("suggested-action")

    def _fetch_rar(self, *_):
        self.rar_btn.set_sensitive(False)
        self.rar_row.set_subtitle(t("downloading"))

        def work():
            try:
                rarfetch.install()
                err = None
            except Exception as e:  # shown to the user
                err = str(e)
            GLib.idle_add(done, err)

        def done(err):
            self.rar_btn.set_sensitive(True)
            self._rar_status()
            self.add_toast(Adw.Toast(title=t("download_fail", e=err) if err else t("rar_ok_toast")))
        threading.Thread(target=work, daemon=True).start()
