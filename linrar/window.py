"""Main window: browse the filesystem and archives in one list, run archive commands."""
import os
import shutil
import tempfile
import threading
from datetime import datetime
from pathlib import Path

from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk

from . import AUTHOR, AUTHOR_URL, ICON, NAME, REPO_URL, __version__, backend, dialogs, i18n, integration, rarfetch
from .i18n import t, tn

CSS = """
.wx-toolbar { padding: 4px 8px; border-bottom: 1px solid alpha(currentColor, .10); }
.wx-tool { padding: 6px 12px; min-width: 64px; }
.wx-tool label { font-size: 0.86em; }
.wx-status { padding: 4px 12px; border-top: 1px solid alpha(currentColor, .10); font-size: 0.9em; }
.wx-status progressbar { min-width: 180px; }
.wx-path { min-width: 360px; }
"""

_ct_cache = {}


def _kind(name, is_dir):
    """(GIcon, description) for a file name, cached by content type."""
    if is_dir:
        return Gio.ThemedIcon.new("folder"), t("folder")
    ct, _ = Gio.content_type_guess(name, None)
    if ct not in _ct_cache:
        _ct_cache[ct] = (Gio.content_type_get_icon(ct), Gio.content_type_get_description(ct))
    return _ct_cache[ct]


def _fmt_time(ts):
    return datetime.fromtimestamp(ts).strftime(t("date_fmt")) if ts else ""


class Row(GObject.Object):
    __gtype_name__ = "LinrarRow"

    def __init__(self, name, path, is_dir, size=0, packed=None, mtime_key="", mtime="", encrypted=False):
        super().__init__()
        self.name, self.path, self.is_dir = name, path, is_dir
        self.size, self.packed = size, packed
        self.mtime_key, self.mtime, self.encrypted = mtime_key, mtime, encrypted
        self.gicon, self.kind = _kind(name, is_dir)


