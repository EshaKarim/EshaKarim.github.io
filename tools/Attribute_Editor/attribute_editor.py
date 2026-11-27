#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Attribute Editor for ArcGIS Pro
===============================

A stand-alone, record-by-record attribute editor for any feature class or
table in a geodatabase (file GDB, enterprise .sde connection, mobile
.geodatabase, GeoPackage, or a folder of shapefiles).

Workflow
  1. Choose a workspace (GDB) and a feature class / table inside it.
  2. Choose all or some of its attributes (fields).
  3. Step through the records one *index* at a time, edit the values with a
     data-type guide next to every field, or type an index to jump to.
     Progress (last index viewed / last index edited / furthest index edited)
     is remembered per feature class and you are offered a jump back to it
     the next time you open that feature class.
  4. When closing, you are reminded which index you last worked on.

"Index" = 1-based position of a record when the records are sorted by
ObjectID (index 1 = smallest ObjectID).  The ObjectID is stored as well, so a
remembered position survives records being added / deleted.

Run it with ArcGIS Pro's Python environment, e.g.

    "C:\Program Files\ArcGIS\Pro\bin\Python\scripts\propy.bat" attribute_editor.py [feature_class_path]

or use the "Launch Attribute Editor" tool in AttributeEditor.pyt from inside
ArcGIS Pro, or double-click Launch_Attribute_Editor.bat.

