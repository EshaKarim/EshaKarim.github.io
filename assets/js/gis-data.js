/* ==========================================================================
   Esha Karim — Shared GIS Dictionary (Client-Side Port of learning.php),
   Global Journey Milestones (Port of map.js), & Appendix C Hazard Classifier
   ========================================================================== */
window.EK_DATA = (function () {
  "use strict";

  // 1. Complete Local GIS Dictionary — all 49 terms from learning.php + 15 modern enterprise GIS/BI terms
  const GIS_DICTIONARY = {
    "gis": { cat: "Core GIS", size: 5, def: "A Geographic Information System (GIS) is a system designed to capture, store, manipulate, analyze, manage, and present all types of geographical data." },
    "raster": { cat: "Data Models", size: 4, def: "Raster data is a model that represents spatial data as a grid of cells (pixels). Each cell holds a value representing continuous information such as temperature, elevation, slope, or land cover. Common formats include GeoTIFF and JPEG." },
    "vector": { cat: "Data Models", size: 4, def: "Vector data represents spatial features using points, lines (polylines), and polygons. Points mark discrete locations, lines capture linear networks (roads, rivers), and polygons represent bounded areas (parcels, dissemination blocks)." },
    "geocoding": { cat: "Spatial Analysis", size: 3, def: "Geocoding converts an address or place name into geographic coordinates (latitude and longitude). In Renewal Development's practicum, standardising irregular CRM addresses prior to geocoding ensured reliable property placement." },
    "projection": { cat: "Geodesy", size: 4, def: "A map projection represents the curved surface of the Earth on a flat 2D surface. Every projection balances distortion across area, shape, direction, or distance — e.g., BC Albers (EPSG:3005) preserves metric accuracy across British Columbia." },
    "lidar": { cat: "Remote Sensing", size: 3, def: "LiDAR (Light Detection and Ranging) uses pulsed laser light from airborne or terrestrial sensors to measure precise 3D distances to the Earth's surface, generating high-resolution elevation and canopy models." },
    "remote sensing": { cat: "Remote Sensing", size: 5, def: "Remote sensing is the science of obtaining information about objects or landscapes from a distance via satellite, aircraft, or RPAS sensors detecting reflected or emitted electromagnetic energy." },
    "attribute": { cat: "Data Models", size: 2, def: "In GIS, an attribute is non-spatial descriptive data associated with a geographic feature (e.g., Population, Hazard_Type, or DBUID), stored in relational attribute tables." },
    "shapefile": { cat: "Data Models", size: 2, def: "A shapefile (.shp) is a classic Esri vector format stored as a multi-file collection (.shp, .shx, .dbf, .prj) that must remain together in the same folder." },
    "dem": { cat: "Remote Sensing", size: 3, def: "A Digital Elevation Model (DEM) is a raster representation of bare-earth terrain elevation, widely used for slope analysis, hydrology, viewshed modelling, and 3D visualisation." },
    "sql": { cat: "Databases & BI", size: 4, def: "Structured Query Language (SQL) is the standard language for defining schemas (DDL), querying, filtering, and joining relational and spatial databases such as PostgreSQL/PostGIS." },
    "metadata": { cat: "Core GIS", size: 2, def: "Metadata is 'data about data' — documenting creator, lineage, coordinate reference system, accuracy, and field definitions so datasets remain trustworthy and auditable." },
    "gps": { cat: "Geodesy", size: 2, def: "The Global Positioning System (GPS) is a satellite-based navigation constellation providing geolocation and timing to receivers with unobstructed sightlines to four or more satellites." },
    "topology": { cat: "Spatial Analysis", size: 3, def: "Topology defines spatial connectivity and adjacency rules (e.g., polygons must not overlap; road segments must connect at nodes). In GIST 8125, continuous network topology solved disconnected street-name false positives." },
    "geomatics": { cat: "Core GIS", size: 2, def: "Geomatics is the integrated discipline of acquiring, modelling, analysing, and managing geographically referenced data across GIS, remote sensing, GPS, surveying, and cartography." },
    "python": { cat: "Automation", size: 4, def: "Python is the primary scripting language for GIS automation, ETL cleaning, and statistical analysis — powering ArcPy (ArcGIS Pro), PyQGIS (QGIS), Pandas, and ecological pipelines like AddaxAI." },
    "arcpy": { cat: "Automation", size: 4, def: "ArcPy is Esri's Python site package for programmatic geoprocessing, map automation (arcpy.mp), data access cursors (arcpy.da), and building reusable custom ArcGIS Pro script toolboxes (.atbx)." },
    "postgis": { cat: "Databases & BI", size: 4, def: "PostGIS is a spatial database extender for PostgreSQL that adds geometry/geography data types, spatial indexing (GiST), and hundreds of SQL spatial analysis functions." },
    "machine learning": { cat: "Automation", size: 3, def: "Machine Learning trains algorithms to identify patterns and generate predictions — applied in GIS for land-cover image classification, ecological acoustic/camera detection, and suitability modelling." },
    "vancouver": { cat: "Regional", size: 2, def: "Vancouver is a major coastal city in British Columbia's Lower Mainland, serving as the study region for the Vancouver Kingsway 2021 Census Dashboard, Climate Normals analysis, and Renewal Development practicum." },
    "database": { cat: "Databases & BI", size: 3, def: "A database is an organised collection of structured data. Spatial databases (PostgreSQL/PostGIS, Esri Enterprise Geodatabases) combine relational integrity with geographic indexing." },
    "json": { cat: "Web GIS", size: 2, def: "JavaScript Object Notation (JSON) is a lightweight, human-readable data-interchange format used by REST APIs, webhooks (Make.com/Zoho CRM), and GeoJSON web maps." },
    "api": { cat: "Web GIS", size: 3, def: "An Application Programming Interface (API) defines protocols enabling software systems to exchange data — such as Nominatim geocoding, Overpass Turbo OSM extraction, and Zoho CRM V7 REST webhooks." },
    "cartography": { cat: "Core GIS", size: 5, def: "Cartography is the art, science, and engineering of mapmaking — balancing symbology, visual hierarchy, projection choice, typography, and clarity for decision-making." },
    "photogrammetry": { cat: "Remote Sensing", size: 2, def: "Photogrammetry extracts precise 3D measurements, orthomosaics, and surface models from overlapping aerial, satellite, or drone (RPAS) photography." },
    "javascript": { cat: "Web GIS", size: 3, def: "JavaScript is the core language of interactive web mapping, driving libraries like Leaflet, Chart.js, and client-side geospatial calculators without requiring server-side PHP." },
    "leaflet": { cat: "Web GIS", size: 4, def: "Leaflet is a leading lightweight open-source JavaScript library for interactive web maps — powering the census choropleth, distance calculator, climate map, and WMS explorer in this portfolio." },
    "html": { cat: "Web GIS", size: 1, def: "HyperText Markup Language (HTML) provides the semantic document structure for web applications and web-based GIS portals." },
    "css": { cat: "Web GIS", size: 1, def: "Cascading Style Sheets (CSS) controls typography, layout grids, responsive breakpoints, theme variables, and print formatting for web pages." },
    "geospatial": { cat: "Core GIS", size: 3, def: "Geospatial refers to data or analytics anchored to a physical location on, above, or beneath the Earth's surface." },
    "kriging": { cat: "Spatial Analysis", size: 2, def: "Kriging is an advanced geostatistical interpolation method using spatial autocorrelation (variograms) to predict values at unmeasured locations alongside prediction uncertainty." },
    "interpolation": { cat: "Spatial Analysis", size: 4, def: "Spatial interpolation estimates continuous surfaces (like temperature or elevation) from discrete sample stations using methods such as IDW, Spline, or Kriging." },
    "buffer": { cat: "Spatial Analysis", size: 3, def: "A buffer generates a polygon zone at a specified distance around points, lines, or polygons — essential for restricted land-use setbacks, clearance zones, and proximity screening." },
    "symbology": { cat: "Core GIS", size: 2, def: "Symbology applies colour ramps, line weights, icons, and classification breaks to communicate geographic distributions clearly and accurately." },
    "qgis": { cat: "Core GIS", size: 3, def: "QGIS is a free, open-source cross-platform desktop GIS supporting vector/raster editing, PostGIS connectivity, PyQGIS scripting, and WMS/WFS publishing." },
    "arcgis": { cat: "Core GIS", size: 4, def: "ArcGIS (ArcGIS Pro, ArcGIS Online, ArcGIS Enterprise) is Esri's enterprise geospatial platform for desktop analysis, cloud web maps, Field Maps data capture, and custom .atbx toolboxes." },
    "geojson": { cat: "Web GIS", size: 3, def: "GeoJSON is an open JSON-based standard for encoding vector geometries (Point, LineString, Polygon) and their properties for seamless browser rendering." },
    "ai": { cat: "Automation", size: 5, def: "Artificial Intelligence (AI) encompasses machine learning and automated pattern recognition applied in GIS for imagery feature extraction, ecological survey classification (AddaxAI, Perch 2.0), and routing intelligence." },
    "artificial intelligence": { cat: "Automation", size: 2, def: "See AI — applying machine learning, deep learning, and automated classification models to geospatial imagery, sensor streams, and decision-support pipelines." },
    "wms": { cat: "Web GIS", size: 3, def: "Web Map Service (WMS) is an Open Geospatial Consortium (OGC) standard for serving dynamically rendered georeferenced map images (PNG/JPEG) over HTTP." },
    "wfs": { cat: "Web GIS", size: 2, def: "Web Feature Service (WFS) is an OGC protocol serving actual vector geometry and attribute records over HTTP so clients can query, style, and analyse features directly." },
    "cloud computing": { cat: "Databases & BI", size: 2, def: "Cloud computing delivers scalable compute and database infrastructure on demand — e.g., hosting a PostgreSQL MVP database on Oracle Cloud Infrastructure or mapping in ArcGIS Online." },
    "data science": { cat: "Databases & BI", size: 4, def: "Data Science combines statistics, programming, and domain expertise to extract insights and predictive models. Spatial Data Science adds location, topology, and neighbourhood context." },
    "blockchain": { cat: "Core GIS", size: 1, def: "A decentralised, immutable ledger occasionally explored in geomatics for transparent cadastral land records and geospatial supply-chain provenance." },
    "datum": { cat: "Geodesy", size: 3, def: "A geodetic datum defines the reference ellipsoid and origin anchoring coordinates to the Earth — such as NAD83 (CSRS) for Canadian mapping and WGS84 for GPS/web maps." },
    "ellipsoid": { cat: "Geodesy", size: 1, def: "A mathematically smooth 3D oblate spheroid approximating Earth's shape (flattened at the poles), forming the geometric foundation of a geodetic datum." },
    "tin": { cat: "Data Models", size: 2, def: "A Triangulated Irregular Network (TIN) models 3D terrain surfaces using connected non-overlapping triangles derived from elevation sample points." },
    "urban planning": { cat: "Regional", size: 2, def: "Urban planning guides land-use zoning, transit corridors, and housing policy using GIS demographic density, parcel suitability, and infrastructure analyses." },
    "forestry": { cat: "Regional", size: 2, def: "Forestry applies GIS and remote sensing to inventory timber stands, plan sustainable harvest blocks, monitor canopy health, and assess wildfire risk." },
    "geology": { cat: "Regional", size: 1, def: "Geology uses GIS for lithological mapping, subsurface modelling, terrain stability, and natural resource exploration." },
    "climate change": { cat: "Regional", size: 2, def: "GIS and long-term meteorological normals track climate shifts, sea-level rise, glacier retreat, and urban heat/precipitation patterns." },
    "sustainability": { cat: "Regional", size: 3, def: "Sustainability balances environmental stewardship with development — exemplified by circular-economy home rescue (Renewal Development) and Species at Risk habitat protection." },
    "photosynthesis": { cat: "Remote Sensing", size: 1, def: "Biological conversion of light into chemical energy by vegetation; monitored in GIS via spectral remote-sensing indices such as NDVI." },
    "mcda": { cat: "Spatial Analysis", size: 4, def: "Multi-Criteria Decision Analysis (MCDA) evaluates and weights multiple spatial layers (zoning, slope, road access, critical habitat buffers) to rank parcel suitability objectively." },
    "ssot": { cat: "Databases & BI", size: 3, def: "Single Source of Truth (SSOT) is an architecture principle ensuring every team queries one authoritative, normalised central database (e.g., PostgreSQL) instead of fragmented spreadsheets." },
    "erd": { cat: "Databases & BI", size: 3, def: "An Entity-Relationship Diagram (ERD) maps database tables, primary/foreign keys, and cardinalities (including many-to-many link tables) prior to writing SQL DDL." },
    "etl": { cat: "Automation", size: 4, def: "Extract, Transform, Load (ETL) pipelines pull raw records from disparate sources (DataBC, Field Maps, Zoho CRM), clean/standardise schemas via Python or Safe FME, and load them into production databases." },
    "fme": { cat: "Automation", size: 3, def: "Safe Software FME (Feature Manipulation Engine) is a leading spatial ETL platform for automated format translation, CAD-to-GIS conversion, coordinate reprojection, and attribute QA/QC." },
    "databc": { cat: "Regional", size: 3, def: "DataBC is the Government of British Columbia's authoritative open geospatial data catalogue, providing the Digital Road Atlas (DRA), administrative boundaries, and environmental layers." },
    "webhook": { cat: "Web GIS", size: 3, def: "A webhook is an event-driven HTTP callback (JSON payload) triggered automatically when data changes — e.g., pushing an ArcPy 'Clear' hazard status to Make.com to update a Zoho CRM deal." },
    "epsg:3005": { cat: "Geodesy", size: 3, def: "NAD83 / BC Albers (EPSG:3005) is British Columbia's standard projected coordinate system in metres, ensuring distortion-free distance and proximity measurements province-wide." },
    "ocap": { cat: "Core GIS", size: 2, def: "OCAP® (Ownership, Control, Access, and Possession) establishes how First Nations data and information are collected, protected, used, and shared with Indigenous data sovereignty." },
    "rpas": { cat: "Remote Sensing", size: 2, def: "Remotely Piloted Aircraft Systems (drones) regulated by Transport Canada, used in geomatics for high-resolution photogrammetry, site inspections, and orthomosaic mapping." }
  };

  // 2. Global Journey Milestones (upgraded from mapgallery.html + map.js)
  const JOURNEY_STOPS = [
    {
      id: "dhaka",
      region: "origin",
      name: "Dhaka, Bangladesh",
      tag: "Origin · Finance & BI Leadership",
      years: "2007 – 2020",
      coords: [23.7771, 90.3994],
      color: "#10b981",
      highlights: [
        "BBA & MBA in Finance — Institute of Business Administration (IBA), University of Dhaka",
        "Eastern Bank Limited (9 Years): MTO → Associate Relationship Manager → Team Lead, BI & MIS (Senior Associate Manager)",
        "Directed corporate banking analytics teams, MIS relational databases & executive KPI dashboards"
      ]
    },
    {
      id: "delhi",
      region: "origin",
      name: "New Delhi / Gurgaon, India",
      tag: "International Research Internship",
      years: "Oct – Nov 2010",
      coords: [28.4595, 77.0266],
      color: "#14b8a6",
      highlights: [
        "Research Intern — Reebok India & Grameen Creative Lab Joint Social Business Project",
        "Executed primary field surveys, focus groups, interviews, and quantitative/qualitative reporting"
      ]
    },
    {
      id: "stockholm",
      region: "europe",
      name: "Stockholm, Sweden",
      tag: "European Graduate Studies · Swedish Institute Scholar",
      years: "2014 – 2016",
      coords: [59.3652, 18.0550],
      color: "#38bdf8",
      highlights: [
        "MSc in Management (Operations Management & Control, 120 ECTS) — Stockholm University",
        "Awarded the prestigious Swedish Institute Study Scholarship (2014)",
        "Master's Dissertation & top grades in Qualitative Research [A] and Financial Analysis [B]"
      ]
    },
    {
      id: "warsaw",
      region: "europe",
      name: "Warsaw, Poland",
      tag: "Erasmus Exchange · Big Data & Risk",
      years: "2015",
      coords: [52.2089, 21.0086],
      color: "#818cf8",
      highlights: [
        "Warsaw School of Economics (SGH) — 35.5 ECTS credited graduate exchange",
        "Awarded Erasmus Study Scholarship (2015)",
        "Studied Big Data, Financial Engineering, Corporate Financial Risk Management & Logistics"
      ]
    },
    {
      id: "vancouver",
      region: "habitat",
      name: "Burnaby & Vancouver, BC, Canada",
      tag: "Habitat · BCIT GIS & Practicum",
      years: "2022 – Present",
      coords: [49.2500, -123.0014],
      color: "#00f2ff",
      highlights: [
        "BTech in GIS Candidate — BCIT Burnaby (66 Credits, 78% GPA; Spatial Analysis 91%)",
        "GIS & Planning Practicum — Renewal Development (Vancouver): PostgreSQL MVP & ArcPy Hazard Pipeline",
        "Financial Services Representative — TD Canada Trust (2022–2025); 3 Google Data & BI Certificates (2026)"
      ]
    },
    {
      id: "chilliwack",
      region: "habitat",
      name: "Chilliwack, BC, Canada",
      tag: "Current Role · Federal Environment GIS",
      years: "Jun 2026 – Present",
      coords: [49.1579, -121.9514],
      color: "#f59e0b",
      highlights: [
        "GIS Specialist / Student, Environment Team — Department of National Defence (CFB Suffield Detachment)",
        "Enterprise geodatabases, Species at Risk (SAR) critical habitat MCDA & Python/AddaxAI/Perch 2.0 ETL pipelines"
      ]
    }
  ];

  // 3. Appendix C ArcPy Hazard Classifier ported faithfully to JavaScript for interactive demo
  const HAZARD_DOMAINS = [
    "Barrier_Center", "Barrier_Side", "Bollard", "Bridge", "Chokepoint", "Gate", "Guy_Wire",
    "Low_Volt_Wire", "Max_Rd_Width", "Max_Width", "Max_Measure", "Max_Height", "Other",
    "Overpass", "Power_Line", "Power_Pole", "Railing", "Roundabout", "Skytrain", "Sound_Barrier",
    "Street_Light", "Telecom_Bell", "Telecom_Telus", "Telecom", "Trolley", "Traffic_Light",
    "Tree_Overhang", "Tree_NoOverhang", "Tunnel", "Wall", "Wire_Low", "Wire_Mid", "Wire_High",
    "Wire", "Fence"
  ];

  function classifyHazard(description, heightFt, heightIn, origHazard) {
    const cleanOrig = (origHazard || "").trim();
    if (cleanOrig && HAZARD_DOMAINS.includes(cleanOrig)) {
      return { domain: cleanOrig, rule: "Preserved valid existing coded domain from Hazard_Type", severity: getHazardSeverity(cleanOrig) };
    }
    const desc = String(description || "").toLowerCase().trim();
    if (!desc || desc === "nan") {
      return { domain: "Other", rule: "Empty or NaN description fallback", severity: "Low" };
    }

    let domain = "Other";
    let rule = "Default fallback ('Other')";

    if (desc.includes("skytrain") || desc.includes("skybridge")) {
      domain = "Skytrain"; rule = "Matched transit guideway keyword ('skytrain' / 'skybridge')";
    } else if (desc.includes("tunnel")) {
      domain = "Tunnel"; rule = "Matched structural clearance keyword ('tunnel')";
    } else if (desc.includes("overpass")) {
      domain = "Overpass"; rule = "Matched overhead clearance keyword ('overpass')";
    } else if (desc.includes("bridge")) {
      domain = "Bridge"; rule = "Matched load/width constraint keyword ('bridge')";
    } else if (desc.includes("roundabout") || desc.includes("rotary")) {
      domain = "Roundabout"; rule = "Matched turning-radius keyword ('roundabout' / 'rotary')";
    } else if (desc.includes("sound barrier")) {
      domain = "Sound_Barrier"; rule = "Matched corridor edge keyword ('sound barrier')";
    } else if (desc.includes("chokepoint") || desc.includes("traffic island")) {
      domain = "Chokepoint"; rule = "Matched lateral constriction keyword ('chokepoint' / 'traffic island')";
    } else if (desc.includes("light") || desc.includes("lamp")) {
      domain = (desc.includes("traffic") || desc.includes("signal")) ? "Traffic_Light" : "Street_Light";
      rule = domain === "Traffic_Light" ? "Matched lighting + signal context → Traffic_Light" : "Matched lighting keyword → Street_Light";
    } else if (desc.includes("trolley")) {
      domain = "Trolley"; rule = "Matched transit overhead catenary keyword ('trolley')";
    } else if (/\bgate\b/.test(desc)) {
      domain = "Gate"; rule = "Matched word-boundary regex /\\bgate\\b/";
    } else if (["power line", "high tension", "high voltage"].some((k) => desc.includes(k))) {
      domain = "Power_Line"; rule = "Matched high-voltage utility line keyword";
    } else if (desc.includes("bollard") || desc.includes("pylon")) {
      domain = "Bollard"; rule = "Matched roadside obstruction ('bollard' / 'pylon')";
    } else if (desc.includes("tree") || desc.includes("vegetation")) {
      domain = ["trim", "overhang", "branch"].some((k) => desc.includes(k)) ? "Tree_Overhang" : "Tree_NoOverhang";
      rule = domain === "Tree_Overhang" ? "Matched vegetation + overhang/branch context" : "Matched vegetation without overhang indicator";
    } else if (desc.includes("telecom") || desc.includes("fiber")) {
      if (desc.includes("bell")) { domain = "Telecom_Bell"; rule = "Matched telecom utility carrier (Bell)"; }
      else if (desc.includes("telus")) { domain = "Telecom_Telus"; rule = "Matched telecom utility carrier (Telus)"; }
      else { domain = "Telecom"; rule = "Matched generic telecom/fiber line"; }
    } else if (desc.includes("guy wire") || desc.includes("guide wire")) {
      domain = "Guy_Wire"; rule = "Matched support cable ('guy wire' / 'guide wire')";
    } else if (desc.includes("low volt")) {
      domain = "Low_Volt_Wire"; rule = "Matched utility voltage descriptor ('low volt')";
    } else if (desc.includes("wire") || desc.includes("cable")) {
      domain = "Wire";
      rule = "Matched overhead wire/cable keyword";
      const ft = parseFloat(heightFt);
      const inc = parseFloat(heightIn) || 0;
      if (!isNaN(ft)) {
        const totalFt = ft + inc / 12.0;
        if (totalFt <= 15) { domain = "Wire_Low"; rule = `Wire height ${totalFt.toFixed(2)} ft (≤ 15 ft threshold) → Wire_Low`; }
        else if (totalFt <= 30) { domain = "Wire_Mid"; rule = `Wire height ${totalFt.toFixed(2)} ft (15–30 ft band) → Wire_Mid`; }
        else { domain = "Wire_High"; rule = `Wire height ${totalFt.toFixed(2)} ft (> 30 ft band) → Wire_High`; }
      }
    } else if (desc.includes("pole")) {
      domain = "Power_Pole"; rule = "Matched roadside utility structure ('pole')";
    } else if (desc.includes("k rail")) {
      domain = "Railing"; rule = "Matched concrete jersey/k-rail barrier";
    } else if (desc.includes("fence")) {
      domain = "Fence"; rule = "Matched corridor boundary ('fence')";
    } else if (desc.includes("wall") && !desc.includes("barrier")) {
      domain = "Wall"; rule = "Matched retaining/corridor wall (excluding barrier)";
    } else if (desc.includes("barrier") || desc.includes("median")) {
      domain = (desc.includes("center") || desc.includes("median")) ? "Barrier_Center" : "Barrier_Side";
      rule = `Matched barrier geometry → ${domain}`;
    } else if (["width", "curb", "clearance"].some((k) => desc.includes(k))) {
      domain = (desc.includes("road") || desc.includes("lane")) ? "Max_Rd_Width" : "Max_Width";
      rule = `Matched geometric width constraint → ${domain}`;
    } else if (/(\d+\.?\d*\s*(ft|m|feet|meters|inch|in\b))/.test(desc)) {
      domain = desc.includes("height") ? "Max_Height" : "Max_Measure";
      rule = `Matched numeric measurement regex → ${domain}`;
    }

    return { domain, rule, severity: getHazardSeverity(domain) };
  }

  function getHazardSeverity(domain) {
    const critical = ["Skytrain", "Tunnel", "Overpass", "Bridge", "Power_Line", "Trolley", "Wire_Low", "Chokepoint", "Max_Height", "Max_Rd_Width"];
    const moderate = ["Roundabout", "Traffic_Light", "Tree_Overhang", "Wire_Mid", "Low_Volt_Wire", "Telecom", "Telecom_Bell", "Telecom_Telus", "Barrier_Center", "Power_Pole", "Gate"];
    if (critical.includes(domain)) return "Critical Blocker";
    if (moderate.includes(domain)) return "Operational Review";
    return "Standard Constraint";
  }

  const CARTO_API_KEY = "cb1_4moj_1_cca547bd1689263569db0d20";
  const MAP_STYLES = {
    cartoKey: CARTO_API_KEY,
    voyagerGlStyle: `https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json?key=${CARTO_API_KEY}`,
    voyagerRaster: `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png?key=${CARTO_API_KEY}`,
    darkMatterRaster: `https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key=${CARTO_API_KEY}`,
    positronRaster: `https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key=${CARTO_API_KEY}`,
    osmFallback: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    esriFallback: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
  };

  // Embedded fallback for ECCC Climate Normals so Tab 3 also works over local file:// protocol
  const CLIMATE_NORMALS = {
    meta: {
      source: "Environment and Climate Change Canada — Canadian Climate Normals",
      region: "Metro Vancouver, British Columbia",
      months: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    },
    stations: [
      {
        id: "1108447", name: "Vancouver International Airport (YVR)", lat: 49.1939, lng: -123.1844, elevation_m: 4.3,
        precip_mm: [168.4, 104.6, 113.9, 88.5, 65.0, 53.8, 35.6, 36.7, 50.9, 120.8, 188.9, 161.9],
        max_temp_c: [6.9, 8.2, 10.3, 13.2, 16.7, 19.6, 22.2, 22.2, 18.9, 13.5, 9.2, 6.3],
        mean_temp_c: [4.1, 4.9, 6.9, 9.4, 12.8, 15.7, 18.0, 18.0, 14.9, 10.3, 6.3, 3.6],
        min_temp_c: [1.4, 1.6, 3.4, 5.6, 8.8, 11.7, 13.7, 13.8, 10.8, 7.0, 3.5, 0.8]
      },
      {
        id: "1108446", name: "Vancouver Harbour CS", lat: 49.2953, lng: -123.1219, elevation_m: 2.5,
        precip_mm: [205.2, 133.4, 148.6, 111.5, 83.2, 67.4, 44.8, 46.9, 68.1, 154.0, 238.5, 201.7],
        max_temp_c: [7.2, 8.6, 10.7, 13.7, 17.2, 20.1, 22.8, 22.7, 19.3, 13.8, 9.5, 6.7],
        mean_temp_c: [4.8, 5.7, 7.5, 10.1, 13.4, 16.3, 18.7, 18.7, 15.6, 11.0, 7.0, 4.4],
        min_temp_c: [2.4, 2.8, 4.3, 6.5, 9.6, 12.4, 14.6, 14.7, 11.9, 8.2, 4.6, 2.1]
      },
      {
        id: "1101158", name: "Burnaby Simon Fraser University", lat: 49.2781, lng: -122.9199, elevation_m: 365.0,
        precip_mm: [280.9, 178.4, 194.2, 149.1, 112.4, 92.6, 58.2, 60.5, 91.8, 211.3, 314.8, 267.4],
        max_temp_c: [5.1, 6.6, 9.0, 12.1, 15.8, 18.7, 21.6, 21.5, 17.9, 12.0, 7.4, 4.6],
        mean_temp_c: [2.7, 3.8, 5.7, 8.4, 11.8, 14.6, 17.2, 17.2, 14.2, 9.2, 5.0, 2.3],
        min_temp_c: [0.3, 1.0, 2.4, 4.7, 7.8, 10.5, 12.8, 12.9, 10.5, 6.4, 2.6, 0.0]
      }
    ]
  };

  function createTileLayer(L, url, opts) {
    const baseOpts = url.includes("{s}") ? { crossOrigin: true, subdomains: "abcd" } : { crossOrigin: true };
    const layer = L.tileLayer(url, Object.assign(baseOpts, opts));
    let swapped = false;
    layer.on("tileerror", () => {
      if (swapped) return;
      swapped = true;
      layer.setUrl(url === MAP_STYLES.voyagerRaster ? MAP_STYLES.esriFallback : MAP_STYLES.voyagerRaster);
    });
    return layer;
  }

  return { GIS_DICTIONARY, JOURNEY_STOPS, HAZARD_DOMAINS, classifyHazard, MAP_STYLES, CLIMATE_NORMALS, createTileLayer };
})();
