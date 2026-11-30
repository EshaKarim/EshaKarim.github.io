# -*- coding: utf-8 -*-
"""
Map & Geometry Preview for Attribute Editor
===========================================

Projects and renders the active record's geometry (Point, Multipoint, Polyline,
Polygon — including multipart shapes and interior holes) onto an interactive
Tkinter canvas, with:
  * Hide / Open toggle and Dock / Pop-out into a separate maximizable window
  * Offline vector world basemap (assets/world_basemap.geojson) with
    zoom-dependent, collision-free continent, ocean, country, and city labels
  * Custom background layers from any Geodatabase feature class, Shapefile
    (.shp), or GeoJSON (.geojson / .json)
  * On-the-fly reprojection to WGS 84 via ArcPy when available, rendered in
    conformal Spherical Mercator (with automatic 1:1 Cartesian fallback for
    datasets with an Unknown / non-earth coordinate system)
"""

import json
import math
import os
import struct
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BASEMAP = os.path.join(HERE, "assets", "world_basemap.geojson")

MAX_MERC_LAT = 85.05112878
EARTH_RADIUS_M = 6378137.0
MAX_BG_FEATURES = 40000
MAX_SIBLING_FEATURES = 15000

# Non-green distinct layer colors: (dark_mode_hex, light_mode_hex)
BG_LAYER_COLORS = [
    ("#818cf8", "#4f46e5"),  # Indigo
    ("#f59e0b", "#d97706"),  # Amber
    ("#c084fc", "#7c3aed"),  # Violet
    ("#f472b6", "#db2777"),  # Rose
    ("#60a5fa", "#0284c7"),  # Sky / Cobalt
]

LABEL_KEYS = (
    "name", "NAME", "Name", "NAME_EN", "ADMIN", "SOVEREIGNT", "CNTRY_NAME",
    "COUNTRY", "CITY_NAME", "LABEL", "label", "TITLE", "title",
)


# --------------------------------------------------------------------------
# Projection math (Spherical Mercator in degree-scaled units: X in [-180, 180])
# --------------------------------------------------------------------------
def merc_x(lon):
    return float(lon)


def merc_y(lat):
    lat = max(-MAX_MERC_LAT, min(MAX_MERC_LAT, float(lat)))
    return math.degrees(math.log(math.tan(math.pi / 4.0 + math.radians(lat) / 2.0)))


def inv_merc_y(my):
    return math.degrees(2.0 * math.atan(math.exp(math.radians(my))) - math.pi / 2.0)


def fmt_latlon(lon, lat):
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return f"{abs(lat):.5f}°{ns}, {abs(lon):.5f}°{ew}"


def ring_signed_area(ring):
    """Shoelace area (>0 counter-clockwise, <0 clockwise in standard XY)."""
    if len(ring) < 3:
        return 0.0
    area = 0.0
    for i in range(len(ring) - 1):
        x1, y1 = ring[i]
        x2, y2 = ring[i + 1]
        area += x1 * y2 - x2 * y1
    x1, y1 = ring[-1]
    x2, y2 = ring[0]
    area += x1 * y2 - x2 * y1
    return 0.5 * area


def ensure_winding(ring, ccw=True):
    if not ring:
        return ring
    pts = list(ring)
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    area = ring_signed_area(pts)
    if (ccw and area < 0) or (not ccw and area > 0):
        pts.reverse()
    return pts


# --------------------------------------------------------------------------
# Normalized geometry representation & parsers
# --------------------------------------------------------------------------
class ParsedFeature:
    """Projected geometry ready for fast viewport-culled canvas drawing."""
    __slots__ = ("kind", "parts", "bbox", "label", "rank", "subkind", "oid")

    def __init__(self, kind, parts, bbox, label="", rank=3, subkind="", oid=None):
        self.kind = kind          # "point" | "line" | "poly"
        self.parts = parts
        self.bbox = bbox          # (minx, miny, maxx, maxy) in map space
        self.label = label
        self.rank = rank
        self.subkind = subkind
        self.oid = oid

    @property
    def vertex_count(self):
        if self.kind == "point":
            return len(self.parts)
        if self.kind == "line":
            return sum(len(p) for p in self.parts)
        return sum(sum(len(r) for r in poly) for poly in self.parts)


def _proj_pt(pt, geo):
    x, y = float(pt[0]), float(pt[1])
    if geo:
        return (merc_x(x), merc_y(y))
    return (x, y)


def _compute_bbox(pts_iter):
    minx = miny = float("inf")
    maxx = maxy = float("-inf")
    any_pt = False
    for x, y in pts_iter:
        any_pt = True
        if x < minx:
            minx = x
        if x > maxx:
            maxx = x
        if y < miny:
            miny = y
        if y > maxy:
            maxy = y
    return (minx, miny, maxx, maxy) if any_pt else None


def _unwrap_coords(raw_coords, geo):
    if not geo or not raw_coords:
        return [_proj_pt(c, geo) for c in raw_coords if c and len(c) >= 2]
    pts = []
    prev_lon = None
    for c in raw_coords:
        if not c or len(c) < 2:
            continue
        lon, lat = float(c[0]), float(c[1])
        if prev_lon is not None:
            while lon - prev_lon > 180.0:
                lon -= 360.0
            while lon - prev_lon < -180.0:
                lon += 360.0
        prev_lon = lon
        pts.append((merc_x(lon), merc_y(lat)))
    return pts


def geojson_geom_to_feature(gdict, geo=True, label="", rank=3, subkind="", oid=None):
    """Convert a GeoJSON geometry dict into a ParsedFeature (or None if empty)."""
    if not isinstance(gdict, dict):
        return None
    gtype = gdict.get("type", "")
    coords = gdict.get("coordinates")

    if gtype == "Point":
        if not coords or len(coords) < 2 or coords[0] is None or coords[1] is None:
            return None
        p = _proj_pt(coords, geo)
        return ParsedFeature("point", [p], (p[0], p[1], p[0], p[1]), label, rank, subkind, oid)

    if gtype == "MultiPoint":
        if not coords:
            return None
        pts = [_proj_pt(c, geo) for c in coords if c and len(c) >= 2 and c[0] is not None]
        bb = _compute_bbox(pts)
        return ParsedFeature("point", pts, bb, label, rank, subkind, oid) if bb else None

    if gtype == "LineString":
        if not coords or len(coords) < 2:
            return None
        line = _unwrap_coords(coords, geo)
        bb = _compute_bbox(line)
        return ParsedFeature("line", [line], bb, label, rank, subkind, oid) if bb and len(line) >= 2 else None

    if gtype == "MultiLineString":
        if not coords:
            return None
        lines = []
        for part in coords:
            line = _unwrap_coords(part or [], geo)
            if len(line) >= 2:
                lines.append(line)
        bb = _compute_bbox(pt for ln in lines for pt in ln)
        return ParsedFeature("line", lines, bb, label, rank, subkind, oid) if bb else None

    if gtype in ("Polygon", "MultiPolygon"):
        if not coords:
            return None
        raw_polys = [coords] if gtype == "Polygon" else coords
        polys = []
        for rings in raw_polys:
            if not rings:
                continue
            proj_rings = []
            for idx, r in enumerate(rings):
                pts = _unwrap_coords(r or [], geo)
                if len(pts) >= 3:
                    proj_rings.append(ensure_winding(pts, ccw=(idx == 0)))
            if proj_rings:
                polys.append(proj_rings)
        bb = _compute_bbox(pt for poly in polys for ring in poly for pt in ring)
        return ParsedFeature("poly", polys, bb, label, rank, subkind, oid) if bb else None

    if gtype == "GeometryCollection":
        sub = [geojson_geom_to_feature(g, geo, label, rank, subkind, oid)
               for g in (gdict.get("geometries") or [])]
        sub = [s for s in sub if s is not None]
        return sub[0] if sub else None

    return None


