# Attribute Editor for ArcGIS Pro

Modern, offline-ready, record-by-record attribute editor with an interactive geometry & map preview
for any feature class, table, or shapefile (File GDB `.gdb`, Enterprise `.sde`, Mobile `.geodatabase`,
GeoPackage `.gpkg`, or Shapefile `.shp`).

## Files
| File | Purpose |
|---|---|
| `attribute_editor.py` | Main desktop application (ArcPy + Tkinter, Windows 11 styling, Aptos/Calibri typography) |
| `map_preview.py` | Interactive Point / Polyline / Polygon projection & preview panel + background layer engine |
| `help_dialog.py` | Searchable multi-section Help & Reference window (`? Help` button or `F1`) |
| `assets/world_basemap.geojson` | Bundled 100% offline vector world basemap (continents, islands, 240+ countries, 300+ cities) |
| `AttributeEditor.pyt` | ArcGIS Pro Python Toolbox → *Launch Attribute Editor* |
| `Launch_Attribute_Editor.bat` | Standalone double-click launcher using ArcGIS Pro's `propy.bat` |

Keep all files (including the `assets/` folder) together in the same directory.

## How to Start
* **From ArcGIS Pro:** Catalog pane → *Toolboxes* → *Add Toolbox* → `AttributeEditor.pyt` →
  run **Launch Attribute Editor**. Leave the input empty to browse, or pick a map layer/shapefile to skip Step 1.
* **Outside Pro:** Double-click `Launch_Attribute_Editor.bat`, or run:
  `"C:\Program Files\ArcGIS\Pro\bin\Python\scripts\propy.bat" attribute_editor.py [dataset_path]`

## Features & Workflow
1. **Choose Dataset (Step 1):** Browse to a `.gdb` folder, `.sde` / `.gpkg` / `.geodatabase` file, or `.shp` shapefile/folder. Reopen recent datasets with a double-click and see saved progress directly in the table.
2. **Choose Attributes (Step 2):** Tick all fields, editable fields only, or a custom subset. Read-only fields (`OBJECTID`, `Shape`, `GlobalID`, `Shape_Length`, etc.) can be displayed for reference.
3. **Edit & Preview (Step 3):**
   * **Type-Guided Editing:** Every attribute displays expected data type, max length, range bounds, or coded-value domain dropdown, with instant amber (modified) and crimson (validation error) status feedback.
   * **Index Navigation:** Step via First / Previous / Next / Last or jump to any 1-based ObjectID index (`Ctrl+G`).
   * **Map & Geometry Preview:** Projects and highlights the active record's Point, Multipoint, Polyline, or Polygon (including interior holes) in conformal Spherical Mercator (with automatic 1:1 Cartesian fallback for Unknown/local XY coordinate systems).
     * **Show / Hide & Pop Out:** Click **🗺 Show/Hide Map** (`Ctrl+M`) to collapse or open the preview pane, or **⧉ Pop out** to move it to a separate maximizable window on a second monitor.
     * **Background Layers (`＋ Background…`):** Overlay any number of reference **Shapefiles (`.shp`)**, **GeoJSON files (`.geojson`)**, or **Geodatabase feature classes**.
     * **Offline World Basemap:** Bundled `assets/world_basemap.geojson` provides zero-internet landmasses, lat/lon graticule, scale bar, and collision-free continent, country, and city labels.
4. **Close & Resume (Step 4):** Prompts on unsaved edits, reminds you of your last viewed/edited/furthest index, and offers one-click resume next time.

## Appearance, Window Controls & Help
* **Pitch-Black Dark Mode & Windows 11 Light Mode:** Toggle **☾ Dark mode** in the top bar. Dark mode uses a `#000000` pitch-black background with electric-blue (`#2563eb` / `#38bdf8`) accents and Windows 11 dark title bars.
* **Fonts:** Automatically uses **Aptos** or **Calibri** on Windows (falling back cleanly to Segoe UI / system sans).
* **Maximize & Minimize:** All windows support native OS Minimize, Maximize/Restore, and Windows 11 Snap Layouts, plus header `—` / `□` controls and `F11`.
* **In-App Help (`? Help` or `F1`):** Opens a full offline, searchable reference guide.

## Upgrading the Offline World Basemap for Regional Research
The bundled `assets/world_basemap.geojson` (~100 KB) works completely offline out of the box. For higher-detail coastlines or administrative borders on air-gapped field machines:
1. Download Public Domain **Natural Earth** vectors (`ne_110m_admin_0_countries`, `ne_50m_admin_0_countries`, or `ne_10m_admin_0_countries` `.geojson` or `.shp` from `naturalearthdata.com`) before going offline.
2. In the Map Preview toolbar, click **`＋ Background…` → `Set Custom World Basemap File…`** (or replace `assets/world_basemap.geojson`), or load regional GADM / census / road shapefiles and GDB feature classes via **`＋ Background…`**.

## Progress Memory
Saved in the geodatabase's parent ("mother") folder so progress travels with the data:
* `C:\Data\City.gdb` → `C:\Data\City.gdb_edit_progress.json`
* Shapefile folder → `<Folder>\edit_progress.json`
* Read-only fallback & personal UI settings → `%APPDATA%\ArcGISAttributeEditor\progress.json` (errors logged to `error.log`).
