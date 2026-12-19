"""Add / Extract / Info / prompt dialogs."""
import threading
from pathlib import Path

from gi.repository import Adw, Gio, GLib, Gtk

from . import backend, rarfetch
from .i18n import t

DICT_SIZES = [0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]
QUICK_OPEN = ["", "-", "+"]  # rar -qo modes; labels: qo_large, qo_none, qo_all
TIME_FILTER = [("", ""), ("1d", ""), ("7d", ""), ("30d", ""), ("", "30d")]  # (newer_than, older_than)
ARCHIVE_TIME = ["now", "latest", "keep"]
OVERWRITE = ["a", "s", "t", "u"]  # 7z -ao modes
STORE_DEFAULT = "*.rar *.zip *.zipx *.cab *.7z *.ace *.arj *.bz2 *.gz *.lha *.lz *.lzh *.xz *.zst *.jpg *.png *.mp3 *.mp4 *.mkv"


def levels():
    return [t(k) for k in ("lvl_store", "lvl_fastest", "lvl_fast", "lvl_normal", "lvl_good", "lvl_best")]


def _combo(title, labels, subtitle=None):
    r = Adw.ComboRow(title=title, model=Gtk.StringList.new(labels))
    if subtitle:
        r.set_subtitle(subtitle)
    return r


def _group(page, title=None, description=None):
    g = Adw.PreferencesGroup(title=title or "", description=description)
    page.add(g)
    return g


def _dialog(title, ok_label, width=480):
    """Adw.Dialog with Cancel / OK header and a preferences page body. Returns (dialog, page, ok)."""
    dlg = Adw.Dialog(title=title, content_width=width)
    tv = Adw.ToolbarView()
    hb = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
    cancel = Gtk.Button(label=t("cancel"))
    cancel.connect("clicked", lambda *_: dlg.close())
    ok = Gtk.Button(label=ok_label, css_classes=["suggested-action"])
    hb.pack_start(cancel)
    hb.pack_end(ok)
    tv.add_top_bar(hb)
    page = Adw.PreferencesPage()
    tv.set_content(page)
    dlg.set_child(tv)
    dlg.set_default_widget(ok)
    return dlg, page, ok


def _folder_button(entry_row, parent):
    btn = Gtk.Button(icon_name="folder-open-symbolic", valign=Gtk.Align.CENTER,
                     tooltip_text=t("choose_folder"), css_classes=["flat"])

    def pick(*_):
        fd = Gtk.FileDialog(title=t("choose_folder"))
        cur = Path(entry_row.get_text()).expanduser()
        if cur.is_dir():
            fd.set_initial_folder(Gio.File.new_for_path(str(cur)))

        def done(d, res):
            try:
                entry_row.set_text(d.select_folder_finish(res).get_path())
            except GLib.Error:
                pass
        fd.select_folder(parent, None, done)
    btn.connect("clicked", pick)
    return btn


def password_dialog(parent, current, encrypt, on_ok):
    """Password with verification. on_ok(password or None, encrypt_names)."""
    dlg = Adw.AlertDialog(heading=t("pw_set_title"), body=t("pw_set_body"))
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    pw1 = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t("pw_ph"), text=current or "")
    pw2 = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t("pw_again"), text=current or "")
    pw2.set_property("activates-default", True)
    enc = Gtk.CheckButton(label=t("pw_enc_names"), active=encrypt)
    warn = Gtk.Label(label=t("pw_mismatch"), css_classes=["error", "caption"], xalign=0, visible=False)
    for w in (pw1, pw2, warn, enc):
        box.append(w)
    dlg.set_extra_child(box)
    dlg.add_response("cancel", t("cancel"))
    if current:
        dlg.add_response("clear", t("pw_remove"))
        dlg.set_response_appearance("clear", Adw.ResponseAppearance.DESTRUCTIVE)
    dlg.add_response("ok", t("ok"))
    dlg.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    dlg.set_default_response("ok")

    def check(*_):
        a, b = pw1.get_text(), pw2.get_text()
        warn.set_visible(bool(b) and a != b)
        dlg.set_response_enabled("ok", bool(a) and a == b)
    pw1.connect("changed", check)
    pw2.connect("changed", check)
    check()

    def resp(_d, r):
        if r == "ok":
            on_ok(pw1.get_text(), enc.get_active())
        elif r == "clear":
            on_ok(None, False)
    dlg.connect("response", resp)
    dlg.present(parent)
    pw1.grab_focus()