def _esri_rings_to_polygons(rings):
    """Group Esri JSON rings (clockwise=exterior, counter-clockwise=hole) into polygons."""
    polys = []
    for raw in rings:
        pts = [(float(c[0]), float(c[1])) for c in (raw or []) if c and len(c) >= 2]
        if len(pts) < 3:
            continue
        if ring_signed_area(pts) <= 0:  # clockwise exterior in Esri convention
            polys.append([pts])
        elif polys:
            polys[-1].append(pts)
        else:
            polys.append([pts])
    return {"type": "MultiPolygon", "coordinates": polys} if polys else None


def arcpy_geom_to_geojson(geom):
    """Extract a GeoJSON-compatible dict from an ArcPy Geometry (or mock equivalent)."""
    if geom is None:
        return None
    if isinstance(geom, dict):
        return geom
    if isinstance(geom, (tuple, list)) and len(geom) >= 2 and isinstance(geom[0], (int, float)):
        return {"type": "Point", "coordinates": [float(geom[0]), float(geom[1])]}

    if getattr(geom, "pointCount", 1) == 0:
        return None

    # 1. Fast C-level __geo_interface__ (ArcGIS Pro 2.x / 3.x)
    try:
        gi = getattr(geom, "__geo_interface__", None)
        if isinstance(gi, dict) and gi.get("type"):
            return gi
    except Exception:
        # True-curve geometries may need densification before __geo_interface__
        if hasattr(geom, "densify"):
            try:
                d = geom.densify("ANGLE", 10000, 0.15)
                gi = getattr(d, "__geo_interface__", None)
                if isinstance(gi, dict) and gi.get("type"):
                    return gi
                geom = d
            except Exception:
                pass

    # 2. Esri JSON fallback
    if hasattr(geom, "JSON"):
        try:
            ej = json.loads(geom.JSON)
            if "x" in ej and "y" in ej and ej["x"] is not None:
                return {"type": "Point", "coordinates": [ej["x"], ej["y"]]}
            if "points" in ej:
                return {"type": "MultiPoint", "coordinates": ej["points"]}
            if "paths" in ej:
                return {"type": "MultiLineString", "coordinates": ej["paths"]}
            if "rings" in ej:
                return _esri_rings_to_polygons(ej["rings"])
        except Exception:
            pass

    # 3. Part-by-part fallback
    try:
        gtype = getattr(geom, "type", "").lower()
        if gtype == "point" and hasattr(geom, "firstPoint") and geom.firstPoint:
            return {"type": "Point", "coordinates": [geom.firstPoint.X, geom.firstPoint.Y]}
        if gtype == "multipoint":
            pts = [[pt.X, pt.Y] for pt in geom if pt]
            return {"type": "MultiPoint", "coordinates": pts}
        if gtype == "polyline":
            lines = [[[pt.X, pt.Y] for pt in part if pt] for part in geom]
            return {"type": "MultiLineString", "coordinates": lines}
        if gtype == "polygon":
            polys = []
            for part in geom:
                rings, cur = [], []
                for pt in part:
                    if pt is None:
                        if cur:
                            rings.append(cur)
                            cur = []
                    else:
                        cur.append([pt.X, pt.Y])
                if cur:
                    rings.append(cur)
                if rings:
                    polys.append(rings)
            return {"type": "MultiPolygon", "coordinates": polys}
    except Exception:
        pass
    return None


# --------------------------------------------------------------------------
# Pure-Python Shapefile (.shp + .dbf) fallback reader + GeoJSON file reader
# --------------------------------------------------------------------------
def _read_dbf_labels(shp_path):
    """Read first string-like label column from companion .dbf if present."""
    base = os.path.splitext(shp_path)[0]
    dbf_path = next((base + ext for ext in (".dbf", ".DBF") if os.path.isfile(base + ext)), None)
    if not dbf_path:
        return []
    try:
        with open(dbf_path, "rb") as f:
            hdr = f.read(32)
            if len(hdr) < 32:
                return []
            num_rec, hdr_len, rec_len = struct.unpack("<4xIHH20x", hdr)
            fields = []
            while True:
                desc = f.read(32)
                if not desc or desc[0] == 0x0D:
                    break
                fname = desc[:11].split(b"\x00", 1)[0].decode("latin1", "ignore").strip()
                ftype = chr(desc[11])
                flen = desc[16]
                fields.append((fname, ftype, flen))
            # Pick best label field
            target_idx = None
            for pref in LABEL_KEYS:
                for i, (fn, ft, _fl) in enumerate(fields):
                    if ft == "C" and fn.lower() == pref.lower():
                        target_idx = i
                        break
                if target_idx is not None:
                    break
            if target_idx is None:
                return []
            offset = 1 + sum(fl for _fn, _ft, fl in fields[:target_idx])
            flen = fields[target_idx][2]
            f.seek(hdr_len)
            labels = []
            for _ in range(num_rec):
                raw = f.read(rec_len)
                if len(raw) < rec_len:
                    break
                if raw[0] == 0x2A:  # deleted record
                    continue
                val = raw[offset:offset + flen].decode("utf-8", "replace").strip()
                labels.append(val)
            return labels
    except Exception:
        return []


def read_shapefile_pure(shp_path, geo=True, limit=MAX_BG_FEATURES):
    """Pure-Python reader for standard 2D/3D/M .shp files (used when arcpy is absent
    or for direct WGS84 shapefiles)."""
    labels = _read_dbf_labels(shp_path)
    features = []
    with open(shp_path, "rb") as f:
        header = f.read(100)
        if len(header) < 100:
            raise ValueError("Invalid shapefile header.")
        rec_idx = 0
        while len(features) < limit:
            rh = f.read(8)
            if len(rh) < 8:
                break
            _rec_num, content_words = struct.unpack(">2i", rh)
            content = f.read(content_words * 2)
            if len(content) < 4:
                break
            stype = struct.unpack("<i", content[:4])[0]
            lbl = labels[rec_idx] if rec_idx < len(labels) else ""
            rec_idx += 1
            if stype == 0:
                continue
            if stype in (1, 11, 21):  # Point, PointZ, PointM
                x, y = struct.unpack("<2d", content[4:20])
                feat = geojson_geom_to_feature({"type": "Point", "coordinates": [x, y]},
                                               geo=geo, label=lbl)
                if feat:
                    features.append(feat)
            elif stype in (8, 18, 28):  # MultiPoint
                npts = struct.unpack("<i", content[36:40])[0]
                coords = struct.unpack(f"<{npts * 2}d", content[40:40 + npts * 16])
                pts = [[coords[i], coords[i + 1]] for i in range(0, len(coords), 2)]
                feat = geojson_geom_to_feature({"type": "MultiPoint", "coordinates": pts},
                                               geo=geo, label=lbl)
                if feat:
                    features.append(feat)
            elif stype in (3, 13, 23, 5, 15, 25):  # PolyLine / Polygon
                nparts, npts = struct.unpack("<2i", content[36:44])
                parts_idx = list(struct.unpack(f"<{nparts}i", content[44:44 + nparts * 4]))
                pstart = 44 + nparts * 4
                coords = struct.unpack(f"<{npts * 2}d", content[pstart:pstart + npts * 16])
                pts = [[coords[i], coords[i + 1]] for i in range(0, len(coords), 2)]
                parts_idx.append(npts)
                parts = [pts[parts_idx[i]:parts_idx[i + 1]] for i in range(nparts)]
                if stype in (3, 13, 23):
                    gdict = {"type": "MultiLineString", "coordinates": parts}
                else:
                    gdict = _esri_rings_to_polygons(parts)
                feat = geojson_geom_to_feature(gdict, geo=geo, label=lbl)
                if feat:
                    features.append(feat)
    return features


def read_geojson_file(path, geo=True, limit=MAX_BG_FEATURES):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    raw_items = []
    if data.get("type") == "FeatureCollection":
        raw_items = data.get("features") or []
    elif data.get("type") == "Feature":
        raw_items = [data]
    elif data.get("type"):
        raw_items = [{"type": "Feature", "properties": {}, "geometry": data}]

    out = []
    for item in raw_items[:limit]:
        if not isinstance(item, dict):
            continue
        props = item.get("properties") or {}
        lbl = ""
        for k in LABEL_KEYS:
            v = props.get(k)
            if v:
                lbl = str(v)
                break
        rank = int(props.get("rank") or 3)
        subkind = str(props.get("kind") or "")
        feat = geojson_geom_to_feature(item.get("geometry"), geo=geo, label=lbl,
                                       rank=rank, subkind=subkind)
        if feat:
            out.append(feat)
    return out


