/* ==========================================================================
   Esha Karim — Interactive Web GIS Lab Controller (100% Static, Zero PHP)
   Powers 6 live apps:
     1. Vancouver Kingsway 2021 Census Dashboard (674 real blocks + Chart.js)
     2. Geodesic Distance Calculator (Haversine + Nominatim + localStorage CSV)
     3. Vancouver Climate Normals Dashboard (ECCC 3 stations + Climograph)
     4. Origin & Habitat Global Journey Map (Animated flyTo + curved arcs)
     5. Multi-Layer Web GIS & BC Open WMS Explorer
     6. GIS Dictionary & Interactive Word Cloud (Local 64 terms + live API)
   ========================================================================== */
(function () {
  "use strict";

  const initialized = {};
  const maps = {};

  function switchTab(tabId, updateHash = true) {
    const valid = ["census", "distance", "climate", "journey", "wms", "dictionary"];
    if (!valid.includes(tabId)) tabId = "census";

    document.querySelectorAll(".lab-tab").forEach((btn) => {
      btn.setAttribute("aria-selected", String(btn.dataset.tab === tabId));
    });
    document.querySelectorAll(".lab-panel").forEach((panel) => {
      panel.classList.toggle("is-active", panel.id === `panel-${tabId}`);
    });
    if (updateHash) history.replaceState(null, "", `#${tabId}`);

    if (!initialized[tabId]) {
      initialized[tabId] = true;
      if (tabId === "census") initCensus();
      if (tabId === "distance") initDistance();
      if (tabId === "climate") initClimate();
      if (tabId === "journey") initJourney();
      if (tabId === "wms") initWms();
      if (tabId === "dictionary") initDictionary();
    } else if (maps[tabId]) {
      setTimeout(() => maps[tabId].invalidateSize(), 60);
    }
  }

  /* ========================================================================
     1. VANCOUVER KINGSWAY 2021 CENSUS DASHBOARD (REAL MULTIPOLYGON CHOROPLETH)
     ======================================================================== */
  const CENSUS_BINS = [
    { label: "Very Low", range: "0 – 500", short: "0-500", min: 0, max: 500, color: "rgba(226, 238, 248, 0.35)" },
    { label: "Low", range: "500 – 1,000", short: "500-1k", min: 500, max: 1000, color: "#f7fbff" },
    { label: "Low-Med", range: "1,000 – 2,000", short: "1k-2k", min: 1000, max: 2000, color: "#deebf7" },
    { label: "Medium", range: "2,000 – 4,000", short: "2k-4k", min: 2000, max: 4000, color: "#c6dbef" },
    { label: "Med-High", range: "4,000 – 6,000", short: "4k-6k", min: 4000, max: 6000, color: "#9ecae1" },
    { label: "High", range: "6,000 – 8,000", short: "6k-8k", min: 6000, max: 8000, color: "#6baed6" },
    { label: "Very High", range: "8,000 – 10,000", short: "8k-10k", min: 8000, max: 10000, color: "#4292c6" },
    { label: "Dense Urban", range: "10,000 – 15,000", short: "10k-15k", min: 10000, max: 15000, color: "#2171b5" },
    { label: "High Density", range: "15,000 – 20,000", short: "15k-20k", min: 15000, max: 20000, color: "#08519c" },
    { label: "Extr. High", range: "20,000 – 30,000", short: "20k-30k", min: 20000, max: 30000, color: "#08306b" },
    { label: "Peak Density", range: "30,000+", short: "30k+", min: 30000, max: 1e9, color: "#00f2ff" }
  ];

  function getCensusBinIndex(val) {
    const v = Number(val) || 0;
    for (let i = 0; i < CENSUS_BINS.length; i++) {
      if (v >= CENSUS_BINS[i].min && v < CENSUS_BINS[i].max) return i;
    }
    return 0;
  }

  async function initCensus() {
    const map = L.map("census-map").setView([49.245, -123.063], 13);
    maps.census = map;

    const styles = window.EK_DATA.MAP_STYLES;
    const mk = (u, o) => window.EK_DATA.createTileLayer(L, u, o);
    const darkTiles = mk(styles.darkMatterRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 20
    }).addTo(map);
    const voyagerTiles = mk(styles.voyagerRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 20
    });
    const lightTiles = mk(styles.positronRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 20
    });
    const osmTiles = mk(styles.osmFallback, {
      attribution: "&copy; OpenStreetMap contributors", maxZoom: 19
    });
    L.control.layers({
      "CARTO Dark Matter": darkTiles,
      "CARTO Voyager": voyagerTiles,
      "CARTO Positron": lightTiles,
      "OpenStreetMap": osmTiles
    }, null, { position: "topleft" }).addTo(map);

    // Info panel (top right)
    const info = L.control({ position: "topright" });
    info.onAdd = function () {
      this._div = L.DomUtil.create("div", "map-info");
      this.update();
      return this._div;
    };
    info.update = function (p) {
      this._div.innerHTML = `<h4><i class="fa-solid fa-users"></i> Vancouver Kingsway (2021)</h4>` +
        (p
          ? `<strong>${window.EK.escapeHtml(p.CSD || "Vancouver")} · DBUID ${window.EK.escapeHtml(p.DBUID)}</strong><br>
             <span style="color:var(--accent);font-weight:700;font-size:1.12em">${Number(p.DENS).toLocaleString()}</span> ppl / km²<br>
             <span class="xsmall muted">Pop: ${Number(p.POP).toLocaleString()} · Dwellings: ${Number(p.DWELL || 0).toLocaleString()} · Area: ${p.AREA} km²</span>`
          : `<span class="xsmall muted">Hover or click any dissemination block polygon</span>`);
    };
    info.addTo(map);

    // Esha's signature Viewing Altitude / Elevation Control (bottom left)
    const elevCtrl = L.control({ position: "bottomleft" });
    elevCtrl.onAdd = function () {
      const div = L.DomUtil.create("div", "elev-ctrl");
      div.innerHTML = `
        <i class="fa-solid fa-eye" style="color:#00f2ff"></i>
        <span>Alt:</span>
        <input type="number" id="census-alt-input" value="2000" min="50" max="100000" step="100" aria-label="Viewing altitude in metres" />
        <span>m</span>
      `;
      L.DomEvent.disableClickPropagation(div);
      return div;
    };
    elevCtrl.addTo(map);

    function syncAltDisplay() {
      const inp = document.getElementById("census-alt-input");
      if (!inp) return;
      const approx = Math.round(Math.pow(10, (20 - map.getZoom()) / 3) * 10);
      inp.value = Math.max(50, approx);
    }
    map.on("zoomend", syncAltDisplay);
    setTimeout(() => {
      const inp = document.getElementById("census-alt-input");
      if (inp) {
        const applyAlt = () => {
          const m = Math.max(50, parseInt(inp.value, 10) || 2000);
          const z = Math.min(18, Math.max(10, 20 - 3 * Math.log10(m / 10)));
          map.setView(map.getCenter(), z, { animate: true });
        };
        inp.addEventListener("change", applyAlt);
        inp.addEventListener("keypress", (e) => { if (e.key === "Enter") { e.preventDefault(); applyAlt(); } });
        syncAltDisplay();
      }
    }, 100);

    // Legend (bottom right)
    const legend = L.control({ position: "bottomright" });
    legend.onAdd = function () {
      const div = L.DomUtil.create("div", "map-legend");
      div.innerHTML = `<strong>Density (ppl/km²)</strong><br>` +
        CENSUS_BINS.map((b) => `<div><i style="background:${b.color}"></i>${b.range}</div>`).join("");
      L.DomEvent.disableClickPropagation(div);
      return div;
    };
    legend.addTo(map);

    // Load real 674-polygon GeoJSON from preloaded JS bundle (works on file:// AND https://) with fetch fallback
    let geojsonData = window.VANCOUVER_CENSUS_GEOJSON || null;
    if (!geojsonData) {
      try {
        const resp = await fetch("data/vancouver_kingsway_census2021.geojson");
        geojsonData = await resp.json();
      } catch (err) {
        window.EK.showToast("Could not load Vancouver Kingsway polygons.", "fa-triangle-exclamation");
        return;
      }
    }

    const features = geojsonData.features || [];
    let geoLayer = null;
    let selectedBin = null;

    function blockStyle(feature) {
      const p = feature.properties || {};
      const binIdx = getCensusBinIndex(p.DENS);
      const bin = CENSUS_BINS[binIdx];
      return {
        weight: selectedBin !== null ? 1.6 : 1,
        opacity: 1,
        color: selectedBin !== null ? "#00f2ff" : "rgba(0, 242, 255, 0.35)",
        dashArray: selectedBin !== null ? "" : "3",
        fillOpacity: 0.82,
        fillColor: bin.color
      };
    }

    function renderMap(binFilter) {
      if (geoLayer) map.removeLayer(geoLayer);

      const visibleFeatures = binFilter === null
        ? features
        : features.filter((f) => getCensusBinIndex((f.properties || {}).DENS) === binFilter);

      let popSum = 0, areaSum = 0, maxD = 0;
      visibleFeatures.forEach((f) => {
        const p = f.properties || {};
        popSum += Number(p.POP) || 0;
        areaSum += Number(p.AREA) || 0;
        if ((Number(p.DENS) || 0) > maxD) maxD = Number(p.DENS) || 0;
      });

      geoLayer = L.geoJSON(
        { type: "FeatureCollection", features: visibleFeatures },
        {
          style: blockStyle,
          onEachFeature: (feature, layer) => {
            const p = feature.properties || {};
            const bin = CENSUS_BINS[getCensusBinIndex(p.DENS)];
            layer.on({
              mouseover: (e) => {
                const l = e.target;
                l.setStyle({ weight: 2.8, color: "#ffffff", dashArray: "", fillOpacity: 0.94 });
                if (l.bringToFront) l.bringToFront();
                info.update(p);
              },
              mouseout: (e) => {
                if (geoLayer) geoLayer.resetStyle(e.target);
                info.update();
              },
              click: (e) => {
                map.fitBounds(e.target.getBounds(), { maxZoom: 16, padding: [30, 30] });
              }
            });
            layer.bindPopup(`
              <strong>${window.EK.escapeHtml(p.FED || "Vancouver Kingsway")} (${window.EK.escapeHtml(p.CSD || "Vancouver")})</strong><br>
              <span class="mono">DBUID: ${window.EK.escapeHtml(p.DBUID)}</span> · <span class="mono">DA: ${window.EK.escapeHtml(p.DAUID)}</span>${p.CT ? ` · <span class="mono">CT: ${window.EK.escapeHtml(p.CT)}</span>` : ""}<br>
              <strong>Density:</strong> ${Number(p.DENS).toLocaleString()} ppl/km²<br>
              <strong>Population (2021):</strong> ${Number(p.POP).toLocaleString()}<br>
              <strong>Private Dwellings:</strong> ${Number(p.DWELL || 0).toLocaleString()} (${Number(p.OCC_DWELL || 0).toLocaleString()} occupied)<br>
              <strong>Land Area:</strong> ${p.AREA} km²<br>
              <strong>Class:</strong> ${bin.label} (${bin.range})
            `);
          }
        }
      ).addTo(map);

      document.getElementById("kpi-blocks").textContent = visibleFeatures.length.toLocaleString();
      document.getElementById("kpi-pop").textContent = popSum.toLocaleString();
      document.getElementById("kpi-avg").textContent = areaSum > 0 ? Math.round(popSum / areaSum).toLocaleString() : "0";
      document.getElementById("kpi-max").textContent = Math.round(maxD).toLocaleString();
      document.getElementById("census-filter-label").textContent =
        binFilter === null ? `Filter: All Density Classes (${features.length})` : `Filter: ${CENSUS_BINS[binFilter].label} (${CENSUS_BINS[binFilter].range})`;

      const b = geoLayer.getBounds();
      if (b && b.isValid()) map.fitBounds(b, { padding: [20, 20], maxZoom: 15 });
    }

    // Compute bin counts for Charts & Table
    const counts = new Array(CENSUS_BINS.length).fill(0);
    features.forEach((f) => counts[getCensusBinIndex((f.properties || {}).DENS)]++);
    const total = features.length || 1;

    // Bar chart
    new Chart(document.getElementById("census-bar-chart"), {
      type: "bar",
      data: {
        labels: CENSUS_BINS.map((b) => b.short),
        datasets: [{
          label: "Dissemination Blocks",
          data: counts,
          backgroundColor: CENSUS_BINS.map((b) => b.color),
          borderColor: "rgba(15,118,110,0.4)",
          borderWidth: 1,
          borderRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        onClick: (_, els) => {
          if (els.length) toggleBin(els[0].index);
        },
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, title: { display: true, text: "Blocks" } } }
      }
    });

    // Doughnut chart
    new Chart(document.getElementById("census-donut-chart"), {
      type: "doughnut",
      data: {
        labels: CENSUS_BINS.map((b) => b.short),
        datasets: [{
          data: counts,
          backgroundColor: CENSUS_BINS.map((b) => b.color),
          borderWidth: 1,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        onClick: (_, els) => {
          if (els.length) toggleBin(els[0].index);
        },
        plugins: { legend: { position: "right", labels: { boxWidth: 11, font: { size: 10 } } } }
      }
    });

    // Frequency Table
    const tbody = document.querySelector("#census-freq-table tbody");
    tbody.innerHTML = CENSUS_BINS.map((b, i) => `
      <tr class="freq-row" data-bin="${i}">
        <td><span class="swatch" style="background:${b.color}"></span>${b.label} <span class="xsmall muted">(${b.range})</span></td>
        <td class="num">${counts[i]}</td>
        <td class="num">${((counts[i] / total) * 100).toFixed(1)}%</td>
      </tr>
    `).join("");

    function toggleBin(idx) {
      selectedBin = selectedBin === idx ? null : idx;
      tbody.querySelectorAll(".freq-row").forEach((r) => {
        r.classList.toggle("is-selected", Number(r.dataset.bin) === selectedBin);
      });
      renderMap(selectedBin);
    }

    tbody.querySelectorAll(".freq-row").forEach((row) => {
      row.addEventListener("click", () => toggleBin(Number(row.dataset.bin)));
    });
    document.getElementById("census-reset-btn").addEventListener("click", () => {
      selectedBin = null;
      tbody.querySelectorAll(".freq-row").forEach((r) => r.classList.remove("is-selected"));
      renderMap(null);
    });

    renderMap(null);
  }

  /* ========================================================================
     2. GEODESIC DISTANCE CALCULATOR (CLIENT-SIDE PORT OF distance.php)
     ======================================================================== */
  const HIST_KEY = "ek_distance_history_v1";

  function haversineKm(lat1, lon1, lat2, lon2) {
    const R = 6371.0088;
    const toRad = (d) => (d * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function initialBearing(lat1, lon1, lat2, lon2) {
    const toRad = (d) => (d * Math.PI) / 180;
    const toDeg = (r) => (r * 180) / Math.PI;
    const y = Math.sin(toRad(lon2 - lon1)) * Math.cos(toRad(lat2));
    const x = Math.cos(toRad(lat1)) * Math.sin(toRad(lat2)) - Math.sin(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.cos(toRad(lon2 - lon1));
    const brng = (toDeg(Math.atan2(y, x)) + 360) % 360;
    const dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
    return `${brng.toFixed(1)}° (${dirs[Math.round(brng / 45) % 8]})`;
  }

  function geodesicArcPoints(lat1, lon1, lat2, lon2, steps = 48) {
    const toRad = (d) => (d * Math.PI) / 180;
    const toDeg = (r) => (r * 180) / Math.PI;
    const p1 = toRad(lat1), l1 = toRad(lon1), p2 = toRad(lat2), l2 = toRad(lon2);
    const d = 2 * Math.asin(Math.sqrt(Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2));
    if (d < 1e-6) return [[lat1, lon1], [lat2, lon2]];
    const pts = [];
    for (let i = 0; i <= steps; i++) {
      const f = i / steps;
      const A = Math.sin((1 - f) * d) / Math.sin(d);
      const B = Math.sin(f * d) / Math.sin(d);
      const x = A * Math.cos(p1) * Math.cos(l1) + B * Math.cos(p2) * Math.cos(l2);
      const y = A * Math.cos(p1) * Math.sin(l1) + B * Math.cos(p2) * Math.sin(l2);
      const z = A * Math.sin(p1) + B * Math.sin(p2);
      pts.push([toDeg(Math.atan2(z, Math.sqrt(x * x + y * y))), toDeg(Math.atan2(y, x))]);
    }
    return pts;
  }

  function initDistance() {
    const map = L.map("dist-map").setView([38, -20], 2);
    maps.distance = map;
    const styles = window.EK_DATA.MAP_STYLES;
    window.EK_DATA.createTileLayer(L, styles.voyagerRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 19
    }).addTo(map);

    const p1El = document.getElementById("dist-p1");
    const p2El = document.getElementById("dist-p2");
    const lat1El = document.getElementById("dist-lat1");
    const lon1El = document.getElementById("dist-lon1");
    const lat2El = document.getElementById("dist-lat2");
    const lon2El = document.getElementById("dist-lon2");
    const resBox = document.getElementById("dist-result");

    let m1 = null, m2 = null, arc = null;

    function dotIcon(color) {
      return L.divIcon({
        className: "",
        html: `<div style="width:16px;height:16px;border-radius:50%;background:${color};border:3px solid #fff;box-shadow:0 2px 10px rgba(0,0,0,0.45)"></div>`,
        iconSize: [16, 16], iconAnchor: [8, 8]
      });
    }

    function drawRoute(lat1, lon1, lat2, lon2, label1, label2) {
      if (m1) map.removeLayer(m1);
      if (m2) map.removeLayer(m2);
      if (arc) map.removeLayer(arc);

      m1 = L.marker([lat1, lon1], { icon: dotIcon("#16a34a") }).addTo(map).bindPopup(`<strong>Origin:</strong> ${window.EK.escapeHtml(label1)}`);
      m2 = L.marker([lat2, lon2], { icon: dotIcon("#dc2626") }).addTo(map).bindPopup(`<strong>Destination:</strong> ${window.EK.escapeHtml(label2)}`);
      const pts = geodesicArcPoints(lat1, lon1, lat2, lon2);
      arc = L.polyline(pts, { color: "#0f766e", weight: 3, dashArray: "7 6" }).addTo(map);
      map.fitBounds(arc.getBounds(), { padding: [44, 44], maxZoom: 11 });

      const km = haversineKm(lat1, lon1, lat2, lon2);
      const mi = km * 0.621371;
      const nm = km * 0.539957;
      const bearing = initialBearing(lat1, lon1, lat2, lon2);
      const flightHrs = (km / 880).toFixed(1);

      document.getElementById("res-km").textContent = km.toLocaleString(undefined, { maximumFractionDigits: 2 });
      document.getElementById("res-mi").textContent = mi.toLocaleString(undefined, { maximumFractionDigits: 2 });
      document.getElementById("res-nm").textContent = nm.toLocaleString(undefined, { maximumFractionDigits: 2 });
      document.getElementById("res-meta").textContent = `Initial Bearing: ${bearing} · Est. Jet Flight: ~${flightHrs} hrs`;
      resBox.classList.remove("hidden");
      return { km: Number(km.toFixed(2)), bearing };
    }

    async function reverseGeocode(lat, lon) {
      try {
        const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}&accept-language=en`);
        const d = await r.json();
        return d.display_name ? d.display_name.split(",").slice(0, 3).join(",") : `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
      } catch (_) {
        return `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
      }
    }

    async function forwardGeocode(query) {
      const r = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=5&accept-language=en&q=${encodeURIComponent(query)}`);
      return await r.json();
    }

    map.on("click", async (e) => {
      const { lat, lng } = e.latlng;
      if (!m1) {
        m1 = L.marker([lat, lng], { icon: dotIcon("#16a34a") }).addTo(map);
        lat1El.value = lat; lon1El.value = lng;
        p1El.value = "Locating address…";
        p1El.value = await reverseGeocode(lat, lng);
      } else if (!m2) {
        lat2El.value = lat; lon2El.value = lng;
        p2El.value = "Locating address…";
        const addr2 = await reverseGeocode(lat, lng);
        p2El.value = addr2;
        drawRoute(parseFloat(lat1El.value), parseFloat(lon1El.value), lat, lng, p1El.value, addr2);
      } else {
        window.EK.showToast("Click Reset Map to pick a new pair of points", "fa-circle-info");
      }
    });

    function setupAutocomplete(inputEl, listEl, latTarget, lonTarget) {
      let timer;
      inputEl.addEventListener("input", () => {
        latTarget.value = ""; lonTarget.value = "";
        clearTimeout(timer);
        const q = inputEl.value.trim();
        if (q.length < 3) { listEl.classList.remove("is-open"); return; }
        timer = setTimeout(async () => {
          try {
            const results = await forwardGeocode(q);
            if (!results.length) { listEl.classList.remove("is-open"); return; }
            listEl.innerHTML = results.map((item, idx) => `<div class="ac-item" data-idx="${idx}">${window.EK.escapeHtml(item.display_name)}</div>`).join("");
            listEl.classList.add("is-open");
            listEl.querySelectorAll(".ac-item").forEach((el) => {
              el.addEventListener("click", () => {
                const chosen = results[Number(el.dataset.idx)];
                inputEl.value = chosen.display_name.split(",").slice(0, 3).join(",");
                latTarget.value = chosen.lat;
                lonTarget.value = chosen.lon;
                listEl.classList.remove("is-open");
              });
            });
          } catch (_) {}
        }, 380);
      });
      document.addEventListener("click", (e) => {
        if (!inputEl.parentElement.contains(e.target)) listEl.classList.remove("is-open");
      });
    }
    setupAutocomplete(p1El, document.getElementById("dist-ac1"), lat1El, lon1El);
    setupAutocomplete(p2El, document.getElementById("dist-ac2"), lat2El, lon2El);

    function loadHistory() {
      try {
        const raw = localStorage.getItem(HIST_KEY);
        if (raw) return JSON.parse(raw);
      } catch (_) {}
      return [
        { ts: "Sample Route", p1: "Dhaka, Bangladesh", lat1: 23.7771, lon1: 90.3994, p2: "Vancouver, BC, Canada", lat2: 49.2827, lon2: -123.1207, km: 11262.11, bearing: "16.5° (NNE)" },
        { ts: "Sample Route", p1: "BCIT Burnaby, BC", lat1: 49.2500, lon1: -123.0014, p2: "Chilliwack, BC (DND)", lat2: 49.1579, lon2: -121.9514, km: 77.14, bearing: "97.3° (E)" }
      ];
    }

    function saveHistory(items) {
      localStorage.setItem(HIST_KEY, JSON.stringify(items.slice(0, 40)));
      renderHistory();
    }

    function renderHistory() {
      const items = loadHistory();
      const tbody = document.querySelector("#dist-history-table tbody");
      if (!items.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center muted">No calculations logged yet.</td></tr>`;
        return;
      }
      tbody.innerHTML = items.map((r, i) => `
        <tr>
          <td class="mono xsmall">${window.EK.escapeHtml(r.ts)}</td>
          <td>${window.EK.escapeHtml(r.p1)}</td>
          <td>${window.EK.escapeHtml(r.p2)}</td>
          <td class="num"><strong>${Number(r.km).toLocaleString()}</strong></td>
          <td class="num xsmall">${window.EK.escapeHtml(r.bearing)}</td>
          <td><button type="button" class="btn btn-sm" data-replay="${i}"><i class="fa-solid fa-eye"></i> Plot</button></td>
        </tr>
      `).join("");

      tbody.querySelectorAll("[data-replay]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = items[Number(btn.dataset.replay)];
          p1El.value = item.p1; lat1El.value = item.lat1; lon1El.value = item.lon1;
          p2El.value = item.p2; lat2El.value = item.lat2; lon2El.value = item.lon2;
          drawRoute(item.lat1, item.lon1, item.lat2, item.lon2, item.p1, item.p2);
        });
      });
    }

    document.getElementById("dist-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("dist-calc-btn");
      btn.disabled = true;
      try {
        let lat1 = parseFloat(lat1El.value), lon1 = parseFloat(lon1El.value);
        let lat2 = parseFloat(lat2El.value), lon2 = parseFloat(lon2El.value);
        if (isNaN(lat1) || isNaN(lon1)) {
          const r1 = await forwardGeocode(p1El.value);
          if (!r1.length) throw new Error("Could not geocode Origin.");
          lat1 = parseFloat(r1[0].lat); lon1 = parseFloat(r1[0].lon);
          lat1El.value = lat1; lon1El.value = lon1;
        }
        if (isNaN(lat2) || isNaN(lon2)) {
          const r2 = await forwardGeocode(p2El.value);
          if (!r2.length) throw new Error("Could not geocode Destination.");
          lat2 = parseFloat(r2[0].lat); lon2 = parseFloat(r2[0].lon);
          lat2El.value = lat2; lon2El.value = lon2;
        }
        const { km, bearing } = drawRoute(lat1, lon1, lat2, lon2, p1El.value, p2El.value);
        const hist = loadHistory();
        const ts = new Date().toISOString().replace("T", " ").slice(0, 16);
        hist.unshift({ ts, p1: p1El.value, lat1, lon1, p2: p2El.value, lat2, lon2, km, bearing });
        saveHistory(hist);
        window.EK.showToast(`Calculated ${km.toLocaleString()} km and saved to history`);
      } catch (err) {
        window.EK.showToast(err.message || "Geocoding failed — try clicking on the map", "fa-triangle-exclamation");
      } finally {
        btn.disabled = false;
      }
    });

    document.querySelectorAll("#dist-presets .pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        p1El.value = btn.dataset.p1; lat1El.value = btn.dataset.lat1; lon1El.value = btn.dataset.lon1;
        p2El.value = btn.dataset.p2; lat2El.value = btn.dataset.lat2; lon2El.value = btn.dataset.lon2;
        drawRoute(parseFloat(btn.dataset.lat1), parseFloat(btn.dataset.lon1), parseFloat(btn.dataset.lat2), parseFloat(btn.dataset.lon2), btn.dataset.p1, btn.dataset.p2);
      });
    });

    document.getElementById("dist-reset-btn").addEventListener("click", () => {
      if (m1) map.removeLayer(m1); if (m2) map.removeLayer(m2); if (arc) map.removeLayer(arc);
      m1 = m2 = arc = null;
      [p1El, p2El, lat1El, lon1El, lat2El, lon2El].forEach((el) => (el.value = ""));
      resBox.classList.add("hidden");
      map.setView([38, -20], 2);
    });

    document.getElementById("dist-export-csv").addEventListener("click", () => {
      const items = loadHistory();
      const lines = [["Timestamp", "Origin", "Lat1", "Lon1", "Destination", "Lat2", "Lon2", "Distance_km", "Bearing"].join(",")];
      items.forEach((r) => {
        lines.push([r.ts, `"${r.p1}"`, r.lat1, r.lon1, `"${r.p2}"`, r.lat2, r.lon2, r.km, `"${r.bearing}"`].join(","));
      });
      const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "esha_distance_calculations.csv"; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      window.EK.showToast("Exported distances CSV", "fa-file-csv");
    });

    document.getElementById("dist-clear-hist").addEventListener("click", () => {
      saveHistory([]);
      window.EK.showToast("Cleared calculation history");
    });

    renderHistory();
    // Draw default signature route
    drawRoute(23.7771, 90.3994, 49.2827, -123.1207, "Dhaka, Bangladesh", "Vancouver, BC, Canada");
    p1El.value = "Dhaka, Bangladesh"; lat1El.value = 23.7771; lon1El.value = 90.3994;
    p2El.value = "Vancouver, BC, Canada"; lat2El.value = 49.2827; lon2El.value = -123.1207;
  }

  /* ========================================================================
     3. VANCOUVER CLIMATE NORMALS DASHBOARD
     ======================================================================== */
  async function initClimate() {
    const map = L.map("climate-map").setView([49.25, -123.06], 11);
    maps.climate = map;
    const styles = window.EK_DATA.MAP_STYLES;
    window.EK_DATA.createTileLayer(L, styles.voyagerRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 19
    }).addTo(map);

    let data = window.EK_DATA.CLIMATE_NORMALS || null;
    if (!data) {
      try {
        const resp = await fetch("data/vancouver_climate_normals.json");
        data = await resp.json();
      } catch (_) {
        window.EK.showToast("Could not load climate normals JSON.", "fa-triangle-exclamation");
        return;
      }
    }

    const months = data.meta.months;
    let combinedChart = null, precipChart = null, tempChart = null;
    const pillsWrap = document.getElementById("climate-station-pills");

    pillsWrap.innerHTML = data.stations.map((s, idx) =>
      `<button type="button" class="pill ${idx === 0 ? "is-active" : ""}" data-st="${idx}">${window.EK.escapeHtml(s.name.split(" ")[0])} (${s.elevation_m}m)</button>`
    ).join("");

    data.stations.forEach((s, idx) => {
      const marker = L.marker([s.lat, s.lng]).addTo(map)
        .bindPopup(`<strong>${window.EK.escapeHtml(s.name)}</strong><br>Climate ID: ${s.id}<br>Elevation: ${s.elevation_m} m<br>Annual Precip: ${Math.round(s.precip_mm.reduce((a, b) => a + b, 0))} mm`);
      marker.on("click", () => selectStation(idx));
    });

    function selectStation(idx) {
      const s = data.stations[idx];
      document.getElementById("climate-active-name").textContent = `${s.name} (ID ${s.id} · ${s.elevation_m} m)`;
      pillsWrap.querySelectorAll(".pill").forEach((b, i) => b.classList.toggle("is-active", i === idx));
      map.flyTo([s.lat, s.lng], 12, { duration: 0.7 });

      if (combinedChart) combinedChart.destroy();
      if (precipChart) precipChart.destroy();
      if (tempChart) tempChart.destroy();

      combinedChart = new Chart(document.getElementById("climate-combined-chart"), {
        type: "bar",
        data: {
          labels: months,
          datasets: [
            { type: "bar", label: "Precipitation (mm)", data: s.precip_mm, backgroundColor: "rgba(14, 165, 233, 0.55)", borderColor: "#0284c7", borderWidth: 1, borderRadius: 4, yAxisID: "y" },
            { type: "line", label: "Mean Temp (°C)", data: s.mean_temp_c, borderColor: "#0f766e", backgroundColor: "rgba(15, 118, 110, 0.15)", borderWidth: 2.5, tension: 0.35, yAxisID: "y1" }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: {
            y: { position: "left", beginAtZero: true, title: { display: true, text: "Precipitation (mm)" } },
            y1: { position: "right", grid: { drawOnChartArea: false }, title: { display: true, text: "Temperature (°C)" } }
          }
        }
      });

      precipChart = new Chart(document.getElementById("climate-precip-chart"), {
        type: "bar",
        data: {
          labels: months.slice(0, 6),
          datasets: [{ label: "Avg Precipitation (mm)", data: s.precip_mm.slice(0, 6), backgroundColor: "rgba(56, 189, 248, 0.65)", borderRadius: 5 }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
      });

      tempChart = new Chart(document.getElementById("climate-temp-chart"), {
        type: "line",
        data: {
          labels: months,
          datasets: [
            { label: "Daily Max (°C)", data: s.max_temp_c, borderColor: "#ea580c", backgroundColor: "rgba(234,88,12,0.12)", fill: "+1", tension: 0.35 },
            { label: "Daily Min (°C)", data: s.min_temp_c, borderColor: "#2563eb", tension: 0.35 }
          ]
        },
        options: { responsive: true, maintainAspectRatio: false }
      });

      const tbody = document.querySelector("#climate-table tbody");
      tbody.innerHTML = months.map((m, i) => `
        <tr>
          <td><strong>${m}</strong></td>
          <td class="num">${s.max_temp_c[i].toFixed(1)}°</td>
          <td class="num">${s.mean_temp_c[i].toFixed(1)}°</td>
          <td class="num">${s.precip_mm[i].toFixed(1)}</td>
        </tr>
      `).join("");
    }

    pillsWrap.querySelectorAll(".pill").forEach((b) => b.addEventListener("click", () => selectStation(Number(b.dataset.st))));
    selectStation(0);
  }

  /* ========================================================================
     4. ORIGIN & HABITAT WORLD JOURNEY MAP
     ======================================================================== */
  function initJourney() {
    const map = L.map("journey-map").setView([42, 10], 2);
    maps.journey = map;
    const styles = window.EK_DATA.MAP_STYLES;
    window.EK_DATA.createTileLayer(L, styles.voyagerRaster, {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO", maxZoom: 19
    }).addTo(map);

    const stops = window.EK_DATA.JOURNEY_STOPS;
    const markers = {};

    // Draw geodesic flight legs connecting milestones
    for (let i = 0; i < stops.length - 1; i++) {
      const a = stops[i].coords, b = stops[i + 1].coords;
      L.polyline(geodesicArcPoints(a[0], a[1], b[0], b[1], 40), {
        color: "#0f766e", weight: 2, opacity: 0.7, dashArray: "6 6"
      }).addTo(map);
    }

    stops.forEach((s) => {
      const icon = L.divIcon({
        className: "",
        html: `<div style="width:16px;height:16px;border-radius:50%;background:${s.color};border:3px solid #fff;box-shadow:0 0 14px ${s.color}"></div>`,
        iconSize: [16, 16], iconAnchor: [8, 8]
      });
      markers[s.id] = L.marker(s.coords, { icon }).addTo(map).bindPopup(`
        <strong>${window.EK.escapeHtml(s.name)}</strong><br>
        <span class="mono xsmall">${window.EK.escapeHtml(s.years)} · ${window.EK.escapeHtml(s.tag)}</span>
        <ul style="margin:6px 0 0;padding-left:16px;font-size:12px;">${s.highlights.map((h) => `<li>${window.EK.escapeHtml(h)}</li>`).join("")}</ul>
      `);
    });

    const listEl = document.getElementById("journey-stops-list");
    listEl.innerHTML = stops.map((s) => `
      <div class="card card-hover" style="cursor:pointer;padding:1.1rem 1.25rem;" data-stop="${s.id}">
        <div class="flex items-center justify-between gap-sm">
          <span class="card-kicker" style="color:${s.color}">${window.EK.escapeHtml(s.tag)}</span>
          <span class="badge">${window.EK.escapeHtml(s.years)}</span>
        </div>
        <h3 class="mt-1 mb-1" style="font-size:1.1rem;">${window.EK.escapeHtml(s.name)}</h3>
        <p class="xsmall muted mb-0">${window.EK.escapeHtml(s.highlights[0])}</p>
      </div>
    `).join("");

    listEl.querySelectorAll("[data-stop]").forEach((card) => {
      card.addEventListener("click", () => {
        const stop = stops.find((x) => x.id === card.dataset.stop);
        if (!stop) return;
        map.flyTo(stop.coords, 10, { duration: 1.1 });
        setTimeout(() => markers[stop.id].openPopup(), 900);
      });
    });

    const views = {
      origin: { center: [24.5, 89.5], zoom: 6 },
      europe: { center: [56.0, 19.5], zoom: 5 },
      habitat: { center: [49.24, -122.55], zoom: 9 },
      world: { center: [40, 0], zoom: 2 }
    };
    document.querySelectorAll("[data-fly]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const v = views[btn.dataset.fly];
        if (v) map.flyTo(v.center, v.zoom, { duration: 1.2 });
      });
    });
  }

  /* ========================================================================
     5. MULTI-LAYER WEB GIS & BC OPEN WMS EXPLORER
     ======================================================================== */
  function initWms() {
    const styles = window.EK_DATA.MAP_STYLES;
    const mk = (u, o) => window.EK_DATA.createTileLayer(L, u, o);
    const cartoVoyager = mk(styles.voyagerRaster, { maxZoom: 20, attribution: "&copy; OSM &copy; CARTO" });
    const cartoLight = mk(styles.positronRaster, { maxZoom: 20, attribution: "&copy; OSM &copy; CARTO" });
    const cartoDark = mk(styles.darkMatterRaster, { maxZoom: 20, attribution: "&copy; OSM &copy; CARTO" });
    const osm = mk(styles.osmFallback, { maxZoom: 19, attribution: "&copy; OpenStreetMap" });
    const esriGray = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", { maxZoom: 16, attribution: "&copy; Esri" });
    const esriSat = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { maxZoom: 19, attribution: "&copy; Esri World Imagery" });

    const map = L.map("wms-map", { center: [49.24, -123.02], zoom: 12, layers: [cartoVoyager] });
    maps.wms = map;

    const bcWms = "https://openmaps.gov.bc.ca/geo/pub/wms";
    const draRoads = L.tileLayer.wms(bcWms, {
      layers: "pub:WHSE_BASEMAPPING.DRA_DGTL_ROAD_ATLAS_MPAR_SP", format: "image/png", transparent: true, attribution: "GeoBC Digital Road Atlas"
    });
    const bcParks = L.tileLayer.wms(bcWms, {
      layers: "pub:WHSE_TANTALIS.TA_PARK_ECORES_PA_SVW", format: "image/png", transparent: true, opacity: 0.65, attribution: "GeoBC Parks"
    });
    const bcWater = L.tileLayer.wms(bcWms, {
      layers: "pub:WHSE_BASEMAPPING.FWA_LAKES_POLY", format: "image/png", transparent: true, opacity: 0.7, attribution: "GeoBC Freshwater Atlas"
    });
    const bcitQgis = L.tileLayer.wms("https://gisweb.soce.bcit.ca/qgis-server?MAP=/data/students/ekarim4/QGIS/myQGIS.qgs", {
      layers: "Census(2021)", format: "image/png", transparent: true, attribution: "BCIT GIS Student Server"
    });

    draRoads.addTo(map);
    bcParks.addTo(map);

    L.control.layers(
      { "CARTO Voyager": cartoVoyager, "CARTO Positron": cartoLight, "CARTO Dark Matter": cartoDark, "OpenStreetMap": osm, "Esri Light Gray": esriGray, "Esri Satellite Imagery": esriSat },
      { "GeoBC Digital Road Atlas (WMS)": draRoads, "GeoBC Parks & Protected Areas (WMS)": bcParks, "GeoBC Freshwater Lakes (WMS)": bcWater, "BCIT QGIS Server Census (Campus)": bcitQgis },
      { collapsed: false }
    ).addTo(map);

    L.control.scale({ imperial: false }).addTo(map);

    const badge = document.getElementById("wms-coords");
    map.on("click", (e) => {
      const lat = e.latlng.lat.toFixed(5), lng = e.latlng.lng.toFixed(5);
      badge.innerHTML = `<i class="fa-solid fa-crosshairs"></i> ${lat}° N, ${lng}° W (WGS84)`;
      L.popup().setLatLng(e.latlng).setContent(`<strong>Clicked Location</strong><br><span class="mono">${lat}, ${lng}</span><br><span class="xsmall muted">WGS84 (EPSG:4326) · BC Project CRS: EPSG:3005</span>`).openOn(map);
    });
  }

  /* ========================================================================
     6. GIS DICTIONARY & INTERACTIVE WORD CLOUD (PORT OF learning.php)
     ======================================================================== */
  function initDictionary() {
    const dict = window.EK_DATA.GIS_DICTIONARY;
    const keys = Object.keys(dict).sort();
    const cats = ["All", ...Array.from(new Set(keys.map((k) => dict[k].cat))).sort()];

    const catsEl = document.getElementById("dict-cats");
    const cloudEl = document.getElementById("dict-cloud");
    const searchEl = document.getElementById("dict-search");
    const titleEl = document.getElementById("dict-title");
    const defEl = document.getElementById("dict-def");
    const srcEl = document.getElementById("dict-source");
    const catBadge = document.getElementById("dict-cat-badge");

    let activeCat = "All";
    let activeKey = "gis";

    catsEl.innerHTML = cats.map((c) => `<button type="button" class="pill ${c === "All" ? "is-active" : ""}" data-cat="${c}">${c}</button>`).join("");

    function renderCloud(filterText = "") {
      const q = filterText.trim().toLowerCase();
      const matched = keys.filter((k) => (activeCat === "All" || dict[k].cat === activeCat) && (!q || k.includes(q) || dict[k].def.toLowerCase().includes(q)));
      cloudEl.innerHTML = matched.length
        ? matched.map((k) => {
            const label = k.length <= 4 ? k.toUpperCase() : k.replace(/\b\w/g, (c) => c.toUpperCase());
            return `<button type="button" class="wc-pill wc-s${dict[k].size} ${k === activeKey ? "is-active" : ""}" data-term="${window.EK.escapeHtml(k)}">${window.EK.escapeHtml(label)}</button>`;
          }).join("")
        : `<p class="small muted mb-0">No local GIS glossary matches for "${window.EK.escapeHtml(filterText)}" — press <strong>Define Term</strong> to query the live Public Dictionary API.</p>`;

      cloudEl.querySelectorAll(".wc-pill").forEach((btn) => {
        btn.addEventListener("click", () => defineTerm(btn.dataset.term));
      });
    }

    async function defineTerm(raw) {
      const term = (raw || "").trim();
      if (!term) return;
      const key = term.toLowerCase();
      activeKey = key;

      cloudEl.querySelectorAll(".wc-pill").forEach((b) => b.classList.toggle("is-active", b.dataset.term === key));

      if (dict[key]) {
        const entry = dict[key];
        titleEl.textContent = key.length <= 4 ? key.toUpperCase() : term.replace(/\b\w/g, (c) => c.toUpperCase());
        defEl.textContent = entry.def;
        srcEl.textContent = `Local GIS Knowledge Base (${keys.length} Curated Terms)`;
        catBadge.textContent = entry.cat;
        return;
      }

      // Client-side fallback matching learning.php -> dictionaryapi.dev
      titleEl.textContent = term;
      defEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Searching public English dictionary API…`;
      srcEl.textContent = "Live Public Dictionary API";
      catBadge.textContent = "External Lookup";

      try {
        const resp = await fetch(`https://api.dictionaryapi.dev/api/v2/entries/en/${encodeURIComponent(term)}`);
        const data = await resp.json();
        const found = Array.isArray(data) && data[0]?.meanings?.[0]?.definitions?.[0]?.definition;
        if (found) {
          defEl.textContent = found;
          catBadge.textContent = data[0].meanings[0].partOfSpeech || "General";
        } else {
          defEl.textContent = `No definition found for "${term}" in either the local GIS dictionary or the public dictionary API.`;
        }
      } catch (_) {
        defEl.textContent = `Unable to reach the external dictionary API right now. Try one of the ${keys.length} curated local GIS terms below!`;
      }
    }

    catsEl.querySelectorAll(".pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeCat = btn.dataset.cat;
        catsEl.querySelectorAll(".pill").forEach((b) => b.classList.toggle("is-active", b === btn));
        renderCloud(searchEl.value);
      });
    });

    searchEl.addEventListener("input", () => renderCloud(searchEl.value));
    document.getElementById("dict-form").addEventListener("submit", (e) => {
      e.preventDefault();
      defineTerm(searchEl.value);
    });

    renderCloud();
    defineTerm("gis");
  }

  /* ---------- Boot ---------- */
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lab-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    const hash = window.location.hash.replace("#", "").toLowerCase();
    switchTab(hash || "census", false);
    window.addEventListener("hashchange", () => {
      const h = window.location.hash.replace("#", "").toLowerCase();
      if (h) switchTab(h, false);
    });
  });
})();
