# Attribute Editor for ArcGIS Pro

A standalone, record-by-record desktop attribute editor built with **Python**, **ArcPy**, and **Tkinter** for inspecting and editing any feature class or table across File Geodatabases (`.gdb`), Enterprise Geodatabases (`.sde`), Mobile Geodatabases (`.geodatabase`), GeoPackages (`.gpkg`), SQLite databases (`.sqlite`), and shapefile folders.

---

## Included Files

| File | Purpose |
| --- | --- |
| `attribute_editor.py` | Main standalone desktop application (`arcpy` + `tkinter` + Windows DWM dark titlebar support) |
| `AttributeEditor.pyt` | ArcGIS Pro Python Toolbox providing the **Launch Attribute Editor** geoprocessing tool |
| `Launch_Attribute_Editor.bat` | One-click Windows launcher that auto-detects ArcGIS Pro's `propy.bat` (system or per-user installs) |

> Keep all three files in the same folder.

---

## Quick Start

### Option 1 — From Inside ArcGIS Pro
1. Open the **Catalog Pane** → right-click **Toolboxes** → **Add Toolbox** → select `AttributeEditor.pyt`.
2. Run **Launch Attribute Editor**.
3. Optionally pick a layer, feature class, or table to skip Step 1 — or leave it empty to browse any workspace.
4. The editor opens cleanly in its own detached window (Tkinter runs outside the ArcGIS Pro GUI process).

### Option 2 — Standalone on Windows
* Double-click `Launch_Attribute_Editor.bat` (or drag a feature class path onto it), **or**
* Run from a terminal:
  ```bat
  "C:\Program Files\ArcGIS\Pro\bin\Python\scripts\propy.bat" attribute_editor.py [optional_dataset_path]
  ```

---

## Key Features & 4-Step Workflow

1. **Choose Data (Step 1):** Browse to a `.gdb` folder, `.sde` / `.gpkg` / `.geodatabase` file, or shapefile directory, filter datasets by name/feature dataset, or double-click any entry in **Recently edited**.
2. **Choose Attributes (Step 2):** Select all fields or only a working subset (with read-only system fields like `ObjectID`, `Shape`, `GlobalID`, and `Shape_Length` available for reference). Field selections are remembered automatically per dataset.
3. **Guided Record-by-Record Editing (Step 3):**
   * Inline **Expected input** guide next to every field showing data type, character limit, range domain bounds, coded-value dropdowns, and required/nullable rules.
   * Real-time colour-coded **Status** badges (`● modified`, `✖ validation error`) with strict type/range/GUID/date parsing before committing to ArcPy.
   * Automatic `arcpy.da.Editor` session fallback when editing versioned, topology, or utility-network datasets.
   * Jump directly by 1-based record index (sorted by `ObjectID`), step via navigation buttons, or return to the last saved edit.
4. **Close & Resume Memory (Step 4):** Prompts before discarding unsaved edits and displays a session summary showing your current index, last saved edit, and furthest edited index.

### Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl + S` | Save changes to current record |
| `Ctrl + Enter` | Save changes & advance to next record |
| `PageUp` / `Alt + Left` | Previous record |
| `PageDown` / `Alt + Right` | Next record |
| `Ctrl + G` | Focus the index jump box |
| `Esc` | Close active modal dialog |

---

## Portable Progress Memory & Dark Mode

* **Portable Sidecar JSON:** Progress is stored next to each geodatabase (e.g., `City.gdb_edit_progress.json`) using relative dataset paths so progress travels automatically if the geodatabase is copied, moved, or shared on a network drive. If the parent folder is read-only, progress falls back seamlessly to `%APPDATA%\ArcGISAttributeEditor\progress.json`.
* **ObjectID Re-Matching:** Both the 1-based index and `ObjectID` are stored, so reopening a dataset re-matches the exact same record even if features were added or deleted elsewhere.
* **Instant Light / Dark Mode:** Toggle **☾ Dark mode** in any window (persisted per user; includes native Windows 10/11 dark window titlebars via DWM API).

---

## Notes & Limitations

* Edits write directly to the dataset outside ArcGIS Pro's in-memory undo stack — save or discard pending Pro edits on the same layer first, then press `F5` in Pro to refresh the map.
* Field-level coded-value and range domains are enforced; subtype-specific domains are not applied.
* Layer definition queries and map selections are ignored so every record in the source dataset can be audited sequentially.

---

*Built by **Esha Karim** — [eshakarim.github.io](https://eshakarim.github.io)*