# --------------------------------------------------------------------------
# Spatial reference helper & layer loader
# --------------------------------------------------------------------------
def get_wgs84_sr(arcpy_mod):
    if arcpy_mod is None or not hasattr(arcpy_mod, "SpatialReference"):
        return None
    try:
        return arcpy_mod.SpatialReference(4326)
    except Exception:
        return None


def detect_coord_mode(arcpy_mod, path):
    """Return ('geo' | 'xy', sr_label, needs_wgs84_reproject)."""
    if arcpy_mod is None:
        return "geo", "WGS 84", False
    try:
        desc = arcpy_mod.Describe(path)
        sr = getattr(desc, "spatialReference", None)
        sr_name = getattr(sr, "name", "") or ""
        sr_type = getattr(sr, "type", "") or ""
        code = getattr(sr, "factoryCode", 0) or 0
        if sr_type == "Projected":
            has_sr_engine = hasattr(arcpy_mod, "SpatialReference")
            return ("geo" if has_sr_engine else "xy"), sr_name, has_sr_engine
        if sr_type == "Geographic":
            reproj = (code not in (0, 4326)) and hasattr(arcpy_mod, "SpatialReference")
            return "geo", (sr_name or "Geographic"), reproj
        # Unknown CRS or mock Describe: inspect extent if available
        ext = getattr(desc, "extent", None)
        if ext is not None:
            vals = (getattr(ext, "XMin", None), getattr(ext, "XMax", None),
                    getattr(ext, "YMin", None), getattr(ext, "YMax", None))
            if all(isinstance(v, (int, float)) for v in vals):
                if -180.5 <= vals[0] <= 180.5 and -180.5 <= vals[1] <= 180.5 and \
                   -90.5 <= vals[2] <= 90.5 and -90.5 <= vals[3] <= 90.5:
                    return "geo", sr_name or "Geographic (assumed WGS 84)", False
                return "xy", "Local XY (Unknown CRS)", False
    except Exception:
        pass
    return "geo", "WGS 84", False


def read_arcpy_features(arcpy_mod, path, geo=True, reproject_wgs84=False,
                        where=None, limit=MAX_BG_FEATURES, include_label=False):
    """Read geometries from an ArcPy dataset (GDB feature class or shapefile)."""
    wgs84 = get_wgs84_sr(arcpy_mod) if (geo and reproject_wgs84) else None
    fields = ["OID@", "SHAPE@"]
    label_field = None
    if include_label:
        try:
            avail = {f.name: f.name for f in arcpy_mod.ListFields(path) if f.type == "String"}
            for k in LABEL_KEYS:
                for fn in avail:
                    if fn.lower() == k.lower():
                        label_field = fn
                        break
                if label_field:
                    break
            if label_field:
                fields.append(label_field)
        except Exception:
            label_field = None

    features = []
    kwargs = {}
    if wgs84 is not None:
        kwargs["spatial_reference"] = wgs84

    def _open_cursor():
        try:
            return arcpy_mod.da.SearchCursor(path, fields, where, **kwargs)
        except TypeError:
            # Mock or older cursor signature without spatial_reference kwarg
            return arcpy_mod.da.SearchCursor(path, fields, where)

    with _open_cursor() as cur:
        for row in cur:
            oid, geom = row[0], row[1]
            lbl = str(row[2]) if (label_field and len(row) > 2 and row[2] is not None) else ""
            if geom is not None and wgs84 is not None and not kwargs and hasattr(geom, "projectAs"):
                try:
                    geom = geom.projectAs(wgs84)
                except Exception:
                    pass
            gdict = arcpy_geom_to_geojson(geom)
            feat = geojson_geom_to_feature(gdict, geo=geo, label=lbl, oid=oid)
            if feat:
                # Auto-switch if supposed 'geo' coords are clearly unprojected meters
                if geo and (abs(feat.bbox[0]) > 360 or abs(feat.bbox[2]) > 360):
                    feat = geojson_geom_to_feature(gdict, geo=False, label=lbl, oid=oid)
                if feat:
                    features.append(feat)
            if len(features) >= limit:
                break
    return features


def load_vector_layer(arcpy_mod, path, geo=True):
    """Load any .geojson/.json, .shp, or GDB feature class into a list of ParsedFeatures."""
    low = path.lower()
    if low.endswith((".geojson", ".json")):
        return read_geojson_file(path, geo=geo)
    if low.endswith(".shp"):
        if arcpy_mod is not None:
            try:
                if arcpy_mod.Exists(path):
                    _mode, _sr, reproj = detect_coord_mode(arcpy_mod, path)
                    return read_arcpy_features(arcpy_mod, path, geo=geo,
                                               reproject_wgs84=reproj, include_label=True)
            except Exception:
                pass
        return read_shapefile_pure(path, geo=geo)
    if arcpy_mod is None:
        raise RuntimeError("ArcPy is required to read geodatabase feature classes.")
    _mode, _sr, reproj = detect_coord_mode(arcpy_mod, path)
    return read_arcpy_features(arcpy_mod, path, geo=geo,
                               reproject_wgs84=reproj, include_label=True)


def union_bbox(features):
    minx = miny = float("inf")
    maxx = maxy = float("-inf")
    found = False
    for f in features:
        b = f.bbox
        if not b:
            continue
        found = True
        if b[0] < minx:
            minx = b[0]
        if b[1] < miny:
            miny = b[1]
        if b[2] > maxx:
            maxx = b[2]
        if b[3] > maxy:
            maxy = b[3]
    return (minx, miny, maxx, maxy) if found else None


# --------------------------------------------------------------------------
# Background Layer model
# --------------------------------------------------------------------------
class BackgroundLayer:
    def __init__(self, name, path, features, color_idx=0):
        self.name = name
        self.path = path
        self.features = features
        self.bbox = union_bbox(features)
        self.visible = tk.BooleanVar(value=True)
        self.color_idx = color_idx