Author: Esha Karim (https://eshakarim.github.io)
"""

import bisect
import datetime as dt
import getpass
import json
import os
import sys
import traceback
import uuid
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

arcpy = None  # imported lazily in main() (slow) after a splash window is shown

APP_NAME = "Attribute Editor for ArcGIS Pro"
APP_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                       "ArcGISAttributeEditor")
PROGRESS_FILE = os.path.join(APP_DIR, "progress.json")
LOG_FILE = os.path.join(APP_DIR, "error.log")
SETTINGS_KEY = "__settings__"
RECENT_KEY = "__recent__"
FALLBACK_KEY = "__fallback__"
SIDECAR_SUFFIX = "_edit_progress.json"

WORKSPACE_SUFFIXES = (".gdb", ".sde", ".mdb", ".gpkg", ".geodatabase", ".sqlite")
READ_ONLY_TYPES = {"OID", "Geometry", "GlobalID", "Blob", "Raster"}
INT_RANGES = {
    "SmallInteger": (-32768, 32767),
    "Integer": (-2147483648, 2147483647),
    "BigInteger": (-(2 ** 53) + 1, 2 ** 53 - 1),
}
TYPE_LABELS = {
    "String": "Text", "SmallInteger": "Short Integer", "Integer": "Long Integer",
    "BigInteger": "Big Integer", "Single": "Float", "Double": "Double",
    "Date": "Date", "DateOnly": "Date Only", "TimeOnly": "Time Only",
    "TimestampOffset": "Timestamp Offset", "Guid": "GUID", "GlobalID": "Global ID",
    "OID": "Object ID", "Geometry": "Geometry", "Blob": "Blob", "Raster": "Raster",
}
DATE_FORMATS = (
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S",
    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d",
    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y", "%d.%m.%Y",
)
TIME_FORMATS = ("%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p")
EDIT_SESSION_HINTS = ("edit session", "edit operation", "outside an edit")

LIGHT = {
    "bg": "#f0f0f0", "fg": "#1a1a1a", "hint": "#666666", "disabled": "#a0a0a0",
    "entry": "#ffffff", "readonly": "#e8e8e8", "border": "#a8a8a8",
    "button": "#e1e1e1", "button_active": "#d0e4f7", "accent": "#0067c0", "accent_fg": "#ffffff",
    "accent_active": "#1975c5", "select": "#0078d7", "select_fg": "#ffffff", "trough": "#dddddd",
    "modified_bg": "#fff4cc", "error_bg": "#ffdede", "modified_fg": "#b36b00", "error_fg": "#c00000",
}
DARK = {
    "bg": "#1e1f22", "fg": "#dfe1e5", "hint": "#9aa0a6", "disabled": "#6b6f75",
    "entry": "#2b2d31", "readonly": "#25262a", "border": "#4a4d52",
    "button": "#393b40", "button_active": "#4a4d53", "accent": "#3574f0", "accent_fg": "#ffffff",
    "accent_active": "#4c85f2", "select": "#2f5fb8", "select_fg": "#ffffff", "trough": "#2b2d31",
    "modified_bg": "#4a3f1a", "error_bg": "#5c2626", "modified_fg": "#f0b44c", "error_fg": "#ff7b72",
}
PAL = dict(LIGHT)  # current palette, updated in place by Theme.apply()


def set_titlebar_dark(win, dark):
    """Dark window title bar on Windows 10 (20H1+) / 11; no-op elsewhere."""
    if os.name != "nt":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new / old build numbers)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        if win.winfo_viewable():  # force Windows to repaint the caption
            w, h = win.winfo_width(), win.winfo_height()
            win.geometry(f"{w + 1}x{h}")
            win.after(30, lambda: win.geometry(f"{w}x{h}"))
    except Exception:
        pass


class Theme:
    """Light / dark appearance.  The choice is stored in the progress file."""

    root = None
    store = None
    var = None
    dark = False
    rows = None  # weak set of FieldRow objects to recolour

    @classmethod
    def init(cls, root, store):
        import weakref
        cls.root, cls.store = root, store
        cls.rows = weakref.WeakSet()
        cls.var = tk.BooleanVar(master=root, value=bool(store.setting("dark_mode", False)))
        cls.apply(cls.var.get())

    @classmethod
    def toggle(cls):
        cls.apply(cls.var.get())
        cls.store.set_setting("dark_mode", cls.dark)

    @classmethod
    def checkbutton(cls, parent):
        return ttk.Checkbutton(parent, text="☾ Dark mode", variable=cls.var, command=cls.toggle)

    @classmethod
    def apply(cls, dark):
        cls.dark = bool(dark)
        PAL.clear()
        PAL.update(DARK if cls.dark else LIGHT)
        p = PAL
        root = cls.root
        style = ttk.Style(root)
        names = style.theme_names()
        native = "vista" if "vista" in names else None
        style.theme_use(native if (native and not cls.dark) else "clam")
        custom_colors = style.theme_use() == "clam"

        base_font = ("Segoe UI", 9)
        if custom_colors:
            style.configure(".", background=p["bg"], foreground=p["fg"],
                            fieldbackground=p["entry"], bordercolor=p["border"],
                            darkcolor=p["bg"], lightcolor=p["bg"], troughcolor=p["trough"],
                            selectbackground=p["select"], selectforeground=p["select_fg"],
                            insertcolor=p["fg"], focuscolor=p["accent"], arrowcolor=p["fg"])
            style.map(".", foreground=[("disabled", p["disabled"])],
                      background=[("disabled", p["bg"])])
            style.configure("TFrame", background=p["bg"])
            style.configure("TLabel", background=p["bg"], foreground=p["fg"])
            style.configure("TLabelframe", background=p["bg"], bordercolor=p["border"])
            style.configure("TLabelframe.Label", background=p["bg"], foreground=p["fg"])
            style.configure("TButton", background=p["button"], foreground=p["fg"],
                            bordercolor=p["border"], lightcolor=p["button"],
                            darkcolor=p["button"], padding=(8, 3))
            style.map("TButton",
                      background=[("disabled", p["bg"]), ("pressed", p["select"]),
                                  ("active", p["button_active"])],
                      foreground=[("disabled", p["disabled"])],
                      lightcolor=[("active", p["button_active"])],
                      darkcolor=[("active", p["button_active"])])
            style.configure("Accent.TButton", background=p["accent"], foreground=p["accent_fg"],
                            lightcolor=p["accent"], darkcolor=p["accent"],
                            font=base_font + ("bold",))
            style.map("Accent.TButton",
                      background=[("pressed", p["select"]), ("active", p["accent_active"])],
                      lightcolor=[("active", p["accent_active"])],
                      darkcolor=[("active", p["accent_active"])])
            style.configure("TEntry", fieldbackground=p["entry"], foreground=p["fg"],
                            insertcolor=p["fg"], bordercolor=p["border"],
                            lightcolor=p["entry"], darkcolor=p["entry"])
            style.map("TEntry", bordercolor=[("focus", p["accent"])],
                      lightcolor=[("focus", p["accent"])])
            style.configure("TCombobox", fieldbackground=p["entry"], foreground=p["fg"],
                            background=p["button"], arrowcolor=p["fg"],
                            bordercolor=p["border"], lightcolor=p["entry"], darkcolor=p["entry"])
            style.map("TCombobox",
                      fieldbackground=[("readonly", p["entry"])],
                      foreground=[("readonly", p["fg"])],
                      selectbackground=[("readonly", p["entry"])],
                      selectforeground=[("readonly", p["fg"])],
                      background=[("active", p["button_active"]), ("readonly", p["button"])],
                      bordercolor=[("focus", p["accent"])])
            style.configure("TCheckbutton", background=p["bg"], foreground=p["fg"],
                            indicatorbackground=p["entry"], indicatorforeground=p["fg"],
                            indicatorrelief="flat", bordercolor=p["border"],
                            upperbordercolor=p["border"], lowerbordercolor=p["border"])
            style.map("TCheckbutton", background=[("active", p["bg"])],
                      indicatorbackground=[("pressed", p["button_active"]),
                                           ("selected", p["accent"])],
                      indicatorforeground=[("selected", p["accent_fg"])])
            style.configure("Treeview", background=p["entry"], fieldbackground=p["entry"],
                            foreground=p["fg"], bordercolor=p["border"])
            style.map("Treeview", background=[("selected", p["select"])],
                      foreground=[("selected", p["select_fg"])])
            style.configure("Treeview.Heading", background=p["button"], foreground=p["fg"],
                            bordercolor=p["border"], lightcolor=p["button"], darkcolor=p["button"])
            style.map("Treeview.Heading", background=[("active", p["button_active"])])
            style.configure("TScrollbar", background=p["button"], troughcolor=p["trough"],
                            bordercolor=p["bg"], arrowcolor=p["fg"],
                            lightcolor=p["button"], darkcolor=p["button"])
            style.map("TScrollbar", background=[("active", p["button_active"])])
            style.configure("Horizontal.TProgressbar", background=p["accent"],
                            troughcolor=p["trough"], bordercolor=p["border"],
                            lightcolor=p["accent"], darkcolor=p["accent"])
        else:  # native Windows theme for light mode
            style.configure("Accent.TButton", font=base_font + ("bold",))

        style.configure("Title.TLabel", font=("Segoe UI", 13, "bold"), foreground=p["fg"])
        style.configure("Header.TLabel", font=base_font + ("bold",), foreground=p["fg"])
        style.configure("Hint.TLabel", foreground=p["hint"])
        style.configure("Modified.TLabel", foreground=p["modified_fg"])
        style.configure("Error.TLabel", foreground=p["error_fg"])
        style.configure("Line.TFrame", background=p["border"])

        # combobox drop-down lists created from now on
        for opt, key in (("background", "entry"), ("foreground", "fg"),
                         ("selectBackground", "select"), ("selectForeground", "select_fg")):
            root.option_add(f"*TCombobox*Listbox.{opt}", p[key])

        cls._recolor_tree(root)
        for row in list(cls.rows):
            try:
                row.refresh_colors()
            except tk.TclError:
                pass

    @classmethod
    def _recolor_tree(cls, w):
        p = PAL
        try:
            kind = w.winfo_class()
            if kind in ("Tk", "Toplevel"):
                w.configure(bg=p["bg"])
                set_titlebar_dark(w, cls.dark)
            elif kind == "Canvas":
                w.configure(bg=p["bg"])
            elif kind == "Entry":  # plain tk.Entry (value fields)
                cls.style_entry(w)
            elif kind == "TCombobox":
                popdown = w.tk.eval(f"ttk::combobox::PopdownWindow {w}")
                w.tk.call(f"{popdown}.f.l", "configure", "-background", p["entry"],
                          "-foreground", p["fg"], "-selectbackground", p["select"],
                          "-selectforeground", p["select_fg"])
        except tk.TclError:
            pass
        for child in w.winfo_children():
            cls._recolor_tree(child)

    @staticmethod
    def style_entry(entry):
        p = PAL
        entry.configure(fg=p["fg"], bg=p["entry"], insertbackground=p["fg"],
                        readonlybackground=p["readonly"], disabledbackground=p["readonly"],
                        selectbackground=p["select"], selectforeground=p["select_fg"],
                        highlightbackground=p["border"], highlightcolor=p["accent"],
                        highlightthickness=1, relief="flat", bd=2)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def log_error(text):
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n[{dt.datetime.now():%Y-%m-%d %H:%M:%S}]\n{text}\n")
    except OSError:
        pass


def show_error(title, exc, parent=None):
    log_error("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    messagebox.showerror(title, f"{exc}\n\n(Details were written to {LOG_FILE})",
                         parent=parent)


def center_window(win, width=None, height=None):
    win.update_idletasks()
    w = width or win.winfo_reqwidth()
    h = height or win.winfo_reqheight()
    x = max((win.winfo_screenwidth() - w) // 2, 0)
    y = max((win.winfo_screenheight() - h) // 3, 0)
    if width and height:
        win.geometry(f"{w}x{h}+{x}+{y}")
    else:
        win.geometry(f"+{x}+{y}")


def is_url(path):
    return isinstance(path, str) and path.lower().startswith(("http://", "https://"))


def find_workspace(path):
    """Walk up a dataset path until the geodatabase / workspace is found."""
    if is_url(path):
        return path
    p = os.path.normpath(os.path.abspath(path))
    cur = p
    while True:
        if cur.lower().endswith(WORKSPACE_SUFFIXES):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.dirname(p)  # shapefile / folder workspace


def sidecar_path(workspace):
    """Return the progress JSON path in the GDB's parent ('mother') folder.

    e.g. C:\\Data\\City.gdb -> C:\\Data\\City.gdb_edit_progress.json
         C:\\Data\\Shapes   -> C:\\Data\\Shapes\\edit_progress.json
    """
    if not workspace or is_url(workspace):
        return None
    ws = os.path.normpath(os.path.abspath(workspace))
    if ws.lower().endswith(WORKSPACE_SUFFIXES):
        return os.path.join(os.path.dirname(ws), os.path.basename(ws) + SIDECAR_SUFFIX)
    return os.path.join(ws, "edit_progress.json")


def dataset_rel(path, workspace=None):
    """Return (normalized_key, display_name) of a dataset inside its workspace."""
    if is_url(path):
        return path.lower(), path
    ws = os.path.normpath(os.path.abspath(workspace or find_workspace(path)))
    p = os.path.normpath(os.path.abspath(path))
    try:
        rel = os.path.relpath(p, ws)
    except ValueError:
        rel = os.path.basename(p)
    if rel == "." or rel.startswith(".."):
        rel = os.path.basename(p)
    disp = rel.replace("\\", "/")
    return disp.lower(), disp


def fmt_progress(rec):
    if not rec or rec.get("last_index") is None:
        return ""
    text = f"#{rec['last_index']} of {rec.get('total', '?')}"
    if rec.get("last_edited_index"):
        text += f" (edit #{rec['last_edited_index']})"
    return text


def fmt_value(value):
    """Turn a value read from a cursor into editable text."""
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            return value.isoformat(sep=" ")
        if value.time() == dt.time(0):
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dt.time):
        return value.strftime("%H:%M:%S")
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"<binary data, {len(bytes(value)):,} bytes>"
    if hasattr(value, "pointCount") and hasattr(value, "type"):  # arcpy Geometry
        text = f"<{value.type}, {value.pointCount:,} vertices"
        if value.type == "polygon":
            text += f", area {value.area:,.2f}"
        elif value.type == "polyline":
            text += f", length {value.length:,.2f}"
        return text + ">"
    return str(value)


def _parse_int(text):
    try:
        return int(text)
    except ValueError:
        pass
    try:
        f = float(text)
    except ValueError:
        raise ValueError("Enter a whole number, e.g. 42") from None
    if not f.is_integer():
        raise ValueError("Decimals are not allowed – enter a whole number.")
    return int(f)


def _parse_datetime(text):
    for f in DATE_FORMATS:
        try:
            return dt.datetime.strptime(text, f)
        except ValueError:
            pass
    try:
        return dt.datetime.fromisoformat(text).replace(tzinfo=None)
    except ValueError:
        raise ValueError("Use YYYY-MM-DD or YYYY-MM-DD HH:MM:SS, "
                         "e.g. 2024-03-15 14:30:00") from None


def _parse_time(text):
    for f in TIME_FORMATS:
        try:
            return dt.datetime.strptime(text, f).time()
        except ValueError:
            pass
    raise ValueError("Use HH:MM:SS (24-hour), e.g. 14:30:00")


def _parse_offset(text):
    try:
        value = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Use YYYY-MM-DD HH:MM:SS+HH:MM, "
                         "e.g. 2024-03-15 14:30:00-08:00") from None
    if value.tzinfo is None:
        raise ValueError("Include the UTC offset, e.g. 2024-03-15 14:30:00-08:00")
    return value


# --------------------------------------------------------------------------
# Progress memory (one JSON per GDB in its parent folder + user settings)
# --------------------------------------------------------------------------
def _read_json(path):
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _write_json(path, data):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
        os.replace(tmp, path)
    except BaseException:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise


def _current_user():
    try:
        return getpass.getuser()
    except Exception:
        return ""


class ProgressStore:
    """Stores per-GDB progress in a JSON file in the GDB's parent folder.

    User-only settings (dark mode, last browsed folder, recent shortcut list)
    and a fallback for read-only folders stay in %APPDATA%\\ArcGISAttributeEditor.
    """

    def __init__(self, path=PROGRESS_FILE):
        self.path = path
        self.data = _read_json(self.path) or {}
        self._saved_to = {}     # dataset key -> path where progress was last saved
        self._warned_paths = set()

    def _save_user(self):
        try:
            _write_json(self.path, self.data)
        except OSError as exc:
            log_error(f"Could not save user settings file: {exc}")

    @staticmethod
    def key(path):
        return path.lower() if is_url(path) else os.path.normcase(os.path.abspath(path))

    @staticmethod
    def sidecar_for(path):
        return sidecar_path(find_workspace(path))

    def saved_location(self, path):
        """Return (file_path, is_fallback) for where this dataset's progress lives."""
        k = self.key(path)
        dest = self._saved_to.get(k)
        if dest:
            return dest, dest == self.path
        sc = self.sidecar_for(path)
        return (sc, False) if sc else (self.path, True)

    def workspace_records(self, workspace):
        """Return {normalized_rel_key: rec} from the workspace's sidecar JSON."""
        data = _read_json(sidecar_path(workspace))
        ds = data.get("datasets") if data else None
        return ds if isinstance(ds, dict) else {}

    def fallback_get(self, path):
        k = self.key(path)
        fb = self.data.get(FALLBACK_KEY)
        if isinstance(fb, dict) and isinstance(fb.get(k), dict):
            return fb[k]
        # Legacy top-level entries from earlier versions
        if k not in (SETTINGS_KEY, RECENT_KEY, FALLBACK_KEY):
            old = self.data.get(k)
            if isinstance(old, dict):
                return old
        return None

    def get(self, path):
        ws = find_workspace(path)
        rkey, _ = dataset_rel(path, ws)
        rec = self.workspace_records(ws).get(rkey)
        if isinstance(rec, dict):
            return rec
        return self.fallback_get(path)

    def update(self, path, **values):
        ws = find_workspace(path)
        sc = sidecar_path(ws)
        rkey, rdisp = dataset_rel(path, ws)
        k = self.key(path)
        now = dt.datetime.now().isoformat(sep=" ", timespec="seconds")
        user = _current_user()

        # Re-read the sidecar fresh so edits to other feature classes or by other
        # users in the same GDB are preserved.
        sc_data = (_read_json(sc) if sc else None) or {"workspace": os.path.basename(ws), "datasets": {}}
        if not isinstance(sc_data.get("datasets"), dict):
            sc_data["datasets"] = {}
        sc_data["workspace"] = os.path.basename(ws)

        existing = sc_data["datasets"].get(rkey)
        if not isinstance(existing, dict):
            legacy = self.fallback_get(path)
            existing = {fk: fv for fk, fv in legacy.items() if fk != "path"} if legacy else {}
        rec = dict(existing)
        rec.update(values)
        rec["dataset"] = rdisp
        rec["updated"] = now
        if user:
            rec["updated_by"] = user
        sc_data["datasets"][rkey] = rec

        wrote_sidecar = False
        if sc:
            try:
                _write_json(sc, sc_data)
                wrote_sidecar = True
            except OSError as exc:
                if sc not in self._warned_paths:
                    self._warned_paths.add(sc)
                    log_error(f"Could not write progress file '{sc}' "
                              f"(falling back to user profile): {exc}")

        if wrote_sidecar:
            self._saved_to[k] = sc
            # Clear any fallback/legacy copy so deleting the sidecar resets progress
            fb = self.data.get(FALLBACK_KEY)
            if isinstance(fb, dict):
                fb.pop(k, None)
            self.data.pop(k, None)
        else:
            self._saved_to[k] = self.path
            fb_rec = dict(rec)
            fb_rec["path"] = path
            self.data.setdefault(FALLBACK_KEY, {})[k] = fb_rec

        # Keep a lightweight shortcut entry for Step 1's "Recently edited" list
        self.data.setdefault(RECENT_KEY, {})[k] = {
            "path": path,
            "name": rec.get("name") or os.path.basename(path),
            "last_index": rec.get("last_index"),
            "last_edited_index": rec.get("last_edited_index"),
            "total": rec.get("total"),
            "updated": now,
        }
        self._save_user()
        return rec

    def recent(self, limit=10):
        by_key = {}
        for k, r in self.data.items():
            if k not in (SETTINGS_KEY, RECENT_KEY, FALLBACK_KEY) and isinstance(r, dict) and r.get("path"):
                by_key[k] = r
        recents = self.data.get(RECENT_KEY)
        if isinstance(recents, dict):
            for k, r in recents.items():
                if isinstance(r, dict) and r.get("path"):
                    by_key[k] = r
        items = sorted(by_key.values(), key=lambda r: r.get("updated", ""), reverse=True)[:limit]
        out = []
        for item in items:
            entry = dict(item)
            p = entry["path"]
            # Refresh displayed index from local sidecars (skip UNC shares to avoid stalls)
            if not is_url(p) and not p.startswith("\\\\"):
                ws = find_workspace(p)
                rkey, _ = dataset_rel(p, ws)
                live = self.workspace_records(ws).get(rkey)
                if isinstance(live, dict):
                    for fld in ("last_index", "last_edited_index", "total", "updated", "name"):
                        if fld in live:
                            entry[fld] = live[fld]
                elif os.path.exists(ws) and not self.fallback_get(p):
                    entry["last_index"] = None
                    entry["last_edited_index"] = None
            out.append(entry)
        return out

    def setting(self, name, default=None):
        return self.data.get(SETTINGS_KEY, {}).get(name, default)

    def set_setting(self, name, value):
        self.data.setdefault(SETTINGS_KEY, {})[name] = value
        self._save_user()


# --------------------------------------------------------------------------
# Field metadata, input guidance, parsing and validation
# --------------------------------------------------------------------------
class FieldInfo:
    def __init__(self, field, domain=None):
        self.name = field.name
        self.alias = field.aliasName or field.name
        self.type = field.type
        self.length = field.length or 0
        self.nullable = bool(field.isNullable)
        self.editable = bool(field.editable) and field.type not in READ_ONLY_TYPES
        self.domain_name = field.domain or ""
        self.domain = domain
        self._code_to_label = {}
        self._label_to_code = {}
        if domain is not None and getattr(domain, "domainType", "") == "CodedValue":
            for code, desc in domain.codedValues.items():
                label = f"{code} — {desc}"
                self._code_to_label[code] = label
                self._label_to_code[label] = code

    # -- properties ------------------------------------------------------
    @property
    def is_coded(self):
        return bool(self._code_to_label)

    @property
    def choices(self):
        return ([""] if self.nullable else []) + list(self._code_to_label.values())

    @property
    def value_range(self):
        if self.domain is not None and getattr(self.domain, "domainType", "") == "Range":
            return tuple(self.domain.range)
        return None

    @property
    def cursor_token(self):
        return "SHAPE@" if self.type == "Geometry" else self.name

    @property
    def type_label(self):
        label = TYPE_LABELS.get(self.type, self.type)
        if self.type == "String" and self.length:
            label += f" ({self.length})"
        return label

    # -- guidance --------------------------------------------------------
    def hint(self):
        if not self.editable:
            return f"{self.type_label} – read-only"
        if self.is_coded:
            text = f"Pick from list (domain '{self.domain_name}')"
        else:
            text = {
                "String": f"Text, max {self.length:,} characters" if self.length else "Text",
                "SmallInteger": "Whole number, -32,768 to 32,767",
                "Integer": "Whole number, -2,147,483,648 to 2,147,483,647",
                "BigInteger": "Whole number (64-bit, up to ±9,007,199,254,740,991)",
                "Single": "Decimal number, e.g. 12.75 (≈7 significant digits)",
                "Double": "Decimal number, e.g. 1234.5678",
                "Date": "Date [time]: YYYY-MM-DD [HH:MM:SS]",
                "DateOnly": "Date: YYYY-MM-DD",
                "TimeOnly": "Time: HH:MM:SS (24-hour)",
                "TimestampOffset": "Date time + offset: YYYY-MM-DD HH:MM:SS+HH:MM",
                "Guid": "GUID: {XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX}",
            }.get(self.type, self.type_label)
            rng = self.value_range
            if rng:
                text += f" · allowed {fmt_value(rng[0])} to {fmt_value(rng[1])}"
        text += " · blank = NULL" if self.nullable else " · required"
        return text

    # -- conversion ------------------------------------------------------
    def to_text(self, value):
        if value is None:
            return ""
        if self.is_coded:
            return self._code_to_label.get(value, str(value))
        return fmt_value(value)

    def _blank(self):
        if self.nullable:
            return None
        if self.type == "String" and not self.is_coded:
            return ""
        raise ValueError("A value is required (this field does not allow NULL).")

    def parse(self, text):
        """Convert user text to a value of the right type, or raise ValueError."""
        stripped = text.strip()
        if self.is_coded:
            if not stripped:
                return self._blank()
            if text in self._label_to_code:
                return self._label_to_code[text]
            for code in self._code_to_label:
                if stripped == str(code):
                    return code
            raise ValueError("Choose one of the listed domain values.")
        if not stripped:
            return self._blank()

        ft = self.type
        if ft in INT_RANGES:
            value = _parse_int(stripped)
            lo, hi = INT_RANGES[ft]
            if not lo <= value <= hi:
                raise ValueError(f"Must be between {lo:,} and {hi:,}.")
        elif ft in ("Single", "Double"):
            try:
                value = float(stripped)
            except ValueError:
                raise ValueError("Enter a number using '.' as decimal separator, "
                                 "e.g. 12.5") from None
        elif ft == "String":
            value = text
            if self.length and len(value) > self.length:
                raise ValueError(f"Too long: {len(value)} characters (max {self.length}).")
        elif ft == "Date":
            value = _parse_datetime(stripped)
        elif ft == "DateOnly":
            value = _parse_datetime(stripped).date()
        elif ft == "TimeOnly":
            value = _parse_time(stripped)
        elif ft == "TimestampOffset":
            value = _parse_offset(stripped)
        elif ft == "Guid":
            try:
                value = "{" + str(uuid.UUID(stripped.strip("{}"))).upper() + "}"
            except ValueError:
                raise ValueError("Not a valid GUID, expected "
                                 "{XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX}") from None
        else:
            raise ValueError(f"Fields of type '{ft}' cannot be edited here.")

        rng = self.value_range
        if rng is not None:
            try:
                ok = rng[0] <= value <= rng[1]
            except TypeError:
                ok = True
            if not ok:
                raise ValueError(f"Outside the allowed range "
                                 f"{fmt_value(rng[0])} to {fmt_value(rng[1])}.")
        return value


# --------------------------------------------------------------------------
# Data access
# --------------------------------------------------------------------------
class DataSource:
    def __init__(self, path):
        desc = arcpy.Describe(path)
        self.path = getattr(desc, "catalogPath", None) or path
        self.name = desc.name
        self.kind = desc.dataType
        self.shape_type = getattr(desc, "shapeType", None)
        self.oid_field = desc.OIDFieldName if getattr(desc, "hasOID", False) else None
        if not self.oid_field:
            raise ValueError(f"'{self.name}' has no ObjectID field, so its records "
                             "cannot be indexed or edited.")
        self.workspace = find_workspace(self.path)
        self.is_versioned = bool(getattr(desc, "isVersioned", False))
        self.needs_edit_session = self.is_versioned
        domains = {}
        try:
            domains = {d.name: d for d in arcpy.da.ListDomains(self.workspace)}
        except Exception:  # shapefile folders etc. have no domains
            pass
        self.fields = [FieldInfo(f, domains.get(f.domain)) for f in arcpy.ListFields(self.path)]
        self.oids = []
        self.refresh_oids()

    @property
    def kind_label(self):
        if self.shape_type:
            return f"{self.shape_type} feature class"
        return "Table"

    def refresh_oids(self):
        with arcpy.da.SearchCursor(self.path, ["OID@"]) as cur:
            self.oids = sorted(row[0] for row in cur)

    def index_of_oid(self, oid):
        """1-based index of an ObjectID, or None if it no longer exists."""
        if oid is None:
            return None
        i = bisect.bisect_left(self.oids, oid)
        if i < len(self.oids) and self.oids[i] == oid:
            return i + 1
        return None

    def where(self, oid):
        return f"{arcpy.AddFieldDelimiters(self.path, self.oid_field)} = {int(oid)}"

    def read(self, oid, tokens):
        with arcpy.da.SearchCursor(self.path, tokens, self.where(oid)) as cur:
            for row in cur:
                return dict(zip(tokens, row))
        return None

    def _editor(self):
        try:
            return arcpy.da.Editor(self.workspace, multiuser_mode=self.is_versioned)
        except TypeError:  # older arcpy without multiuser_mode
            return arcpy.da.Editor(self.workspace)

    def write(self, oid, values):
        names = list(values)
        new_row = [values[n] for n in names]

        def _update():
            count = 0
            with arcpy.da.UpdateCursor(self.path, names, self.where(oid)) as cur:
                for _row in cur:
                    cur.updateRow(new_row)
                    count += 1
            if count == 0:
                raise RuntimeError(f"Record {self.oid_field} = {oid} was not found "
                                   "(was it deleted?). Use 'Refresh record list'.")

        if not self.needs_edit_session:
            try:
                _update()
                return
            except RuntimeError as exc:
                if not any(h in str(exc).lower() for h in EDIT_SESSION_HINTS):
                    raise
                # versioned / topology / network data: retry inside an edit session
                self.needs_edit_session = True
        with self._editor():
            _update()


# --------------------------------------------------------------------------
# Generic UI pieces
# --------------------------------------------------------------------------
class ScrollableFrame(ttk.Frame):
    """A vertically scrolling frame; put children into `.inner`."""

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg=PAL["bg"])
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=vsb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._win, width=e.width))
        self.bind("<Enter>", self._bind_wheel)
        self.bind("<Leave>", self._unbind_wheel)

    def _scroll(self, event):
        if getattr(event, "num", None) == 4:
            step = -3
        elif getattr(event, "num", None) == 5:
            step = 3
        else:
            step = -3 if event.delta > 0 else 3
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(step, "units")
        return "break"

    def _bind_wheel(self, _e=None):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(seq, self._scroll)

    def _unbind_wheel(self, _e=None):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)

    def protect(self, widget):
        """Stop the mouse wheel from changing combobox values while scrolling."""
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(seq, self._scroll)

    def scroll_to(self, widget):
        self.update_idletasks()
        total = max(self.inner.winfo_reqheight(), 1)
        self.canvas.yview_moveto(max(widget.winfo_y() - 20, 0) / total)

    def destroy(self):
        self._unbind_wheel()
        super().destroy()