class AddDialog:
    """Tabbed 'archive name and parameters'. on_ok(dict): archive, files, fmt, separate, delete_mode, ext
    and backend.add keyword arguments (only those the chosen format supports)."""

    def __init__(self, parent, files, settings, on_ok, on_cancel=None):
        self.parent, self.on_ok = parent, on_ok
        self.files = [Path(f) for f in files]
        self.keys = list(backend.CREATE_FORMATS)
        self.password, self.encrypt_names = None, False
        self.confirmed = False
        self.opt = {}  # backend option name -> row, for SUPPORT-driven sensitivity

        dlg = self.dlg = Adw.Dialog(title=t("add_title"), content_width=640, content_height=700)
        if on_cancel:
            dlg.connect("closed", lambda *_: self.confirmed or on_cancel())
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label=t("cancel"))
        cancel.connect("clicked", lambda *_: dlg.close())
        self.ok = Gtk.Button(label=t("create"), css_classes=["suggested-action"])
        self.ok.connect("clicked", self._ok)
        hb.pack_start(cancel)
        hb.pack_end(self.ok)
        tv.add_top_bar(hb)
        stack = self.stack = Adw.ViewStack()
        if hasattr(Adw, "InlineViewSwitcher"):  # libadwaita >= 1.7
            sw = Adw.InlineViewSwitcher(stack=stack, display_mode=Adw.InlineViewSwitcherDisplayMode.BOTH,
                                        margin_start=12, margin_end=12, margin_bottom=6, homogeneous=True)
        else:  # Ubuntu 24.04 / Mint 22 ship libadwaita 1.5
            sw = Adw.ViewSwitcher(stack=stack, policy=Adw.ViewSwitcherPolicy.WIDE, margin_bottom=6)
        tv.add_top_bar(sw)
        tv.set_content(stack)
        dlg.set_child(tv)
        dlg.set_default_widget(self.ok)

        for name, title, icon, build in [
            ("general", t("tab_general"), "package-x-generic-symbolic", self._page_general),
            ("advanced", t("tab_advanced"), "preferences-other-symbolic", self._page_advanced),
            ("files", t("tab_files"), "folder-documents-symbolic", self._page_files),
            ("time", t("tab_time"), "preferences-system-time-symbolic", self._page_time),
            ("comment", t("tab_comment"), "document-edit-symbolic", self._page_comment),
        ]:
            page = Adw.PreferencesPage()
            build(page, settings)
            stack.add_titled_with_icon(page, name, title, icon)

        self._sync()
        dlg.present(parent)
        self.name.grab_focus()

    # ---------------- pages
    def _page_general(self, page, settings):
        g = _group(page, t("g_archive"), self._summary())
        first = self.files[0]
        stem = first.stem if len(self.files) == 1 and first.is_file() else (
            first.name if len(self.files) == 1 else first.parent.name or "archive")
        self.stem = stem
        self.name = Adw.EntryRow(title=t("arc_name"))
        browse = Gtk.Button(icon_name="document-save-as-symbolic", valign=Gtk.Align.CENTER,
                            css_classes=["flat"], tooltip_text=t("browse"))
        browse.connect("clicked", self._browse_save)
        self.name.add_suffix(browse)
        self.dest = Adw.EntryRow(title=t("location"), text=str(first.parent))
        self.dest.add_suffix(_folder_button(self.dest, self.parent))
        self.fmt = _combo(t("format"), [backend.CREATE_FORMATS[k][0] for k in self.keys])
        fmt = settings.get("default_format", "rar")
        self.fmt.set_selected(self.keys.index(fmt) if fmt in self.keys else 1)
        self.update_mode = _combo(t("update_mode"), [t(f"um_{m}") for m in backend.UPDATE_MODES])
        self.level = _combo(t("method"), levels())
        self.level.set_selected(settings.get("level", 3))
        self.dictionary = _combo(t("dict_size"), [t("auto")] + [f"{n} MB" for n in DICT_SIZES[1:]])
        self.split = Adw.SpinRow(title=t("split"), subtitle=t("split_sub"), digits=0,
                                 adjustment=Gtk.Adjustment(lower=0, upper=10_000_000, step_increment=100))
        for r in (self.name, self.dest, self.fmt, self.update_mode, self.level, self.dictionary, self.split):
            g.add(r)
        self.opt.update(update_mode=self.update_mode, level=self.level, dictionary_mb=self.dictionary,
                        volume_mb=self.split)

        # RAR needs RARLAB's rar; offer a one-click download in place.
        self.rar_banner = Adw.ActionRow(title=t("rar_missing"), subtitle=t("rar_missing_sub"),
                                        icon_name="folder-download-symbolic")
        self.rar_btn = Gtk.Button(label=t("enable"), valign=Gtk.Align.CENTER, css_classes=["suggested-action"])
        self.rar_btn.connect("clicked", self._fetch_rar)
        self.rar_banner.add_suffix(self.rar_btn)
        g.add(self.rar_banner)

        o = _group(page, t("g_options"))
        self.delete_after = Adw.SwitchRow(title=t("o_delete"))
        self.sfx = Adw.SwitchRow(title=t("o_sfx"), subtitle=t("o_sfx_sub"))
        self.solid = Adw.SwitchRow(title=t("o_solid"), subtitle=t("o_solid_sub"))
        self.recovery = Adw.SwitchRow(title=t("o_recovery"), subtitle=t("o_recovery_sub"))
        self.test_after = Adw.SwitchRow(title=t("o_test"))
        self.lock = Adw.SwitchRow(title=t("o_lock"), subtitle=t("o_lock_sub"))
        for key, r in (("delete_after", self.delete_after), ("sfx", self.sfx), ("solid", self.solid),
                       ("recovery", self.recovery), ("test_after", self.test_after), ("lock", self.lock)):
            o.add(r)
            self.opt[key] = r
            r.connect("notify::active", lambda *_: self._sync())

        p = _group(page, t("g_password"))
        self.pw_row = Adw.ActionRow(title=t("set_pw"), activatable=True, icon_name="dialog-password-symbolic")
        self.pw_row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.pw_row.connect("activated", self._ask_password)
        p.add(self.pw_row)
        self.opt["password"] = self.pw_row

        self.fmt.connect("notify::selected", lambda *_: self._rename_ext())
        self.split.connect("notify::value", lambda *_: self._sync())
        self.name.set_text(self.stem + self._ext())

    def _page_advanced(self, page, _settings):
        r = _group(page, t("g_recovery"), t("rar_only_note"))
        self.recovery_pct = Adw.SpinRow(title=t("rec_record"), subtitle=t("percent"), digits=0,
                                        adjustment=Gtk.Adjustment(lower=1, upper=100, value=3, step_increment=1))
        self.recovery_volumes = Adw.SpinRow(title=t("rec_vols"), subtitle=t("rec_vols_sub"), digits=0,
                                            adjustment=Gtk.Adjustment(lower=0, upper=100, step_increment=1))
        r.add(self.recovery_pct)
        r.add(self.recovery_volumes)
        self.opt["recovery_volumes"] = self.recovery_volumes

        lk = _group(page, t("g_links"))
        self.symlinks = Adw.SwitchRow(title=t("l_sym"))
        self.hardlinks = Adw.SwitchRow(title=t("l_hard"))
        self.owner = Adw.SwitchRow(title=t("l_owner"))
        for key, w in (("symlinks", self.symlinks), ("hardlinks", self.hardlinks), ("owner", self.owner)):
            lk.add(w)
            self.opt[key] = w

        d = _group(page, t("g_del_qo"))
        self.delete_mode = _combo(t("del_mode"), [t("del_perm"), t("del_trash")])
        self.quick_open = _combo(t("quick_open"), [t("qo_large"), t("qo_none"), t("qo_all")])
        d.add(self.delete_mode)
        d.add(self.quick_open)
        self.opt["quick_open"] = self.quick_open

        f = _group(page, t("g_features"))
        self.blake2 = Adw.SwitchRow(title=t("f_blake2"))
        self.dedup = Adw.SwitchRow(title=t("f_dedup"))
        self.save_name_time = Adw.SwitchRow(title=t("f_name_time"))
        for key, w in (("blake2", self.blake2), ("dedup", self.dedup), ("save_name_time", self.save_name_time)):
            f.add(w)
            self.opt[key] = w

        b = _group(page, t("g_backup"))
        self.name_by_date = Adw.SwitchRow(title=t("b_by_date"))
        self.date_mask = Adw.EntryRow(title=t("b_mask"), text="YYYYMMDDHHMMSS")
        self.keep_versions = Adw.SwitchRow(title=t("b_versions"))
        for w in (self.name_by_date, self.date_mask, self.keep_versions):
            b.add(w)
        self.opt.update(name_by_date=self.name_by_date, keep_versions=self.keep_versions)
        self.name_by_date.connect("notify::active", lambda *_: self._sync())

        x = _group(page, t("g_extra"), t("extra_desc"))
        self.extra_args = Adw.EntryRow(title=t("g_extra"))
        x.add(self.extra_args)

    def _page_files(self, page, _settings):
        self.files_group = _group(page, t("g_files"))
        add = Gtk.Button(label=t("add_more"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        add.connect("clicked", self._pick_more)
        self.files_group.set_header_suffix(add)
        self.file_rows = []
        self._fill_files()

        g = _group(page, t("g_filters"))
        self.exclude = Adw.EntryRow(title=t("exclude"))
        self.store_masks = Adw.EntryRow(title=t("store_only"), text=STORE_DEFAULT)
        self.paths = _combo(t("paths"), [t("p_relative"), t("p_none")])
        self.separate = Adw.SwitchRow(title=t("separate"))
        for w in (self.exclude, self.store_masks, self.paths, self.separate):
            g.add(w)
        self.opt.update(store_masks=self.store_masks, no_paths=self.paths)
        self.separate.connect("notify::active", lambda *_: self._sync())

    def _page_time(self, page, _settings):
        ft = _group(page, t("g_ftime"))
        self.store_mtime = Adw.SwitchRow(title=t("t_mtime"), active=True)
        self.store_ctime = Adw.SwitchRow(title=t("t_ctime"))
        self.store_atime = Adw.SwitchRow(title=t("t_atime"))
        self.high_precision = Adw.SwitchRow(title=t("t_precise"), active=True)
        self.preserve_atime = Adw.SwitchRow(title=t("t_keep_atime"))
        for key in ("store_mtime", "store_ctime", "store_atime", "high_precision", "preserve_atime"):
            ft.add(getattr(self, key))
            self.opt[key] = getattr(self, key)
        p = _group(page, t("g_process"))
        self.time_filter = _combo(t("include"), [t(k) for k in ("tf_any", "tf_1d", "tf_7d", "tf_30d", "tf_old")])
        p.add(self.time_filter)
        self.opt["newer_than"] = self.time_filter
        a = _group(page, t("g_arctime"))
        self.archive_time = _combo(t("set_arctime"), [t("at_now"), t("at_latest"), t("at_keep")])
        a.add(self.archive_time)
        self.opt["archive_time"] = self.archive_time

    def _page_comment(self, page, _settings):
        g = _group(page, t("g_comment"), t("comment_desc"))
        load = Gtk.Button(label=t("load_file"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        load.connect("clicked", self._load_comment)
        g.set_header_suffix(load)
        self.comment = Gtk.TextBuffer()
        view = Gtk.TextView(buffer=self.comment, wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10,
                            left_margin=10, right_margin=10)
        self.comment_box = Gtk.ScrolledWindow(child=view, min_content_height=260, css_classes=["card"])
        g.add(self.comment_box)
        self.opt["comment"] = self.comment_box

    # ---------------- behaviour
    def _summary(self):
        from .i18n import tn
        return self.files[0].name if len(self.files) == 1 else tn("n_items", len(self.files))

    @property
    def key(self):
        return self.keys[self.fmt.get_selected()]

    def _ext(self):
        return ".sfx" if self.sfx.get_active() and self.key in backend.SUPPORT["sfx"] else backend.default_ext(self.key)

    def _rename_ext(self):
        name = self.name.get_text()
        for ext in sorted({backend.default_ext(k) for k in self.keys} | {".sfx"}, key=len, reverse=True):
            if name.lower().endswith(ext):
                name = name[: -len(ext)]
                break
        self.name.set_text(name + self._ext())
        self._sync()

    def _sync(self):
        k = self.key
        have_rar = bool(rarfetch.find_rar())
        for opt, w in self.opt.items():
            w.set_sensitive(k in backend.SUPPORT[opt])
        if hasattr(self, "pw_row"):
            self.pw_row.set_subtitle((t("pw_set_names") if self.encrypt_names else t("pw_set"))
                                     if self.password else t("pw_none"))
        self.rar_banner.set_visible(k == "rar" and not have_rar)
        self.ok.set_sensitive(not (k == "rar" and not have_rar))
        if hasattr(self, "recovery_pct"):
            self.recovery_pct.set_sensitive(k == "rar" and self.recovery.get_active())
            self.recovery_volumes.set_sensitive(k == "rar" and self.split.get_value() > 0)
            self.delete_mode.set_sensitive(self.delete_after.get_active())
            self.date_mask.set_sensitive(k == "rar" and self.name_by_date.get_active())
        if hasattr(self, "separate"):
            self.name.set_sensitive(not self.separate.get_active())
        if getattr(self, "_last_sfx", None) != self.sfx.get_active():
            self._last_sfx = self.sfx.get_active()
            self._rename_ext()

    def _ask_password(self, *_):
        def done(pw, enc):
            self.password, self.encrypt_names = pw, enc
            self._sync()
        password_dialog(self.dlg, self.password, self.encrypt_names, done)

    def _fill_files(self):
        for r in self.file_rows:
            self.files_group.remove(r)
        self.file_rows = []
        for f in self.files:
            row = Adw.ActionRow(title=f.name, subtitle=str(f.parent), subtitle_lines=1)
            row.add_prefix(Gtk.Image(icon_name="folder-symbolic" if f.is_dir() else "text-x-generic-symbolic"))
            rm = Gtk.Button(icon_name="list-remove-symbolic", valign=Gtk.Align.CENTER, css_classes=["flat"],
                            tooltip_text=t("remove_from_list"), sensitive=len(self.files) > 1)
            rm.connect("clicked", lambda _b, f=f: self._remove_file(f))
            row.add_suffix(rm)
            self.files_group.add(row)
            self.file_rows.append(row)

    def _remove_file(self, f):
        self.files.remove(f)
        self._fill_files()

    def _pick_more(self, *_):
        def done(d, res):
            try:
                new = [Path(x.get_path()) for x in d.open_multiple_finish(res) if x.get_path()]
            except GLib.Error:
                return
            self.files += [f for f in new if f not in self.files]
            self._fill_files()
        Gtk.FileDialog(title=t("add_files_title")).open_multiple(self.parent, None, done)

    def _browse_save(self, *_):
        fd = Gtk.FileDialog(title=t("arc_name"), initial_name=self.name.get_text())
        dest = Path(self.dest.get_text()).expanduser()
        if dest.is_dir():
            fd.set_initial_folder(Gio.File.new_for_path(str(dest)))

        def done(d, res):
            try:
                p = Path(d.save_finish(res).get_path())
            except GLib.Error:
                return
            self.dest.set_text(str(p.parent))
            self.name.set_text(p.name)
        fd.save(self.parent, None, done)

    def _load_comment(self, *_):
        def done(d, res):
            try:
                path = d.open_finish(res).get_path()
                self.comment.set_text(Path(path).read_text(errors="replace"))
            except (GLib.Error, OSError):
                pass
        Gtk.FileDialog(title=t("comment_file")).open(self.parent, None, done)

    def _fetch_rar(self, *_):
        self.rar_btn.set_sensitive(False)
        self.rar_banner.set_subtitle(t("downloading"))

        def work():
            try:
                rarfetch.install(lambda f: GLib.idle_add(self.rar_banner.set_subtitle,
                                                         t("downloading_pct", p=int(f * 100))))
                err = None
            except Exception as e:  # network / disk errors are shown to the user
                err = str(e)
            GLib.idle_add(done, err)

        def done(err):
            if err:
                self.rar_banner.set_subtitle(t("download_fail", e=err))
                self.rar_btn.set_sensitive(True)
            self._sync()
        threading.Thread(target=work, daemon=True).start()

    def _ok(self, *_):
        name = self.name.get_text().strip()
        if not name or not self.files:
            return
        k = self.key
        newer, older = TIME_FILTER[self.time_filter.get_selected()]
        buf = self.comment
        o = {
            "password": self.password, "encrypt_names": self.encrypt_names,
            "level": self.level.get_selected(), "volume_mb": int(self.split.get_value()),
            "update_mode": backend.UPDATE_MODES[self.update_mode.get_selected()],
            "dictionary_mb": DICT_SIZES[self.dictionary.get_selected()],
            "solid": self.solid.get_active(), "sfx": self.sfx.get_active(),
            "test_after": self.test_after.get_active(), "lock": self.lock.get_active(),
            "recovery": int(self.recovery_pct.get_value()) if self.recovery.get_active() else 0,
            "recovery_volumes": int(self.recovery_volumes.get_value()),
            "delete_after": self.delete_after.get_active(),
            "symlinks": self.symlinks.get_active(), "hardlinks": self.hardlinks.get_active(),
            "owner": self.owner.get_active(), "quick_open": QUICK_OPEN[self.quick_open.get_selected()],
            "blake2": self.blake2.get_active(), "dedup": self.dedup.get_active(),
            "save_name_time": self.save_name_time.get_active(),
            "exclude": self.exclude.get_text().split(), "store_masks": self.store_masks.get_text().split(),
            "no_paths": self.paths.get_selected() == 1,
            "name_by_date": self.date_mask.get_text().strip() if self.name_by_date.get_active() else "",
            "keep_versions": self.keep_versions.get_active(),
            "store_mtime": self.store_mtime.get_active(), "store_ctime": self.store_ctime.get_active(),
            "store_atime": self.store_atime.get_active(), "high_precision": self.high_precision.get_active(),
            "preserve_atime": self.preserve_atime.get_active(), "newer_than": newer, "older_than": older,
            "archive_time": ARCHIVE_TIME[self.archive_time.get_selected()],
            "comment": buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip(),
            "extra_args": self.extra_args.get_text().strip(),
        }
        o = {key: v for key, v in o.items() if key not in backend.SUPPORT or k in backend.SUPPORT[key]}
        self.confirmed = True
        self.dlg.close()
        self.on_ok({
            **o, "archive": str(Path(self.dest.get_text()).expanduser() / name), "fmt": k,
            "files": [str(f) for f in self.files], "separate": self.separate.get_active(),
            "delete_mode": "trash" if self.delete_mode.get_selected() == 1 else "delete",
            "ext": self._ext(),
        })


class ExtractDialog:
    """on_ok(dest, overwrite, password)."""

    def __init__(self, parent, title, dest, need_password, on_ok):
        dlg, page, ok = _dialog(t("extract_title"), t("tb_extract"))
        g = Adw.PreferencesGroup(title=t("g_dest"), description=title)
        page.add(g)
        self.dest = Adw.EntryRow(title=t("folder"), text=str(dest))
        self.dest.add_suffix(_folder_button(self.dest, parent))
        self.mode = _combo(t("same_name"), [t("ow_all"), t("ow_skip"), t("ow_rename_new"), t("ow_rename_old")])
        g.add(self.dest)
        g.add(self.mode)
        self.pw = Adw.PasswordEntryRow(title=t("pw_ph"))
        if need_password:
            pg = Adw.PreferencesGroup(title=t("encrypted_arc"))
            pg.add(self.pw)
            page.add(pg)

        def go(*_):
            dlg.close()
            on_ok(Path(self.dest.get_text()).expanduser(), OVERWRITE[self.mode.get_selected()],
                  self.pw.get_text() or None)
        ok.connect("clicked", go)
        dlg.present(parent)


def info_dialog(parent, info):
    dlg = Adw.Dialog(title=t("info_title"), content_width=460)
    tv = Adw.ToolbarView()
    tv.add_top_bar(Adw.HeaderBar())
    page = Adw.PreferencesPage()
    tv.set_content(page)
    dlg.set_child(tv)
    files = [e for e in info.entries if not e.is_dir]
    size = sum(e.size for e in files)
    packed = info.physical_size or sum(e.packed for e in files)
    ratio = f"{packed * 100 / size:.1f}%" if size else "—"
    g = Adw.PreferencesGroup(title=Path(info.path).name)
    page.add(g)
    encrypted = (t("yes_names") if info.headers_encrypted else t("yes")) if info.encrypted else t("no")
    rows = [
        (t("i_format"), info.type or "—"),
        (t("i_location"), str(Path(info.path).parent)),
        (t("i_contents"), t("i_contents_val", f=len(files), d=len(info.entries) - len(files))),
        (t("i_size"), GLib.format_size(size)),
        (t("i_arcsize"), GLib.format_size(packed)),
        (t("i_ratio"), ratio),
        (t("i_solid"), t("yes") if info.solid else t("no")),
        (t("i_encrypted"), encrypted),
    ]
    for label, val in rows:
        g.add(Adw.ActionRow(title=label, subtitle=val, subtitle_selectable=True, css_classes=["property"]))
    if info.comment:
        cg = Adw.PreferencesGroup(title=t("tab_comment"))
        lbl = Gtk.Label(label=info.comment, wrap=True, selectable=True, xalign=0,
                        css_classes=["card", "monospace"], margin_top=6)
        lbl.set_margin_start(12)
        cg.add(lbl)
        page.add(cg)
    dlg.present(parent)


def ask_text(parent, heading, body, initial, ok_label, on_ok, password=False, multiline=False):
    dlg = Adw.AlertDialog(heading=heading, body=body or "")
    dlg.add_response("cancel", t("cancel"))
    dlg.add_response("ok", ok_label)
    dlg.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    dlg.set_default_response("ok")
    if multiline:
        buf = Gtk.TextBuffer(text=initial or "")
        view = Gtk.TextView(buffer=buf, wrap_mode=Gtk.WrapMode.WORD_CHAR, monospace=True,
                            top_margin=8, bottom_margin=8, left_margin=8, right_margin=8)
        sw = Gtk.ScrolledWindow(child=view, min_content_height=160, css_classes=["card"])
        dlg.set_extra_child(sw)
        get = lambda: buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
    else:
        entry = Gtk.PasswordEntry(show_peek_icon=True) if password else Gtk.Entry(text=initial or "")
        entry.set_property("activates-default", True)
        dlg.set_extra_child(entry)
        get = entry.get_text
        if not password and initial and "." in initial:
            GLib.idle_add(entry.select_region, 0, initial.rfind("."))

    def resp(_d, r):
        if r == "ok":
            on_ok(get())
    dlg.connect("response", resp)
    dlg.present(parent)


def confirm(parent, heading, body, ok_label, on_ok, destructive=True):
    dlg = Adw.AlertDialog(heading=heading, body=body or "")
    dlg.add_response("cancel", t("cancel"))
    dlg.add_response("ok", ok_label)
    dlg.set_response_appearance("ok", Adw.ResponseAppearance.DESTRUCTIVE if destructive
                                else Adw.ResponseAppearance.SUGGESTED)
    dlg.connect("response", lambda _d, r: r == "ok" and on_ok())
    dlg.present(parent)


def error(parent, heading, body):
    dlg = Adw.AlertDialog(heading=heading, body=body or "")
    dlg.add_response("ok", t("ok"))
    dlg.present(parent)