def _cmp(a, b):
    return (a > b) - (a < b)


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Linrar", default_width=1100, default_height=680)
        self.settings = integration.load_settings()
        self.mode = "fs"  # or "archive"
        self.cwd = Path.home()
        self.info = None  # backend.ArchiveInfo when mode == "archive"
        self.tree = {}
        self.apath = None
        self.inner = ""
        self.passwords = {}  # archive path -> password for this session
        self.job = None
        self.oneshot = False  # opened from a file-manager menu: close after the job
        self.show_hidden = False
        self._tmpdirs = []
        self._dragging = False

        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._build_actions(app)
        self._build_ui()
        self.connect("close-request", self._cleanup)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.toasts = Adw.ToastOverlay()
        tv = Adw.ToolbarView(top_bar_style=Adw.ToolbarStyle.FLAT)
        self.toasts.set_child(tv)
        self.set_content(self.toasts)

        # header: up, path, search, menu
        hb = Adw.HeaderBar()
        up = Gtk.Button(icon_name="go-up-symbolic", tooltip_text=t("tip_up"), action_name="win.up")
        hb.pack_start(up)
        self.path_entry = Gtk.Entry(hexpand=True, css_classes=["wx-path"])
        self.path_entry.connect("activate", self._on_path_entry)
        hb.set_title_widget(self.path_entry)
        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=self._main_menu(),
                                  tooltip_text=t("tip_menu"), primary=True)
        hb.pack_end(menu_btn)
        self.search_btn = Gtk.ToggleButton(icon_name="system-search-symbolic", tooltip_text=t("tip_find"))
        hb.pack_end(self.search_btn)
        tv.add_top_bar(hb)

        # toolbar: the classic command row, as flat icon+label buttons
        bar = Gtk.Box(spacing=2, css_classes=["wx-toolbar"])
        for icon, label, action, tip in [
            ("list-add-symbolic", t("tb_add"), "add", t("tip_add")),
            ("folder-download-symbolic", t("tb_extract"), "extract", t("tip_extract")),
            ("object-select-symbolic", t("tb_test"), "test", t("tip_test")),
            ("view-reveal-symbolic", t("tb_view"), "view", t("tip_view")),
            ("user-trash-symbolic", t("tb_delete"), "delete", t("tip_delete")),
            ("edit-find-symbolic", t("tb_find"), "find", t("tip_find")),
            ("help-about-symbolic", t("tb_info"), "info", t("tip_info")),
            ("applications-engineering-symbolic", t("tb_repair"), "repair", t("tip_repair")),
        ]:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            box.append(Gtk.Image(icon_name=icon, pixel_size=22))
            box.append(Gtk.Label(label=label))
            bar.append(Gtk.Button(child=box, action_name=f"win.{action}", tooltip_text=tip,
                                  css_classes=["flat", "wx-tool"]))
        tv.add_top_bar(bar)

        self.search_bar = Gtk.SearchBar()
        self.search_entry = Gtk.SearchEntry(placeholder_text=t("search_ph"), hexpand=True)
        clamp = Adw.Clamp(maximum_size=560, child=self.search_entry)
        self.search_bar.set_child(clamp)
        self.search_bar.connect_entry(self.search_entry)
        self.search_bar.set_key_capture_widget(self)
        self.search_btn.bind_property("active", self.search_bar, "search-mode-enabled",
                                      GObject.BindingFlags.BIDIRECTIONAL)
        self.search_entry.connect("search-changed", lambda *_: self.refresh())
        tv.add_top_bar(self.search_bar)

        # file list
        self.store = Gio.ListStore(item_type=Row)
        self.filter = Gtk.CustomFilter.new(self._filter_fn)
        filtered = Gtk.FilterListModel(model=self.store, filter=self.filter)
        self.cv = Gtk.ColumnView(show_column_separators=False, css_classes=["data-table"], hexpand=True,
                                 vexpand=True)
        dirs_first = Gtk.CustomSorter.new(lambda a, b, *_: _cmp(not a.is_dir, not b.is_dir))
        multi = Gtk.MultiSorter()
        multi.append(dirs_first)
        multi.append(self.cv.get_sorter())
        self.sel = Gtk.MultiSelection(model=Gtk.SortListModel(model=filtered, sorter=multi))
        self.sel.connect("selection-changed", lambda *_: self._update_state())
        self.sel.connect("items-changed", lambda *_: self._update_state())
        self.cv.set_model(self.sel)
        self.cv.connect("activate", self._on_activate)

        self.name_col = self._column(t("col_name"), lambda r: r.name, lambda r: r.name.casefold(), expand=True, icon=True)
        self._column(t("col_size"), lambda r: "" if r.is_dir and not r.size else GLib.format_size(r.size),
                     lambda r: r.size, align=1)
        self.packed_col = self._column(t("col_packed"), lambda r: "" if r.packed is None or r.is_dir
                                       else GLib.format_size(r.packed), lambda r: r.packed or 0, align=1)
        self._column(t("col_type"), lambda r: r.kind, lambda r: r.kind.casefold(), width=170)
        self._column(t("col_modified"), lambda r: r.mtime, lambda r: r.mtime_key, width=150)
        self.cv.sort_by_column(self.name_col, Gtk.SortType.ASCENDING)

        scroller = Gtk.ScrolledWindow(child=self.cv)
        self.empty = Adw.StatusPage(icon_name="folder-symbolic", title=t("empty_title"),
                                    description=t("empty_desc"))
        self.stack = Gtk.Stack()
        self.stack.add_named(scroller, "list")
        self.stack.add_named(self.empty, "empty")
        tv.set_content(self.stack)

        # context menu, keys local to the list, drag & drop
        self.ctx_menu = Gtk.PopoverMenu.new_from_model(self._context_menu())
        self.ctx_menu.set_parent(self.cv)
        self.ctx_menu.set_has_arrow(False)
        rc = Gtk.GestureClick(button=3)
        rc.connect("pressed", self._on_right_click)
        self.cv.add_controller(rc)
        keys = Gtk.ShortcutController()
        for trig, act in [("Delete", "win.delete"), ("F2", "win.rename"), ("BackSpace", "win.up")]:
            keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string(trig),
                                           action=Gtk.NamedAction.new(act)))
        self.cv.add_controller(keys)

        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self._on_drop)
        self.stack.add_controller(drop)
        drag = Gtk.DragSource(actions=Gdk.DragAction.COPY)
        drag.connect("prepare", self._on_drag_prepare)
        drag.connect("drag-end", lambda *_: setattr(self, "_dragging", False))
        self.cv.add_controller(drag)

        # status bar
        status = Gtk.Box(spacing=10, css_classes=["wx-status"])
        self.lock_icon = Gtk.Image(icon_name="channel-secure-symbolic", tooltip_text=t("tip_encrypted"), visible=False)
        self.status = Gtk.Label(xalign=0, hexpand=True, ellipsize=3)
        self.progress = Gtk.ProgressBar(valign=Gtk.Align.CENTER, visible=False)
        self.progress_label = Gtk.Label(visible=False, css_classes=["dim-label"])
        self.cancel_btn = Gtk.Button(icon_name="process-stop-symbolic", tooltip_text=t("cancel"),
                                     css_classes=["flat", "circular"], visible=False)
        self.cancel_btn.connect("clicked", lambda *_: self.job and self.job.cancel())
        for w in (self.lock_icon, self.status, self.progress_label, self.progress, self.cancel_btn):
            status.append(w)
        tv.add_bottom_bar(status)

    def _column(self, title, text, key, expand=False, align=0, icon=False, width=0):
        factory = Gtk.SignalListItemFactory()

        def setup(_f, li):
            label = Gtk.Label(xalign=align, ellipsize=3, hexpand=True)
            if icon:
                box = Gtk.Box(spacing=8)
                box.append(Gtk.Image(pixel_size=16))
                box.append(label)
                child = box
            else:
                child = label
            # right-click selects the row under the pointer before the menu opens
            g = Gtk.GestureClick(button=3)
            g.connect("pressed", lambda *_: self._select_for_menu(li.get_position()))
            child.add_controller(g)
            li.set_child(child)

        def bind(_f, li):
            row, child = li.get_item(), li.get_child()
            if icon:
                child.get_first_child().set_from_gicon(row.gicon)
                child.get_last_child().set_text(text(row))
            else:
                child.set_text(text(row))
            if align and isinstance(child, Gtk.Label):
                child.add_css_class("numeric")

        factory.connect("setup", setup)
        factory.connect("bind", bind)
        col = Gtk.ColumnViewColumn(title=title, factory=factory, expand=expand, resizable=True)
        if width:
            col.set_fixed_width(width)
        col.set_sorter(Gtk.CustomSorter.new(lambda a, b, *_: _cmp(key(a), key(b))))
        self.cv.append_column(col)
        return col

    def _main_menu(self):
        m = Gio.Menu()
        s1 = Gio.Menu()
        s1.append(t("m_open"), "win.open")
        s1.append(t("m_reload"), "win.reload")
        m.append_section(None, s1)
        s2 = Gio.Menu()
        s2.append(t("m_rename"), "win.rename")
        s2.append(t("m_comment"), "win.comment")
        s2.append(t("m_protect"), "win.protect")
        s2.append(t("m_lock"), "win.lock")
        m.append_section(t("m_archive"), s2)
        s3 = Gio.Menu()
        s3.append(t("m_hidden"), "win.show-hidden")
        m.append_section(None, s3)
        s4 = Gio.Menu()
        s4.append(t("m_prefs"), "win.prefs")
        s4.append(t("m_about"), "win.about")
        m.append_section(None, s4)
        return m

    def _context_menu(self):
        m = Gio.Menu()
        a = Gio.Menu()
        a.append(t("open"), "win.view")
        a.append(t("c_extract_here"), "win.extract-here")
        a.append(t("c_extract_to"), "win.extract")
        a.append(t("c_add"), "win.add")
        a.append(t("tb_test"), "win.test")
        m.append_section(None, a)
        b = Gio.Menu()
        b.append(t("m_rename"), "win.rename")
        b.append(t("tb_delete"), "win.delete")
        m.append_section(None, b)
        return m

    # ------------------------------------------------------------------ actions
    def _build_actions(self, app):
        acts = {
            "add": (self.on_add, ["<Alt>a"]),
            "extract": (self.on_extract, ["<Alt>e"]),
            "extract-here": (self.on_extract_here, ["<Alt>w"]),
            "test": (self.on_test, ["<Alt>t"]),
            "view": (self.on_view, ["<Alt>v"]),
            "delete": (self.on_delete, []),
            "rename": (self.on_rename, []),
            "find": (lambda: self.search_btn.set_active(not self.search_btn.get_active()), ["<Control>f", "F3"]),
            "info": (self.on_info, ["<Alt>i"]),
            "repair": (self.on_repair, ["<Alt>r"]),
            "comment": (self.on_comment, ["<Alt>m"]),
            "protect": (self.on_protect, ["<Alt>p"]),
            "lock": (self.on_lock, ["<Alt>l"]),
            "open": (self.on_open, ["<Control>o"]),
            "up": (self.on_up, ["<Alt>Up"]),
            "reload": (self.reload, ["F5", "<Control>r"]),
            "prefs": (self.on_prefs, ["<Control>comma"]),
            "about": (self.on_about, []),
        }
        self.actions = {}
        for name, (fn, accels) in acts.items():
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, fn=fn: fn())
            self.add_action(a)
            self.actions[name] = a
            if accels:
                app.set_accels_for_action(f"win.{name}", accels)
        hidden = Gio.SimpleAction.new_stateful("show-hidden", None, GLib.Variant("b", False))
        hidden.connect("change-state", self._toggle_hidden)
        self.add_action(hidden)
        app.set_accels_for_action("win.show-hidden", ["<Control>h"])
        for name, fn in (("open-path", self.open_path), ("show-folder", self.launch)):
            a = Gio.SimpleAction.new(name, GLib.VariantType("s"))
            a.connect("activate", lambda _a, p, fn=fn: fn(p.get_string()))
            self.add_action(a)

    def _toggle_hidden(self, action, value):
        action.set_state(value)
        self.show_hidden = value.get_boolean()
        self.refresh()

    # ------------------------------------------------------------------ navigation
    def open_path(self, path):
        p = Path(path).expanduser()
        if p.is_dir():
            self.browse(p)
        elif p.is_file() and backend.is_archive(p):
            self.open_archive(p)
        elif p.is_file():
            self.browse(p.parent)
            self.launch(str(p))
        else:
            self.toast(t("not_found", p=p))

    def browse(self, path, select=None):
        self.mode, self.info, self.apath, self.inner = "fs", None, None, ""
        self.cwd = Path(path)
        self.search_entry.set_text("")
        self.refresh(select)

    def open_archive(self, path, inner=""):
        path = Path(path).resolve()
        key = str(path)

        def done(info):
            self.mode, self.info, self.apath = "archive", info, path
            self.tree = backend.tree(info.entries)
            self.inner = inner if inner in self.tree else ""
            self.search_entry.set_text("")
            self.refresh()
        self.run_task(t("j_opening"), lambda p, j, pw: backend.list_archive(path, pw), done, password_for=key,
                      quiet=True)

    def reload(self):
        if self.mode == "archive":
            self.open_archive(self.apath, self.inner)
        else:
            self.refresh()

    def on_up(self):
        if self.mode == "archive":
            if self.inner:
                self.inner = self.inner.rpartition("/")[0]
                self.refresh()
            else:
                self.browse(self.apath.parent, select=self.apath.name)
        elif self.cwd.parent != self.cwd:
            self.browse(self.cwd.parent, select=self.cwd.name)

    def _on_path_entry(self, entry):
        text = entry.get_text().strip()
        if self.mode == "archive" and text.startswith(str(self.apath)):
            inner = text[len(str(self.apath)):].strip("/")
            if inner in self.tree:
                self.inner = inner
                self.refresh()
                return
        self.open_path(text)

    def _on_activate(self, _cv, pos):
        row = self.sel.get_item(pos)
        if row.is_dir:
            if self.mode == "archive":
                self.inner = row.path
                self.search_entry.set_text("")
                self.refresh()
            else:
                self.browse(row.path)
        elif self.mode == "fs" and backend.is_archive(row.path):
            self.open_archive(row.path)
        else:
            self.on_view()

    def refresh(self, select=None):
        query = self.search_entry.get_text().strip().casefold()
        rows = []
        if self.mode == "fs":
            try:
                with os.scandir(self.cwd) as it:
                    for e in it:
                        if not self.show_hidden and e.name.startswith("."):
                            continue
                        try:
                            is_dir = e.is_dir()
                            st = e.stat()
                        except OSError:
                            continue
                        rows.append(Row(e.name, e.path, is_dir, 0 if is_dir else st.st_size, None,
                                        st.st_mtime, _fmt_time(st.st_mtime)))
            except OSError as err:
                self.toast(t("folder_error", e=err.strerror))
            self.path_entry.set_text(str(self.cwd))
            self.set_title(f"{self.cwd.name or '/'} — Linrar")
            self.path_entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "folder-symbolic")
        else:
            if query:  # Find: search the whole archive, not only this folder
                entries = [e for e in self.info.entries if query in e.name.casefold()]
                names = lambda e: e.path
            else:
                entries = self.tree.get(self.inner, [])
                names = lambda e: e.name
            for e in entries:
                rows.append(Row(names(e), e.path.strip("/"), e.is_dir, e.size, e.packed, e.mtime,
                                self._arc_time(e.mtime), e.encrypted))
            self.path_entry.set_text(str(self.apath) + ("/" + self.inner if self.inner else ""))
            self.set_title(f"{self.apath.name} — Linrar")
            self.path_entry.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "package-x-generic-symbolic")
        self.packed_col.set_visible(self.mode == "archive")
        self.lock_icon.set_visible(self.mode == "archive" and self.info.encrypted)
        self.store.splice(0, self.store.get_n_items(), rows)
        self.filter.changed(Gtk.FilterChange.DIFFERENT)
        if select:
            for i in range(self.sel.get_n_items()):
                if self.sel.get_item(i).name == select:
                    self.sel.select_item(i, True)
                    self.cv.scroll_to(i, None, Gtk.ListScrollFlags.FOCUS, None)
                    break
        self._update_state()

    @staticmethod
    def _arc_time(s):
        try:
            return datetime.strptime(s, "%Y-%m-%d %H:%M").strftime(t("date_fmt"))
        except ValueError:
            return s

    def _filter_fn(self, row, *_):
        q = self.search_entry.get_text().strip().casefold()
        return self.mode == "archive" or not q or q in row.name.casefold()

    # ------------------------------------------------------------------ selection & state
    def selected(self):
        bits = self.sel.get_selection()
        return [self.sel.get_item(bits.get_nth(i)) for i in range(bits.get_size())]

    def _select_for_menu(self, pos):
        if pos != Gtk.INVALID_LIST_POSITION and not self.sel.is_selected(pos):
            self.sel.select_item(pos, True)

    def target_archives(self):
        """Archives a command applies to: the open one, or selected archive files."""
        if self.mode == "archive":
            return [self.apath]
        return [Path(r.path) for r in self.selected() if not r.is_dir and backend.is_archive(r.path)]

    def _update_state(self):
        sel = self.selected()
        files = [r for r in sel if not r.is_dir]
        arcs = self.target_archives()
        in_arc = self.mode == "archive"
        rar = in_arc and self.info.is_rar
        have_rar = bool(rarfetch.find_rar())
        # same rule as adding to an open archive: only RAR, 7Z and ZIP can be changed in place
        editable = not in_arc or self.info.is_rar or self.info.type.lower() in ("7z", "zip")
        en = {
            "add": in_arc or bool(sel),
            "extract": bool(arcs),
            "extract-here": bool(arcs),
            "test": bool(arcs),
            "view": len(files) == 1,
            "delete": bool(sel) and editable,
            "rename": len(sel) == 1 and editable,
            "info": len(arcs) == 1,
            "repair": len(arcs) == 1 and str(arcs[0]).lower().endswith(".rar") and have_rar,
            "comment": rar and have_rar,
            "protect": rar and have_rar,
            "lock": rar and have_rar,
        }
        for k, v in en.items():
            self.actions[k].set_enabled(v and self.job is None)

        n = self.sel.get_n_items()
        self.stack.set_visible_child_name("list" if n else "empty")
        if self.search_entry.get_text().strip():
            self.empty.set_title(t("no_results"))
            self.empty.set_description(None)
        else:
            self.empty.set_title(t("empty_title"))
            self.empty.set_description(t("empty_desc"))
        if sel:
            size = sum(r.size for r in sel)
            self.status.set_text(t("st_selected", items=tn("n_items", len(sel)), s=GLib.format_size(size)))
        else:
            items = [self.sel.get_item(i) for i in range(n)]
            nf = sum(1 for r in items if not r.is_dir)
            size = sum(r.size for r in items)  # fs folders are 0; archive folders hold their content size
            text = t("st_list", f=nf, d=n - nf, s=GLib.format_size(size))
            if in_arc:
                text = f"{self.info.type}  ·  {text}  ·  " + t("st_archive", s=GLib.format_size(self.info.physical_size))
            self.status.set_text(text)

    # ------------------------------------------------------------------ background jobs
    def run_task(self, title, work, done=None, password_for=None, quiet=False):
        """Run work(progress, job, password) in a thread; ask for a password and retry if needed."""
        if self.job:
            self.toast(t("busy"))
            return
        job = self.job = backend.Job()
        self._update_state()
        self.progress.set_fraction(0)
        self.progress_label.set_text(title + "…")
        for w in (self.progress, self.progress_label, self.cancel_btn):
            w.set_visible(True)
        state = {"frac": False}

        def pulse():
            if self.job is not job:
                return False
            if not state["frac"]:
                self.progress.pulse()
            return True
        GLib.timeout_add(120, pulse)

        def progress(f):
            state["frac"] = True
            GLib.idle_add(self.progress.set_fraction, f)

        def thread():
            try:
                res, err = work(progress, job, self.passwords.get(password_for)), None
            except Exception as e:  # reported in finish()
                res, err = None, e
            GLib.idle_add(finish, res, err)

        def finish(res, err):
            self.job = None
            for w in (self.progress, self.progress_label, self.cancel_btn):
                w.set_visible(False)
            self._update_state()
            if isinstance(err, backend.PasswordError) and password_for:
                had = password_for in self.passwords
                name = Path(password_for).name

                def retry(pw):
                    self.passwords[password_for] = pw
                    self.run_task(title, work, done, password_for, quiet)
                dialogs.ask_text(self, t("pw_needed") if not had else t("pw_wrong"),
                                 t("pw_body", n=name), "", t("ok"), retry, password=True)
            elif isinstance(err, backend.Cancelled):
                self.toast(t("cancelled"))
            elif err:
                dialogs.error(self, t("failed", t=title), str(err))
            elif done:
                done(res)
        threading.Thread(target=thread, daemon=True).start()

    def chain(self, steps, on_all_done=None):
        """Run (title, work, password_for) steps one after another."""
        if not steps:
            if on_all_done:
                on_all_done()
            return
        title, work, key = steps[0]
        self.run_task(title, work, lambda _r: self.chain(steps[1:], on_all_done), password_for=key)

    def _finish_oneshot(self):
        if self.oneshot:
            self.close()

    # ------------------------------------------------------------------ commands
    def on_add(self, files=None):
        if self.mode == "archive" and files is None:
            fd = Gtk.FileDialog(title=t("add_to_title", n=self.apath.name))
            fd.open_multiple(self, None, lambda d, r: self._add_to_open(self._finish_files(d.open_multiple_finish, r)))
            return
        if self.mode == "archive":
            return self._add_to_open(files)
        files = files or [r.path for r in self.selected()]
        if files:
            dialogs.AddDialog(self, files, self.settings, self._do_add,
                              on_cancel=self._finish_oneshot)

    @staticmethod
    def _finish_files(fn, res):
        try:
            return [f.get_path() for f in fn(res) if f.get_path()]
        except GLib.Error:
            return []

    def _add_to_open(self, files):
        if not files:
            return
        typ = self.info.type.lower()
        fmt = "rar" if self.info.is_rar else "7z" if typ == "7z" else "zip" if typ == "zip" else None
        if not fmt:
            dialogs.error(self, t("e_add_title"), t("e_add_body", t=self.info.type))
            return
        # shortcut: files go to the archive root, not the folder being viewed.
        a = self.apath
        self.run_task(t("j_adding"),
                      lambda p, j, pw: backend.add(a, files, fmt, self.settings["level"], pw, progress=p, job=j),
                      lambda _r: (self.toast(t("added", items=tn("n_items", len(files)))), self.reload()), password_for=str(a))

    def _do_add(self, o):
        archive = Path(o.pop("archive"))
        if o["fmt"].startswith("tar.") and archive.exists():
            dialogs.confirm(self, t("exists_title"), t("exists_body", n=archive.name), t("overwrite"),
                            lambda: self._start_add(archive, o))
        else:
            self._start_add(archive, o)

    def _start_add(self, archive, o):
        files = o.pop("files")
        separate, ext = o.pop("separate", False), o.pop("ext", "")
        trash = o.pop("delete_mode", "delete") == "trash" and o.get("delete_after")
        if trash:
            o["delete_after"] = False  # we move them to the trash ourselves after success
        if separate:
            jobs = [(archive.parent / ((Path(f).stem if Path(f).is_file() else Path(f).name) + ext), [f])
                    for f in files]
        else:
            jobs = [(archive, files)]
        steps = [(t("j_compressing"), lambda p, j, _pw, a=a, fs=fs: backend.add(a, fs, progress=p, job=j, **o), None)
                 for a, fs in jobs]

        def done():
            if trash:
                for f in files:
                    try:
                        Gio.File.new_for_path(f).trash(None)
                    except GLib.Error as e:
                        self.toast(t("trash_fail", n=Path(f).name, e=e.message))
            last = jobs[-1][0]
            made = last if last.exists() or not ext == ".sfx" else last.with_suffix(".sfx")
            self.refresh(select=made.name if self.mode == "fs" and made.parent == self.cwd else None)
            title = t("created_one", n=made.name) if len(jobs) == 1 else t("created_many", n=len(jobs))
            self.toasts.add_toast(Adw.Toast(title=title, button_label=t("open"), action_name="win.open-path",
                                            action_target=GLib.Variant("s", str(made))))
            self._finish_oneshot()
        self.chain(steps, done)

    def _default_dest(self, archive):
        name = archive.name
        for ext in (".tar.gz", ".tar.xz", ".tar.zst", ".tar.bz2"):
            if name.lower().endswith(ext):
                return archive.parent / name[: -len(ext)]
        stem = archive.stem
        if stem.lower().rsplit(".", 1)[-1].startswith("part"):
            stem = stem.rsplit(".", 1)[0]
        return archive.parent / stem

    def on_extract(self):
        arcs = self.target_archives()
        if not arcs:
            return
        if self.mode == "archive":
            members = [r.path for r in self.selected()]
            what = tn("n_items", len(members)) if members else t("all_in", n=self.apath.name)
            need_pw = self.info.encrypted and str(self.apath) not in self.passwords
        else:
            members, need_pw = [], False
            what = arcs[0].name if len(arcs) == 1 else t("many_arcs", n=len(arcs))
        dest = self._default_dest(arcs[0]) if len(arcs) == 1 else arcs[0].parent

        def go(dest, mode, pw):
            if pw:
                for a in arcs:
                    self.passwords[str(a)] = pw
            if len(arcs) == 1:
                self._extract([(arcs[0], dest, members)], mode)
            else:
                self._extract([(a, dest / self._default_dest(a).name, []) for a in arcs], mode)
        dialogs.ExtractDialog(self, what, dest, need_pw, go)

    def on_extract_here(self, to_folder=False):
        arcs = self.target_archives()
        members = [r.path for r in self.selected()] if self.mode == "archive" else []
        self._extract([(a, self._default_dest(a) if to_folder else a.parent, members) for a in arcs], "t")

    def _extract(self, items, overwrite):
        # shortcut: selected members keep their full in-archive path under dest (7z has no "strip prefix").
        steps = [(t("j_extracting"),
                  lambda p, j, pw, a=a, d=d, m=m: backend.extract(a, d, m, pw, overwrite, p, j), str(a))
                 for a, d, m in items]
        last = items[-1][1]

        def done():
            if self.mode == "fs":
                self.refresh()
            toast = Adw.Toast(title=t("extract_done"), button_label=t("open_folder"),
                          action_name="win.show-folder", action_target=GLib.Variant("s", str(last)))
            self.toasts.add_toast(toast)
            self._finish_oneshot()
        self.chain(steps, done)

    def on_test(self):
        arcs = self.target_archives()
        steps = [(t("j_testing"), lambda p, j, pw, a=a: backend.test(a, pw, p, j), str(a)) for a in arcs]
        self.chain(steps, lambda: self.toast(
            t("test_ok_many", n=len(arcs)) if len(arcs) > 1 else t("test_ok")))

    def on_view(self):
        files = [r for r in self.selected() if not r.is_dir]
        if len(files) != 1:
            return
        row = files[0]
        if self.mode == "fs":
            return self.launch(row.path)
        tmp = tempfile.mkdtemp(prefix="linrar-")
        self._tmpdirs.append(tmp)
        a = self.apath
        self.run_task(t("j_opening"), lambda p, j, pw: backend.extract(a, tmp, [row.path], pw, "a", p, j),
                      lambda _r: self.launch(os.path.join(tmp, row.path)), password_for=str(a))

    def launch(self, path):
        f = Gio.File.new_for_path(path)
        Gtk.FileLauncher.new(f).launch(self, None, None)

    def on_delete(self):
        rows = self.selected()
        if not rows:
            return
        label = t("quoted", n=rows[0].name) if len(rows) == 1 else tn("n_items", len(rows))
        if self.mode == "fs":
            def trash():
                failed = []
                for r in rows:
                    try:
                        Gio.File.new_for_path(r.path).trash(None)
                    except GLib.Error as e:
                        failed.append(f"{r.name}: {e.message}")
                if failed:
                    dialogs.error(self, t("del_some_fail"), "\n".join(failed))
                self.refresh()
            dialogs.confirm(self, t("trash_q"), t("trash_body", what=label), t("trash_btn"), trash)
        else:
            a, rar = self.apath, self.info.is_rar
            members = [r.path for r in rows]
            dialogs.confirm(self, t("del_arc_q"), t("del_arc_body", what=label), t("tb_delete"),
                            lambda: self.run_task(t("j_deleting"),
                                                  lambda p, j, pw: backend.delete(a, members, pw, rar),
                                                  lambda _r: self.reload(), password_for=str(a)))

    def on_rename(self):
        rows = self.selected()
        if len(rows) != 1:
            return
        row = rows[0]

        def apply(new):
            new = new.strip()
            if not new or new == row.name or "/" in new:
                return
            if self.mode == "fs":
                dst = Path(row.path).with_name(new)
                if dst.exists():
                    return dialogs.error(self, t("rename_fail"), t("already_exists", n=new))
                try:
                    os.rename(row.path, dst)
                except OSError as e:
                    return dialogs.error(self, t("rename_fail"), e.strerror)
                self.refresh(select=new)
            else:
                a, rar = self.apath, self.info.is_rar
                parent = row.path.rpartition("/")[0]
                newp = f"{parent}/{new}" if parent else new
                self.run_task(t("j_renaming"), lambda p, j, pw: backend.rename(a, row.path, newp, pw, rar),
                              lambda _r: self.reload(), password_for=str(a))
        dialogs.ask_text(self, t("m_rename"), None, row.name, t("m_rename"), apply)

    def on_info(self):
        arcs = self.target_archives()
        if self.mode == "archive":
            return dialogs.info_dialog(self, self.info)
        if len(arcs) == 1:
            a = arcs[0]
            self.run_task(t("j_reading"), lambda p, j, pw: backend.list_archive(a, pw),
                          lambda info: dialogs.info_dialog(self, info), password_for=str(a))

    def on_repair(self):
        arcs = self.target_archives()
        if len(arcs) != 1:
            return
        a = arcs[0]

        def done(out):
            if self.mode == "fs":
                self.refresh()
            if out:
                self.toasts.add_toast(Adw.Toast(title=t("repaired", n=Path(out).name), button_label=t("open"),
                                                action_name="win.open-path", action_target=GLib.Variant("s", out)))
            else:
                self.toast(t("repair_done"))
        self.run_task(t("j_repairing"), lambda p, j, _pw: backend.repair(a, p, j), done)

    def on_comment(self):
        a = self.apath
        dialogs.ask_text(self, t("g_comment"), None, self.info.comment, t("save"),
                         lambda text: self.run_task(t("j_comment"),
                                                    lambda p, j, pw: backend.set_comment(a, text, pw),
                                                    lambda _r: self.reload(), password_for=str(a)),
                         multiline=True)

    def on_protect(self):
        a = self.apath
        self.run_task(t("j_recovery"), lambda p, j, pw: backend.add_recovery(a, pw),
                      lambda _r: self.toast(t("recovery_added")), password_for=str(a))

    def on_lock(self):
        a = self.apath
        dialogs.confirm(self, t("lock_q"), t("lock_body"), t("lock_btn"),
                        lambda: self.run_task(t("j_locking"), lambda p, j, pw: backend.lock(a, pw),
                                              lambda _r: self.toast(t("locked")), password_for=str(a)))

    def on_open(self):
        fd = Gtk.FileDialog(title=t("open_title"))
        flt = Gtk.FileFilter(name=t("archives_filter"))
        for ext in backend.ARCHIVE_EXTS:
            flt.add_suffix(ext.lstrip("."))
        store = Gio.ListStore(item_type=Gtk.FileFilter)
        store.append(flt)
        fd.set_filters(store)
        fd.set_initial_folder(Gio.File.new_for_path(str(self.cwd)))

        def done(d, r):
            try:
                self.open_path(d.open_finish(r).get_path())
            except GLib.Error:
                pass
        fd.open(self, None, done)

    def on_prefs(self):
        from .prefs import Preferences
        p = Preferences(self.settings, on_language=self.get_application().rebuild)
        p.connect("closed", lambda *_: self._update_state())
        p.present(self)

    def on_about(self):
        about = Adw.AboutDialog(application_name=NAME, application_icon=ICON, version=__version__,
                                comments=t("about_comments"), developer_name=AUTHOR,
                                developers=[f"{AUTHOR} {AUTHOR_URL}"], copyright=f"© 2026 {AUTHOR}",
                                license_type=Gtk.License.MIT_X11, website=REPO_URL,
                                issue_url=f"{REPO_URL}/issues")
        about.add_link("GitHub", AUTHOR_URL)
        about.present(self)

    # ------------------------------------------------------------------ misc
    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text))

    def _on_right_click(self, gesture, _n, x, y):
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        self.ctx_menu.set_pointing_to(rect)
        self.ctx_menu.popup()

    def _on_drop(self, _target, value, _x, _y):
        if self._dragging:  # our own drag coming back
            return False
        files = [f.get_path() for f in value.get_files() if f.get_path()]
        if files:
            self.on_add(files)
        return bool(files)

    def _on_drag_prepare(self, source, _x, _y):
        rows = self.selected()
        if not rows:
            return None
        if self.mode == "fs":
            paths = [r.path for r in rows]
        else:
            # shortcut: extracts synchronously so the drop has real files; slow for huge selections.
            tmp = tempfile.mkdtemp(prefix="linrar-drag-")
            self._tmpdirs.append(tmp)
            try:
                backend.extract(self.apath, tmp, [r.path for r in rows], self.passwords.get(str(self.apath)))
            except backend.ArchiveError:
                return None
            paths = [os.path.join(tmp, r.path) for r in rows]
        self._dragging = True
        files = Gdk.FileList.new_from_list([Gio.File.new_for_path(p) for p in paths])
        return Gdk.ContentProvider.new_for_value(files)

    def _cleanup(self, *_):
        if self.job:
            self.job.cancel()
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)
        return False