class Dialog(tk.Toplevel):
    """Modal dialog base class.  `show()` returns `self.result`."""

    size = None

    def __init__(self, master, title):
        super().__init__(master)
        self.withdraw()
        self.title(title)
        self.configure(bg=PAL["bg"])
        self.result = None
        if master.winfo_viewable():
            self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())

    def show(self):
        if Theme.root is not None:
            Theme._recolor_tree(self)
        if self.size:
            center_window(self, *self.size)
        else:
            center_window(self)
        self.deiconify()
        set_titlebar_dark(self, Theme.dark)
        self.lift()
        self.focus_force()
        self.grab_set()
        self.wait_window()
        return self.result

    def cancel(self):
        self.result = None
        self.destroy()


# --------------------------------------------------------------------------
# Step 1 – choose a feature class / table
# --------------------------------------------------------------------------
class DatasetPicker(Dialog):
    size = (900, 640)

    def __init__(self, master, store):
        super().__init__(master, "Step 1 of 2 — Choose a feature class or table")
        self.store = store
        self.items = []
        self._ws_progress = {}
        self.minsize(680, 480)
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)

        # Recently edited
        recent = [r for r in store.recent() if r.get("path")]
        if recent:
            lf = ttk.LabelFrame(body, text="Recently edited — double-click to reopen", padding=6)
            lf.pack(fill="x")
            cols = ("name", "progress", "when", "path")
            self.recent_tv = ttk.Treeview(lf, columns=cols, show="headings",
                                          height=min(5, len(recent)), selectmode="browse")
            for col, text, width in (("name", "Name", 160), ("progress", "Last index", 150),
                                     ("when", "Last opened", 140), ("path", "Path", 380)):
                self.recent_tv.heading(col, text=text, anchor="w")
                self.recent_tv.column(col, width=width, stretch=(col == "path"))
            for r in recent:
                self.recent_tv.insert("", "end", iid=r["path"], values=(
                    r.get("name", os.path.basename(r["path"])), fmt_progress(r),
                    r.get("updated", ""), r["path"]))
            self.recent_tv.pack(fill="x")
            self.recent_tv.bind("<Double-1>", self._open_recent)

        # Workspace chooser
        wsf = ttk.LabelFrame(body, text="Geodatabase / workspace", padding=6)
        wsf.pack(fill="x", pady=(8, 0))
        self.ws_var = tk.StringVar(value=store.setting("last_workspace", ""))
        entry = ttk.Entry(wsf, textvariable=self.ws_var)
        entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        entry.bind("<Return>", lambda e: self.list_contents())
        ttk.Button(wsf, text="File GDB folder…", command=self.browse_gdb).grid(row=0, column=1)
        ttk.Button(wsf, text=".sde / .gpkg / .geodatabase…",
                   command=self.browse_file).grid(row=0, column=2, padx=4)
        ttk.Button(wsf, text="List contents", command=self.list_contents).grid(row=0, column=3)
        wsf.columnconfigure(0, weight=1)

        # Dataset list
        dsf = ttk.LabelFrame(body, text="Feature classes and tables — double-click or press Next",
                             padding=6)
        dsf.pack(fill="both", expand=True, pady=(8, 0))
        top = ttk.Frame(dsf)
        top.pack(fill="x", pady=(0, 4))
        ttk.Label(top, text="Filter:").pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *a: self._refill())
        ttk.Entry(top, textvariable=self.filter_var, width=30).pack(side="left", padx=4)
        self.count_label = ttk.Label(top, text="", style="Hint.TLabel")
        self.count_label.pack(side="left", padx=8)

        tvf = ttk.Frame(dsf)
        tvf.pack(fill="both", expand=True)
        self.tv = ttk.Treeview(tvf, columns=("name", "type", "fds", "progress"),
                               show="headings", selectmode="browse")
        for col, text, width in (("name", "Name", 240), ("type", "Type", 105),
                                 ("fds", "Feature dataset / sub-folder", 220),
                                 ("progress", "Saved progress", 190)):
            self.tv.heading(col, text=text, anchor="w")
            self.tv.column(col, width=width, stretch=(col in ("fds", "progress")))
        vsb = ttk.Scrollbar(tvf, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=vsb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tv.bind("<Double-1>", lambda e: self.ok())
        self.tv.bind("<Return>", lambda e: self.ok())

        btns = ttk.Frame(body)
        btns.pack(fill="x", pady=(10, 0))
        Theme.checkbutton(btns).pack(side="left")
        ttk.Button(btns, text="Next ▶", style="Accent.TButton",
                   command=self.ok).pack(side="right")
        ttk.Button(btns, text="Cancel", command=self.cancel).pack(side="right", padx=6)

        last_ws = self.ws_var.get()
        if last_ws and os.path.exists(last_ws):
            self.after(100, self.list_contents)

    def browse_gdb(self):
        start = self.ws_var.get()
        d = filedialog.askdirectory(parent=self, title="Select a file geodatabase (.gdb folder) "
                                    "or a folder of shapefiles",
                                    initialdir=os.path.dirname(start) if start else None)
        if d:
            self.ws_var.set(os.path.normpath(d))
            self.list_contents()

    def browse_file(self):
        start = self.ws_var.get()
        f = filedialog.askopenfilename(
            parent=self, title="Select a database connection or geodatabase file",
            initialdir=os.path.dirname(start) if start else None,
            filetypes=[("Geodatabases / connections", "*.sde *.gpkg *.geodatabase *.sqlite"),
                       ("All files", "*.*")])
        if f:
            self.ws_var.set(os.path.normpath(f))
            self.list_contents()

    def list_contents(self):
        ws = self.ws_var.get().strip().strip('"')
        if not ws or not arcpy.Exists(ws):
            messagebox.showwarning("Workspace not found",
                                   "Choose an existing geodatabase or folder first.", parent=self)
            return
        self.config(cursor="watch")
        self.update_idletasks()
        items = []
        try:
            for dtype, label in (("FeatureClass", "Feature class"), ("Table", "Table")):
                for dirpath, _dirs, files in arcpy.da.Walk(ws, datatype=dtype):
                    rel = os.path.relpath(dirpath, ws)
                    for fn in files:
                        items.append((fn, label, "" if rel == "." else rel,
                                      os.path.join(dirpath, fn)))
        except Exception as exc:
            show_error("Could not read workspace", exc, parent=self)
        finally:
            self.config(cursor="")
        self.items = sorted(items, key=lambda t: (t[2].lower(), t[0].lower()))
        self._ws_progress = {}
        for _name, _label, _fds, full in self.items:
            w = find_workspace(full)
            if w not in self._ws_progress:
                self._ws_progress[w] = self.store.workspace_records(w)
        self.store.set_setting("last_workspace", ws)
        self._refill()

    def _refill(self):
        self.tv.delete(*self.tv.get_children())
        flt = self.filter_var.get().strip().lower()
        shown = 0
        for name, label, fds, full in self.items:
            if flt and flt not in name.lower() and flt not in fds.lower():
                continue
            w = find_workspace(full)
            rkey, _ = dataset_rel(full, w)
            rec = self._ws_progress.get(w, {}).get(rkey) or self.store.fallback_get(full)
            self.tv.insert("", "end", iid=full, values=(name, label, fds, fmt_progress(rec)))
            shown += 1
        self.count_label.config(text=f"{shown} of {len(self.items)} shown")
        kids = self.tv.get_children()
        if kids:
            self.tv.selection_set(kids[0])
            self.tv.focus(kids[0])

    def _open_recent(self, _e=None):
        sel = self.recent_tv.selection()
        if not sel:
            return
        path = sel[0]
        if not arcpy.Exists(path):
            messagebox.showwarning("Not found", f"This dataset no longer exists:\n{path}",
                                   parent=self)
            return
        self.result = path
        self.destroy()

    def ok(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showinfo("Nothing selected", "Select a feature class or table.",
                                parent=self)
            return
        self.result = sel[0]
        self.destroy()


# --------------------------------------------------------------------------
# Step 2 – choose attributes
# --------------------------------------------------------------------------
class FieldPicker(Dialog):
    size = (900, 620)

    def __init__(self, master, ds, preselect=None):
        super().__init__(master, f"Step 2 of 2 — Choose attributes of '{ds.name}'")
        self.minsize(640, 400)
        self.fields = [f for f in ds.fields if f.type != "Raster"]
        names = {f.name for f in self.fields}
        restored = set(preselect or []) & names
        selected = restored or {f.name for f in self.fields if f.editable}

        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        intro = (f"{ds.kind_label} with {len(ds.oids):,} records.  Tick the attributes you want "
                 "to see and edit.  Read-only fields (ObjectID, Shape, GlobalID, Shape_Length …) "
                 "can be shown for reference but cannot be edited.")
        if restored:
            intro += "\nYour attribute selection from the last session has been restored."
        ttk.Label(body, text=intro, wraplength=840, justify="left").pack(fill="x")

        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="Select all", command=lambda: self._set_all(lambda f: True)
                   ).pack(side="left")
        ttk.Button(bar, text="Select none", command=lambda: self._set_all(lambda f: False)
                   ).pack(side="left", padx=4)
        ttk.Button(bar, text="Editable only", command=lambda: self._set_all(lambda f: f.editable)
                   ).pack(side="left")
        self.count_label = ttk.Label(bar, text="", style="Hint.TLabel")
        self.count_label.pack(side="left", padx=10)

        sf = ScrollableFrame(body)
        sf.pack(fill="both", expand=True)
        grid = sf.inner
        for c, text in enumerate(("", "Field name", "Alias", "Type", "Domain", "Editable")):
            ttk.Label(grid, text=text, style="Header.TLabel").grid(
                row=0, column=c, sticky="w", padx=6, pady=(0, 4))
        self.vars = []
        for r, fi in enumerate(self.fields, start=1):
            var = tk.BooleanVar(value=fi.name in selected)
            self.vars.append((fi, var))
            ttk.Checkbutton(grid, variable=var, command=self._update_count).grid(
                row=r, column=0, padx=6)
            cells = (fi.name, fi.alias if fi.alias != fi.name else "", fi.type_label,
                     fi.domain_name, "Yes" if fi.editable else "Read-only")
            for c, text in enumerate(cells, start=1):
                lbl = ttk.Label(grid, text=text,
                                style="TLabel" if fi.editable else "Hint.TLabel")
                lbl.grid(row=r, column=c, sticky="w", padx=6, pady=1)
                lbl.bind("<Button-1>", lambda e, v=var: self._toggle(v))
        grid.columnconfigure(2, weight=1)

        btns = ttk.Frame(body)
        btns.pack(fill="x", pady=(10, 0))
        Theme.checkbutton(btns).pack(side="left")
        ttk.Button(btns, text="Start editing ▶", style="Accent.TButton",
                   command=self.ok).pack(side="right")
        ttk.Button(btns, text="◀ Back", command=self.cancel).pack(side="right", padx=6)
        self.bind("<Return>", lambda e: self.ok())
        self._update_count()

    def _toggle(self, var):
        var.set(not var.get())
        self._update_count()

    def _set_all(self, predicate):
        for fi, var in self.vars:
            var.set(bool(predicate(fi)))
        self._update_count()

    def _update_count(self):
        n = sum(v.get() for _f, v in self.vars)
        e = sum(v.get() and f.editable for f, v in self.vars)
        self.count_label.config(text=f"{n} of {len(self.vars)} selected ({e} editable)")

    def ok(self):
        chosen = [fi for fi, var in self.vars if var.get()]
        if not chosen:
            messagebox.showinfo("No attributes", "Select at least one attribute.", parent=self)
            return
        self.result = chosen
        self.destroy()


# --------------------------------------------------------------------------
# "Welcome back" dialog
# --------------------------------------------------------------------------
class ResumeDialog(Dialog):
    def __init__(self, master, ds, rec, options):
        super().__init__(master, "Resume where you left off?")
        self.result = 1
        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=f"Welcome back to '{ds.name}'", style="Title.TLabel").pack(anchor="w")
        who = rec.get("updated_by")
        when = rec.get("updated", "unknown")
        lines = [f"Last session: {when}" + (f"  (by {who})" if who else "")]
        for idx, label, oid in options:
            lines.append(f"  •  {label}: index {idx:,}  ({ds.oid_field} = {oid})")
        old_total, now_total = rec.get("total"), len(ds.oids)
        if old_total is not None and old_total != now_total:
            lines.append(f"\nNote: the record count changed from {old_total:,} to {now_total:,}; "
                         "positions were re-matched by ObjectID.")
        ttk.Label(body, text="\n".join(lines), justify="left").pack(anchor="w", pady=(8, 12))
        for i, (idx, label, _oid) in enumerate(options):
            b = ttk.Button(body, text=f"Jump to index {idx:,}  ({label})",
                           style="Accent.TButton" if i == 0 else "TButton",
                           command=lambda x=idx: self._choose(x))
            b.pack(fill="x", pady=2)
            if i == 0:
                b.focus_set()
                self.bind("<Return>", lambda e, x=idx: self._choose(x))
        ttk.Button(body, text="Start at index 1", command=lambda: self._choose(1)
                   ).pack(fill="x", pady=(8, 0))

    def _choose(self, idx):
        self.result = idx
        self.destroy()

    def cancel(self):
        self.result = 1
        self.destroy()


