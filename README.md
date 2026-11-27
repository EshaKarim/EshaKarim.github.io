# Esha Karim — Geospatial Research, GIS & Data Science Portfolio

Source repository for [**EshaKarim.github.io**](https://eshakarim.github.io) — the multi-page academic & applied portfolio, graduate theses archive, BCIT GIST 8125 Final Report, custom ArcGIS Pro toolboxes, and interactive Web GIS Lab of **Esha Karim** (BTech GIS Candidate, ECCE Student Associate, MSc, MBA, BBA).

Engineered to be **100% static and GitHub Pages compatible** (zero PHP, zero build step required). Every legacy server-side PHP feature from earlier BCIT coursework (`distance.php`, `learning.php`, `contact.php`) has been re-engineered cleanly in client-side JavaScript.

---

## Site Map & Features

| Page | Purpose & Highlights |
| --- | --- |
| [**`index.html`**](./index.html) | Scholarly & applied overview, animated topographic contour hero, quick Academic CV download & vCard, three research tracks, university logo pedigree ribbon, flagship theses/tools cards, interactive Origin → Europe → Habitat preview map, and verified credentials. |
| [**`research.html`**](./research.html) | Dedicated **Research, Theses & Fall 2027 MSc Profile**: Research Overview, **4 Core Research Pillars** (*Multi-Hazard & Wildfire Modelling*, *Geospatial Data Science, MCDA & Workflow Automation*, *Computational Ecology, Bioacoustics & Conservation GIS*, *Resilient Infrastructure, Urban Spatial Analytics & Environmental Governance*), Research Methods strip, full archived PDFs + inline viewers for the 2016 Stockholm MSc Thesis (65 pp.) and 2017 IBA MBA Report (40 pp.), 2026 applied studies, talks, fellowships, and Fall 2027 MSc supervision callout. |
| [**`experience.html`**](./experience.html) | 5-domain Research & Technical Competency Matrix, Chart.js cross-disciplinary radar profile, filterable Software & Bioacoustics Stack (ArcGIS, Python, R `wildrtrax`, Google Perch, AddaxAI, Chirpity, Gretl, SPSS, PostGIS, FME), and filterable 9-role Research & Industry timeline. |
| [**`capstone.html`**](./capstone.html) | Complete interactive showcase of the **BCIT GIST 8125 Final Report** (*Designing a Prototype Relational Database and Spatial Hazard Pipeline for House Relocation Workflows*, Renewal Development, May 17, 2026): dual-stream architecture diagram, **live browser-run ArcPy 35-domain Hazard Classifier Simulator**, topological false-positive comparison diagram, full structured chapters, Appendix C Python code, and embedded/downloadable 23-page PDF. |
| [**`toolbox.html`**](./toolbox.html) | Featured showcase & download for the standalone **Attribute Editor for ArcGIS Pro** (`tools/Attribute_Editor.zip` — Python/ArcPy/Tkinter desktop QA/QC app + `.pyt` Pro launcher + interactive browser validator demo) AND **`ArcGIS_Script_Tools.atbx`** (`SearchAndExtract`, `OSMDownloader`, `BasemapLoader`, `BatchConvertPytToAtbx`, `StringSearcher`). |
| [**`gis-lab.html`**](./gis-lab.html) | Six live, zero-PHP Web GIS applications: **(1)** Vancouver Kingsway 2021 Census Dashboard (674 real dissemination blocks, altitude control, synchronized Chart.js bar/donut & cross-filtering frequency table); **(2)** Geodesic Distance Calculator (Haversine arcs, Nominatim geocoding, `localStorage` history & CSV export); **(3)** Vancouver Climate Normals Dashboard (3 ECCC stations + dual-axis climograph); **(4)** Origin & Habitat World Journey Map; **(5)** Multi-Layer GeoBC OpenMaps WMS Explorer; **(6)** 63-term GIS Dictionary & Word Cloud with live Free Dictionary API fallback. |
| [**`education.html`**](./education.html) | 4 WES-evaluated degrees with university logo badges and expandable official transcripts (BCIT BTech GIS, Stockholm University MSc + SGH Warsaw exchange, IBA MBA & BBA), direct thesis PDF links, official BCIT course outline links, 4 Esri MOOCs, 3 Google Professional Certificates (Aug 2026), Transport Canada RPAS, Canadian Red Cross First Aid/CPR, CSI CSC, and European merit fellowships. |
| [**`resume.html`**](./resume.html) | Web-formatted **Full Academic CV** & **Concise Industry Résumé** toggle with direct download for the official 3-page PDF (`docs/Esha_Karim_Academic_CV.pdf`) and clean browser **Print / Save as PDF** styling. |
| [**`contact.html`**](./contact.html) | No-PHP static contact page welcoming graduate supervision, research collaborations, and applied GIS/data roles — with quick subject presets, direct `mailto:` composer, downloadable `.vcf` vCard, and browser-stored local inquiry log with CSV export. |
| [**`404.html`**](./404.html) | Custom GitHub Pages 404 fallback matching the site theme. |

---

## Repository Structure

```text
EshaKarim.github.io/
├── index.html                                           # Home & scholarly/applied overview
├── research.html                                        # Research interests, graduate theses, reports & talks
├── experience.html                                      # 9-role research/industry timeline & software stack
├── capstone.html                                        # BCIT GIST 8125 Final Report + live ArcPy simulator
├── toolbox.html                                         # Attribute Editor + 5-tool ArcGIS Pro toolbox
├── gis-lab.html                                         # 6 interactive zero-PHP Web GIS apps & dashboards
├── education.html                                       # 4 degrees, university logos, transcripts & certs
├── resume.html                                          # Web Academic CV & Concise Résumé (+ PDF link)
├── contact.html                                         # No-PHP contact composer, vCard & local CSV log
├── 404.html                                             # Custom GitHub Pages 404 page
├── ArcGIS_Script_Tools.atbx                             # Downloadable 5-tool ArcGIS Pro toolbox
├── assets/
│   ├── css/main.css                                     # Shared responsive design system (Auto/Light/Dark)
│   ├── img/
│   │   ├── favicon.svg                                  # Custom SVG geospatial compass/contour titlebar icon
│   │   └── logos/
│   │       ├── bcit.png                                 # BCIT institutional logo
│   │       ├── stockholm-university.png                 # Stockholm University crest
│   │       └── iba-dhaka.png                            # IBA, University of Dhaka logo
│   └── js/
│       ├── app.js                                       # Shared navbar, footer, theme, Ctrl+K, topo canvas
│       ├── gis-data.js                                  # 63-term dictionary, CARTO styles, journey & rules
│       └── gis-lab.js                                   # Controller for all 6 Web GIS Lab applications
├── data/
│   ├── vancouver_kingsway_polygons.js                   # 674 Vancouver Kingsway MultiPolygon blocks (JS bundle)
│   ├── vancouver_kingsway_census2021.geojson            # 674 Vancouver Kingsway MultiPolygon blocks (GeoJSON)
│   ├── vancouver_kingsway_census2021.json               # 674 Statistics Canada 2021 Census attributes (JSON)
│   ├── vancouver_kingsway_census2021.csv                # 674 Statistics Canada 2021 Census blocks (CSV)
│   └── vancouver_climate_normals.json                   # ECCC climate normals (YVR, Harbour, Burnaby SFU)
├── docs/
│   ├── Esha_Karim_Academic_CV.pdf                       # Official 3-page Academic CV (2026)
│   ├── Karim_2016_MSc_Thesis_Stockholm_University.pdf   # 65-page MSc Dissertation (Stockholm Univ., 2016)
│   ├── Karim_2017_MBA_Report_Credit_Risk_Prediction.pdf # 40-page MBA Research Report (IBA Dhaka, 2017)
│   └── GIST8125_Final_Report_Renewal_Development.pdf    # 23-page BCIT GIST 8125 Capstone Report (2026)
├── tools/
│   ├── Attribute_Editor.zip                             # Cleaned distributable bundle (24 KB)
│   └── Attribute_Editor/
│       ├── attribute_editor.py                          # Standalone Python/ArcPy/Tkinter attribute editor
│       ├── AttributeEditor.pyt                          # ArcGIS Pro Python Toolbox launcher
│       ├── Launch_Attribute_Editor.bat                  # Auto-detecting Windows propy.bat launcher
│       └── README.md                                    # Tool documentation & keyboard shortcuts
└── README.md
```

---

## Deploying to GitHub Pages (`main` branch)

Because Git on Windows is case-insensitive and an older uppercase `Index.html` entry may exist in the Git index alongside `index.html`, run these commands once before pushing so GitHub Pages (Linux) cleanly serves `index.html`:

```bash
git rm --cached Index.html
git add .
git commit -m "Add research hub, academic CV & graduate theses; restore original palette"
git push origin main
```

---

## Contact

* **Name:** Esha Karim (BTech GIS Candidate, ECCE Student Associate, MSc, MBA, BBA)
* **Location:** Maple Ridge, BC, Canada
* **Phone:** (236) 971-0731
* **Email:** [ekarim4@my.bcit.ca](mailto:ekarim4@my.bcit.ca)
* **LinkedIn:** [linkedin.com/in/eshakarim](https://www.linkedin.com/in/eshakarim)
* **GitHub:** [github.com/EshaKarim](https://github.com/EshaKarim)
