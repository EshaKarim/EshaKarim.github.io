#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Attribute Editor for ArcGIS Pro
===============================

A modern, offline-ready, record-by-record attribute editor with live geometry
preview for any feature class, table, or shapefile (file GDB, enterprise .sde,
mobile .geodatabase, GeoPackage, or shapefile).

Workflow
  1. Choose a workspace (GDB / folder / file) and a feature class or table.
  2. Choose all or selective attributes (fields).
  3. Edit records one *index* at a time with live data-type guidance, jump to
     any index, and inspect the feature's Point / Polyline / Polygon geometry
     projected onto a hideable / dockable Map Preview (with offline vector
     world basemap + custom GDB / shapefile background layers).
     Progress is saved in a portable JSON file in the GDB's parent folder.
  4. On closing, you are reminded which index you last worked on.
"""

import bisect
import datetime as dt
import getpass
import json
import os
import sys
import traceback
import uuid
import weakref
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from map_preview import MapPreviewPanel
from help_dialog import HelpWindow

arcpy = None  # imported lazily in main() after splash window is shown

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

# Windows 11 Light & Pitch-Black Dark palettes (strictly blue/amber/rose — zero green)
LIGHT = {
    "bg": "#f3f5f9", "card": "#ffffff", "surface": "#eaeef5",
    "fg": "#181c24", "hint": "#5c6675", "disabled": "#9aa3b0",
    "entry": "#ffffff", "readonly": "#f1f4f9",
    "border": "#d5dce6", "border_strong": "#b8c2d1",
    "button": "#ffffff", "button_active": "#e6eefb",
    "accent": "#0067c0", "accent_active": "#1975c5", "accent_bright": "#0067c0",
    "accent_fg": "#ffffff",
    "select": "#0067c0", "select_soft": "#dbeafe", "select_fg": "#ffffff",
    "trough": "#dfe5ef",
    "modified_bg": "#fff6d6", "modified_fg": "#b45309",
    "error_bg": "#ffe4e6", "error_fg": "#be123c",
    "map_ocean": "#e8f1fb", "map_land": "#f8fafc", "map_land_border": "#b4c5dc",
    "map_grid": "#d6e3f3", "map_label": "#526580", "map_city": "#364963",
    "map_sibling": "#94a3b8", "map_feature_fill": "#bfdbfe",
    "map_feature_stroke": "#005fb8", "map_feature_halo": "#60a5fa",
    "map_vertex": "#1d4ed8",
}
DARK = {
    "bg": "#000000", "card": "#080b10", "surface": "#0f141e",
    "fg": "#f0f4f8", "hint": "#8b96a8", "disabled": "#4b5565",
    "entry": "#0c1018", "readonly": "#05070b",
    "border": "#1e2636", "border_strong": "#2e3b52",
    "button": "#111722", "button_active": "#1c2638",
    "accent": "#2563eb", "accent_active": "#3b82f6", "accent_bright": "#38bdf8",
    "accent_fg": "#ffffff",
    "select": "#1d4ed8", "select_soft": "#102042", "select_fg": "#ffffff",
    "trough": "#0c1018",
    "modified_bg": "#2b1f06", "modified_fg": "#fbbf24",
    "error_bg": "#360e16", "error_fg": "#fb7185",
    "map_ocean": "#000000", "map_land": "#0c121d", "map_land_border": "#24344d",
    "map_grid": "#0f1724", "map_label": "#6e84a6", "map_city": "#93a8c7",
    "map_sibling": "#2c3b57", "map_feature_fill": "#153268",
    "map_feature_stroke": "#38bdf8", "map_feature_halo": "#1d4ed8",
    "map_vertex": "#e0f2fe",
}
PAL = dict(LIGHT)

PREFERRED_UI_FONTS = (
    "Aptos", "Calibri", "Segoe UI Variable Text", "Segoe UI",
    "Liberation Sans", "DejaVu Sans",
)
PREFERRED_MONO_FONTS = (
    "Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Liberation Mono", "Courier New",
)


# --------------------------------------------------------------------------
# Windows 11 window chrome & cross-platform Maximize / Minimize helpers
# --------------------------------------------------------------------------
def set_window_chrome(win, dark):
    """Apply Windows 10/11 dark caption, pitch-black titlebar, and rounded corners
    without disturbing maximized ('zoomed') window state."""
    if os.name != "nt":
        return
    try:
        import ctypes
        win.update_idletasks()
        wid = win.winfo_id()
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = user32.GetAncestor(wid, 2) or user32.GetParent(wid) or wid

        val = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            if dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val),
                                            ctypes.sizeof(val)) == 0:
                break

        # Windows 11 Build 22000+: DWMWA_WINDOW_CORNER_PREFERENCE = 33 (2 = round)
        round_pref = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(round_pref),
                                     ctypes.sizeof(round_pref))

        # Windows 11 Build 22000+: DWMWA_CAPTION_COLOR = 35 (COLORREF 0x00BBGGRR)
        # 0x00000000 = pitch black; 0xFFFFFFFF = DWMWA_COLOR_DEFAULT
        cap_col = ctypes.c_uint(0x00000000 if dark else 0xFFFFFFFF)
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_col),
                                     ctypes.sizeof(cap_col))

        # Repaint frame cleanly without changing size or unmaximizing
        # SWP_NOSIZE(0x1) | SWP_NOMOVE(0x2) | SWP_NOZORDER(0x4) | SWP_NOACTIVATE(0x10) | SWP_FRAMECHANGED(0x20)
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0037)
    except Exception:
        pass


def is_window_maximized(win):
    try:
        if win.state() == "zoomed":
            return True
    except tk.TclError:
        pass
    try:
        return bool(win.attributes("-zoomed"))
    except tk.TclError:
        return False


def toggle_maximize(win, btn=None):
    """Cross-platform Maximize / Restore toggle."""
    maximized = is_window_maximized(win)
    try:
        win.state("normal" if maximized else "zoomed")
    except tk.TclError:
        try:
            win.attributes("-zoomed", not maximized)
        except tk.TclError:
            if not maximized:
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                win.geometry(f"{sw}x{sh - 48}+0+0")
    if btn is not None and btn.winfo_exists():
        btn.configure(text="❐" if not maximized else "□")


class Theme:
    """Modern Windows 11 Light / Pitch-Black Dark theme & Aptos/Calibri font manager."""

    root = None
    store = None
    var = None
    dark = False
    font_family = "Calibri"
    mono_family = "Consolas"
    rows = None
    previews = None
    helps = None

    @classmethod
    def pal(cls):
        return PAL

    @classmethod
    def _pick_font(cls, root, candidates, fallback):
        try:
            installed = {f.lower(): f for f in tkfont.families(root)}
            for name in candidates:
                if name.lower() in installed:
                    return installed[name.lower()]
        except Exception:
            pass
        return fallback

    @classmethod
    def init(cls, root, store):
        cls.root, cls.store = root, store
        cls.rows = weakref.WeakSet()
        cls.previews = weakref.WeakSet()
        cls.helps = weakref.WeakSet()
        cls.font_family = cls._pick_font(root, PREFERRED_UI_FONTS, "Sans")
        cls.mono_family = cls._pick_font(root, PREFERRED_MONO_FONTS, "TkFixedFont")
        cls.var = tk.BooleanVar(master=root, value=bool(store.setting("dark_mode", False)))
        cls.apply(cls.var.get())

    @classmethod
    def register_preview(cls, panel):
        if cls.previews is not None:
            cls.previews.add(panel)

    @classmethod
    def register_help(cls, win):
        if cls.helps is not None:
            cls.helps.add(win)

    @classmethod
    def style_window(cls, win):
        set_window_chrome(win, cls.dark)

    @classmethod
    def toggle(cls):
        cls.apply(cls.var.get())
        cls.store.set_setting("dark_mode", cls.dark)

    @classmethod
    def checkbutton(cls, parent, style_name="TCheckbutton"):
        return ttk.Checkbutton(parent, text="☾ Dark mode", variable=cls.var,
                               style=style_name, command=cls.toggle)

    @classmethod
    def apply(cls, dark):
        cls.dark = bool(dark)
        PAL.clear()
        PAL.update(DARK if cls.dark else LIGHT)
        p = PAL
        root = cls.root
        fam = cls.font_family

        # Flat modern Windows 11 styling in both Light and Pitch-Black Dark modes
        style = ttk.Style(root)
        style.theme_use("clam")

        f_body = (fam, 10)
        f_bold = (fam, 10, "bold")
        f_small = (fam, 9)
        f_title = (fam, 14, "bold")

        root.option_add("*Font", f_body)
        for opt, key in (("background", "entry"), ("foreground", "fg"),
                         ("selectBackground", "select"), ("selectForeground", "select_fg")):
            root.option_add(f"*TCombobox*Listbox.{opt}", p[key])

        style.configure(".", background=p["bg"], foreground=p["fg"],
                        fieldbackground=p["entry"], bordercolor=p["border"],
                        darkcolor=p["bg"], lightcolor=p["bg"], troughcolor=p["trough"],
                        selectbackground=p["select"], selectforeground=p["select_fg"],
                        insertcolor=p["fg"], focuscolor=p["accent_bright"],
                        arrowcolor=p["fg"], font=f_body)
        style.map(".", foreground=[("disabled", p["disabled"])],
                  background=[("disabled", p["bg"])])

        # Containers
        style.configure("TFrame", background=p["bg"])
        style.configure("Card.TFrame", background=p["card"], bordercolor=p["border"],
                        lightcolor=p["border"], darkcolor=p["border"],
                        relief="solid", borderwidth=1)
        style.configure("CardInner.TFrame", background=p["card"])
        style.configure("Surface.TFrame", background=p["surface"])
        style.configure("Line.TFrame", background=p["border"])

        style.configure("TPanedwindow", background=p["bg"])
        style.configure("Sash", sashthickness=6, gripcount=0,
                        background=p["bg"], bordercolor=p["border"],
                        lightcolor=p["bg"], darkcolor=p["bg"])

        # Labels
        style.configure("TLabel", background=p["bg"], foreground=p["fg"], font=f_body)
        style.configure("Card.TLabel", background=p["card"], foreground=p["fg"], font=f_body)
        style.configure("Surface.TLabel", background=p["surface"], foreground=p["fg"], font=f_body)
        style.configure("Title.TLabel", background=p["bg"], foreground=p["fg"], font=f_title)
        style.configure("TitleSurface.TLabel", background=p["surface"], foreground=p["fg"],
                        font=f_title)
        style.configure("Section.TLabel", background=p["surface"], foreground=p["fg"],
                        font=f_bold)
        style.configure("Header.TLabel", background=p["card"], foreground=p["fg"], font=f_bold)
        style.configure("NavHeader.TLabel", background=p["card"], foreground=p["accent_bright"],
                        font=f_bold)
        style.configure("Hint.TLabel", background=p["bg"], foreground=p["hint"], font=f_small)
        style.configure("CardHint.TLabel", background=p["card"], foreground=p["hint"],
                        font=f_small)
        style.configure("SurfaceHint.TLabel", background=p["surface"], foreground=p["hint"],
                        font=f_small)
        style.configure("Modified.TLabel", background=p["card"], foreground=p["modified_fg"],
                        font=f_small)
        style.configure("Error.TLabel", background=p["card"], foreground=p["error_fg"],
                        font=f_small)

        style.configure("TLabelframe", background=p["card"], bordercolor=p["border"],
                        lightcolor=p["border"], darkcolor=p["border"], relief="solid",
                        borderwidth=1)
        style.configure("TLabelframe.Label", background=p["card"], foreground=p["fg"],
                        font=f_bold)

        # Buttons (modern flat Windows 11 geometry)
        for sname, pad, fnt in (("TButton", (11, 5), f_body),
                                ("Small.TButton", (8, 3), f_small)):
            style.configure(sname, background=p["button"], foreground=p["fg"],
                            bordercolor=p["border"], lightcolor=p["button"],
                            darkcolor=p["button"], relief="solid", borderwidth=1,
                            padding=pad, font=fnt)
            style.map(sname,
                      background=[("disabled", p["bg"]), ("pressed", p["select"]),
                                  ("active", p["button_active"])],
                      foreground=[("disabled", p["disabled"]), ("pressed", p["select_fg"])],
                      bordercolor=[("focus", p["accent_bright"]), ("active", p["border_strong"])],
                      lightcolor=[("active", p["button_active"])],
                      darkcolor=[("active", p["button_active"])])

        style.configure("Accent.TButton", background=p["accent"], foreground=p["accent_fg"],
                        bordercolor=p["accent"], lightcolor=p["accent"], darkcolor=p["accent"],
                        relief="flat", borderwidth=1, padding=(13, 5), font=f_bold)
        style.map("Accent.TButton",
                  background=[("disabled", p["button"]), ("pressed", p["select"]),
                              ("active", p["accent_active"])],
                  foreground=[("disabled", p["disabled"])],
                  bordercolor=[("active", p["accent_bright"])],
                  lightcolor=[("active", p["accent_active"])],
                  darkcolor=[("active", p["accent_active"])])

        style.configure("Small.TMenubutton", background=p["button"], foreground=p["fg"],
                        bordercolor=p["border"], lightcolor=p["button"], darkcolor=p["button"],
                        arrowcolor=p["fg"], relief="solid", borderwidth=1,
                        padding=(8, 3), font=f_small)
        style.map("Small.TMenubutton",
                  background=[("active", p["button_active"])],
                  bordercolor=[("active", p["border_strong"])])

        # Entries & Comboboxes
        style.configure("TEntry", fieldbackground=p["entry"], foreground=p["fg"],
                        insertcolor=p["fg"], bordercolor=p["border"],
                        lightcolor=p["entry"], darkcolor=p["entry"], padding=(6, 4))
        style.map("TEntry", bordercolor=[("focus", p["accent_bright"])],
                  lightcolor=[("focus", p["accent_bright"])])

        style.configure("TCombobox", fieldbackground=p["entry"], foreground=p["fg"],
                        background=p["button"], arrowcolor=p["fg"],
                        bordercolor=p["border"], lightcolor=p["entry"],
                        darkcolor=p["entry"], padding=(6, 4))
        style.map("TCombobox",
                  fieldbackground=[("readonly", p["entry"])],
                  foreground=[("readonly", p["fg"])],
                  selectbackground=[("readonly", p["entry"])],
                  selectforeground=[("readonly", p["fg"])],
                  background=[("active", p["button_active"]), ("readonly", p["button"])],
                  bordercolor=[("focus", p["accent_bright"])])

        # Checkbuttons on bg / card / surface
        for cname, bg_key in (("TCheckbutton", "bg"),
                              ("Card.TCheckbutton", "card"),
                              ("Surface.TCheckbutton", "surface")):
            style.configure(cname, background=p[bg_key], foreground=p["fg"],
                            indicatorbackground=p["entry"], indicatorforeground=p["fg"],
                            indicatorrelief="flat", bordercolor=p["border_strong"],
                            upperbordercolor=p["border_strong"],
                            lowerbordercolor=p["border_strong"], font=f_small if cname != "TCheckbutton" else f_body)
            style.map(cname, background=[("active", p[bg_key])],
                      indicatorbackground=[("pressed", p["button_active"]),
                                           ("selected", p["accent"])],
                      indicatorforeground=[("selected", p["accent_fg"])])

        # Treeview & Scrollbar & Progressbar
        style.configure("Treeview", background=p["card"], fieldbackground=p["card"],
                        foreground=p["fg"], bordercolor=p["border"], rowheight=27, font=f_body)
        style.map("Treeview", background=[("selected", p["select"])],
                  foreground=[("selected", p["select_fg"])])
        style.configure("Treeview.Heading", background=p["surface"], foreground=p["fg"],
                        bordercolor=p["border"], lightcolor=p["surface"],
                        darkcolor=p["surface"], padding=(8, 5), font=f_bold)
        style.map("Treeview.Heading", background=[("active", p["button_active"])])

        style.configure("TScrollbar", background=p["button"], troughcolor=p["trough"],
                        bordercolor=p["bg"], arrowcolor=p["hint"],
                        lightcolor=p["button"], darkcolor=p["button"], width=12)
        style.map("TScrollbar", background=[("active", p["button_active"])])

        style.configure("Horizontal.TProgressbar", background=p["accent_bright"],
                        troughcolor=p["trough"], bordercolor=p["border"],
                        lightcolor=p["accent_bright"], darkcolor=p["accent_bright"],
                        thickness=7)

        cls._recolor_tree(root)
        for row in list(cls.rows):
            try:
                row.refresh_colors()
            except tk.TclError:
                pass
        for prev in list(cls.previews):
            try:
                prev.refresh_theme()
            except tk.TclError:
                pass
        for hlp in list(cls.helps):
            try:
                hlp.refresh_theme()
            except tk.TclError:
                pass

    @classmethod
    def _recolor_tree(cls, w):
        p = PAL
        try:
            kind = w.winfo_class()
            if kind in ("Tk", "Toplevel"):
                w.configure(bg=p["bg"])
                set_window_chrome(w, cls.dark)
            elif kind == "Canvas":
                # Leave MapPreviewPanel's map canvas to refresh_theme()
                if str(getattr(w, "cget", lambda _: "")("cursor")) != "fleur":
                    w.configure(bg=p["card"])
            elif kind == "Entry":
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

    @classmethod
    def style_entry(cls, entry):
        p = PAL
        entry.configure(fg=p["fg"], bg=p["entry"], insertbackground=p["fg"],
                        readonlybackground=p["readonly"], disabledbackground=p["readonly"],
                        selectbackground=p["select"], selectforeground=p["select_fg"],
                        highlightbackground=p["border"], highlightcolor=p["accent_bright"],
                        highlightthickness=1, relief="flat", bd=4,
                        font=(cls.font_family, 10))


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


def add_window_controls(bar, win, include_help=True):
    """Add Help + Dark Mode + Minimize/Maximize controls to a top bar."""
    max_btn = ttk.Button(bar, text="❐" if is_window_maximized(win) else "□",
                         width=3, style="Small.TButton")
    max_btn.configure(command=lambda: toggle_maximize(win, max_btn))
    max_btn.pack(side="right", padx=(2, 0))

    min_btn = ttk.Button(bar, text="—", width=3, style="Small.TButton",
                         command=win.iconify)
    min_btn.pack(side="right", padx=(8, 0))

    Theme.checkbutton(bar, "Surface.TCheckbutton").pack(side="right", padx=(8, 0))

    if include_help:
        ttk.Button(bar, text="? Help", style="Small.TButton",
                   command=lambda: HelpWindow.open(win, Theme)).pack(side="right", padx=(6, 0))
    return max_btn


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
    """Return the progress JSON path in the GDB's parent ('mother') folder."""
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
            fb = self.data.get(FALLBACK_KEY)
            if isinstance(fb, dict):
                fb.pop(k, None)
            self.data.pop(k, None)
        else:
            self._saved_to[k] = self.path
            fb_rec = dict(rec)
            fb_rec["path"] = path
            self.data.setdefault(FALLBACK_KEY, {})[k] = fb_rec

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

    @property
    def is_coded(self):
        return bool(self._code_to_label)

    @property
    def choices(self):
        return ([""] if self.nullable else []) + list(self._code_to_label.values())

    @property
    def value_range(self):
        if self.domain is not None and getattr(self.domain, "domainType", "") == "Range":
            rng = tuple(self.domain.range)
            if len(rng) == 2 and rng[0] is not None and rng[1] is not None:
                return rng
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

    def to_text(self, value):
        if value is None:
            return ""
        if self.is_coded:
            if value in self._code_to_label:
                return self._code_to_label[value]
            for code, lbl in self._code_to_label.items():
                if str(code) == str(value):
                    return lbl
            return str(value)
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
        except Exception:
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
        except TypeError:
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
                self.needs_edit_session = True
        with self._editor():
            _update()