# --------------------------------------------------------------------------
# Step 3 – the record editor
# --------------------------------------------------------------------------
class FieldRow:
    """One attribute row: label, value widget, type guide, status."""

    def __init__(self, parent, r, fi, scroller, on_change):
        self.fi = fi
        self.var = tk.StringVar()
        self.original = ""
        self._loading = False
        self.on_change = on_change

        name = fi.alias if fi.alias == fi.name else f"{fi.alias}\n({fi.name})"
        ttk.Label(parent, text=name, justify="left",
                  style="TLabel" if fi.editable else "Hint.TLabel").grid(
            row=r, column=0, sticky="nw", padx=(4, 10), pady=4)

        if fi.is_coded and fi.editable:
            self.widget = ttk.Combobox(parent, textvariable=self.var, values=fi.choices,
                                       state="readonly", width=44)
            scroller.protect(self.widget)
            self.is_entry = False
        else:
            self.widget = tk.Entry(parent, textvariable=self.var, width=48)
            Theme.style_entry(self.widget)
            if not fi.editable:
                self.widget.configure(state="readonly", takefocus=0)
            self.is_entry = True
        self.widget.grid(row=r, column=1, sticky="ew", pady=4, ipady=2)

        ttk.Label(parent, text=fi.hint(), style="Hint.TLabel", wraplength=330,
                  justify="left").grid(row=r, column=2, sticky="w", padx=10, pady=4)
        self.status = ttk.Label(parent, text="", wraplength=230, justify="left")
        self.status.grid(row=r, column=3, sticky="w", padx=(0, 4), pady=4)
        self.state, self.msg = None, ""
        self.var.trace_add("write", self._changed)
        if Theme.rows is not None:
            Theme.rows.add(self)

    @property
    def changed(self):
        return self.fi.editable and self.var.get() != self.original

    def set_original(self, text):
        self._loading = True
        self.original = text
        self.var.set(text)
        self._loading = False
        self._show(None)

    def revert(self):
        self.set_original(self.original)

    def _bg(self, key):
        if self.is_entry and self.fi.editable:
            self.widget.configure(bg=PAL[key])

    def _show(self, state, msg=""):
        self.state, self.msg = state, msg
        if state == "error":
            self.status.configure(text="✖ " + msg, style="Error.TLabel")
            self._bg("error_bg")
        elif state == "modified":
            self.status.configure(text="● modified", style="Modified.TLabel")
            self._bg("modified_bg")
        else:
            self.status.configure(text="", style="TLabel")
            self._bg("entry")

    def refresh_colors(self):
        """Re-apply state colours after a light/dark switch."""
        if self.is_entry:
            Theme.style_entry(self.widget)
        self._show(self.state, self.msg)

    def set_error(self, msg):
        self._show("error", msg)

    def _changed(self, *_):
        if self._loading:
            return
        self._show("modified" if self.changed else None)
        self.on_change()


