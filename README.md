# Esha Karim — GIS, Data Analytics & Business Intelligence Portfolio

Source repository for [**EshaKarim.github.io**](https://eshakarim.github.io) — the multi-page interactive résumé, BCIT GIST 8125 Capstone Final Report, custom ArcGIS Pro toolbox, and Web GIS Lab of **Esha Karim** (BTech GIS Candidate, MSc, MBA, BBA).

Engineered to be **100% static and GitHub Pages compatible** (zero PHP, zero build step required). Every legacy server-side PHP feature from earlier BCIT coursework (`distance.php`, `learning.php`, `contact.php`) has been re-engineered cleanly in client-side JavaScript.

---

## Site Map & Features

| Page | Purpose & Highlights |
| --- | --- |
| [**`index.html`**](./index.html) | Executive overview, animated topographic contour hero, quick contact & vCard download, 3 practice pillars, interactive Origin → Europe → Habitat preview map, flagship project cards, and verified Google credentials. |
| [**`experience.html`**](./experience.html) | 5-domain Core Competency Matrix, Chart.js cross-disciplinary radar profile, filterable Software & Tech Stack, and filterable 7-role career timeline (DND Environment Team, Renewal Development Practicum, TD Canada Trust, Eastern Bank Limited ×3, Reebok India). |
| [**`capstone.html`**](./capstone.html) | Complete interactive showcase of the **BCIT GIST 8125 Final Report** (*Designing a Prototype Relational Database and Spatial Hazard Pipeline for House Relocation Workflows*, Renewal Development, May 17, 2026): dual-stream architecture diagram, **live browser-run ArcPy 35-domain Hazard Classifier Simulator**, topological false-positive comparison diagram, full structured chapters, Appendix C Python code, and embedded/downloadable 23-page PDF. |
| [**`toolbox.html`**](./toolbox.html) | Featured showcase & download for the standalone **Attribute Editor for ArcGIS Pro** (`tools/Attribute_Editor.zip` — Python/ArcPy/Tkinter desktop QA/QC app + `.pyt` Pro launcher + interactive browser validator demo) AND **`ArcGIS_Script_Tools.atbx`** (`SearchAndExtract`, `OSMDownloader`, `BasemapLoader`, `BatchConvertPytToAtbx`, `StringSearcher`). |
| [**`gis-lab.html`**](./gis-lab.html) | Six live, zero-PHP Web GIS applications: **(1)** Vancouver Kingsway 2021 Census Dashboard (674 real dissemination blocks, altitude control, synchronized Chart.js bar/donut & cross-filtering frequency table); **(2)** Geodesic Distance Calculator (Haversine arcs, Nominatim geocoding, `localStorage` history & CSV export); **(3)** Vancouver Climate Normals Dashboard (3 ECCC stations + dual-axis climograph); **(4)** Origin & Habitat World Journey Map; **(5)** Multi-Layer GeoBC OpenMaps WMS Explorer; **(6)** 63-term GIS Dictionary & Word Cloud with live Free Dictionary API fallback. |
| [**`education.html`**](./education.html) | 4 WES-evaluated degrees with full expandable official transcripts (BCIT BTech GIS, Stockholm University MSc + SGH Warsaw exchange, IBA MBA & BBA), official BCIT course outline links, 3 Google Professional Certificates (Aug 2026), Macquarie Excel Specialisation, 4 Esri MOOCs, Transport Canada RPAS Pilot Certificate, and European merit scholarships. |
| [**`resume.html`**](./resume.html) | Clean, ATS-friendly printable résumé & full academic CV toggle with instant browser **Print / Save as PDF** styling. |
| [**`contact.html`**](./contact.html) | No-PHP static contact page with direct `mailto:` composer, one-click copy email/phone/draft, downloadable `.vcf` vCard, and browser-stored local inquiry log with CSV export. |
| [**`404.html`**](./404.html) | Custom GitHub Pages 404 fallback matching the site theme. |

---

## Repository Structure

```text
EshaKarim.github.io/
├── index.html                                    # Home & executive portfolio overview
├── experience.html                               # 7-role career timeline, skills & software stack
├── capstone.html                                 # BCIT GIST 8125 Final Report + live ArcPy simulator
├── toolbox.html                                  # Custom 5-tool ArcGIS Pro toolbox documentation
├── gis-lab.html                                  # 6 interactive zero-PHP Web GIS apps & dashboards
├── education.html                                # 4 degrees, official transcripts & verified certs
├── resume.html                                   # Printable ATS Résumé / Full Academic CV
├── contact.html                                  # No-PHP contact composer, vCard & local CSV log
├── 404.html                                      # Custom GitHub Pages 404 page
├── ArcGIS_Script_Tools.atbx                      # Downloadable 5-tool ArcGIS Pro toolbox
├── assets/
│   ├── css/main.css                              # Shared responsive design system (Auto/Light/Dark)
│   └── js/
│       ├── app.js                                # Shared navbar, footer, theme, Ctrl+K palette, topo canvas
│       ├── gis-data.js                           # 64-term GIS dictionary, journey stops & hazard rules
│       └── gis-lab.js                            # Controller for all 6 Web GIS Lab applications
├── data/
│   ├── vancouver_kingsway_census2021.json        # 674 Statistics Canada 2021 Census blocks (JSON)
│   ├── vancouver_kingsway_census2021.csv         # 674 Statistics Canada 2021 Census blocks (CSV)
│   └── vancouver_climate_normals.json            # ECCC climate normals (YVR, Harbour, Burnaby SFU)
├── docs/
│   └── GIST8125_Final_Report_Renewal_Development.pdf  # Full 23-page BCIT GIST 8125 Final Report PDF
├── tools/
│   ├── Attribute_Editor.zip                      # Cleaned distributable bundle (24 KB)
│   └── Attribute_Editor/
│       ├── attribute_editor.py                   # Standalone Python/ArcPy/Tkinter attribute editor
│       ├── AttributeEditor.pyt                   # ArcGIS Pro Python Toolbox launcher
│       ├── Launch_Attribute_Editor.bat           # Auto-detecting Windows propy.bat launcher
│       └── README.md                             # Tool documentation & keyboard shortcuts
└── README.md
```

---

## Deploying to GitHub Pages (`main` branch)

Because Git on Windows is case-insensitive and an older uppercase `Index.html` entry may exist in the Git index alongside `index.html`, run these commands once before pushing so GitHub Pages (Linux) cleanly serves `index.html`:

```bash
git rm --cached Index.html
git add .
git commit -m "Launch upgraded multi-page GIS, Data Analytics & Capstone portfolio"
git push origin main
```

---

## Contact

* **Name:** Esha Karim (BTech GIS Candidate, MSc, MBA, BBA)
* **Location:** British Columbia, Canada
* **Phone:** 236-971-0731
* **Email:** [ekarim4@my.bcit.ca](mailto:ekarim4@my.bcit.ca)
* **LinkedIn:** [linkedin.com/in/eshakarim](https://www.linkedin.com/in/eshakarim)
* **GitHub:** [github.com/EshaKarim](https://github.com/EshaKarim)
