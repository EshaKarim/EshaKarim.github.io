/* ==========================================================================
   Esha Karim — Minimalist Academic Site Chrome, Theme Toggle & Quick Jump
   100% static GitHub Pages compatible.
   ========================================================================== */
(function () {
  "use strict";

  const NAV_ITEMS = [
    { id: "home", label: "About", href: "index.html" },
    { id: "research", label: "Research", href: "research.html" },
    { id: "toolbox", label: "Projects & Tools", href: "toolbox.html" },
    { id: "experience", label: "Experience", href: "experience.html" },
    { id: "education", label: "Education", href: "education.html" },
    { id: "resume", label: "CV", href: "resume.html" },
    { id: "contact", label: "Contact", href: "contact.html" }
  ];

  const PALETTE_ITEMS = [
    { group: "Academic Pages", label: "About & CV Overview", hint: "index.html", icon: "fa-user-graduate", href: "index.html" },
    { group: "Academic Pages", label: "Research Interests, Theses & Applied Reports", hint: "research.html", icon: "fa-microscope", href: "research.html" },
    { group: "Academic Pages", label: "Applied Projects & Open-Source GIS Tools", hint: "toolbox.html", icon: "fa-toolbox", href: "toolbox.html" },
    { group: "Academic Pages", label: "Research Experience, Skills & Work History", hint: "experience.html", icon: "fa-briefcase", href: "experience.html" },
    { group: "Academic Pages", label: "Education, Transcripts & Certifications", hint: "education.html", icon: "fa-graduation-cap", href: "education.html" },
    { group: "Academic Pages", label: "Curriculum Vitae & Printable Résumé", hint: "resume.html", icon: "fa-file-lines", href: "resume.html" },
    { group: "Academic Pages", label: "Contact & Fall 2027 MSc Inquiries", hint: "contact.html", icon: "fa-envelope", href: "contact.html" },
    { group: "Theses & Project Reports", label: "Official Academic CV (PDF, 3 pp.)", hint: "PDF", icon: "fa-file-pdf", href: "docs/Esha_Karim_Academic_CV.pdf" },
    { group: "Theses & Project Reports", label: "MSc Dissertation — Regulatory Authorities in Bangladesh RMG (2016)", hint: "Stockholm Univ.", icon: "fa-book", href: "docs/Karim_2016_MSc_Thesis_Stockholm_University.pdf" },
    { group: "Theses & Project Reports", label: "MBA Thesis Report — CRG & Credit Risk Prediction at EBL (2017)", hint: "IBA Dhaka", icon: "fa-book-open", href: "docs/Karim_2017_MBA_Report_Credit_Risk_Prediction.pdf" },
    { group: "Theses & Project Reports", label: "GIST 8125 Applied Project Report — Renewal Development (2026)", hint: "capstone.html", icon: "fa-file-contract", href: "capstone.html" },
    { group: "Theses & Project Reports", label: "VanVolt — Esri Canada ECCE App Challenge (Team_SET)", hint: "GitHub ↗", icon: "fa-bolt", href: "https://github.com/EsriCanada-CE/ecce-app-challenge-2026/tree/gh-pages/Team_SET" },
    { group: "Software & Archive", label: "Attribute Editor for ArcGIS Pro (.zip & Full Source)", hint: "Python / ArcPy", icon: "fa-code", href: "toolbox.html#attribute-editor" },
    { group: "Software & Archive", label: "ArcGIS_Script_Tools.atbx (5 Geoprocessing Tools)", hint: ".atbx", icon: "fa-download", href: "toolbox.html#atbx-tools" },
    { group: "Software & Archive", label: "BCIT Web GIS Coursework Archive (Maps & Dashboards)", hint: "gis-lab.html", icon: "fa-map", href: "gis-lab.html" },
    { group: "Actions", label: "Copy Email (ekarim4@my.bcit.ca)", hint: "Clipboard", icon: "fa-copy", action: "copy-email" },
    { group: "Actions", label: "Download Contact vCard (.vcf)", hint: "vCard", icon: "fa-address-card", action: "vcard" },
    { group: "Actions", label: "Switch Theme (Auto / Light / Dark)", hint: "Appearance", icon: "fa-circle-half-stroke", action: "theme" }
  ];

  /* ---------- Theme Engine ---------- */
  const THEME_KEY = "ek_portfolio_theme";
  const mql = window.matchMedia("(prefers-color-scheme: dark)");

  function getThemeMode() {
    return localStorage.getItem(THEME_KEY) || "light";
  }

  function applyTheme(mode) {
    const dark = mode === "dark" || (mode === "auto" && mql.matches);
    document.documentElement.classList.toggle("dark", dark);
    document.documentElement.dataset.themeMode = mode;

    const btn = document.getElementById("theme-toggle-btn");
    if (btn) {
      const iconMap = { light: "fa-sun", dark: "fa-moon", auto: "fa-circle-half-stroke" };
      const labelMap = { light: "Light theme (click for Dark)", dark: "Dark theme (click for Auto)", auto: "System theme (click for Light)" };
      btn.innerHTML = `<i class="fa-solid ${iconMap[mode] || iconMap.light}"></i>`;
      btn.title = labelMap[mode] || labelMap.light;
      btn.setAttribute("aria-label", btn.title);
    }
    window.dispatchEvent(new CustomEvent("ek:themechange", { detail: { mode, dark } }));
  }

  function cycleTheme() {
    const order = ["light", "dark", "auto"];
    const cur = getThemeMode();
    const next = order[(order.indexOf(cur) + 1) % order.length];
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
    showToast(`Appearance: ${next.charAt(0).toUpperCase() + next.slice(1)}`);
  }

  applyTheme(getThemeMode());
  mql.addEventListener("change", () => {
    if (getThemeMode() === "auto") applyTheme("auto");
  });

  /* ---------- Toast & Clipboard ---------- */
  let toastTimer = null;
  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  }

  function showToast(message) {
    let el = document.getElementById("ek-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "ek-toast";
      el.className = "toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.innerHTML = `<span>${escapeHtml(message)}</span>`;
    requestAnimationFrame(() => el.classList.add("is-visible"));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-visible"), 2800);
  }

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
      "TITLE:GIS Student (Environment Team, DND) & ECCE Student Associate",
      "ORG:Department of National Defence / British Columbia Institute of Technology",
      "TEL;TYPE=CELL,VOICE:+1-236-971-0731",
      "EMAIL;TYPE=PREF,INTERNET:ekarim4@my.bcit.ca",
      "ADR;TYPE=HOME:;;Maple Ridge;BC;;Canada",
      "URL:https://eshakarim.github.io",
      "X-SOCIALPROFILE;TYPE=linkedin:https://www.linkedin.com/in/eshakarim",
      "X-SOCIALPROFILE;TYPE=github:https://github.com/EshaKarim",
      "NOTE:Spatial Data Science, Multi-Hazard & Wildfire Modelling, Computational Ecology & Bioacoustics, MCDA, Environmental Governance.",
      "END:VCARD"
    ].join("\r\n");
    const blob = new Blob([vcf], { type: "text/vcard;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Esha_Karim.vcf";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast("Downloaded Esha_Karim.vcf");
  }

  /* ---------- Minimal Header & Footer ---------- */
  function buildHeader(activePage) {
    const header = document.getElementById("site-header");
    if (!header) return;
    header.className = "site-header";

    // Highlight Projects & Tools when viewing GIST 8125 report or GIS Lab archive
    const navMatch = (activePage === "capstone" || activePage === "gis-lab") ? "toolbox" : activePage;

    const navHtml = NAV_ITEMS.map(
      (item) => `<a href="${item.href}" class="${item.id === navMatch ? "is-active" : ""}">${item.label}</a>`
    ).join("");

    const mobileHtml = NAV_ITEMS.map(
      (item) => `<a href="${item.href}" class="${item.id === navMatch ? "is-active" : ""}">${item.label}</a>`
    ).join("");

    header.innerHTML = `
      <a class="skip-link" href="#main-content">Skip to content</a>
      <div class="container header-inner">
        <a href="index.html" class="brand">Esha Karim</a>

        <nav class="main-nav" aria-label="Primary Navigation">
          ${navHtml}
        </nav>

        <div class="header-actions">
          <button type="button" class="icon-btn" id="theme-toggle-btn" title="Switch Theme"></button>
          <button type="button" class="icon-btn menu-toggle" id="mobile-menu-btn" aria-label="Open menu" aria-expanded="false">
            <i class="fa-solid fa-bars"></i>
          </button>
        </div>
      </div>
      <div class="mobile-menu" id="mobile-menu" aria-label="Mobile Navigation">${mobileHtml}</div>
    `;

    applyTheme(getThemeMode());

    document.getElementById("theme-toggle-btn").addEventListener("click", cycleTheme);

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
        <div class="footer-row">
          <div>
            &copy; 2026 Esha Karim &middot; Maple Ridge, BC, Canada &middot; <span class="mono xsmall">49.22° N, 122.60° W</span>
          </div>
          <div class="footer-links">
            <a href="mailto:ekarim4@my.bcit.ca">ekarim4@my.bcit.ca</a>
            <a href="docs/Esha_Karim_Academic_CV.pdf" target="_blank" rel="noopener">CV (PDF)</a>
            <a href="https://www.linkedin.com/in/eshakarim" target="_blank" rel="noopener noreferrer">LinkedIn</a>
            <a href="https://github.com/EshaKarim" target="_blank" rel="noopener noreferrer">GitHub</a>
            <a href="gis-lab.html">Web GIS Coursework</a>
          </div>
        </div>
      </div>
    `;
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
      <div class="modal" role="dialog" aria-modal="true" aria-label="Quick Navigation">
        <div class="cmdk-input-wrap">
          <i class="fa-solid fa-magnifying-glass"></i>
          <input type="text" class="cmdk-input" id="cmdk-input" placeholder="Jump to section, thesis PDF, or project…" autocomplete="off" />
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
      list.innerHTML = `<li class="cmdk-empty">No matches for "${escapeHtml(query)}"</li>`;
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
    document.querySelectorAll("#cmdk-list .cmdk-item").forEach((r, i) => {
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
    } else if (item.href) {
      if (item.href.startsWith("http")) {
        window.open(item.href, "_blank", "noopener,noreferrer");
      } else {
        window.location.href = item.href;
      }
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

  /* ---------- Delegated Copy Buttons & Keyboard Shortcut ---------- */
  document.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-copy]");
    if (!btn) return;
    copyText(btn.dataset.copy, btn.dataset.copyLabel || "Copied to clipboard");
  });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (paletteBackdrop && paletteBackdrop.classList.contains("is-open")) closeCommandPalette();
      else openCommandPalette();
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    const pageId = document.body.dataset.page || "home";
    buildHeader(pageId);
    buildFooter();
  });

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