class EditorFrame(ttk.Frame):
    def __init__(self, master, app, ds, fields, store):
        super().__init__(master, padding=8)
        self.app, self.ds, self.fields, self.store = app, ds, fields, store
        self.root = master
        self.current_index = None
        self.current_oid = None
        self.saved_this_session = set()
        self.rows = []
        self.tokens = list(dict.fromkeys(f.cursor_token for f in fields))
        self._build()
        self._bind_keys()

    # -- layout ----------------------------------------------------------
    def _build(self):
        hdr = ttk.Frame(self)
        hdr.pack(fill="x")
        ttk.Label(hdr, text=self.ds.name, style="Title.TLabel").pack(side="left")
        self.summary = ttk.Label(hdr, text="", style="Hint.TLabel")
        self.summary.pack(side="left", padx=10)
        Theme.checkbutton(hdr).pack(side="right")
        ttk.Label(self, text=self.ds.path, style="Hint.TLabel").pack(fill="x")

        nav = ttk.LabelFrame(self, text="Record index (position in ObjectID order)", padding=6)
        nav.pack(fill="x", pady=(6, 4))
        row1 = ttk.Frame(nav)
        row1.pack(fill="x")
        self.btn_first = ttk.Button(row1, text="⏮ First", command=lambda: self.goto(1))
        self.btn_prev = ttk.Button(row1, text="◀ Previous", command=lambda: self.step(-1))
        self.btn_first.pack(side="left")
        self.btn_prev.pack(side="left", padx=(4, 12))
        ttk.Label(row1, text="Index:").pack(side="left")
        self.index_var = tk.StringVar()
        self.index_entry = ttk.Entry(row1, textvariable=self.index_var, width=9,
                                     justify="center", font=("Segoe UI", 11, "bold"))
        self.index_entry.pack(side="left", padx=4)
        self.index_entry.bind("<Return>", lambda e: (self.go_entered(), "break")[1])
        self.total_label = ttk.Label(row1, text="of 0")
        self.total_label.pack(side="left")
        ttk.Button(row1, text="Go", width=4, command=self.go_entered).pack(side="left", padx=4)
        self.btn_next = ttk.Button(row1, text="Next ▶", command=lambda: self.step(1))
        self.btn_last = ttk.Button(row1, text="Last ⏭", command=lambda: self.goto(len(self.ds.oids)))
        self.btn_next.pack(side="left", padx=(12, 4))
        self.btn_last.pack(side="left")
        self.oid_label = ttk.Label(row1, text="", style="Header.TLabel")
        self.oid_label.pack(side="left", padx=16)
        self.btn_last_edit = ttk.Button(row1, text="", command=self.goto_last_edit)
        self.btn_last_edit.pack(side="right")

        row2 = ttk.Frame(nav)
        row2.pack(fill="x", pady=(6, 0))
        self.progress = ttk.Progressbar(row2, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_label = ttk.Label(row2, text="", style="Hint.TLabel", width=26)
        self.progress_label.pack(side="left", padx=8)

        # bottom: buttons + status bar (packed before the expanding middle)
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w",
                  padding=(6, 2)).pack(side="bottom", fill="x", pady=(6, 0))
        btns = ttk.Frame(self)
        btns.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Button(btns, text="Save  (Ctrl+S)", style="Accent.TButton",
                   command=self.save).pack(side="left")
        ttk.Button(btns, text="Save & Next ▶  (Ctrl+Enter)",
                   command=self.save_and_next).pack(side="left", padx=4)
        ttk.Button(btns, text="↶ Revert changes", command=self.revert).pack(side="left")
        ttk.Button(btns, text="Close", command=self.app.quit).pack(side="right")
        ttk.Button(btns, text="Open another feature class…",
                   command=self.open_other).pack(side="right", padx=4)
        ttk.Button(btns, text="Change attributes…", command=self.change_fields).pack(side="right")
        ttk.Button(btns, text="↻ Refresh record list",
                   command=self.refresh_list).pack(side="right", padx=4)

        mid = ttk.LabelFrame(self, text="Attributes", padding=4)
        mid.pack(fill="both", expand=True)
        self.scroller = ScrollableFrame(mid)
        self.scroller.pack(fill="both", expand=True)
        grid = self.scroller.inner
        for c, text in enumerate(("Attribute", "Value", "Expected input", "Status")):
            ttk.Label(grid, text=text, style="Header.TLabel").grid(
                row=0, column=c, sticky="w", padx=4 if c != 2 else 10, pady=(0, 4))
        ttk.Frame(grid, height=1, style="Line.TFrame").grid(
            row=1, column=0, columnspan=4, sticky="ew")
        for r, fi in enumerate(self.fields, start=2):
            self.rows.append(FieldRow(grid, r, fi, self.scroller, self._on_change))
        grid.columnconfigure(1, weight=1)
        self._update_summary()
        self._update_last_edit_button()

    def _bind_keys(self):
        self.root.bind("<Control-s>", lambda e: self.save())
        self.root.bind("<Control-S>", lambda e: self.save())
        self.root.bind("<Control-Return>", lambda e: (self.save_and_next(), "break")[1])
        self.root.bind("<Prior>", lambda e: self.step(-1))
        self.root.bind("<Next>", lambda e: self.step(1))
        self.root.bind("<Alt-Left>", lambda e: self.step(-1))
        self.root.bind("<Alt-Right>", lambda e: self.step(1))
        for seq in ("<Control-g>", "<Control-G>"):
            self.root.bind(seq, lambda e: (self.index_entry.focus_set(),
                                           self.index_entry.select_range(0, "end")))

    def _update_summary(self):
        editable = sum(f.editable for f in self.fields)
        self.summary.config(text=f"{self.ds.kind_label} · {len(self.ds.oids):,} records · "
                                 f"{len(self.fields)} attributes shown ({editable} editable)")

    def _update_last_edit_button(self):
        rec = self.store.get(self.ds.path) or {}
        idx = self.resolve(rec.get("last_edited_index"), rec.get("last_edited_oid"))
        if idx:
            self.btn_last_edit.config(text=f"⟲ Go to last saved edit (#{idx:,})")
            self.btn_last_edit.pack(side="right")
        else:
            self.btn_last_edit.pack_forget()

    # -- state helpers ---------------------------------------------------
    def is_dirty(self):
        return any(r.changed for r in self.rows)

    def _on_change(self):
        star = "* " if self.is_dirty() else ""
        self.root.title(f"{star}{APP_NAME} — {self.ds.name}")

    def set_status(self, text):
        self.status_var.set(text)

    def resolve(self, index, oid):
        """Turn a remembered (index, oid) into a current 1-based index."""
        n = len(self.ds.oids)
        if n == 0:
            return None
        idx = self.ds.index_of_oid(oid)
        if idx:
            return idx
        if isinstance(index, int) and index > 0:
            return min(index, n)
        return None

    def resume_options(self):
        rec = self.store.get(self.ds.path)
        if not rec:
            return rec, []
        opts = []
        for ki, ko, label in (("last_index", "last_oid", "last viewed"),
                              ("last_edited_index", "last_edited_oid", "last saved edit"),
                              ("furthest_edited_index", "furthest_edited_oid", "furthest edit")):
            idx = self.resolve(rec.get(ki), rec.get(ko))
            if not idx:
                continue
            for i, (oidx, olabel, ooid) in enumerate(opts):
                if oidx == idx:
                    opts[i] = (oidx, f"{olabel} & {label}", ooid)
                    break
            else:
                opts.append((idx, label, self.ds.oids[idx - 1]))
        return rec, opts

    def ask_resume(self):
        rec, opts = self.resume_options()
        if not opts:
            return 1
        return ResumeDialog(self.root, self.ds, rec, opts).show() or 1

    def confirm_discard(self):
        """Ask what to do with unsaved edits.  False = stay where we are."""
        if not self.is_dirty():
            return True
        ans = messagebox.askyesnocancel(
            "Unsaved changes",
            f"Index {self.current_index:,} ({self.ds.oid_field} = {self.current_oid}) has unsaved "
            "changes.\n\nSave them now?", parent=self.root)
        if ans is None:
            return False
        if ans:
            return self.save()
        return True

    # -- navigation ------------------------------------------------------
    def step(self, delta):
        if self.current_index is not None:
            self.goto(self.current_index + delta)

    def go_entered(self):
        n = len(self.ds.oids)
        text = self.index_var.get().strip().replace(",", "")
        try:
            idx = int(text)
            if not 1 <= idx <= n:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid index",
                                   f"Enter a whole number between 1 and {n:,}.", parent=self.root)
            self.index_var.set(str(self.current_index or ""))
            return
        self.goto(idx)

    def goto_last_edit(self):
        rec = self.store.get(self.ds.path) or {}
        idx = self.resolve(rec.get("last_edited_index"), rec.get("last_edited_oid"))
        if idx:
            self.goto(idx)

    def goto(self, index, check_unsaved=True, _retry=True):
        n = len(self.ds.oids)
        if n == 0:
            self._show_empty()
            return False
        index = max(1, min(n, int(index)))
        if index == self.current_index and check_unsaved:
            self.index_var.set(str(index))
            return True
        if check_unsaved and not self.confirm_discard():
            self.index_var.set(str(self.current_index or ""))
            return False
        oid = self.ds.oids[index - 1]
        try:
            row = self.ds.read(oid, self.tokens)
        except Exception as exc:
            show_error("Could not read record", exc, parent=self.root)
            return False
        if row is None:
            if _retry:  # record vanished – reload the ObjectID list once
                self.ds.refresh_oids()
                self._update_summary()
                return self.goto(index, check_unsaved=False, _retry=False)
            messagebox.showwarning("Record not found",
                                   f"Index {index} could not be read.", parent=self.root)
            return False

        self.current_index, self.current_oid = index, oid
        for r in self.rows:
            r.set_original(r.fi.to_text(row.get(r.fi.cursor_token)))
        self._on_change()
        self._update_nav()
        rec = self.store.get(self.ds.path) or {}
        self.store.update(self.ds.path, name=self.ds.name, last_index=index, last_oid=oid,
                          total=n, fields=[f.name for f in self.fields],
                          max_index_viewed=max(index, rec.get("max_index_viewed") or 0))
        self.set_status(f"Showing index {index:,} of {n:,}  ({self.ds.oid_field} = {oid}).")
        first = next((r.widget for r in self.rows if r.fi.editable), None)
        if first is not None and self.focus_get() is not self.index_entry:
            first.focus_set()
        return True

    def _update_nav(self):
        n = len(self.ds.oids)
        i = self.current_index or 0
        self.index_var.set(str(i))
        self.total_label.config(text=f"of {n:,}")
        self.oid_label.config(text=f"{self.ds.oid_field} = {self.current_oid}")
        self.progress.config(maximum=max(n, 1), value=i)
        self.progress_label.config(text=f"{i:,} / {n:,}  ({(100.0 * i / n) if n else 0:.1f}%)")
        for b, enabled in ((self.btn_first, i > 1), (self.btn_prev, i > 1),
                           (self.btn_next, i < n), (self.btn_last, i < n)):
            b.state(["!disabled"] if enabled else ["disabled"])

    def _show_empty(self):
        self.current_index = self.current_oid = None
        for r in self.rows:
            r.set_original("")
        self.index_var.set("")
        self.total_label.config(text="of 0")
        self.oid_label.config(text="")
        self.progress.config(value=0)
        self.progress_label.config(text="")
        for b in (self.btn_first, self.btn_prev, self.btn_next, self.btn_last):
            b.state(["disabled"])
        self.set_status("This feature class / table has no records.")

    # -- editing ---------------------------------------------------------
    def save(self):
        if self.current_index is None:
            return False
        values, errors = {}, []
        for r in self.rows:
            if not r.changed:
                continue
            try:
                values[r.fi.name] = r.fi.parse(r.var.get())
            except ValueError as exc:
                r.set_error(str(exc))
                errors.append(r)
        if errors:
            self.set_status(f"✖ {len(errors)} value(s) are not valid – see the red Status column.")
            self.scroller.scroll_to(errors[0].widget)
            errors[0].widget.focus_set()
            self.root.bell()
            return False
        if not values:
            self.set_status("No changes to save.")
            return True
        try:
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            self.ds.write(self.current_oid, values)
        except Exception as exc:
            show_error("Could not save", exc, parent=self.root)
            return False
        finally:
            self.root.config(cursor="")

        # Re-read so the form shows exactly what was stored
        try:
            row = self.ds.read(self.current_oid, self.tokens) or {}
            for r in self.rows:
                r.set_original(r.fi.to_text(row.get(r.fi.cursor_token)))
        except Exception:
            for r in self.rows:
                r.set_original(r.var.get())
        self._on_change()

        self.saved_this_session.add(self.current_oid)
        rec = self.store.get(self.ds.path) or {}
        furthest = rec.get("furthest_edited_index") or 0
        upd = dict(last_edited_index=self.current_index, last_edited_oid=self.current_oid)
        if self.current_index >= furthest:
            upd.update(furthest_edited_index=self.current_index,
                       furthest_edited_oid=self.current_oid)
        self.store.update(self.ds.path, **upd)
        self._update_last_edit_button()
        self.set_status(f"✔ Saved {len(values)} attribute(s) at index {self.current_index:,} "
                        f"({self.ds.oid_field} = {self.current_oid}) at "
                        f"{dt.datetime.now():%H:%M:%S}.")
        return True

    def save_and_next(self):
        if not self.save():
            return
        if self.current_index < len(self.ds.oids):
            self.goto(self.current_index + 1, check_unsaved=False)
        else:
            self.set_status(self.status_var.get() + "  This is the last record.")

    def revert(self):
        for r in self.rows:
            r.revert()
        self._on_change()
        self.set_status("Changes reverted.")

    def refresh_list(self):
        if not self.confirm_discard():
            return
        oid = self.current_oid
        try:
            self.ds.refresh_oids()
        except Exception as exc:
            show_error("Could not refresh", exc, parent=self.root)
            return
        self._update_summary()
        self.current_index = None
        self.goto(self.ds.index_of_oid(oid) or 1, check_unsaved=False)
        self.set_status(f"Record list refreshed – {len(self.ds.oids):,} records.")

    def change_fields(self):
        if not self.confirm_discard():
            return
        fields = FieldPicker(self.root, self.ds, [f.name for f in self.fields]).show()
        if fields:
            self.app.start_editor(self.ds, fields, start_index=self.current_index or 1)

    def open_other(self):
        if not self.confirm_discard():
            return
        self.app.choose_and_open()

    # -- step 4: reminder ------------------------------------------------
    def remind_progress(self):
        if self.current_index is None:
            return
        rec = self.store.get(self.ds.path) or {}
        oidf = self.ds.oid_field
        lines = [f"You were last working on index {self.current_index:,} of "
                 f"{len(self.ds.oids):,} in '{self.ds.name}'  ({oidf} = {self.current_oid})."]
        le = rec.get("last_edited_index")
        if le:
            lines.append(f"Last saved edit: index {le:,}  ({oidf} = {rec.get('last_edited_oid')}).")
        fe = rec.get("furthest_edited_index")
        if fe and fe != le:
            lines.append(f"Furthest index edited so far: {fe:,}.")
        lines.append(f"Records saved in this session: {len(self.saved_this_session):,}.")
        saved_to, is_fallback = self.store.saved_location(self.ds.path)
        note = "  (GDB folder was not writable – saved in user profile instead)" if is_fallback else ""
        lines.append(f"\nProgress saved to:\n{saved_to}{note}")
        messagebox.showinfo("Where you left off", "\n".join(lines), parent=self.root)


