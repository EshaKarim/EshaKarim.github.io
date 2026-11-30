# -*- coding: utf-8 -*-
"""
Detailed Interactive Help Window for Attribute Editor
=====================================================

Accessible from the '? Help' button on every screen or by pressing F1.
Fully offline, searchable, resizable, minimizable, and maximizable.
"""

import tkinter as tk
from tkinter import ttk

HELP_SECTIONS = [
    (
        "1. Overview & Workflow",
        [
            ("h1", "Attribute Editor for ArcGIS Pro — User Guide"),
            ("p", "Attribute Editor is a standalone, offline-ready desktop tool for inspecting and "
                  "editing records one index at a time across any geodatabase feature class, table, "
                  "or shapefile. It is designed for researchers systematically reviewing datasets "
                  "without losing their place."),
            ("h2", "Four-Step Workflow"),
            ("b", "Step 1 — Select Dataset: Browse to a File Geodatabase (.gdb), Enterprise "
                  "connection (.sde), Mobile Geodatabase (.geodatabase), GeoPackage (.gpkg), or a "
                  "folder/file of Shapefiles (.shp). Recently edited datasets appear at the top for "
                  "one-click reopening, and a 'Saved progress' column displays where work stopped."),
            ("b", "Step 2 — Select Attributes: Choose all fields, editable fields only, or a custom "
                  "subset. Read-only fields (OBJECTID, Shape, GlobalID, Shape_Length, Shape_Area) "
                  "can be ticked for visual reference. Your field selection is remembered per dataset."),
            ("b", "Step 3 — Edit & Preview: Step through records by 1-based Index (ordered by "
                  "ObjectID) or jump directly to any index. Every field shows a live data-type "
                  "guide, domain dropdown or range check, and modification/error status alongside "
                  "an interactive Map Preview of the record's Point, Polyline, or Polygon."),
            ("b", "Step 4 — Close & Resume Later: Unsaved edits trigger a confirmation prompt. "
                  "On closing, a summary reminds you which index you were viewing, your last saved "
                  "edit, the furthest index edited, and the exact JSON file storing that memory."),
        ],
    ),
    (
        "2. Data Types & Domains",
        [
            ("h1", "Expected Input Formats & Validation"),
            ("p", "Before writing anything to disk, every modified value is validated against the "
                  "field's ArcGIS data type, maximum character length, nullability, and geodatabase "
                  "domain. Invalid inputs highlight in crimson with a specific explanation."),
            ("h2", "Accepted Input Formats by Field Type"),
            ("code",
             "Text (String)         Any text up to max length. Leave blank for NULL (if nullable)\n"
             "                      or empty string '' (if non-nullable).\n"
             "Short Integer         Whole number from -32,768 to 32,767 (e.g. 42)\n"
             "Long Integer          Whole number from -2,147,483,648 to 2,147,483,647\n"
             "Big Integer           64-bit whole number (ArcGIS Pro 3.2+ 64-bit IDs/integers)\n"
             "Float / Double        Decimal number using '.' separator (e.g. 12.75, -0.004)\n"
             "Date                  YYYY-MM-DD or YYYY-MM-DD HH:MM:SS (also accepts MM/DD/YYYY)\n"
             "Date Only             YYYY-MM-DD (e.g. 2026-03-15)\n"
             "Time Only             24-hour HH:MM:SS or HH:MM (e.g. 14:30:00)\n"
             "Timestamp Offset      ISO timestamp with UTC offset: 2026-03-15 14:30:00-08:00\n"
             "GUID                  {XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX} (braces optional)"),
            ("h2", "Domains & Special Values"),
            ("b", "Coded-Value Domains: Rendered automatically as a dropdown list showing "
                  "'code — description'. Selecting the blank top item writes NULL when allowed."),
            ("b", "Range Domains: Numeric/date bounds are shown in the Expected Input column and "
                  "enforced before saving."),
            ("b", "NULL vs Empty: When a field allows NULL ('blank = NULL'), clearing the box "
                  "stores a database NULL. Non-nullable fields display 'required'."),
            ("b", "Color Cues: Modified values highlight in warm amber; validation errors highlight "
                  "in red/rose; active focus and selection highlight in electric blue."),
        ],
    ),
    (
        "3. Index & Progress Memory",
        [
            ("h1", "Record Indexing & Sidecar Progress JSON"),
            ("p", "Records are ordered by ascending ObjectID: Index 1 is the smallest ObjectID and "
                  "Index N is the largest. Both the 1-based index AND the ObjectID are saved."),
            ("h2", "What Happens If Records Are Added or Deleted?"),
            ("p", "When reopening a dataset, the editor looks up your remembered ObjectIDs using "
                  "binary search. Even if rows were inserted or deleted in ArcGIS Pro, your "
                  "'last viewed', 'last saved edit', and 'furthest edit' jump back to the exact "
                  "same feature."),
            ("h2", "Where Progress Is Stored"),
            ("code",
             "File GDB:        <ParentFolder>\\<Name>.gdb_edit_progress.json\n"
             "DB / GPKG / SDE: <ParentFolder>\\<Name>.gpkg_edit_progress.json\n"
             "Shapefile dir:   <ShapefileFolder>\\edit_progress.json\n"
             "Fallback / Prefs:%APPDATA%\\ArcGISAttributeEditor\\progress.json"),
            ("b", "Portable & Team-Friendly: Progress JSON is stored in the geodatabase's parent "
                  "('mother') folder — never inside the .gdb directory itself — using relative "
                  "dataset names (e.g. 'Infra/Poles'). You can move, zip, or share the parent "
                  "folder across machines and network drives without losing progress."),
            ("b", "Multi-Dataset Safe: Updating one feature class preserves entries for all other "
                  "feature classes in the same geodatabase and records 'updated_by'."),
            ("b", "Resetting Progress: Delete '<Name>.gdb_edit_progress.json' to reset memory for "
                  "that geodatabase."),
            ("b", "Read-Only Folders: If the geodatabase's parent folder is read-only, progress "
                  "automatically falls back to %APPDATA%\\ArcGISAttributeEditor\\progress.json."),
        ],
    ),
    (
        "4. Map & Geometry Preview",
        [
            ("h1", "Interactive Geometry & Map Preview"),
            ("p", "The Map Preview projects and displays Point, Multipoint, Polyline, and Polygon "
                  "features (including multipart shapes and interior courtyard/lake holes)."),
            ("h2", "Showing, Hiding & Multi-Monitor Pop-Out"),
            ("b", "Show / Hide: Click 'Map Preview' in the top toolbar (or press Ctrl+M, or click "
                  "'Hide ✕' on the preview header) to collapse or reopen the preview pane."),
            ("b", "Pop Out / Dock: Click '⧉ Pop out' to detach the preview into its own "
                  "independent, maximizable/minimizable window — ideal for dual-monitor workstations. "
                  "Click '↙ Dock' to return it to the split view."),
            ("h2", "Projection & Coordinate Systems"),
            ("b", "Automatic WGS 84 Alignment: When ArcPy is active and a dataset has a Projected "
                  "(UTM, State Plane, Albers, National Grid, Web Mercator) or Geographic CRS, "
                  "geometries are projected on the fly to WGS 84 and rendered in conformal "
                  "Spherical Mercator so angles and local shapes remain true without high-latitude "
                  "squishing."),
            ("b", "Unknown / Local XY Fallback: Datasets without a defined CRS whose coordinates "
                  "are in local meters/feet render cleanly in 1:1 Cartesian XY coordinates."),
            ("h2", "Map Navigation & Context Layers"),
            ("b", "Pan & Zoom: Drag with the mouse to pan; scroll the mouse wheel (or double-click / "
                  "use ＋ and －) to zoom. '⊡ Fit feature' frames the active record; '🌐 World' "
                  "zooms out to show global location."),
            ("b", "Small-Feature Beacon: When you zoom out to country or world scale, tiny polygons "
                  "and lines automatically display a blue target beacon so they never vanish."),
            ("b", "Dataset Context: Tick 'Dataset context' to faintly show neighboring features "
                  "from the same dataset behind the highlighted active record."),
            ("b", "Adding Background Layers ('＋ Background…'): Overlay any number of reference "
                  "Shapefiles (.shp), GeoJSON files (.geojson), or Geodatabase feature classes "
                  "(roads, study-area boundaries, watersheds, admin borders). Toggle or remove "
                  "each layer from the chip bar or menu."),
        ],
    ),
    (
        "5. Offline World Basemap",
        [
            ("h1", "Offline Vector World Basemap for Disconnected Research"),
            ("p", "Because field and lab workstations often operate with zero internet access, the "
                  "editor ships with a self-contained offline vector world basemap at:"),
            ("code", "assets/world_basemap.geojson"),
            ("h2", "What Is Bundled Out of the Box"),
            ("b", "Generalized continental, peninsula, and island polygons in WGS 84."),
            ("b", " Zoom-smart, collision-free labels for oceans, continents, 240+ countries, and "
                  "300+ surveyed reference cities (cities appear automatically as you zoom in)."),
            ("b", "Dynamic lat/lon graticule grid, north indicator, and metric scale bar."),
            ("h2", "Upgrading to Higher-Resolution Offline Basemaps"),
            ("p", "You can swap in higher-detail offline vector basemaps at any time with zero "
                  "internet and zero code changes via '＋ Background… → Set Custom World Basemap File…' "
                  "(or by replacing assets/world_basemap.geojson):"),
            ("b", "Natural Earth (Public Domain — recommended): Before going offline, download "
                  "ne_110m_admin_0_countries (.shp or .geojson, ~600 KB), ne_50m_admin_0_countries "
                  "(~2.5 MB), or ne_10m_admin_0_countries + ne_10m_populated_places (~15 MB) from "
                  "naturalearthdata.com. Load it as your custom World Basemap or Background Layer."),
            ("b", "Regional / Study-Area Boundaries: Add GADM, geoBoundaries, national census "
                  "tracts, hydrology, or road shapefiles/GDB feature classes via '＋ Background…' "
                  "for street- or parcel-level context."),
        ],
    ),
    (
        "6. Keyboard Shortcuts",
        [
            ("h1", "Keyboard & Mouse Shortcuts"),
            ("code",
             "Ctrl + S              Save changes to the current record\n"
             "Ctrl + Enter          Save current record and advance to Next index\n"
             "PageUp  / Alt+Left    Previous record index\n"
             "PageDown / Alt+Right  Next record index\n"
             "Ctrl + G              Focus the Index box to type a record number and jump\n"
             "Ctrl + M              Show / Hide the Map Preview panel\n"
             "F1                    Open this Help window\n"
             "F11                   Toggle Maximize / Restore main window\n"
             "Escape                Close modal dialogs\n\n"
             "Map Preview Canvas:\n"
             "Left-drag             Pan map\n"
             "Mouse wheel           Zoom in / out centered on pointer\n"
             "Double-click          Zoom in at pointer (Shift + Double-click to zoom out)"),
        ],
    ),
    (
        "7. ArcGIS Pro & Troubleshooting",
        [
            ("h1", "ArcGIS Pro Integration & Troubleshooting"),
            ("b", "Launching from ArcGIS Pro: Add AttributeEditor.pyt in the Catalog pane under "
                  "Toolboxes, open 'Launch Attribute Editor', optionally pick a map layer, and click "
                  "Run. It launches in a separate window because Tkinter runs outside Pro's UI process."),
            ("b", "Standalone Launch: Double-click Launch_Attribute_Editor.bat (uses ArcGIS Pro's "
                  "propy.bat environment without needing to open the ArcGIS Pro interface)."),
            ("b", "Schema / Edit Locks: Save or discard pending edits on the same dataset inside "
                  "ArcGIS Pro before saving here so Pro does not hold an exclusive write lock. "
                  "Press F5 inside ArcGIS Pro to refresh its map display after editing."),
            ("b", "Versioned & Topology Datasets: Automatically detected and wrapped in an "
                  "arcpy.da.Editor session."),
            ("b", "Window Controls & Dark Mode: All windows support native Windows 11 Minimize, "
                  "Maximize, Restore, and Snap Layouts, plus the header Maximize toggle (F11). "
                  "Dark Mode uses a pitch-black (#000000) surface with electric-blue highlights."),
            ("b", "Diagnostic Log: Detailed stack traces for any database or cursor error are "
                  "appended to %APPDATA%\\ArcGISAttributeEditor\\error.log."),
        ],
    ),
]