# --------------------------------------------------------------------------
# Generic UI pieces
# --------------------------------------------------------------------------
class ScrollableFrame(ttk.Frame):
    """A vertically scrolling card frame; put children into `.inner`."""

    def __init__(self, master, **kw):
        super().__init__(master, style="CardInner.TFrame", **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, bg=PAL["card"])
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="CardInner.TFrame")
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

    def _pointer_inside(self, event):
        try:
            target = self.winfo_containing(event.x_root, event.y_root)
            while target is not None:
                if target is self:
                    return True
                target = target.master
        except Exception:
            pass
        return False

    def _scroll(self, event):
        if not self._pointer_inside(event):
            return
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
    """Modal window base class. Preserves native Minimize & Maximize buttons
    unless `allow_minmax = False` (used only for small prompts)."""

    size = None
    allow_minmax = True

    def __init__(self, master, title):
        super().__init__(master)
        self.withdraw()
        self.title(title)
        self.configure(bg=PAL["bg"])
        self.resizable(True, True)
        self.result = None
        if not self.allow_minmax and master.winfo_viewable():
            self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())
        self.bind("<F1>", lambda e: HelpWindow.open(self, Theme))
        self.bind("<F11>", lambda e: toggle_maximize(self))

    def show(self):
        if Theme.root is not None:
            Theme._recolor_tree(self)
        if self.size:
            center_window(self, *self.size)
        else:
            center_window(self)
        self.deiconify()
        set_window_chrome(self, Theme.dark)
        self.lift()
        self.focus_force()
        self.grab_set()
        self.wait_window()
        return self.result

    def cancel(self):
        self.result = None
        self.destroy()


