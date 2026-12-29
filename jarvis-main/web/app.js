(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  $("year").textContent = new Date().getFullYear();

  const menuToggle = $("menuToggle");
  const siteNav = $("siteNav");
  menuToggle.addEventListener("click", () => {
    const open = siteNav.classList.toggle("open");
    menuToggle.setAttribute("aria-expanded", String(open));
    menuToggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
  });
  siteNav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => {
    siteNav.classList.remove("open");
    menuToggle.setAttribute("aria-expanded", "false");
  }));

  const modes = {
    personal: {
      eyebrow: "YOUR EVERYDAY ADVANTAGE",
      title: "Make room<br>for what matters.",
      description: "Let J.A.R.V.I.S. help with research, professional profile reviews, job discovery and repeatable personal workflows.",
      link: "Explore Personal Agent",
      capabilities: ["WEB RESEARCH", "PROFILE REVIEW", "JOB DISCOVERY", "WORKFLOW AUTOMATION"],
      number: "01",
      labels: ["RESEARCH", "AUTOMATION", "PRODUCTIVITY"]
    },
    enterprise: {
      eyebrow: "CLARITY FOR YOUR BUSINESS",
      title: "Turn information<br>into direction.",
      description: "Explore company datasets, validate data quality, understand performance and create evidence-backed business insights.",
      link: "Explore Enterprise Analyst",
      capabilities: ["CSV / EXCEL ANALYSIS", "DATA QUALITY", "SQL & KPI INSIGHTS", "REPORTING"],
      number: "02",
      labels: ["DATA QUALITY", "ANALYTICS", "DECISIONS"]
    }
  };

  const tabs = [...document.querySelectorAll(".mode-tab")];
  function selectMode(mode) {
    const content = modes[mode];
    if (!content) return;
    tabs.forEach((tab) => {
      const active = tab.dataset.mode === mode;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    $("modeEyebrow").textContent = content.eyebrow;
    $("modeTitle").innerHTML = content.title;
    $("modeDescription").textContent = content.description;
    $("modeLink").textContent = content.link + " ↗";
    $("art-center").textContent = content.number;
    document.querySelectorAll(".art-label").forEach((label, index) => {
      label.textContent = content.labels[index];
    });
    $("modeCapabilities").replaceChildren(...content.capabilities.map((name) => {
      const item = document.createElement("span");
      item.textContent = name;
      return item;
    }));
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => selectMode(tab.dataset.mode));
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      const next = tabs[(index + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      next.focus();
      selectMode(next.dataset.mode);
    });
  });
  selectMode("personal");
})();