class HelpWindow(tk.Toplevel):
    """Non-modal, searchable, resizable/maximizable Help viewer."""

    _instance = None

    @classmethod
    def open(cls, master, theme_cls):
        if cls._instance is not None and cls._instance.winfo_exists():
            cls._instance.deiconify()
            cls._instance.lift()
            cls._instance.focus_force()
            return cls._instance
        cls._instance = cls(master, theme_cls)
        return cls._instance

    def __init__(self, master, theme_cls):
        super().__init__(master)
        self.Theme = theme_cls
        self.title("Help & Documentation — Attribute Editor for ArcGIS Pro")
        self.resizable(True, True)
        self.minsize(720, 480)
        p = self.Theme.pal()
        self.configure(bg=p["bg"])

        # Top header bar
        hdr = ttk.Frame(self, style="Surface.TFrame", padding=(16, 12))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="Documentation & Reference Guide", style="TitleSurface.TLabel").pack(side="left")

        search_frame = ttk.Frame(hdr, style="Surface.TFrame")
        search_frame.pack(side="right")
        ttk.Label(search_frame, text="Search:", style="SurfaceHint.TLabel").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self._on_search())
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=26)
        self.search_entry.pack(side="left")
        ttk.Button(search_frame, text="Clear", style="Small.TButton",
                   command=lambda: self.search_var.set("")).pack(side="left", padx=(4, 0))

        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")

        # Main split: left TOC + right scrollable rich text
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body, style="Card.TFrame", width=230)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)
        ttk.Label(left, text="TOPICS", style="CardHint.TLabel", padding=(12, 10)).pack(anchor="w")
        self.toc = tk.Listbox(left, activestyle="none", relief="flat", bd=0,
                              highlightthickness=0, exportselection=False)
        self.toc.pack(fill="both", expand=True, padx=6, pady=(0, 8))
        for title, _blocks in HELP_SECTIONS:
            self.toc.insert("end", f"  {title}")
        self.toc.bind("<<ListboxSelect>>", self._on_toc_select)

        right = ttk.Frame(body, style="Card.TFrame")
        right.pack(side="left", fill="both", expand=True)
        self.text = tk.Text(right, wrap="word", relief="flat", bd=0, padx=22, pady=18,
                            highlightthickness=0, state="disabled", cursor="arrow")
        vsb = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=vsb.set)
        self.text.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Bottom bar
        ftr = ttk.Frame(self, padding=(12, 0, 12, 10))
        ftr.pack(fill="x")
        self.match_label = ttk.Label(ftr, text="Offline documentation · Press Esc to close",
                                     style="Hint.TLabel")
        self.match_label.pack(side="left")
        ttk.Button(ftr, text="Close", style="Accent.TButton",
                   command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Control-f>", lambda e: (self.search_entry.focus_set(),
                                            self.search_entry.select_range(0, "end")))

        self.Theme.register_help(self)
        self.refresh_theme()
        self.toc.selection_set(0)
        self._render_section(0)

        # Center nicely on screen
        self.update_idletasks()
        w, h = 980, 660
        x = max((self.winfo_screenwidth() - w) // 2, 20)
        y = max((self.winfo_screenheight() - h) // 3, 20)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.Theme.style_window(self)

    def refresh_theme(self):
        p = self.Theme.pal()
        fam = self.Theme.font_family
        mono = self.Theme.mono_family
        self.configure(bg=p["bg"])
        self.toc.configure(bg=p["card"], fg=p["fg"], selectbackground=p["select"],
                           selectforeground=p["select_fg"], font=(fam, 10))
        self.text.configure(bg=p["card"], fg=p["fg"], selectbackground=p["select"],
                            selectforeground=p["select_fg"], insertbackground=p["fg"],
                            font=(fam, 10))
        self.text.tag_configure("h1", font=(fam, 15, "bold"), foreground=p["accent_bright"],
                                spacing1=4, spacing3=10)
        self.text.tag_configure("h2", font=(fam, 11, "bold"), foreground=p["fg"],
                                spacing1=14, spacing3=5)
        self.text.tag_configure("p", font=(fam, 10), foreground=p["fg"],
                                spacing1=2, spacing2=3, spacing3=8)
        self.text.tag_configure("b", font=(fam, 10), foreground=p["fg"],
                                lmargin1=16, lmargin2=30, spacing1=2, spacing2=2, spacing3=6)
        self.text.tag_configure("code", font=(mono, 9), foreground=p["fg"],
                                background=p["surface"], lmargin1=14, lmargin2=14,
                                rmargin=14, spacing1=6, spacing3=8)
        self.text.tag_configure("hit", background=p["accent"], foreground=p["accent_fg"])
        self.Theme.style_window(self)

    def _on_toc_select(self, _e=None):
        sel = self.toc.curselection()
        if sel and not self.search_var.get().strip():
            self._render_section(sel[0])

    def _render_blocks(self, blocks_list):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for idx, (_title, blocks) in enumerate(blocks_list):
            if idx > 0:
                self.text.insert("end", "\n" + ("─" * 64) + "\n\n", "p")
            for tag, content in blocks:
                if tag == "b":
                    self.text.insert("end", "•  " + content + "\n", "b")
                elif tag == "code":
                    self.text.insert("end", content + "\n", "code")
                else:
                    self.text.insert("end", content + "\n", tag)
        self.text.configure(state="disabled")
        self.text.yview_moveto(0.0)

    def _render_section(self, index):
        if 0 <= index < len(HELP_SECTIONS):
            self._render_blocks([HELP_SECTIONS[index]])
            self.match_label.config(text=f"Section {index + 1} of {len(HELP_SECTIONS)} · "
                                         "Ctrl+F to search all topics")

    def _on_search(self):
        q = self.search_var.get().strip()
        if not q:
            sel = self.toc.curselection()
            self._render_section(sel[0] if sel else 0)
            return
        ql = q.lower()
        matched = [sec for sec in HELP_SECTIONS
                   if ql in sec[0].lower() or any(ql in c.lower() for _t, c in sec[1])]
        if not matched:
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.insert("end", f"No help topics matched '{q}'.", "p")
            self.text.configure(state="disabled")
            self.match_label.config(text="0 matches")
            return
        self._render_blocks(matched)
        # Highlight all occurrences
        self.text.configure(state="normal")
        self.text.tag_remove("hit", "1.0", "end")
        count = 0
        pos = "1.0"
        while True:
            pos = self.text.search(q, pos, stopindex="end", nocase=True)
            if not pos:
                break
            end = f"{pos}+{len(q)}c"
            self.text.tag_add("hit", pos, end)
            pos = end
            count += 1
        self.text.configure(state="disabled")
        self.match_label.config(
            text=f"{count} match(es) across {len(matched)} topic(s)")