# --------------------------------------------------------------------------
# Step 1 – choose a feature class / table (also used to pick GDB backgrounds)
# --------------------------------------------------------------------------
class DatasetPicker(Dialog):
    size = (960, 680)

    def __init__(self, master, store, feature_classes_only=False):
        heading = ("Choose a Background Feature Class"
                   if feature_classes_only else
                   "Step 1 of 2 — Choose a Feature Class or Table")
        super().__init__(master, heading)
        self.store = store
        self.feature_classes_only = feature_classes_only
        self.items = []
        self._ws_progress = {}
        self.minsize(720, 500)

        # Modern top header bar with Minimize / Maximize / Dark Mode / Help
        hdr = ttk.Frame(self, style="Surface.TFrame", padding=(16, 10))
        hdr.pack(fill="x")
        ttk.Label(hdr, text=heading, style="TitleSurface.TLabel").pack(side="left")
        add_window_controls(hdr, self)
        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")

        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)

        # Recently edited (only in main Step 1)
        recent = [] if feature_classes_only else [r for r in store.recent() if r.get("path")]
        if recent:
            rcard = ttk.Frame(body, style="Card.TFrame", padding=10)
            rcard.pack(fill="x", pady=(0, 10))
            ttk.Label(rcard, text="Recently edited — double-click to reopen",
                      style="Header.TLabel").pack(anchor="w", pady=(0, 6))
            cols = ("name", "progress", "when", "path")
            self.recent_tv = ttk.Treeview(rcard, columns=cols, show="headings",
                                          height=min(4, len(recent)), selectmode="browse")
            for col, text, width in (("name", "Name", 170), ("progress", "Saved progress", 155),
                                     ("when", "Last opened", 145), ("path", "Path", 390)):
                self.recent_tv.heading(col, text=text, anchor="w")
                self.recent_tv.column(col, width=width, stretch=(col == "path"))
            for r in recent:
                self.recent_tv.insert("", "end", iid=r["path"], values=(
                    r.get("name", os.path.basename(r["path"])), fmt_progress(r),
                    r.get("updated", ""), r["path"]))
            self.recent_tv.pack(fill="x")
            self.recent_tv.bind("<Double-1>", self._open_recent)

        # Workspace chooser card
        wsf = ttk.Frame(body, style="Card.TFrame", padding=10)
        wsf.pack(fill="x", pady=(0, 10))
        ttk.Label(wsf, text="Geodatabase, folder, or shapefile",
                  style="Header.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))
        self.ws_var = tk.StringVar(value=store.setting("last_workspace", ""))
        entry = ttk.Entry(wsf, textvariable=self.ws_var)
        entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        entry.bind("<Return>", lambda e: self.list_contents())
        ttk.Button(wsf, text="File GDB / Folder…", command=self.browse_gdb).grid(row=1, column=1)
        ttk.Button(wsf, text=".sde / .gpkg / .shp…",
                   command=self.browse_file).grid(row=1, column=2, padx=4)
        ttk.Button(wsf, text="List contents", style="Accent.TButton",
                   command=self.list_contents).grid(row=1, column=3)
        wsf.columnconfigure(0, weight=1)

        # Dataset list card
        dsf = ttk.Frame(body, style="Card.TFrame", padding=10)
        dsf.pack(fill="both", expand=True)
        top = ttk.Frame(dsf, style="CardInner.TFrame")
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Filter:", style="Card.TLabel").pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *a: self._refill())
        ttk.Entry(top, textvariable=self.filter_var, width=32).pack(side="left", padx=6)
        self.count_label = ttk.Label(top, text="", style="CardHint.TLabel")
        self.count_label.pack(side="left", padx=8)

        tvf = ttk.Frame(dsf, style="CardInner.TFrame")
        tvf.pack(fill="both", expand=True)
        self.tv = ttk.Treeview(tvf, columns=("name", "type", "fds", "progress"),
                               show="headings", selectmode="browse")
        for col, text, width in (("name", "Name", 240), ("type", "Type", 115),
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
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="? Help",
                   command=lambda: HelpWindow.open(self, Theme)).pack(side="left")
        ok_lbl = "Add Layer ▶" if feature_classes_only else "Next ▶"
        ttk.Button(btns, text=ok_lbl, style="Accent.TButton",
                   command=self.ok).pack(side="right")
        ttk.Button(btns, text="Cancel", command=self.cancel).pack(side="right", padx=6)

        last_ws = self.ws_var.get()
        if last_ws and os.path.exists(last_ws):
            self.after(80, self.list_contents)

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
            parent=self, title="Select a geodatabase, connection, or shapefile",
            initialdir=os.path.dirname(start) if start else None,
            filetypes=[("GIS datasets & databases", "*.sde *.gpkg *.geodatabase *.sqlite *.shp"),
                       ("All files", "*.*")])
        if f:
            f = os.path.normpath(f)
            if f.lower().endswith(".shp"):
                self.ws_var.set(os.path.dirname(f))
                self.list_contents(preselect=f)
            else:
                self.ws_var.set(f)
                self.list_contents()

    def list_contents(self, preselect=None):
        ws = self.ws_var.get().strip().strip('"')
        if not ws or not arcpy.Exists(ws):
            messagebox.showwarning("Workspace not found",
                                   "Choose an existing geodatabase, folder, or shapefile first.",
                                   parent=self)
            return
        if ws.lower().endswith(".shp") and os.path.isfile(ws):
            preselect = ws
            ws = os.path.dirname(ws)
            self.ws_var.set(ws)

        self.config(cursor="watch")
        self.update_idletasks()
        items = []
        dtypes = [("FeatureClass", "Feature class")]
        if not self.feature_classes_only:
            dtypes.append(("Table", "Table"))
        try:
            for dtype, label in dtypes:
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
        self._refill(preselect=preselect)

    def _refill(self, preselect=None):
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
        if preselect and preselect in kids:
            self.tv.selection_set(preselect)
            self.tv.focus(preselect)
            self.tv.see(preselect)
        elif kids:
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
            messagebox.showinfo("Nothing selected", "Select a dataset from the list.",
                                parent=self)
            return
        self.result = sel[0]
        self.destroy()