# --------------------------------------------------------------------------
# Interactive Map Preview Widget (supports docked pane AND pop-out window)
# --------------------------------------------------------------------------
class MapPreviewPanel(ttk.Frame):
    """Self-contained map preview widget. Can move between docked paned-window
    slot and a separate maximizable Toplevel window."""

    def __init__(self, master, theme_cls, store, arcpy_getter, pick_gdb_fc_cb, on_hide_cb,
                 floating_host=None):
        super().__init__(master, style="Card.TFrame", padding=0)
        self.Theme = theme_cls
        self.store = store
        self.get_arcpy = arcpy_getter
        self.pick_gdb_fc_cb = pick_gdb_fc_cb
        self.on_hide_cb = on_hide_cb
        self._floating_host = floating_host
        self._floating_child = None

        self.ds = None
        self.coord_mode = "geo"      # "geo" (Mercator WGS84) or "xy" (Cartesian)
        self.sr_label = "WGS 84"
        self.reproject_ds = False

        self.current_feature = None
        self.current_raw_lonlat = None
        self.sibling_features = []
        self._siblings_loaded_for = None
        self.bg_layers = floating_host.bg_layers if floating_host else []
        self._next_color = floating_host._next_color if floating_host else 0

        # Basemap cache
        self.basemap_path = (floating_host.basemap_path if floating_host
                             else store.setting("basemap_path", DEFAULT_BASEMAP))
        if not self.basemap_path or not os.path.isfile(self.basemap_path):
            self.basemap_path = DEFAULT_BASEMAP
        if floating_host is not None:
            self._basemap_land = floating_host._basemap_land
            self._basemap_labels = floating_host._basemap_labels
        else:
            self._basemap_land = []
            self._basemap_labels = []
            self._load_basemap()

        # Viewport state: center (vx, vy) in map units, scale = pixels per map unit
        self.vx = 0.0
        self.vy = 15.0
        self.scale = 1.6
        self._has_initial_view = False
        self._drag_start = None
        self._popout_win = None

        # Toggles (shared when popped out, persisted in user settings)
        if floating_host is not None:
            self.auto_fit_var = floating_host.auto_fit_var
            self.siblings_var = floating_host.siblings_var
            self.basemap_var = floating_host.basemap_var
            self.labels_var = floating_host.labels_var
        else:
            self.auto_fit_var = tk.BooleanVar(value=bool(store.setting("map_auto_fit", True)))
            self.siblings_var = tk.BooleanVar(value=bool(store.setting("map_show_siblings", True)))
            self.basemap_var = tk.BooleanVar(value=bool(store.setting("map_show_basemap", True)))
            self.labels_var = tk.BooleanVar(value=bool(store.setting("map_show_labels", True)))

        self._build_ui()
        self.Theme.register_preview(self)

    # -- UI construction -------------------------------------------------
    def _build_ui(self):
        # Header bar
        hdr = ttk.Frame(self, style="Surface.TFrame", padding=(10, 6))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="Map Preview", style="Section.TLabel").pack(side="left")
        self.geom_badge = ttk.Label(hdr, text="", style="SurfaceHint.TLabel")
        self.geom_badge.pack(side="left", padx=(8, 0))

        self.btn_hide = ttk.Button(
            hdr, text="Hide ✕", style="Small.TButton",
            command=(self._floating_host._close_popout if self._floating_host else self.on_hide_cb))
        self.btn_hide.pack(side="right")
        pop_text = "↙ Dock" if self._floating_host else "⧉ Pop out"
        pop_cmd = self._floating_host.dock if self._floating_host else self.toggle_popout
        self.btn_popout = ttk.Button(hdr, text=pop_text, style="Small.TButton", command=pop_cmd)
        self.btn_popout.pack(side="right", padx=(0, 4))

        # Toolbar row 1: zoom / extent / background menu
        tb1 = ttk.Frame(self, style="Card.TFrame", padding=(8, 5))
        tb1.pack(fill="x")
        ttk.Button(tb1, text="⊡ Fit feature", style="Small.TButton",
                   command=self.fit_current).pack(side="left")
        ttk.Button(tb1, text="🌐 World", style="Small.TButton",
                   command=self.fit_world).pack(side="left", padx=4)
        ttk.Button(tb1, text="＋", width=3, style="Small.TButton",
                   command=lambda: self.zoom_by(1.6)).pack(side="left")
        ttk.Button(tb1, text="－", width=3, style="Small.TButton",
                   command=lambda: self.zoom_by(1 / 1.6)).pack(side="left", padx=(2, 6))

        self.bg_btn = ttk.Menubutton(tb1, text="＋ Background…", style="Small.TMenubutton")
        self.bg_menu = tk.Menu(self.bg_btn, tearoff=0)
        self.bg_btn["menu"] = self.bg_menu
        self.bg_btn.pack(side="right")
        self._rebuild_bg_menu()

        # Toolbar row 2: layer visibility checkboxes
        tb2 = ttk.Frame(self, style="Card.TFrame", padding=(8, 0))
        tb2.pack(fill="x", pady=(0, 4))
        for text, var, key in (
            ("Auto-zoom", self.auto_fit_var, "map_auto_fit"),
            ("Dataset context", self.siblings_var, "map_show_siblings"),
            ("World basemap", self.basemap_var, "map_show_basemap"),
            ("Labels", self.labels_var, "map_show_labels"),
        ):
            ttk.Checkbutton(
                tb2, text=text, variable=var, style="Card.TCheckbutton",
                command=lambda k=key, v=var: self._on_toggle_opt(k, v)
            ).pack(side="left", padx=(0, 10))

        # Active background layer strip (hidden when empty)
        self.layer_strip = ttk.Frame(self, style="Card.TFrame", padding=(8, 2))

        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")

        # Main drawing canvas
        p = self.Theme.pal()
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0,
                                bg=p["map_ocean"], cursor="fleur")
        self.canvas.pack(fill="both", expand=True)

        # Footer coordinate / CRS bar
        ttk.Frame(self, height=1, style="Line.TFrame").pack(fill="x")
        ftr = ttk.Frame(self, style="Surface.TFrame", padding=(8, 4))
        ftr.pack(fill="x")
        self.coord_label = ttk.Label(ftr, text="", style="SurfaceHint.TLabel")
        self.coord_label.pack(side="left")
        self.crs_label = ttk.Label(ftr, text="", style="SurfaceHint.TLabel")
        self.crs_label.pack(side="right")

        # Canvas bindings
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<ButtonPress-2>", self._on_press)
        self.canvas.bind("<B2-Motion>", self._on_drag)
        self.canvas.bind("<Double-Button-1>", lambda e: self.zoom_at(e.x, e.y, 1.8))
        self.canvas.bind("<Shift-Double-Button-1>", lambda e: self.zoom_at(e.x, e.y, 1 / 1.8))
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda e: (self.zoom_at(e.x, e.y, 1.25), "break")[1])
        self.canvas.bind("<Button-5>", lambda e: (self.zoom_at(e.x, e.y, 0.8), "break")[1])

    def _on_toggle_opt(self, key, var):
        self.store.set_setting(key, bool(var.get()))
        if key == "map_show_siblings" and var.get():
            self._ensure_siblings()
        self.redraw()

    # -- Basemap & Background Layer management ---------------------------
    def _load_basemap(self):
        self._basemap_land = []
        self._basemap_labels = []
        if not self.basemap_path or not os.path.isfile(self.basemap_path):
            return
        try:
            feats = load_vector_layer(self.get_arcpy(), self.basemap_path, geo=True)
            for f in feats:
                if f.kind in ("poly", "line"):
                    self._basemap_land.append(f)
                    if f.label and f.subkind not in ("land",):
                        cx = 0.5 * (f.bbox[0] + f.bbox[2])
                        cy = 0.5 * (f.bbox[1] + f.bbox[3])
                        self._basemap_labels.append(
                            ParsedFeature("point", [(cx, cy)], (cx, cy, cx, cy),
                                          f.label, f.rank or 2, f.subkind or "country"))
                elif f.kind == "point" and f.label:
                    self._basemap_labels.append(f)
        except Exception:
            pass

    def _rebuild_bg_menu(self):
        p = self.Theme.pal()
        self.bg_menu.delete(0, "end")
        self.bg_menu.configure(bg=p["surface"], fg=p["fg"], activebackground=p["select"],
                               activeforeground=p["select_fg"], relief="flat", bd=1)
        self.bg_menu.add_command(label="Add Shapefile / GeoJSON…",
                                 command=self.add_bg_file)
        self.bg_menu.add_command(label="Add from Geodatabase…",
                                 command=self.add_bg_gdb)
        self.bg_menu.add_separator()
        self.bg_menu.add_command(label="Set Custom World Basemap File…",
                                 command=self.choose_basemap_file)
        if self.basemap_path != DEFAULT_BASEMAP and os.path.isfile(DEFAULT_BASEMAP):
            self.bg_menu.add_command(label="Reset to Bundled World Basemap",
                                     command=self.reset_basemap_file)
        if self.bg_layers:
            self.bg_menu.add_separator()
            for idx, lyr in enumerate(self.bg_layers):
                self.bg_menu.add_checkbutton(
                    label=f"{lyr.name}  ({len(lyr.features):,})",
                    variable=lyr.visible, command=self.redraw)
            self.bg_menu.add_command(label=" Zoom to Background Layers",
                                     command=self.fit_backgrounds)
            self.bg_menu.add_command(label="✕ Clear All Background Layers",
                                     command=self.clear_backgrounds)

    def _rebuild_layer_strip(self):
        for w in self.layer_strip.winfo_children():
            w.destroy()
        if not self.bg_layers:
            self.layer_strip.pack_forget()
            return
        self.layer_strip.pack(fill="x", before=self.canvas)
        p = self.Theme.pal()
        dark = self.Theme.dark
        ttk.Label(self.layer_strip, text="Layers:", style="Hint.TLabel").pack(side="left", padx=(0, 4))
        for lyr in self.bg_layers:
            col = BG_LAYER_COLORS[lyr.color_idx % len(BG_LAYER_COLORS)][0 if dark else 1]
            chip = tk.Frame(self.layer_strip, bg=p["surface"], highlightthickness=1,
                            highlightbackground=p["border"])
            chip.pack(side="left", padx=2, pady=1)
            dot = tk.Canvas(chip, width=10, height=10, bg=p["surface"], highlightthickness=0)
            dot.create_oval(2, 2, 9, 9, fill=col, outline=col)
            dot.pack(side="left", padx=(5, 2))
            cb = ttk.Checkbutton(chip, text=lyr.name, variable=lyr.visible,
                                 style="Surface.TCheckbutton", command=self.redraw)
            cb.pack(side="left")
            rm = tk.Label(chip, text="✕", bg=p["surface"], fg=p["hint"], cursor="hand2", padx=4)
            rm.pack(side="left")
            rm.bind("<Button-1>", lambda e, l=lyr: self.remove_bg_layer(l))

    def add_bg_file(self):
        parent = self._popout_win or self.winfo_toplevel()
        init = os.path.dirname(self.ds.workspace) if self.ds else None
        path = filedialog.askopenfilename(
            parent=parent,
            title="Select a Shapefile or GeoJSON background layer",
            initialdir=init,
            filetypes=[("Shapefiles & GeoJSON", "*.shp *.geojson *.json"),
                       ("Shapefile", "*.shp"),
                       ("GeoJSON", "*.geojson *.json"),
                       ("All files", "*.*")])
        if path:
            self._load_and_attach_bg(os.path.normpath(path))

    def add_bg_gdb(self):
        parent = self._popout_win or self.winfo_toplevel()
        path = self.pick_gdb_fc_cb(parent)
        if path:
            self._load_and_attach_bg(path)

    def _load_and_attach_bg(self, path):
        parent = self._popout_win or self.winfo_toplevel()
        try:
            parent.config(cursor="watch")
            parent.update_idletasks()
            feats = load_vector_layer(self.get_arcpy(), path, geo=(self.coord_mode == "geo"))
        except Exception as exc:
            messagebox.showerror("Could not load background layer", str(exc), parent=parent)
            return
        finally:
            parent.config(cursor="")
        if not feats:
            messagebox.showinfo("Empty layer", "No geometries were found in that dataset.",
                                parent=parent)
            return
        name = os.path.splitext(os.path.basename(path))[0]
        lyr = BackgroundLayer(name, path, feats, self._next_color)
        self._next_color += 1
        self.bg_layers.append(lyr)
        self._rebuild_bg_menu()
        self._rebuild_layer_strip()
        if self.current_feature is None and lyr.bbox:
            self._fit_bbox(lyr.bbox)
        else:
            self.redraw()

    def remove_bg_layer(self, lyr):
        if lyr in self.bg_layers:
            self.bg_layers.remove(lyr)
            self._rebuild_bg_menu()
            self._rebuild_layer_strip()
            self.redraw()

    def clear_backgrounds(self):
        self.bg_layers.clear()
        self._rebuild_bg_menu()
        self._rebuild_layer_strip()
        self.redraw()

    def fit_backgrounds(self):
        feats = [f for lyr in self.bg_layers if lyr.visible.get() for f in lyr.features]
        bb = union_bbox(feats)
        if bb:
            self._fit_bbox(bb)

    def choose_basemap_file(self):
        parent = self._popout_win or self.winfo_toplevel()
        path = filedialog.askopenfilename(
            parent=parent,
            title="Select offline World Basemap (.geojson or .shp)",
            initialdir=os.path.join(HERE, "assets"),
            filetypes=[("GeoJSON or Shapefile", "*.geojson *.json *.shp"), ("All files", "*.*")])
        if not path:
            return
        self.basemap_path = os.path.normpath(path)
        self.store.set_setting("basemap_path", self.basemap_path)
        self._load_basemap()
        self.basemap_var.set(True)
        self._rebuild_bg_menu()
        self.redraw()

    def reset_basemap_file(self):
        self.basemap_path = DEFAULT_BASEMAP
        self.store.set_setting("basemap_path", self.basemap_path)
        self._load_basemap()
        self._rebuild_bg_menu()
        self.redraw()

    # -- Dataset & Active Record Binding ---------------------------------
    def set_datasource(self, ds):
        self.ds = ds
        self.current_feature = None
        self.current_raw_lonlat = None
        self.sibling_features = []
        self._siblings_loaded_for = None
        self._has_initial_view = False

        if ds is None or not ds.shape_type:
            self.coord_mode = "geo"
            self.sr_label = "No geometry (Table)"
            self.crs_label.config(text=self.sr_label)
            self.geom_badge.config(text="Table")
            self.redraw()
            return

        mode, sr_lbl, reproj = detect_coord_mode(self.get_arcpy(), ds.path)
        self.coord_mode = mode
        self.sr_label = sr_lbl
        self.reproject_ds = reproj
        self.crs_label.config(text=f"CRS: {sr_lbl}" + (" → WGS 84" if reproj else ""))
        if self.siblings_var.get():
            self._ensure_siblings()
        self.redraw()

    def _ensure_siblings(self):
        if not self.ds or not self.ds.shape_type:
            return
        if self._siblings_loaded_for == self.ds.path:
            return
        self._siblings_loaded_for = self.ds.path
        if len(self.ds.oids) > MAX_SIBLING_FEATURES:
            self.sibling_features = []
            return
        try:
            feats = read_arcpy_features(
                self.get_arcpy(), self.ds.path,
                geo=(self.coord_mode == "geo"),
                reproject_wgs84=self.reproject_ds,
                limit=MAX_SIBLING_FEATURES)
            # Check if detected 'geo' actually turned out to be local XY
            if self.coord_mode == "geo" and feats:
                bb = union_bbox(feats)
                if bb and (abs(bb[0]) > 360 or abs(bb[2]) > 360):
                    self.coord_mode = "xy"
                    self.crs_label.config(text=f"CRS: {self.sr_label} (Local XY)")
            self.sibling_features = feats
        except Exception:
            self.sibling_features = []

    def show_record_oid(self, oid):
        """Load and display the geometry for ObjectID `oid`."""
        if not self.ds or not self.ds.shape_type or oid is None:
            self.current_feature = None
            self.geom_badge.config(text="No geometry" if (self.ds and not self.ds.shape_type) else "")
            self.redraw()
            return

        arcpy_mod = self.get_arcpy()
        feat = None
        try:
            feats = read_arcpy_features(
                arcpy_mod, self.ds.path,
                geo=(self.coord_mode == "geo"),
                reproject_wgs84=self.reproject_ds,
                where=self.ds.where(oid),
                limit=1)
            feat = feats[0] if feats else None
            if feat and self.coord_mode == "geo" and (abs(feat.bbox[0]) > 360 or abs(feat.bbox[2]) > 360):
                self.coord_mode = "xy"
        except Exception:
            feat = None

        self.current_feature = feat
        if feat is None:
            self.geom_badge.config(text="Empty / NULL geometry")
            if self._floating_child is not None and self.is_popped_out:
                self._floating_child._sync_from(self)
                self._floating_child.redraw()
            if not self._has_initial_view:
                self.fit_world()
                self._has_initial_view = True
            else:
                self.redraw()
            return

        # Badge summary
        cx = 0.5 * (feat.bbox[0] + feat.bbox[2])
        cy = 0.5 * (feat.bbox[1] + feat.bbox[3])
        if self.coord_mode == "geo":
            lat = inv_merc_y(cy)
            self.current_raw_lonlat = (cx, lat)
            loc_str = fmt_latlon(cx, lat)
        else:
            self.current_raw_lonlat = None
            loc_str = f"X {cx:,.2f}, Y {cy:,.2f}"

        kname = {"point": "Point", "line": "Polyline", "poly": "Polygon"}.get(feat.kind, "Shape")
        if feat.kind == "point" and feat.vertex_count == 1:
            self.geom_badge.config(text=f"{kname} · {loc_str}")
        else:
            self.geom_badge.config(text=f"{kname} ({feat.vertex_count:,} pts) · {loc_str}")

        if self._floating_child is not None and self.is_popped_out:
            self._floating_child._sync_from(self)
        if self.auto_fit_var.get() or not self._has_initial_view:
            self._has_initial_view = True
            self.fit_current()
            if self._floating_child is not None and self.is_popped_out:
                self._floating_child.fit_current()
        else:
            self.redraw()
            if self._floating_child is not None and self.is_popped_out:
                self._floating_child.redraw()

    def _sync_from(self, other):
        self.ds = other.ds
        self.coord_mode = other.coord_mode
        self.sr_label = other.sr_label
        self.reproject_ds = other.reproject_ds
        self.current_feature = other.current_feature
        self.current_raw_lonlat = other.current_raw_lonlat
        self.sibling_features = other.sibling_features
        self._siblings_loaded_for = other._siblings_loaded_for
        self._next_color = other._next_color
        if self.basemap_path != other.basemap_path:
            self.basemap_path = other.basemap_path
            self._basemap_land = other._basemap_land
            self._basemap_labels = other._basemap_labels
        self.vx, self.vy, self.scale = other.vx, other.vy, other.scale
        self._has_initial_view = other._has_initial_view
        self.geom_badge.config(text=other.geom_badge.cget("text"))
        self.crs_label.config(text=other.crs_label.cget("text"))
        self._rebuild_bg_menu()
        self._rebuild_layer_strip()

    # -- Pop-out / Dock window management --------------------------------
    @property
    def is_popped_out(self):
        return bool(self._popout_win is not None and self._popout_win.winfo_exists())

    def toggle_popout(self):
        if self.is_popped_out:
            self.dock()
        else:
            self.popout()

    def popout(self):
        if self.is_popped_out:
            self._popout_win.lift()
            return
        root = self.Theme.root
        win = tk.Toplevel(root)
        win.title(f"Map Preview — {self.ds.name if self.ds else 'Attribute Editor'}")
        win.configure(bg=self.Theme.pal()["bg"])
        win.resizable(True, True)
        win.minsize(480, 380)
        win.geometry("760x580")
        self.Theme.style_window(win)
        win.protocol("WM_DELETE_WINDOW", self._close_popout)
        self._popout_win = win
        child = MapPreviewPanel(win, self.Theme, self.store, self.get_arcpy,
                                self.pick_gdb_fc_cb, self.on_hide_cb, floating_host=self)
        child.pack(fill="both", expand=True)
        child._sync_from(self)
        self._floating_child = child
        self.on_hide_cb(popped_out=True)
        win.after(40, child.redraw)

    def dock(self):
        win = self._popout_win
        child = self._floating_child
        self._popout_win = None
        self._floating_child = None
        if child is not None:
            self._sync_from(child)
        if win is not None and win.winfo_exists():
            win.destroy()
        self.on_hide_cb(dock_back=True)

    def _close_popout(self):
        win = self._popout_win
        child = self._floating_child
        self._popout_win = None
        self._floating_child = None
        if child is not None:
            self._sync_from(child)
        if win is not None and win.winfo_exists():
            win.destroy()
        self.on_hide_cb(close_popout=True)

    # -- Viewport navigation ---------------------------------------------
    def _canvas_size(self):
        w = max(self.canvas.winfo_width(), 60)
        h = max(self.canvas.winfo_height(), 60)
        return w, h

    def to_screen(self, mx, my, w, h):
        return (0.5 * w + (mx - self.vx) * self.scale,
                0.5 * h - (my - self.vy) * self.scale)

    def to_map(self, px, py, w, h):
        return (self.vx + (px - 0.5 * w) / self.scale,
                self.vy - (py - 0.5 * h) / self.scale)

    def _fit_bbox(self, bbox, pad_factor=1.35):
        if not bbox:
            return
        w, h = self._canvas_size()
        if w <= 65 and h <= 65:
            w, h = 520, 420
        minx, miny, maxx, maxy = bbox
        dx = maxx - minx
        dy = maxy - miny
        self.vx = 0.5 * (minx + maxx)
        self.vy = 0.5 * (miny + maxy)

        if dx < 1e-9 and dy < 1e-9:
            # Single point: frame sibling neighborhood if small, else sensible local span
            sib_bb = union_bbox(self.sibling_features) if self.sibling_features else None
            if sib_bb and (sib_bb[2] - sib_bb[0] > 1e-9 or sib_bb[3] - sib_bb[1] > 1e-9):
                span = max(sib_bb[2] - sib_bb[0], sib_bb[3] - sib_bb[1]) * 0.25
                dx = dy = max(span, 0.04 if self.coord_mode == "geo" else 100.0)
            else:
                dx = dy = 4.0 if self.coord_mode == "geo" else 500.0
        else:
            dx = max(dx * pad_factor, 1e-6)
            dy = max(dy * pad_factor, 1e-6)

        sx = (w - 48) / dx
        sy = (h - 48) / dy
        self.scale = max(min(sx, sy), 1e-6)
        self.redraw()

    def fit_current(self):
        if self.current_feature and self.current_feature.bbox:
            self._fit_bbox(self.current_feature.bbox)
        elif self.sibling_features:
            self._fit_bbox(union_bbox(self.sibling_features))
        else:
            self.fit_world()

    def fit_world(self):
        if self.coord_mode == "geo":
            self._fit_bbox((-175.0, merc_y(-62.0), 178.0, merc_y(76.0)), pad_factor=1.04)
        else:
            all_f = list(self.sibling_features)
            if self.current_feature:
                all_f.append(self.current_feature)
            for lyr in self.bg_layers:
                if lyr.visible.get():
                    all_f.extend(lyr.features)
            bb = union_bbox(all_f)
            if bb:
                self._fit_bbox(bb, pad_factor=1.15)

    def zoom_by(self, factor):
        w, h = self._canvas_size()
        self.zoom_at(0.5 * w, 0.5 * h, factor)

    def zoom_at(self, px, py, factor):
        w, h = self._canvas_size()
        mx, my = self.to_map(px, py, w, h)
        new_scale = max(0.35 if self.coord_mode == "geo" else 1e-7,
                        min(self.scale * factor, 1e8))
        self.scale = new_scale
        self.vx = mx - (px - 0.5 * w) / self.scale
        self.vy = my + (py - 0.5 * h) / self.scale
        self.redraw()

    def _on_press(self, event):
        self._drag_start = (event.x, event.y, self.vx, self.vy)

    def _on_drag(self, event):
        if not self._drag_start:
            return
        sx, sy, svx, svy = self._drag_start
        self.vx = svx - (event.x - sx) / self.scale
        self.vy = svy + (event.y - sy) / self.scale
        self.redraw()

    def _on_release(self, _event):
        self._drag_start = None

    def _on_wheel(self, event):
        factor = 1.25 if event.delta > 0 else 0.8
        self.zoom_at(event.x, event.y, factor)
        return "break"

    def _on_motion(self, event):
        w, h = self._canvas_size()
        mx, my = self.to_map(event.x, event.y, w, h)
        if self.coord_mode == "geo":
            if -185 <= mx <= 185:
                lat = inv_merc_y(my)
                self.coord_label.config(text=fmt_latlon(mx, lat))
            else:
                self.coord_label.config(text="")
        else:
            self.coord_label.config(text=f"X: {mx:,.2f}   Y: {my:,.2f}")

    # -- Theme refresh ---------------------------------------------------
    def refresh_theme(self):
        p = self.Theme.pal()
        self.canvas.configure(bg=p["map_ocean"])
        self._rebuild_bg_menu()
        self._rebuild_layer_strip()
        if self.is_popped_out:
            self._popout_win.configure(bg=p["bg"])
            self.Theme.style_window(self._popout_win)
        self.redraw()

    # -- Fast Canvas Rendering -------------------------------------------
    def _decimate_ring(self, ring, w, h, min_px=0.8):
        """Project map ring to screen flat coordinate list with sub-pixel decimation."""
        out = []
        last_x = last_y = None
        sc = self.scale
        vx, vy = self.vx, self.vy
        hw, hh = 0.5 * w, 0.5 * h
        for mx, my in ring:
            px = hw + (mx - vx) * sc
            py = hh - (my - vy) * sc
            if last_x is None or abs(px - last_x) >= min_px or abs(py - last_y) >= min_px:
                out.append(px)
                out.append(py)
                last_x, last_y = px, py
        return out

    def _draw_feature(self, feat, view_bb, w, h, fill_col, stroke_col, lw=1.2,
                      pt_radius=3.5, min_px=0.8, is_active=False):
        fb = feat.bbox
        if not fb:
            return
        if fb[2] < view_bb[0] or fb[0] > view_bb[2] or fb[3] < view_bb[1] or fb[1] > view_bb[3]:
            return

        c = self.canvas
        px_span = max((fb[2] - fb[0]) * self.scale, (fb[3] - fb[1]) * self.scale)

        # Skip tiny sub-pixel background polygons/lines when zoomed far out
        if not is_active and feat.kind != "point" and px_span < 1.2:
            return

        if feat.kind == "point":
            for mx, my in feat.parts:
                px, py = self.to_screen(mx, my, w, h)
                if -20 <= px <= w + 20 and -20 <= py <= h + 20:
                    if is_active:
                        p = self.Theme.pal()
                        c.create_oval(px - 14, py - 14, px + 14, py + 14,
                                      outline=p["map_feature_halo"], width=1.5, dash=(3, 2))
                        c.create_line(px - 19, py, px - 9, py, fill=stroke_col, width=1.5)
                        c.create_line(px + 9, py, px + 19, py, fill=stroke_col, width=1.5)
                        c.create_line(px, py - 19, px, py - 9, fill=stroke_col, width=1.5)
                        c.create_line(px, py + 9, px, py + 19, fill=stroke_col, width=1.5)
                        c.create_oval(px - 6, py - 6, px + 6, py + 6,
                                      fill=stroke_col, outline=p["bg"], width=2)
                    else:
                        r = pt_radius
                        c.create_oval(px - r, py - r, px + r, py + r,
                                      fill=fill_col or stroke_col, outline=stroke_col)
            return

        if feat.kind == "line":
            p = self.Theme.pal()
            for line in feat.parts:
                coords = self._decimate_ring(line, w, h, min_px=min_px)
                if len(coords) >= 4:
                    if is_active:
                        c.create_line(*coords, fill=p["map_feature_halo"], width=lw + 4,
                                      capstyle="round", joinstyle="round")
                    c.create_line(*coords, fill=stroke_col, width=lw,
                                  capstyle="round", joinstyle="round")
                    if is_active and len(coords) <= 400:
                        for i in range(0, len(coords), 2):
                            vx_, vy_ = coords[i], coords[i + 1]
                            c.create_oval(vx_ - 2.5, vy_ - 2.5, vx_ + 2.5, vy_ + 2.5,
                                          fill=p["map_vertex"], outline=stroke_col)
            if is_active and px_span < 9:
                self._draw_tiny_pin(fb, w, h, stroke_col)
            return

        if feat.kind == "poly":
            p = self.Theme.pal()
            for rings in feat.parts:
                ext = self._decimate_ring(rings[0], w, h, min_px=min_px)
                if len(ext) < 6:
                    continue
                if fill_col:
                    if len(rings) == 1:
                        c.create_polygon(*ext, fill=fill_col, outline="")
                    else:
                        # Stitch interior holes with zero-width bridge seams
                        stitched = list(ext) + [ext[0], ext[1]]
                        for hole in rings[1:]:
                            hcoords = self._decimate_ring(hole, w, h, min_px=min_px)
                            if len(hcoords) >= 6:
                                stitched.extend(hcoords)
                                stitched.extend([hcoords[0], hcoords[1], ext[0], ext[1]])
                        c.create_polygon(*stitched, fill=fill_col, outline="")
                # Crisp ring outlines (exterior solid, interior holes slightly lighter/dashed)
                for idx, ring in enumerate(rings):
                    rc = ext if idx == 0 else self._decimate_ring(ring, w, h, min_px=min_px)
                    if len(rc) >= 4:
                        if rc[0] != rc[-2] or rc[1] != rc[-1]:
                            rc = rc + [rc[0], rc[1]]
                        if is_active and idx == 0:
                            c.create_line(*rc, fill=p["map_feature_halo"], width=lw + 3,
                                          joinstyle="round")
                        c.create_line(*rc, fill=stroke_col, width=lw,
                                      dash=(4, 2) if (is_active and idx > 0) else (),
                                      joinstyle="round")
            # Always show a locator beacon when an active polygon is zoomed out to a tiny speck
            if is_active and px_span < 9:
                self._draw_tiny_pin(fb, w, h, stroke_col)

    def _draw_tiny_pin(self, fb, w, h, stroke_col):
        cx, cy = self.to_screen(0.5 * (fb[0] + fb[2]), 0.5 * (fb[1] + fb[3]), w, h)
        p = self.Theme.pal()
        self.canvas.create_oval(cx - 12, cy - 12, cx + 12, cy + 12,
                                outline=p["map_feature_halo"], width=1.5, dash=(3, 2))
        self.canvas.create_oval(cx - 4.5, cy - 4.5, cx + 4.5, cy + 4.5,
                                fill=stroke_col, outline=p["bg"], width=1.5)

    def _draw_graticule(self, view_bb, w, h):
        p = self.Theme.pal()
        c = self.canvas
        span = view_bb[2] - view_bb[0]
        if self.coord_mode == "geo":
            step = 30
            for s in (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30):
                if span / s <= 7.5:
                    step = s
                    break
            lon_start = max(-180.0, math.floor(view_bb[0] / step) * step)
            lon_end = min(180.0, math.ceil(view_bb[2] / step) * step)
            lon = lon_start
            font_sm = (self.Theme.font_family, 8)
            while lon <= lon_end + 1e-9:
                px, _ = self.to_screen(lon, 0, w, h)
                if 0 <= px <= w:
                    c.create_line(px, 0, px, h, fill=p["map_grid"])
                    if 28 < px < w - 28:
                        ew = "E" if lon > 0 else ("W" if lon < 0 else "")
                        txt = f"{abs(lon):g}°{ew}"
                        c.create_text(px, h - 10, text=txt, fill=p["map_label"], font=font_sm)
                lon += step

            lat_min = max(-80.0, inv_merc_y(view_bb[1]))
            lat_max = min(80.0, inv_merc_y(view_bb[3]))
            lat = math.floor(lat_min / step) * step
            while lat <= lat_max + 1e-9:
                if -84 <= lat <= 84:
                    _, py = self.to_screen(0, merc_y(lat), w, h)
                    if 0 <= py <= h:
                        c.create_line(0, py, w, py, fill=p["map_grid"])
                        if 18 < py < h - 24:
                            ns = "N" if lat > 0 else ("S" if lat < 0 else "")
                            txt = f"{abs(lat):g}°{ns}"
                            c.create_text(6, py - 7, text=txt, anchor="w",
                                          fill=p["map_label"], font=font_sm)
                lat += step
        else:
            if span <= 0:
                return
            raw_step = span / 5.0
            mag = 10 ** math.floor(math.log10(max(raw_step, 1e-9)))
            step = mag * (5 if raw_step / mag >= 3.5 else (2 if raw_step / mag >= 1.6 else 1))
            x = math.floor(view_bb[0] / step) * step
            while x <= view_bb[2]:
                px, _ = self.to_screen(x, 0, w, h)
                c.create_line(px, 0, px, h, fill=p["map_grid"])
                x += step
            y = math.floor(view_bb[1] / step) * step
            while y <= view_bb[3]:
                _, py = self.to_screen(0, y, w, h)
                c.create_line(0, py, w, py, fill=p["map_grid"])
                y += step

    def _draw_labels(self, view_bb, w, h):
        p = self.Theme.pal()
        c = self.canvas
        lon_span = view_bb[2] - view_bb[0]
        candidates = []

        # World basemap labels (only in geographic mode)
        if self.coord_mode == "geo" and self.basemap_var.get():
            for lf in self._basemap_labels:
                mx, my = lf.parts[0]
                if not (view_bb[0] <= mx <= view_bb[2] and view_bb[1] <= my <= view_bb[3]):
                    continue
                rk = lf.rank
                if rk == 1 and lon_span < 50:
                    continue  # hide huge continent banner when zoomed in close
                if rk == 3 and lon_span > 110:
                    continue
                if rk >= 4 and lon_span > 32:
                    continue
                candidates.append((rk, mx, my, lf.label, lf.subkind))

        # Background layer labels when zoomed reasonably close
        for lyr in self.bg_layers:
            if not lyr.visible.get():
                continue
            for f in lyr.features:
                if not f.label or not f.bbox:
                    continue
                mx = 0.5 * (f.bbox[0] + f.bbox[2])
                my = 0.5 * (f.bbox[1] + f.bbox[3])
                if view_bb[0] <= mx <= view_bb[2] and view_bb[1] <= my <= view_bb[3]:
                    candidates.append((3, mx, my, f.label, "bg"))

        candidates.sort(key=lambda t: t[0])
        placed = []
        # Reserve box around active feature center so basemap text never obscures it
        if self.current_feature and self.current_feature.bbox:
            fb = self.current_feature.bbox
            ax, ay = self.to_screen(0.5 * (fb[0] + fb[2]), 0.5 * (fb[1] + fb[3]), w, h)
            placed.append((ax - 22, ay - 16, ax + 22, ay + 16))

        fam = self.Theme.font_family
        for rk, mx, my, text, subkind in candidates:
            px, py = self.to_screen(mx, my, w, h)
            if px < 24 or px > w - 24 or py < 16 or py > h - 22:
                continue
            if rk == 1:
                fnt = (fam, 9, "bold")
                col = p["map_label"]
                char_w, box_h = 6.8, 16
            elif rk == 2:
                fnt = (fam, 9, "bold")
                col = p["fg"] if lon_span < 65 else p["map_city"]
                char_w, box_h = 6.2, 15
            elif subkind == "city" or rk >= 4:
                fnt = (fam, 8)
                col = p["map_city"]
                char_w, box_h = 5.4, 14
            else:
                fnt = (fam, 8)
                col = p["map_label"]
                char_w, box_h = 5.6, 14

            half_w = 0.5 * len(text) * char_w + 6
            half_h = 0.5 * box_h + 3
            box = (px - half_w, py - half_h, px + half_w, py + half_h)
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3])
                   for b in placed):
                continue
            placed.append(box)
            if subkind == "city" or rk >= 4:
                c.create_oval(px - 2, py - 2, px + 2, py + 2,
                              fill=p["accent_bright"], outline="")
                c.create_text(px + 5, py - 1, text=text, anchor="w", fill=col, font=fnt)
            else:
                c.create_text(px, py, text=text, fill=col, font=fnt)
            if len(placed) >= 75:
                break

    def _draw_scale_bar(self, w, h):
        p = self.Theme.pal()
        c = self.canvas
        target_px = 90.0
        if self.coord_mode == "geo":
            lat = max(-80.0, min(80.0, inv_merc_y(self.vy)))
            meters_per_unit = (math.pi / 180.0) * EARTH_RADIUS_M * math.cos(math.radians(lat))
            meters = (target_px / max(self.scale, 1e-9)) * meters_per_unit
        else:
            meters_per_unit = 1.0
            meters = target_px / max(self.scale, 1e-9)

        if meters <= 0:
            return
        mag = 10 ** math.floor(math.log10(meters))
        nice = mag * (5 if meters / mag >= 3.5 else (2 if meters / mag >= 1.6 else 1))
        bar_px = max(24.0, min(160.0, (nice / meters_per_unit) * self.scale))

        if self.coord_mode == "geo":
            lbl = f"{nice / 1000:g} km" if nice >= 1000 else f"{nice:g} m"
        else:
            lbl = f"{nice:,.0f} units" if nice >= 10 else f"{nice:g} units"

        x0 = 14
        y0 = h - 26
        c.create_rectangle(x0 - 5, y0 - 15, x0 + bar_px + 8, y0 + 6,
                           fill=p["surface"], outline=p["border"])
        c.create_line(x0, y0, x0 + bar_px, y0, fill=p["fg"], width=2)
        c.create_line(x0, y0 - 4, x0, y0 + 2, fill=p["fg"], width=1.5)
        c.create_line(x0 + bar_px, y0 - 4, x0 + bar_px, y0 + 2, fill=p["fg"], width=1.5)
        c.create_text(x0 + 0.5 * bar_px, y0 - 8, text=lbl, fill=p["fg"],
                      font=(self.Theme.font_family, 8))

        # Subtle North indicator
        nx, ny = w - 22, 22
        c.create_oval(nx - 12, ny - 12, nx + 12, ny + 12,
                      fill=p["surface"], outline=p["border"])
        c.create_text(nx, ny, text="N▲", fill=p["accent_bright"],
                      font=(self.Theme.font_family, 8, "bold"))

    def redraw(self):
        c = self.canvas
        if not c.winfo_exists():
            return
        c.delete("all")
        w, h = self._canvas_size()
        p = self.Theme.pal()
        c.configure(bg=p["map_ocean"])

        if self.ds is not None and not self.ds.shape_type and not self.bg_layers:
            c.create_text(0.5 * w, 0.5 * h,
                          text="Non-spatial table — no Shape geometry to preview.\n"
                               "You can hide this panel or load a reference shapefile.",
                          fill=p["hint"], justify="center", font=(self.Theme.font_family, 10))
            return

        mx0, my1 = self.to_map(0, 0, w, h)
        mx1, my0 = self.to_map(w, h, w, h)
        view_bb = (min(mx0, mx1), min(my0, my1), max(mx0, mx1), max(my0, my1))

        # 1. Offline World Basemap polygons
        if self.coord_mode == "geo" and self.basemap_var.get():
            for lf in self._basemap_land:
                self._draw_feature(lf, view_bb, w, h,
                                   fill_col=p["map_land"], stroke_col=p["map_land_border"],
                                   lw=1.0, min_px=1.2)

        # 2. Graticule / grid
        self._draw_graticule(view_bb, w, h)

        # 3. Custom Background Layers (GDB feature classes / Shapefiles / GeoJSON)
        dark = self.Theme.dark
        for lyr in self.bg_layers:
            if not lyr.visible.get():
                continue
            stroke = BG_LAYER_COLORS[lyr.color_idx % len(BG_LAYER_COLORS)][0 if dark else 1]
            for f in lyr.features:
                self._draw_feature(f, view_bb, w, h,
                                   fill_col="" if f.kind != "point" else stroke,
                                   stroke_col=stroke, lw=1.2, pt_radius=2.8, min_px=1.0)

        # 4. Sibling context features from the active dataset
        if self.siblings_var.get() and self.sibling_features:
            cur_oid = self.current_feature.oid if self.current_feature else None
            for sf in self.sibling_features:
                if cur_oid is not None and sf.oid == cur_oid:
                    continue
                self._draw_feature(sf, view_bb, w, h,
                                   fill_col="" if sf.kind != "point" else p["map_sibling"],
                                   stroke_col=p["map_sibling"], lw=1.0, pt_radius=2.5, min_px=1.2)

        # 5. Labels (collision-avoided)
        if self.labels_var.get():
            self._draw_labels(view_bb, w, h)

        # 6. Active feature on top (electric blue highlight)
        if self.current_feature is not None:
            self._draw_feature(
                self.current_feature, view_bb, w, h,
                fill_col=p["map_feature_fill"],
                stroke_col=p["map_feature_stroke"],
                lw=2.4, min_px=0.4, is_active=True)
        elif self.ds is not None and self.ds.shape_type:
            c.create_rectangle(14, 14, 240, 40, fill=p["surface"], outline=p["border"])
            c.create_text(24, 27, anchor="w", text="Empty / NULL geometry on record",
                          fill=p["modified_fg"], font=(self.Theme.font_family, 9))

        # 7. Scale bar & north indicator
        self._draw_scale_bar(w, h)