# --------------------------------------------------------------------------
# Application controller
# --------------------------------------------------------------------------
class App:
    def __init__(self, root, initial_path=None):
        self.root = root
        self.store = ProgressStore()
        Theme.init(root, self.store)
        self.editor = None
        self._sized = False
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.withdraw()
        if not self.choose_and_open(initial_path):
            root.destroy()

    def choose_and_open(self, path=None):
        """Steps 1 and 2.  Returns True when an editor was opened."""
        while True:
            if not path:
                path = DatasetPicker(self.root, self.store).show()
                if not path:
                    return False
            try:
                self.root.config(cursor="watch")
                ds = DataSource(path)
            except Exception as exc:
                show_error("Cannot open dataset", exc)
                path = None
                continue
            finally:
                self.root.config(cursor="")
            rec = self.store.get(ds.path) or {}
            fields = FieldPicker(self.root, ds, rec.get("fields")).show()
            if fields is None:  # Back
                path = None
                continue
            self.start_editor(ds, fields)
            return True

    def start_editor(self, ds, fields, start_index=None):
        old = self.editor
        if old is not None:
            if old.ds.path != ds.path:
                old.remind_progress()
            old.destroy()
        self.editor = EditorFrame(self.root, self, ds, fields, self.store)
        self.editor.pack(fill="both", expand=True)
        self.root.title(f"{APP_NAME} — {ds.name}")
        if not self._sized:
            self._sized = True
            self.root.minsize(900, 500)
            w = min(1250, self.root.winfo_screenwidth() - 80)
            h = min(800, self.root.winfo_screenheight() - 120)
            center_window(self.root, w, h)
        self.root.deiconify()
        set_titlebar_dark(self.root, Theme.dark)
        self.root.update()
        if start_index is None:
            start_index = self.editor.ask_resume()
        self.editor.goto(start_index, check_unsaved=False)

    def quit(self):
        if self.editor is not None:
            if not self.editor.confirm_discard():
                return
            self.editor.remind_progress()
        self.root.destroy()


def main():
    global arcpy
    try:  # crisp text on high-DPI Windows displays
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    root.title(APP_NAME)
    splash = ttk.Label(root, text="Loading ArcPy…\nThis can take a few seconds.",
                       padding=40, justify="center")
    splash.pack()
    center_window(root)
    root.update()
    try:
        import arcpy as _arcpy
        arcpy = _arcpy
    except Exception as exc:
        messagebox.showerror(APP_NAME, "Could not import arcpy.\n\nRun this tool with ArcGIS "
                             "Pro's Python (propy.bat, Launch_Attribute_Editor.bat or the "
                             "AttributeEditor.pyt toolbox) and make sure ArcGIS Pro is licensed "
                             f"/ signed in.\n\n{exc}")
        root.destroy()
        return 1
    splash.destroy()

    def report(exc_type, exc, tb):
        log_error("".join(traceback.format_exception(exc_type, exc, tb)))
        messagebox.showerror(APP_NAME, f"Unexpected error:\n{exc}\n\nDetails: {LOG_FILE}")
    root.report_callback_exception = report

    initial = sys.argv[1] if len(sys.argv) > 1 else None
    App(root, initial)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
