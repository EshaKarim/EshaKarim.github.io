/* ==========================================================================
   Esha Karim — Shared Site Chrome, Theme Engine, Topo Canvas & Command Palette
   Zero build step, 100% static GitHub Pages compatible.
   ========================================================================== */
(function () {
  "use strict";

  const NAV_ITEMS = [
    { id: "home", label: "Home", href: "index.html", icon: "fa-house" },
    { id: "research", label: "Research", href: "research.html", icon: "fa-microscope" },
    { id: "experience", label: "Experience", href: "experience.html", icon: "fa-briefcase" },
    { id: "toolbox", label: "Toolbox", href: "toolbox.html", icon: "fa-toolbox" },
    { id: "gis-lab", label: "GIS Lab", href: "gis-lab.html", icon: "fa-map-location-dot" },
    { id: "education", label: "Education", href: "education.html", icon: "fa-graduation-cap" },
    { id: "contact", label: "Contact", href: "contact.html", icon: "fa-paper-plane" }
  ];

  const PALETTE_ITEMS = [
    { group: "Pages", label: "Home & Scholarly Overview", hint: "index.html", icon: "fa-house", href: "index.html" },
    { group: "Pages", label: "Research Pillars, Theses & Fall 2027 MSc Profile", hint: "4 Pillars · Theses · CV", icon: "fa-microscope", href: "research.html" },
    { group: "Pages", label: "Experience, Competencies & Software Stack", hint: "Research & Industry Roles", icon: "fa-briefcase", href: "experience.html" },
    { group: "Pages", label: "GIST 8125 Capstone Final Report — Renewal Development", hint: "Full Report + Appendix C", icon: "fa-file-lines", href: "capstone.html" },
    { group: "Pages", label: "Custom ArcGIS Pro Toolbox (.atbx) & Attribute Editor", hint: "5 Tools + Desktop App", icon: "fa-toolbox", href: "toolbox.html" },
    { group: "Pages", label: "Interactive GIS Lab & Dashboards", hint: "6 Live Web GIS Tools", icon: "fa-map-location-dot", href: "gis-lab.html" },
    { group: "Pages", label: "Education, Official Transcripts & Certifications", hint: "4 Degrees · ECCE · Certs", icon: "fa-graduation-cap", href: "education.html" },
    { group: "Pages", label: "Printable Academic CV & ATS Résumé", hint: "Print / Official PDF", icon: "fa-file-pdf", href: "resume.html" },
    { group: "Pages", label: "Contact & Research Collaboration", hint: "Email · vCard · Links", icon: "fa-paper-plane", href: "contact.html" },
    { group: "Publications & PDFs", label: "Official Academic CV (PDF, 3 Pages)", hint: "Maple Ridge, BC · 2026", icon: "fa-file-pdf", href: "docs/Esha_Karim_Academic_CV.pdf" },
    { group: "Publications & PDFs", label: "MSc Thesis — Regulatory Authorities in Bangladesh RMG (2016)", hint: "Stockholm Univ. · 65 pp.", icon: "fa-book", href: "docs/Karim_2016_MSc_Thesis_Stockholm_University.pdf" },
    { group: "Publications & PDFs", label: "MBA Report — CRG & Credit Risk Prediction at EBL (2017)", hint: "IBA Dhaka · 40 pp.", icon: "fa-book-open", href: "docs/Karim_2017_MBA_Report_Credit_Risk_Prediction.pdf" },
    { group: "Publications & PDFs", label: "GIST 8125 Capstone Final Report PDF (May 2026)", hint: "BCIT / Renewal · 23 pp.", icon: "fa-file-arrow-down", href: "docs/GIST8125_Final_Report_Renewal_Development.pdf" },
    { group: "GIS Lab Tools", label: "Vancouver Kingsway 2021 Census Dashboard", hint: "674 Real Blocks + Charts", icon: "fa-chart-column", href: "gis-lab.html#census" },
    { group: "GIS Lab Tools", label: "Geodesic Distance Calculator (No-PHP)", hint: "Click Map · Haversine · CSV", icon: "fa-route", href: "gis-lab.html#distance" },
    { group: "GIS Lab Tools", label: "Vancouver Climate Normals Dashboard", hint: "Climograph + 3 Stations", icon: "fa-cloud-sun-rain", href: "gis-lab.html#climate" },
    { group: "GIS Lab Tools", label: "Origin & Habitat World Journey Map", hint: "Dhaka → Europe → BC", icon: "fa-earth-americas", href: "gis-lab.html#journey" },
    { group: "GIS Lab Tools", label: "Multi-Layer Web GIS & WMS Explorer", hint: "GeoBC / OSM / Basemaps", icon: "fa-layer-group", href: "gis-lab.html#wms" },
    { group: "GIS Lab Tools", label: "GIS Dictionary & 3D Word Cloud", hint: "63 Terms + Live API", icon: "fa-book-atlas", href: "gis-lab.html#dictionary" },
    { group: "Research & Tools", label: "Appendix C — Full ArcPy Hazard Typification Script", hint: "categorise_hazards.py", icon: "fa-code", href: "capstone.html#appendix-c" },
    { group: "Research & Tools", label: "Attribute Editor for ArcGIS Pro", hint: "Desktop App + .pyt Toolbox", icon: "fa-sliders", href: "toolbox.html#attribute-editor" },
    { group: "Actions", label: "Download Attribute_Editor.zip", hint: "24 KB · Python/Tkinter/ArcPy", icon: "fa-file-zipper", href: "tools/Attribute_Editor.zip", download: true },
    { group: "Actions", label: "Download ArcGIS_Script_Tools.atbx", hint: "34 KB · ArcGIS Pro", icon: "fa-download", href: "ArcGIS_Script_Tools.atbx", download: true },
    { group: "Actions", label: "Copy Email (ekarim4@my.bcit.ca)", hint: "Clipboard", icon: "fa-copy", action: "copy-email" },
    { group: "Actions", label: "Download Contact vCard (.vcf)", hint: "Add to Contacts", icon: "fa-address-card", action: "vcard" },
    { group: "Actions", label: "Cycle Theme (Auto / Light / Dark)", hint: "Appearance", icon: "fa-circle-half-stroke", action: "theme" }
  ];

  /* ---------- Theme Engine ---------- */
  const THEME_KEY = "ek_portfolio_theme";
  const mql = window.matchMedia("(prefers-color-scheme: dark)");

  function getThemeMode() {
    return localStorage.getItem(THEME_KEY) || "auto";
  }

  function applyTheme(mode) {
    const dark = mode === "dark" || (mode === "auto" && mql.matches);
    document.documentElement.classList.toggle("dark", dark);
    document.documentElement.dataset.themeMode = mode;

    const btn = document.getElementById("theme-toggle-btn");
    if (btn) {
      const iconMap = { auto: "fa-circle-half-stroke", light: "fa-sun", dark: "fa-moon" };
      const labelMap = { auto: "Theme: Auto (System)", light: "Theme: Light Mode", dark: "Theme: Dark Mode" };
      btn.innerHTML = `<i class="fa-solid ${iconMap[mode] || iconMap.auto}"></i>`;
      btn.title = `${labelMap[mode] || labelMap.auto} — click to switch`;
      btn.setAttribute("aria-label", btn.title);
    }
    window.dispatchEvent(new CustomEvent("ek:themechange", { detail: { mode, dark } }));
  }

  function cycleTheme() {
    const order = ["auto", "light", "dark"];
    const cur = getThemeMode();
    const next = order[(order.indexOf(cur) + 1) % order.length];
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
    showToast(`Theme switched to ${next.charAt(0).toUpperCase() + next.slice(1)} mode`);
  }

  // Apply immediately before paint if script is in head/early
  applyTheme(getThemeMode());
  mql.addEventListener("change", () => {
    if (getThemeMode() === "auto") applyTheme("auto");
  });

  /* ---------- Toast ---------- */
  let toastTimer = null;
  function showToast(message, icon = "fa-circle-check") {
    let el = document.getElementById("ek-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "ek-toast";
      el.className = "toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.innerHTML = `<i class="fa-solid ${icon}"></i><span>${escapeHtml(message)}</span>`;
    requestAnimationFrame(() => el.classList.add("is-visible"));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-visible"), 3400);
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  }

  /* ---------- Copy to Clipboard ---------- */
  function copyText(text, toastLabel = "Copied to clipboard") {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => showToast(toastLabel)).catch(() => fallbackCopy(text, toastLabel));
    } else {
      fallbackCopy(text, toastLabel);
    }
  }

  function fallbackCopy(text, toastLabel) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (_) {}
    document.body.removeChild(ta);
    showToast(toastLabel);
  }

  /* ---------- vCard Generator ---------- */
  function downloadVCard() {
    const vcf = [
      "BEGIN:VCARD",
      "VERSION:3.0",
      "N:Karim;Esha;;;",
      "FN:Esha Karim (BTech GIS Candidate, MSc, MBA, BBA)",
      "TITLE:Geospatial Researcher & GIS Analyst (ECCE Student Associate)",
      "ORG:Department of National Defence (Environment Team) / BCIT GIS",
      "TEL;TYPE=CELL,VOICE:+1-236-971-0731",
      "EMAIL;TYPE=PREF,INTERNET:ekarim4@my.bcit.ca",
      "ADR;TYPE=HOME:;;Maple Ridge;BC;;Canada",
      "URL:https://eshakarim.github.io",
      "X-SOCIALPROFILE;TYPE=linkedin:https://www.linkedin.com/in/eshakarim",
      "X-SOCIALPROFILE;TYPE=github:https://github.com/EshaKarim",
      "NOTE:Geospatial Data Science, Computational Ecology & Bioacoustics, MCDA, Environmental Governance, Python/ArcPy, R (wildrtrax), PostgreSQL/PostGIS.",
      "END:VCARD"
    ].join("\r\n");
    const blob = new Blob([vcf], { type: "text/vcard;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Esha_Karim_GIS_Analytics.vcf";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast("Downloaded Esha_Karim_GIS_Analytics.vcf", "fa-address-card");
  }

  /* ---------- Header & Footer Injection ---------- */
  function buildHeader(activePage) {
    const header = document.getElementById("site-header");
    if (!header) return;
    header.className = "site-header";

    const navHtml = NAV_ITEMS.map(
      (item) => `<a href="${item.href}" class="${item.id === activePage ? "is-active" : ""}">${item.label}</a>`
    ).join("");

    const mobileHtml = NAV_ITEMS.map(
      (item) => `<a href="${item.href}" class="${item.id === activePage ? "is-active" : ""}"><i class="fa-solid ${item.icon}"></i><span>${item.label}</span></a>`
    ).join("") +
      `<a href="capstone.html" class="${activePage === "capstone" ? "is-active" : ""}"><i class="fa-solid fa-file-lines"></i><span>GIST 8125 Report</span></a>` +
      `<a href="resume.html" class="${activePage === "resume" ? "is-active" : ""}"><i class="fa-solid fa-file-pdf"></i><span>Academic CV / Résumé</span></a>`;

    header.innerHTML = `
      <a class="skip-link" href="#main-content">Skip to content</a>
      <div class="container header-inner">
        <a href="index.html" class="brand" aria-label="Esha Karim Home">
          <span class="brand-mark">EK</span>
          <span class="brand-text">
            <strong>Esha Karim</strong>
            <small>Geospatial Research · GIS · Data</small>
          </span>
        </a>

        <nav class="main-nav" aria-label="Primary Navigation">
          ${navHtml}
        </nav>

        <div class="header-actions">
          <button type="button" class="search-trigger" id="cmdk-trigger" title="Quick Jump (Ctrl+K)">
            <i class="fa-solid fa-magnifying-glass"></i>
            <span class="label">Quick jump…</span>
            <span class="kbd">Ctrl K</span>
          </button>
          <a href="resume.html" class="btn btn-primary btn-sm header-resume" title="Open Academic CV & Printable Résumé">
            <i class="fa-regular fa-file-pdf"></i><span>CV</span>
          </a>
          <button type="button" class="icon-btn" id="theme-toggle-btn" title="Switch Theme"></button>
          <button type="button" class="icon-btn menu-toggle" id="mobile-menu-btn" aria-label="Open menu" aria-expanded="false">
            <i class="fa-solid fa-bars"></i>
          </button>
        </div>
      </div>
      <div class="scroll-progress" aria-hidden="true"><span id="scroll-progress-bar"></span></div>
      <div class="mobile-menu" id="mobile-menu" aria-label="Mobile Navigation">${mobileHtml}</div>
    `;

    applyTheme(getThemeMode());

    document.getElementById("theme-toggle-btn").addEventListener("click", cycleTheme);
    document.getElementById("cmdk-trigger").addEventListener("click", openCommandPalette);

    const menuBtn = document.getElementById("mobile-menu-btn");
    const menuEl = document.getElementById("mobile-menu");
    menuBtn.addEventListener("click", () => {
      const open = menuEl.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", String(open));
      menuBtn.innerHTML = `<i class="fa-solid ${open ? "fa-xmark" : "fa-bars"}"></i>`;
    });
    document.addEventListener("click", (e) => {
      if (menuEl.classList.contains("is-open") && !header.contains(e.target)) {
        menuEl.classList.remove("is-open");
        menuBtn.setAttribute("aria-expanded", "false");
        menuBtn.innerHTML = `<i class="fa-solid fa-bars"></i>`;
      }
    });
  }

  function buildFooter() {
    const footer = document.getElementById("site-footer");
    if (!footer) return;
    footer.className = "site-footer";
    footer.innerHTML = `
      <div class="container">
        <div class="footer-grid">
          <div class="footer-brand">
            <a href="index.html" class="brand">
              <span class="brand-mark">EK</span>
              <span class="brand-text">
                <strong>Esha Karim</strong>
                <small>BTech GIS Candidate · MSc · MBA · BBA</small>
              </span>
            </a>
            <p>
              Geospatial researcher in Maple Ridge, BC (BCIT ECCE Student Associate · DND Environment Team) — pursuing a thesis-based MSc (Fall 2027) in spatial data science, wildfire &amp; multi-hazard modelling, and computational ecology.
            </p>
            <div class="socials">
              <a href="https://www.linkedin.com/in/eshakarim" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn" title="LinkedIn"><i class="fa-brands fa-linkedin-in"></i></a>
              <a href="https://github.com/EshaKarim" target="_blank" rel="noopener noreferrer" aria-label="GitHub" title="GitHub"><i class="fa-brands fa-github"></i></a>
              <a href="mailto:ekarim4@my.bcit.ca" aria-label="Email" title="Email ekarim4@my.bcit.ca"><i class="fa-regular fa-envelope"></i></a>
              <a href="docs/Esha_Karim_Academic_CV.pdf" target="_blank" rel="noopener" aria-label="Academic CV PDF" title="Download Official Academic CV (PDF)"><i class="fa-regular fa-file-pdf"></i></a>
            </div>
          </div>

          <div>
            <h4>Research &amp; Portfolio</h4>
            <ul class="footer-list">
              <li><a href="research.html">Research, Theses &amp; Talks</a></li>
              <li><a href="capstone.html">GIST 8125 Final Report</a></li>
              <li><a href="experience.html">Research &amp; Work Experience</a></li>
              <li><a href="toolbox.html">ArcGIS Toolboxes &amp; Apps</a></li>
              <li><a href="education.html">Education &amp; Transcripts</a></li>
              <li><a href="resume.html">Academic CV &amp; Résumé</a></li>
            </ul>
          </div>

          <div>
            <h4>Documents &amp; GIS Lab</h4>
            <ul class="footer-list">
              <li><a href="docs/Esha_Karim_Academic_CV.pdf" target="_blank" rel="noopener">Academic CV (PDF, 3 pp.)</a></li>
              <li><a href="docs/Karim_2016_MSc_Thesis_Stockholm_University.pdf" target="_blank" rel="noopener">MSc Thesis · Stockholm (2016)</a></li>
              <li><a href="docs/Karim_2017_MBA_Report_Credit_Risk_Prediction.pdf" target="_blank" rel="noopener">MBA Report · IBA (2017)</a></li>
              <li><a href="docs/GIST8125_Final_Report_Renewal_Development.pdf" target="_blank" rel="noopener">GIST 8125 Report · BCIT (2026)</a></li>
              <li><a href="gis-lab.html#census">Vancouver 2021 Census Lab</a></li>
              <li><a href="gis-lab.html#dictionary">GIS Dictionary &amp; Tools</a></li>
            </ul>
          </div>

          <div>
            <h4>Direct Contact</h4>
            <ul class="footer-list">
              <li><i class="fa-solid fa-location-dot" style="color:var(--neon);width:18px"></i> Maple Ridge, BC, Canada</li>
              <li><i class="fa-solid fa-phone" style="color:var(--neon);width:18px"></i> <a href="tel:+12369710731">(236) 971-0731</a></li>
              <li><i class="fa-regular fa-envelope" style="color:var(--neon);width:18px"></i> <a href="mailto:ekarim4@my.bcit.ca">ekarim4@my.bcit.ca</a></li>
              <li><a href="#" id="footer-vcard-link"><i class="fa-regular fa-address-card" style="color:var(--neon);width:18px"></i> Download Contact vCard</a></li>
              <li><a href="tools/Attribute_Editor.zip" download="Attribute_Editor.zip"><i class="fa-solid fa-file-zipper" style="color:var(--neon);width:18px"></i> Attribute Editor (.zip)</a></li>
              <li><a href="ArcGIS_Script_Tools.atbx" download><i class="fa-solid fa-download" style="color:var(--neon);width:18px"></i> ArcGIS Toolbox (.atbx)</a></li>
            </ul>
          </div>
        </div>

        <div class="footer-bottom">
          <div>&copy; 2025–2026 Esha Karim. Hosted statically on GitHub Pages (zero PHP / 100% client-side).</div>
          <div>Built upon BCIT GIS coursework (GIST 7130 / GIST 8125) · Leaflet · Chart.js · OpenStreetMap · Statistics Canada 2021 Census · ECCC Normals.</div>
        </div>
      </div>
    `;

    const vcardLink = document.getElementById("footer-vcard-link");
    if (vcardLink) {
      vcardLink.addEventListener("click", (e) => {
        e.preventDefault();
        downloadVCard();
      });
    }
  }

  /* ---------- Command Palette (Ctrl+K) ---------- */
  let paletteBackdrop = null;
  let paletteIndex = 0;
  let paletteFiltered = [];

  function ensurePalette() {
    if (paletteBackdrop) return;
    paletteBackdrop = document.createElement("div");
    paletteBackdrop.className = "modal-backdrop";
    paletteBackdrop.id = "cmdk-backdrop";
    paletteBackdrop.innerHTML = `
      <div class="modal cmdk" role="dialog" aria-modal="true" aria-label="Quick Jump Command Palette">
        <div class="cmdk-input-wrap">
          <i class="fa-solid fa-magnifying-glass"></i>
          <input type="text" class="cmdk-input" id="cmdk-input" placeholder="Search pages, GIS tools, capstone report, actions…" autocomplete="off" />
          <kbd>ESC</kbd>
        </div>
        <ul class="cmdk-list" id="cmdk-list"></ul>
        <div class="cmdk-foot">
          <span><kbd>↑</kbd> <kbd>↓</kbd> Navigate</span>
          <span><kbd>Enter</kbd> Open</span>
          <span><kbd>Esc</kbd> Close</span>
        </div>
      </div>
    `;
    document.body.appendChild(paletteBackdrop);

    paletteBackdrop.addEventListener("click", (e) => {
      if (e.target === paletteBackdrop) closeCommandPalette();
    });

    const input = document.getElementById("cmdk-input");
    input.addEventListener("input", () => renderPaletteList(input.value));
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        paletteIndex = (paletteIndex + 1) % Math.max(1, paletteFiltered.length);
        highlightPaletteRow();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        paletteIndex = (paletteIndex - 1 + Math.max(1, paletteFiltered.length)) % Math.max(1, paletteFiltered.length);
        highlightPaletteRow();
      } else if (e.key === "Enter" && paletteFiltered[paletteIndex]) {
        e.preventDefault();
        runPaletteItem(paletteFiltered[paletteIndex]);
      } else if (e.key === "Escape") {
        closeCommandPalette();
      }
    });
  }

  function renderPaletteList(query) {
    const q = (query || "").trim().toLowerCase();
    paletteFiltered = PALETTE_ITEMS.filter(
      (item) => !q || `${item.group} ${item.label} ${item.hint}`.toLowerCase().includes(q)
    );
    paletteIndex = 0;
    const list = document.getElementById("cmdk-list");
    if (!paletteFiltered.length) {
      list.innerHTML = `<li class="cmdk-empty">No matching destinations for "${escapeHtml(query)}"</li>`;
      return;
    }

    let html = "";
    let lastGroup = "";
    paletteFiltered.forEach((item, idx) => {
      if (item.group !== lastGroup) {
        html += `<li class="cmdk-group">${escapeHtml(item.group)}</li>`;
        lastGroup = item.group;
      }
      html += `
        <li class="cmdk-item ${idx === 0 ? "is-active" : ""}" data-idx="${idx}">
          <i class="fa-solid ${item.icon}"></i>
          <span>${escapeHtml(item.label)}</span>
          <span class="hint">${escapeHtml(item.hint)}</span>
        </li>`;
    });
    list.innerHTML = html;

    list.querySelectorAll(".cmdk-item").forEach((row) => {
      row.addEventListener("mouseenter", () => {
        paletteIndex = Number(row.dataset.idx);
        highlightPaletteRow();
      });
      row.addEventListener("click", () => runPaletteItem(paletteFiltered[Number(row.dataset.idx)]));
    });
  }

  function highlightPaletteRow() {
    const rows = document.querySelectorAll("#cmdk-list .cmdk-item");
    rows.forEach((r, i) => {
      r.classList.toggle("is-active", i === paletteIndex);
      if (i === paletteIndex) r.scrollIntoView({ block: "nearest" });
    });
  }

  function runPaletteItem(item) {
    closeCommandPalette();
    if (item.action === "copy-email") {
      copyText("ekarim4@my.bcit.ca", "Copied ekarim4@my.bcit.ca");
    } else if (item.action === "vcard") {
      downloadVCard();
    } else if (item.action === "theme") {
      cycleTheme();
    } else if (item.download) {
      const a = document.createElement("a");
      a.href = item.href;
      a.download = "";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      showToast(`Downloading ${item.href.split("/").pop()}`, "fa-download");
    } else if (item.href) {
      window.location.href = item.href;
    }
  }

  function openCommandPalette() {
    ensurePalette();
    paletteBackdrop.classList.add("is-open");
    const input = document.getElementById("cmdk-input");
    input.value = "";
    renderPaletteList("");
    setTimeout(() => input.focus(), 40);
  }

  function closeCommandPalette() {
    if (paletteBackdrop) paletteBackdrop.classList.remove("is-open");
  }

  /* ---------- Topographic Contour Canvas (Hero Visual Signature) ---------- */
  function initTopoCanvases() {
    const canvases = document.querySelectorAll("canvas.topo-canvas");
    if (!canvases.length) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    canvases.forEach((canvas) => {
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      let w = 0, h = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
      function resize() {
        const rect = canvas.parentElement.getBoundingClientRect();
        w = Math.max(300, rect.width);
        h = Math.max(240, rect.height);
        canvas.width = w * dpr;
        canvas.height = h * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
      resize();
      window.addEventListener("resize", resize);

      let t = 0;
      const lines = 16;
      function draw() {
        ctx.clearRect(0, 0, w, h);

        // Soft glowing topographic waves
        for (let i = 0; i < lines; i++) {
          const ratio = i / (lines - 1);
          const baseY = h * (0.14 + ratio * 0.78);
          ctx.beginPath();
          for (let x = 0; x <= w; x += 18) {
            const nx = x / w;
            const elev =
              Math.sin(nx * 5.2 + t * 0.45 + i * 0.42) * 26 +
              Math.cos(nx * 2.7 - t * 0.3 + i * 0.65) * 18 +
              Math.sin(nx * 10.5 + i * 0.25) * 6;
            const y = baseY + elev;
            if (x === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          const alpha = 0.06 + (1 - Math.abs(ratio - 0.5)) * 0.14;
          ctx.strokeStyle = i % 3 === 0
            ? `rgba(0, 242, 255, ${alpha})`
            : `rgba(45, 212, 191, ${alpha * 0.85})`;
          ctx.lineWidth = i % 4 === 0 ? 1.4 : 0.9;
          ctx.stroke();
        }

        // Subtle geospatial coordinate reticles
        const points = [
          { x: w * 0.16, y: h * 0.28, label: "49.2500° N" },
          { x: w * 0.82, y: h * 0.34, label: "123.0600° W" },
          { x: w * 0.74, y: h * 0.72, label: "EPSG:3005" }
        ];
        ctx.font = "11px 'JetBrains Mono', monospace";
        points.forEach((p, idx) => {
          const pulse = 0.5 + 0.5 * Math.sin(t * 1.4 + idx * 2.1);
          ctx.beginPath();
          ctx.arc(p.x, p.y, 2.5, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(0, 242, 255, ${0.4 + pulse * 0.45})`;
          ctx.fill();

          ctx.beginPath();
          ctx.arc(p.x, p.y, 8 + pulse * 5, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(0, 242, 255, ${0.22 - pulse * 0.1})`;
          ctx.lineWidth = 1;
          ctx.stroke();

          ctx.fillStyle = "rgba(0, 242, 255, 0.42)";
          ctx.fillText(p.label, p.x + 14, p.y + 4);
        });

        if (!reduced) {
          t += 0.012;
          requestAnimationFrame(draw);
        }
      }
      draw();
    });
  }

  /* ---------- Scroll Effects, Reveal & Counters ---------- */
  function initScrollAndReveal() {
    const header = document.getElementById("site-header");
    const bar = document.getElementById("scroll-progress-bar");

    // Back-to-top button
    const btt = document.createElement("button");
    btt.type = "button";
    btt.className = "back-to-top";
    btt.setAttribute("aria-label", "Back to top");
    btt.innerHTML = `<i class="fa-solid fa-arrow-up"></i>`;
    btt.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    document.body.appendChild(btt);

    function onScroll() {
      const y = window.scrollY;
      const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      if (header) header.classList.toggle("is-scrolled", y > 16);
      if (bar) bar.style.width = `${Math.min(100, (y / max) * 100)}%`;
      btt.classList.toggle("is-visible", y > 420);
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();

    // Reveal observer
    const reveals = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window && reveals.length) {
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              io.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.08, rootMargin: "0px 0px -30px 0px" }
      );
      reveals.forEach((el) => io.observe(el));
    } else {
      reveals.forEach((el) => el.classList.add("is-visible"));
    }

    // Animated counters
    const counters = document.querySelectorAll("[data-count]");
    if ("IntersectionObserver" in window && counters.length) {
      const cio = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            const el = entry.target;
            const target = parseFloat(el.dataset.count);
            const suffix = el.dataset.suffix || "";
            const decimals = (el.dataset.count.split(".")[1] || "").length;
            const start = performance.now();
            const dur = 950;
            function step(now) {
              const p = Math.min(1, (now - start) / dur);
              const eased = 1 - Math.pow(1 - p, 3);
              const val = target * eased;
              el.textContent = (decimals ? val.toFixed(decimals) : Math.round(val).toLocaleString()) + suffix;
              if (p < 1) requestAnimationFrame(step);
            }
            requestAnimationFrame(step);
            cio.unobserve(el);
          });
        },
        { threshold: 0.3 }
      );
      counters.forEach((el) => cio.observe(el));
    }
  }

  /* ---------- Rotating Typewriter ---------- */
  function initRotators() {
    document.querySelectorAll("[data-rotate]").forEach((el) => {
      const phrases = el.dataset.rotate.split("|").map((s) => s.trim()).filter(Boolean);
      if (!phrases.length) return;
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        el.textContent = phrases[0];
        return;
      }
      let pIdx = 0, cIdx = phrases[0].length, deleting = false;
      el.textContent = phrases[0];
      function tick() {
        const phrase = phrases[pIdx];
        if (!deleting) {
          cIdx++;
          el.textContent = phrase.slice(0, cIdx);
          if (cIdx >= phrase.length) {
            deleting = true;
            setTimeout(tick, 2200);
            return;
          }
          setTimeout(tick, 55);
        } else {
          cIdx--;
          el.textContent = phrase.slice(0, Math.max(0, cIdx));
          if (cIdx <= 0) {
            deleting = false;
            pIdx = (pIdx + 1) % phrases.length;
            setTimeout(tick, 280);
            return;
          }
          setTimeout(tick, 28);
        }
      }
      setTimeout(() => { deleting = true; tick(); }, 2200);
    });
  }

  /* ---------- Delegated Copy Buttons ---------- */
  function initCopyHandlers() {
    document.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-copy]");
      if (!btn) return;
      const val = btn.dataset.copy;
      const label = btn.dataset.copyLabel || "Copied to clipboard";
      copyText(val, label);
    });
  }

  /* ---------- Keyboard Shortcuts ---------- */
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (paletteBackdrop && paletteBackdrop.classList.contains("is-open")) {
        closeCommandPalette();
      } else {
        openCommandPalette();
      }
    }
  });

  /* ---------- Boot ---------- */
  document.addEventListener("DOMContentLoaded", () => {
    const pageId = document.body.dataset.page || "home";
    buildHeader(pageId);
    buildFooter();
    initTopoCanvases();
    initScrollAndReveal();
    initRotators();
    initCopyHandlers();
  });

  // Public helpers for page scripts
  window.EK = {
    showToast,
    copyText,
    downloadVCard,
    cycleTheme,
    getThemeMode,
    openCommandPalette,
    escapeHtml
  };
})();