# --------------------------------------------------------------------------
# Step 2 – choose attributes
# --------------------------------------------------------------------------
class FieldPicker(Dialog):
    size = (940, 650)

    def __init__(self, master, ds, preselect=None):
        title = f"Step 2 of 2 — Choose Attributes of '{ds.name}'"
        super().__init__(master, title)
        self.minsize(680, 440)
        self.fields = [f for f in ds.fields if f.type != "Raster"]
        names = {f.name for f in self.fields}
        restored = set(preselect or []) & names
        selected = restored or {f.name for f in self.fields if f.editable}

        hdr = ttk.Frame(self, style="Surface.TFrame", padding=(16, 10))
        hdr.pack(fill="x")
        ttk.Label(hdr, text=title, style="TitleSurface.TLabel").pack(side="left")
        add_window_controls(hdr, self)
        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")

        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)
        intro = (f"{ds.kind_label} · {len(ds.oids):,} records.  Select the attributes to view "
                 "and edit. Read-only system fields (ObjectID, Shape, GlobalID, Shape_Length…) "
                 "can be shown for reference.")
        if restored:
            intro += "  Your previous attribute selection has been restored."
        ttk.Label(body, text=intro, wraplength=880, justify="left").pack(fill="x", pady=(0, 8))

        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Select all", command=lambda: self._set_all(lambda f: True)
                   ).pack(side="left")
        ttk.Button(bar, text="Select none", command=lambda: self._set_all(lambda f: False)
                   ).pack(side="left", padx=6)
        ttk.Button(bar, text="Editable only", command=lambda: self._set_all(lambda f: f.editable)
                   ).pack(side="left")
        self.count_label = ttk.Label(bar, text="", style="Hint.TLabel")
        self.count_label.pack(side="left", padx=12)

        card = ttk.Frame(body, style="Card.TFrame", padding=6)
        card.pack(fill="both", expand=True)
        sf = ScrollableFrame(card)
        sf.pack(fill="both", expand=True)
        grid = sf.inner
        for c, text in enumerate(("", "Field name", "Alias", "Type", "Domain", "Access")):
            ttk.Label(grid, text=text, style="Header.TLabel").grid(
                row=0, column=c, sticky="w", padx=8, pady=(4, 6))
        ttk.Frame(grid, height=1, style="Line.TFrame").grid(
            row=1, column=0, columnspan=6, sticky="ew", pady=(0, 4))
        self.vars = []
        for r, fi in enumerate(self.fields, start=2):
            var = tk.BooleanVar(value=fi.name in selected)
            self.vars.append((fi, var))
            ttk.Checkbutton(grid, variable=var, style="Card.TCheckbutton",
                            command=self._update_count).grid(row=r, column=0, padx=8, pady=2)
            cells = (fi.name, fi.alias if fi.alias != fi.name else "", fi.type_label,
                     fi.domain_name, "Editable" if fi.editable else "Read-only")
            for c, text in enumerate(cells, start=1):
                lbl = ttk.Label(grid, text=text,
                                style="Card.TLabel" if fi.editable else "CardHint.TLabel")
                lbl.grid(row=r, column=c, sticky="w", padx=8, pady=2)
                lbl.bind("<Button-1>", lambda e, v=var: self._toggle(v))
        grid.columnconfigure(2, weight=1)

        btns = ttk.Frame(body)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="? Help",
                   command=lambda: HelpWindow.open(self, Theme)).pack(side="left")
        ttk.Button(btns, text="Start Editing ▶", style="Accent.TButton",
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
    allow_minmax = False

    def __init__(self, master, ds, rec, options):
        super().__init__(master, "Resume where you left off?")
        self.resizable(False, False)
        self.result = 1
        body = ttk.Frame(self, style="Card.TFrame", padding=20)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        ttk.Label(body, text=f"Welcome back to '{ds.name}'",
                  style="Header.TLabel").pack(anchor="w")
        who = rec.get("updated_by")
        when = rec.get("updated", "unknown")
        lines = [f"Last session: {when}" + (f"  (by {who})" if who else "")]
        for idx, label, oid in options:
            lines.append(f"  •  {label}: index {idx:,}  ({ds.oid_field} = {oid})")
        old_total, now_total = rec.get("total"), len(ds.oids)
        if old_total is not None and old_total != now_total:
            lines.append(f"\nNote: record count changed from {old_total:,} to {now_total:,}; "
                         "positions were re-matched by ObjectID.")
        ttk.Label(body, text="\n".join(lines), style="Card.TLabel",
                  justify="left").pack(anchor="w", pady=(8, 14))
        for i, (idx, label, _oid) in enumerate(options):
            b = ttk.Button(body, text=f"Jump to index {idx:,}  ({label})",
                           style="Accent.TButton" if i == 0 else "TButton",
                           command=lambda x=idx: self._choose(x))
            b.pack(fill="x", pady=3)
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
# Step 3 – the record editor + geometry preview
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
                  style="Card.TLabel" if fi.editable else "CardHint.TLabel").grid(
            row=r, column=0, sticky="nw", padx=(8, 12), pady=5)

        if fi.is_coded and fi.editable:
            self.widget = ttk.Combobox(parent, textvariable=self.var, values=fi.choices,
                                       state="readonly", width=26)
            scroller.protect(self.widget)
            self.is_entry = False
        else:
            self.widget = tk.Entry(parent, textvariable=self.var, width=28)
            Theme.style_entry(self.widget)
            if not fi.editable:
                self.widget.configure(state="readonly", takefocus=0)
            self.is_entry = True
        self.widget.grid(row=r, column=1, sticky="ew", pady=5)

        ttk.Label(parent, text=fi.hint(), style="CardHint.TLabel", wraplength=215,
                  justify="left").grid(row=r, column=2, sticky="w", padx=12, pady=5)
        self.status = ttk.Label(parent, text="", style="Card.TLabel",
                                wraplength=165, justify="left")
        self.status.grid(row=r, column=3, sticky="w", padx=(0, 8), pady=5)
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
            self.status.configure(text="", style="Card.TLabel")
            self._bg("entry")

    def refresh_colors(self):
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
        super().__init__(master, padding=0)
        self.app, self.ds, self.fields, self.store = app, ds, fields, store
        self.root = master
        self.current_index = None
        self.current_oid = None
        self.saved_this_session = set()
        self.rows = []
        self.tokens = list(dict.fromkeys(f.cursor_token for f in fields))

        default_open = bool(ds.shape_type) and bool(store.setting("map_preview_open", True))
        self.preview_open = default_open
        self.preview_panel = None

        self._build()
        self._bind_keys()

    # -- layout ----------------------------------------------------------
    def _build(self):
        # Top Windows-11 style application header bar
        hdr = ttk.Frame(self, style="Surface.TFrame", padding=(14, 9))
        hdr.pack(fill="x")
        title_box = ttk.Frame(hdr, style="Surface.TFrame")
        title_box.pack(side="left", fill="x", expand=True)
        top_line = ttk.Frame(title_box, style="Surface.TFrame")
        top_line.pack(anchor="w")
        ttk.Label(top_line, text=self.ds.name, style="TitleSurface.TLabel").pack(side="left")
        self.summary = ttk.Label(top_line, text="", style="SurfaceHint.TLabel")
        self.summary.pack(side="left", padx=12)
        ttk.Label(title_box, text=self.ds.path, style="SurfaceHint.TLabel").pack(anchor="w")

        self.max_btn = add_window_controls(hdr, self.root, include_help=True)
        self.btn_toggle_map = ttk.Button(
            hdr, text=self._map_btn_label(),
            style="Accent.TButton" if self.preview_open else "Small.TButton",
            command=self.toggle_preview)
        self.btn_toggle_map.pack(side="right", padx=(0, 6))

        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")

        # Main padded body
        body = ttk.Frame(self, padding=(12, 10, 12, 8))
        body.pack(fill="both", expand=True)

        # Navigation card
        nav = ttk.Frame(body, style="Card.TFrame", padding=(12, 9))
        nav.pack(fill="x", pady=(0, 10))
        row1 = ttk.Frame(nav, style="CardInner.TFrame")
        row1.pack(fill="x")
        self.btn_first = ttk.Button(row1, text="⏮ First", command=lambda: self.goto(1))
        self.btn_prev = ttk.Button(row1, text="◀ Previous", command=lambda: self.step(-1))
        self.btn_first.pack(side="left")
        self.btn_prev.pack(side="left", padx=(5, 14))
        ttk.Label(row1, text="Index:", style="Card.TLabel").pack(side="left")
        self.index_var = tk.StringVar()
        self.index_entry = ttk.Entry(row1, textvariable=self.index_var, width=8,
                                     justify="center",
                                     font=(Theme.font_family, 11, "bold"))
        self.index_entry.pack(side="left", padx=5)
        self.index_entry.bind("<Return>", lambda e: (self.go_entered(), "break")[1])
        self.total_label = ttk.Label(row1, text="of 0", style="Card.TLabel")
        self.total_label.pack(side="left")
        ttk.Button(row1, text="Go", width=4, command=self.go_entered).pack(side="left", padx=5)
        self.btn_next = ttk.Button(row1, text="Next ▶", command=lambda: self.step(1))
        self.btn_last = ttk.Button(row1, text="Last ⏭",
                                   command=lambda: self.goto(len(self.ds.oids)))
        self.btn_next.pack(side="left", padx=(14, 5))
        self.btn_last.pack(side="left")
        self.oid_label = ttk.Label(row1, text="", style="NavHeader.TLabel")
        self.oid_label.pack(side="left", padx=18)
        self.btn_last_edit = ttk.Button(row1, text="", style="Small.TButton",
                                        command=self.goto_last_edit)
        self.btn_last_edit.pack(side="right")

        row2 = ttk.Frame(nav, style="CardInner.TFrame")
        row2.pack(fill="x", pady=(8, 0))
        self.progress = ttk.Progressbar(row2, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_label = ttk.Label(row2, text="", style="CardHint.TLabel", width=24,
                                        anchor="e")
        self.progress_label.pack(side="left", padx=(10, 0))

        # Bottom status bar & action buttons (packed before expanding middle split)
        ftr = ttk.Frame(self, style="Surface.TFrame", padding=(14, 5))
        ftr.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(ftr, textvariable=self.status_var, style="SurfaceHint.TLabel",
                  anchor="w").pack(side="left", fill="x", expand=True)
        ttk.Label(ftr, text="F1 Help · Ctrl+M Map · F11 Maximize",
                  style="SurfaceHint.TLabel").pack(side="right")
        ttk.Frame(self, height=1, style="Line.TFrame").pack(side="bottom", fill="x")

        btns = ttk.Frame(body)
        btns.pack(side="bottom", fill="x", pady=(10, 2))
        ttk.Button(btns, text="Save  (Ctrl+S)", style="Accent.TButton",
                   command=self.save).pack(side="left")
        ttk.Button(btns, text="Save & Next ▶  (Ctrl+Enter)",
                   command=self.save_and_next).pack(side="left", padx=6)
        ttk.Button(btns, text="↶ Revert", command=self.revert).pack(side="left")

        ttk.Button(btns, text="Close", command=self.app.quit).pack(side="right")
        ttk.Button(btns, text="Open Dataset…",
                   command=self.open_other).pack(side="right", padx=6)
        ttk.Button(btns, text="Attributes…", command=self.change_fields).pack(side="right")
        ttk.Button(btns, text="↻ Refresh",
                   command=self.refresh_list).pack(side="right", padx=6)

        # Center split pane: Attributes Card (left) + Map Preview Card (right)
        self.paned = ttk.PanedWindow(body, orient="horizontal")
        self.paned.pack(fill="both", expand=True)

        self.attr_card = ttk.Frame(self.paned, style="Card.TFrame", padding=6)
        self.scroller = ScrollableFrame(self.attr_card)
        self.scroller.pack(fill="both", expand=True)
        grid = self.scroller.inner
        for c, text in enumerate(("Attribute", "Value", "Expected input", "Status")):
            ttk.Label(grid, text=text, style="Header.TLabel").grid(
                row=0, column=c, sticky="w", padx=8 if c != 2 else 12, pady=(4, 6))
        ttk.Frame(grid, height=1, style="Line.TFrame").grid(
            row=1, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        for r, fi in enumerate(self.fields, start=2):
            self.rows.append(FieldRow(grid, r, fi, self.scroller, self._on_change))
        grid.columnconfigure(1, weight=1, minsize=210)
        self.paned.add(self.attr_card, weight=3)

        # Build MapPreviewPanel
        self.preview_slot = ttk.Frame(self.paned)
        self.preview_panel = MapPreviewPanel(
            self.preview_slot, Theme, self.store,
            arcpy_getter=lambda: arcpy,
            pick_gdb_fc_cb=self._pick_bg_from_gdb,
            on_hide_cb=self._on_preview_action)
        self.preview_panel.pack(fill="both", expand=True)
        self.preview_panel.set_datasource(self.ds)

        if self.preview_open:
            self.paned.add(self.preview_slot, weight=2)
            self.after(60, self._init_sash)

        self._update_summary()
        self._update_last_edit_button()

    def _init_sash(self):
        try:
            if self.preview_open and len(self.paned.panes()) == 2:
                pw = self.paned.winfo_width()
                if pw > 300:
                    self.paned.sashpos(0, int(pw * 0.57))
        except tk.TclError:
            pass

    # -- Map Preview show / hide / pop-out / dock ------------------------
    def _map_btn_label(self):
        return "🗺 Hide Map" if self.preview_open else "🗺 Show Map"

    def _sync_map_btn(self):
        self.btn_toggle_map.configure(
            text=self._map_btn_label(),
            style="Accent.TButton" if self.preview_open else "Small.TButton")

    def _pick_bg_from_gdb(self, parent):
        return DatasetPicker(parent, self.store, feature_classes_only=True).show()

    def _on_preview_action(self, popped_out=False, dock_back=False, close_popout=False):
        if popped_out:
            if str(self.preview_slot) in self.paned.panes():
                self.paned.forget(self.preview_slot)
            self.preview_open = True
            self._sync_map_btn()
            return

        if dock_back:
            if str(self.preview_slot) not in self.paned.panes():
                self.paned.add(self.preview_slot, weight=2)
            self.preview_open = True
            self._sync_map_btn()
            self.after(40, self.preview_panel.redraw)
            return

        if close_popout:
            self.preview_open = False
            self.store.set_setting("map_preview_open", False)
            self._sync_map_btn()
            return

        self.hide_preview()

    def toggle_preview(self):
        if self.preview_open:
            self.hide_preview()
        else:
            self.show_preview()

    def show_preview(self):
        if self.preview_panel.is_popped_out:
            self.preview_panel._popout_win.deiconify()
            self.preview_panel._popout_win.lift()
        else:
            if str(self.preview_slot) not in self.paned.panes():
                self.paned.add(self.preview_slot, weight=2)
        self.preview_open = True
        self.store.set_setting("map_preview_open", True)
        self._sync_map_btn()
        if self.current_oid is not None:
            self.preview_panel.show_record_oid(self.current_oid)
        else:
            self.preview_panel.redraw()

    def hide_preview(self):
        if self.preview_panel.is_popped_out:
            self.preview_panel._close_popout()
        if str(self.preview_slot) in self.paned.panes():
            self.paned.forget(self.preview_slot)
        self.preview_open = False
        self.store.set_setting("map_preview_open", False)
        self._sync_map_btn()

    def destroy(self):
        if self.preview_panel is not None and self.preview_panel.is_popped_out:
            try:
                self.preview_panel._popout_win.destroy()
            except tk.TclError:
                pass
        super().destroy()

    # -- keyboard shortcuts ----------------------------------------------
    def _active_for_keys(self):
        if not self.winfo_exists():
            return False
        focus = self.root.focus_get()
        if focus is None:
            return True
        return focus.winfo_toplevel() is self.root

    def _bind_keys(self):
        self.root.bind("<Control-s>", lambda e: self.save() if self._active_for_keys() else None)
        self.root.bind("<Control-S>", lambda e: self.save() if self._active_for_keys() else None)
        self.root.bind("<Control-Return>", lambda e: (
            (self.save_and_next(), "break")[1] if self._active_for_keys() else None))
        self.root.bind("<Prior>", lambda e: self.step(-1) if self._active_for_keys() else None)
        self.root.bind("<Next>", lambda e: self.step(1) if self._active_for_keys() else None)
        self.root.bind("<Alt-Left>", lambda e: self.step(-1) if self._active_for_keys() else None)
        self.root.bind("<Alt-Right>", lambda e: self.step(1) if self._active_for_keys() else None)
        self.root.bind("<Control-g>", lambda e: (
            (self.index_entry.focus_set(), self.index_entry.select_range(0, "end"))
            if self._active_for_keys() else None))
        self.root.bind("<Control-m>", lambda e: self.toggle_preview() if self._active_for_keys() else None)
        self.root.bind("<Control-M>", lambda e: self.toggle_preview() if self._active_for_keys() else None)
        self.root.bind("<F1>", lambda e: HelpWindow.open(self.root, Theme))
        self.root.bind("<F11>", lambda e: toggle_maximize(self.root, self.max_btn))

    def _update_summary(self):
        editable = sum(f.editable for f in self.fields)
        self.summary.config(text=f"{self.ds.kind_label} · {len(self.ds.oids):,} records · "
                                 f"{len(self.fields)} attributes ({editable} editable)")

    def _update_last_edit_button(self):
        rec = self.store.get(self.ds.path) or {}
        idx = self.resolve(rec.get("last_edited_index"), rec.get("last_edited_oid"))
        if idx:
            self.btn_last_edit.config(text=f"⟲ Last edit (#{idx:,})")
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
            if _retry:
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

        if self.preview_open and self.preview_panel is not None:
            self.preview_panel.show_record_oid(oid)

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
        if self.preview_open and self.preview_panel is not None:
            self.preview_panel.show_record_oid(None)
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
            self.set_status(f"✖ {len(errors)} value(s) are not valid – see the Status column.")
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
        self.set_status(f"Saved {len(values)} attribute(s) at index {self.current_index:,} "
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
        if self.preview_panel is not None:
            self.preview_panel._siblings_loaded_for = None
            if self.preview_panel.siblings_var.get():
                self.preview_panel._ensure_siblings()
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
        root.resizable(True, True)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.withdraw()
        if not self.choose_and_open(initial_path):
            root.destroy()

    def choose_and_open(self, path=None):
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
            if fields is None:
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
            self.root.minsize(960, 560)
            w = min(1420, self.root.winfo_screenwidth() - 60)
            h = min(840, self.root.winfo_screenheight() - 100)
            center_window(self.root, w, h)
        self.root.deiconify()
        set_window_chrome(self.root, Theme.dark)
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
    try:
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
