(function () {
  "use strict";

  const body = document.body;
  const toastRegion = document.getElementById("toast-region");
  const cityDialog = document.getElementById("city-search-dialog");
  const cityInput = document.getElementById("city-search-input");
  const cityResults = document.getElementById("city-search-results");
  const cityHelp = document.getElementById("city-search-help");
  let confirmResolver = null;

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function number(value, digits = 0, fallback = "暂无") {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) return fallback;
    return numeric.toFixed(digits);
  }

  function dateTime(value) {
    if (!value) return "暂无";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return new Intl.DateTimeFormat("zh-CN", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(date);
  }

  function fullTime(value) {
    if (!value) return "暂无";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return new Intl.DateTimeFormat("zh-CN", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(date);
  }

  function dayLabel(value, includeWeekday = true) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return new Intl.DateTimeFormat("zh-CN", {
      month: "2-digit",
      day: "2-digit",
      weekday: includeWeekday ? "short" : undefined,
    }).format(date);
  }

  function hourLabel(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    const hour = String(date.getHours()).padStart(2, "0");
    return `${month}/${day}<br>${hour}时`;
  }

  async function fetchJson(url, options = {}) {
    const response = await fetch(url, {
      headers: { Accept: "application/json", ...(options.headers || {}) },
      ...options,
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      throw new Error(`服务返回了无法识别的响应（HTTP ${response.status}）。`);
    }
    if (!response.ok || !payload.ok) {
      const message = payload?.error?.message || `请求失败（HTTP ${response.status}）。`;
      const error = new Error(message);
      error.status = response.status;
      error.payload = payload;
      throw error;
    }
    return payload;
  }

  function toast(message, type = "info") {
    const item = document.createElement("div");
    item.className = `toast ${type}`;
    item.textContent = message;
    toastRegion.appendChild(item);
    window.setTimeout(() => {
      item.style.opacity = "0";
      item.style.transform = "translateY(8px)";
      window.setTimeout(() => item.remove(), 180);
    }, 3400);
  }

  function setLoading(target, ready) {
    document.querySelectorAll(target).forEach((element) => {
      element.classList.toggle("is-ready", ready);
    });
  }

  function updateMeta(meta) {
    const mode = meta?.mode || "local";
    const labels = {
      live: "实时获取",
      cache: "缓存数据",
      snapshot: "离线快照",
      local: "本地数据",
      unavailable: "数据不可用",
    };
    document.querySelectorAll("[data-mode-badge]").forEach((badge) => {
      badge.textContent = labels[mode] || mode;
      badge.classList.remove("live", "cache", "snapshot");
      badge.classList.add(mode);
    });
    document.querySelectorAll("[data-source]").forEach((element) => {
      element.textContent = `数据来源：${meta?.source || "Open-Meteo"}`;
    });
    document.querySelectorAll("[data-updated-at]").forEach((element) => {
      element.textContent = `更新时间：${fullTime(meta?.updated_at)}`;
    });
    document.querySelectorAll("[data-stale-note]").forEach((element) => {
      element.textContent = meta?.stale
        ? "当前展示缓存或离线快照，不代表最新观测。"
        : "当前数据已从天气服务获取。";
    });
  }

  function setFavoriteState(favorite) {
    document.querySelectorAll("[data-toggle-favorite]").forEach((button) => {
      button.dataset.favorite = favorite ? "true" : "false";
      const star = button.querySelector(".favorite-star");
      const label = button.querySelector("[data-favorite-label]");
      if (star) star.textContent = favorite ? "★" : "☆";
      if (label) label.textContent = favorite ? "已收藏" : "收藏城市";
      button.setAttribute("aria-pressed", favorite ? "true" : "false");
    });
  }

  function weatherKind(code) {
    const numeric = Number(code);
    if ([0, 1].includes(numeric)) return "sunny";
    if (numeric === 2) return "partly";
    if (numeric === 3) return "cloudy";
    if ([45, 48].includes(numeric)) return "fog";
    if ((numeric >= 51 && numeric <= 67) || (numeric >= 80 && numeric <= 82)) return "rain";
    if ((numeric >= 71 && numeric <= 77) || [85, 86].includes(numeric)) return "snow";
    if (numeric >= 95) return "storm";
    return "cloudy";
  }

  function weatherIcon(code) {
    const kind = weatherKind(code);
    const icons = {
      sunny: `<svg viewBox="0 0 120 100" aria-hidden="true"><circle cx="60" cy="39" r="22"/><path d="M60 6v10M60 62v10M27 39H17M103 39H93M37 16 30 9M90 69l-7-7M83 16l7-7M30 69l7-7"/></svg>`,
      partly: `<svg viewBox="0 0 120 100" aria-hidden="true"><circle cx="40" cy="33" r="18"/><path d="M40 8v8M15 33h-8M65 33h-8M23 16l-6-6M57 16l6-6"/><path d="M35 71h52c12 0 20-8 20-18s-8-18-19-18c-4-11-13-17-24-14-11 3-17 11-17 21-8 2-13 8-13 15 0 8 7 14 16 14Z"/></svg>`,
      cloudy: `<svg viewBox="0 0 120 100" aria-hidden="true"><path d="M31 78h57c14 0 23-9 23-21S102 36 88 36c-3-13-14-22-28-22-17 0-29 12-30 28-8 2-13 8-13 17 0 10 6 19 14 19Z"/></svg>`,
      rain: `<svg viewBox="0 0 120 100" aria-hidden="true"><path d="M31 62h58c13 0 22-8 22-20s-9-20-21-20c-4-12-14-20-27-20-17 0-29 12-30 27-8 2-13 8-13 16 0 10 5 17 11 17Z"/><path d="m41 74-6 13M63 74l-6 13M85 74l-6 13"/></svg>`,
      snow: `<svg viewBox="0 0 120 100" aria-hidden="true"><path d="M31 60h58c13 0 22-8 22-20s-9-20-21-20c-4-12-14-20-27-20-17 0-29 12-30 27-8 2-13 8-13 16 0 10 5 17 11 17Z"/><path d="M42 72v16M34 76l16 8M50 76l-16 8M70 72v16M62 76l16 8M78 76l-16 8"/></svg>`,
      fog: `<svg viewBox="0 0 120 100" aria-hidden="true"><path d="M32 58h57c13 0 22-8 22-19s-9-19-21-19c-4-12-14-20-27-20-17 0-29 12-30 27-8 2-13 8-13 16 0 9 5 15 12 15Z"/><path d="M20 72h80M30 83h60M16 94h82"/></svg>`,
      storm: `<svg viewBox="0 0 120 100" aria-hidden="true"><path d="M31 60h58c13 0 22-8 22-20s-9-20-21-20c-4-12-14-20-27-20-17 0-29 12-30 27-8 2-13 8-13 16 0 10 5 17 11 17Z"/><path d="m62 62-11 20h13l-8 18 23-25H66l9-13Z"/></svg>`,
    };
    return icons[kind] || icons.cloudy;
  }

  function weatherClass(code) {
    const kind = weatherKind(code);
    return ["rain", "snow", "storm"].includes(kind)
      ? "rainy"
      : kind === "sunny"
        ? "sunny"
        : "";
  }

  function aqiLabel(value) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) return { label: "暂无数据", className: "" };
    if (numeric <= 50) return { label: "优", className: "good" };
    if (numeric <= 100) return { label: "良", className: "fair" };
    if (numeric <= 150) return { label: "对敏感人群不健康", className: "sensitive" };
    if (numeric <= 200) return { label: "不健康", className: "unhealthy" };
    if (numeric <= 300) return { label: "非常不健康", className: "very-unhealthy" };
    return { label: "危险", className: "hazardous" };
  }

  function plotlyLayout(extra = {}) {
    return {
      margin: { l: 46, r: 46, t: 16, b: 44 },
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: {
        family: '"Microsoft YaHei", "PingFang SC", sans-serif',
        color: "#334e68",
        size: 11,
      },
      hoverlabel: {
        bgcolor: "#102a43",
        bordercolor: "#102a43",
        font: { color: "#ffffff", size: 12 },
      },
      xaxis: {
        gridcolor: "rgba(217,229,240,0.55)",
        zeroline: false,
        tickfont: { size: 10 },
        automargin: true,
        fixedrange: true,
      },
      yaxis: {
        gridcolor: "rgba(217,229,240,0.65)",
        zeroline: false,
        tickfont: { size: 10 },
        automargin: true,
        fixedrange: true,
      },
      showlegend: false,
      hovermode: "x unified",
      ...extra,
    };
  }

  const plotlyConfig = {
    displayModeBar: false,
    responsive: true,
    scrollZoom: false,
  };

  function debounce(callback, delay = 250) {
    let timer = null;
    return (...args) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => callback(...args), delay);
    };
  }

  function openDialog(dialog) {
    if (!dialog) return;
    if (typeof dialog.showModal === "function") dialog.showModal();
    else dialog.setAttribute("open", "");
  }

  function closeDialog(dialog) {
    if (!dialog) return;
    if (typeof dialog.close === "function") dialog.close();
    else dialog.removeAttribute("open");
  }

  function askConfirm(message, actionLabel = "确认") {
    const dialog = document.getElementById("confirm-dialog");
    const messageNode = document.getElementById("confirm-message");
    const accept = document.getElementById("confirm-accept");
    if (!dialog || !messageNode || !accept) return Promise.resolve(window.confirm(message));
    messageNode.textContent = message;
    accept.textContent = actionLabel;
    openDialog(dialog);
    return new Promise((resolve) => {
      confirmResolver = resolve;
    });
  }

  function renderCityResults(results) {
    cityResults.replaceChildren();
    if (!results.length) {
      cityResults.innerHTML = `<p class="search-help">没有找到匹配城市，请更换关键词。</p>`;
      return;
    }
    results.forEach((city) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "city-result";
      button.disabled = !city.slug;
      button.innerHTML = `<span><strong>${escapeHtml(city.name)}${city.favorite ? " ★" : ""}</strong><small>${escapeHtml(city.province || "")} ${escapeHtml(city.country || "")} · ${escapeHtml(city.timezone || "")}</small></span><span>${city.slug ? "查看天气 →" : "暂无完整快照"}</span>`;
      if (city.slug) {
        button.addEventListener("click", () => {
          localStorage.setItem("weatherCurrentCity", city.slug);
          window.location.href = `/weather/${encodeURIComponent(city.slug)}`;
        });
      }
      cityResults.appendChild(button);
    });
  }

  async function searchCities(query) {
    cityHelp.textContent = "正在搜索城市…";
    try {
      const payload = await fetchJson(`/api/cities/search?q=${encodeURIComponent(query)}&limit=8`);
      renderCityResults(payload.data.results || []);
      cityHelp.textContent = payload.data.message || "选择城市后将进入天气中心。";
    } catch (error) {
      cityResults.innerHTML = `<p class="search-help">${escapeHtml(error.message)}</p>`;
      cityHelp.textContent = "可先尝试上海、北京或成都。";
    }
  }

  const debouncedSearch = debounce((query) => {
    if (query.trim()) searchCities(query.trim());
  }, 260);

  function initializeNavigation() {
    const menuButton = document.getElementById("menu-button");
    const nav = document.getElementById("main-nav");
    menuButton?.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      menuButton.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && nav?.classList.contains("open")) {
        nav.classList.remove("open");
        menuButton?.setAttribute("aria-expanded", "false");
        menuButton?.focus();
      }
    });

    const slug = body.dataset.citySlug;
    if (slug) {
      const dashboardLink = document.querySelector('[data-nav="dashboard"]');
      const weatherLink = document.querySelector('[data-nav="weather"]');
      const wardrobeLink = document.querySelector('[data-nav="wardrobe"]');
      const compareLink = document.querySelector('[data-nav="compare"]');
      const travelLink = document.querySelector('[data-nav="travel"]');
      const insightsLink = document.querySelector('[data-nav="insights"]');
      const favoritesLink = document.querySelector('[data-nav="favorites"]');
      const settingsLink = document.querySelector('[data-nav="settings"]');
      if (dashboardLink) dashboardLink.href = `/?city=${encodeURIComponent(slug)}`;
      if (weatherLink) weatherLink.href = `/weather/${encodeURIComponent(slug)}`;
      if (wardrobeLink) wardrobeLink.href = `/wardrobe?city=${encodeURIComponent(slug)}`;
      if (compareLink) compareLink.href = `/compare?city=${encodeURIComponent(slug)}`;
      if (travelLink) travelLink.href = `/travel?city=${encodeURIComponent(slug)}`;
      if (insightsLink) insightsLink.href = `/insights?city=${encodeURIComponent(slug)}`;
      if (favoritesLink) favoritesLink.href = `/favorites?city=${encodeURIComponent(slug)}`;
      if (settingsLink) settingsLink.href = `/settings?city=${encodeURIComponent(slug)}`;
    }
  }

  function initializeCityDialog() {
    document.getElementById("open-city-search")?.addEventListener("click", () => {
      cityResults.replaceChildren();
      cityInput.value = "";
      cityHelp.textContent = "支持本地快照城市，最近选择会自动保存。";
      openDialog(cityDialog);
      window.setTimeout(() => cityInput.focus(), 40);
      searchCities(body.dataset.cityLabel || "上海");
    });
    cityInput?.addEventListener("input", (event) => debouncedSearch(event.target.value));
    cityInput?.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && cityInput.value.trim()) {
        event.preventDefault();
        searchCities(cityInput.value.trim());
      }
    });
  }

  function initializeDialogs() {
    document.querySelectorAll("[data-close-dialog]").forEach((button) => {
      button.addEventListener("click", () => {
        closeDialog(document.getElementById(button.dataset.closeDialog));
      });
    });
    document.getElementById("confirm-accept")?.addEventListener("click", () => {
      const resolver = confirmResolver;
      confirmResolver = null;
      closeDialog(document.getElementById("confirm-dialog"));
      resolver?.(true);
    });
    document.getElementById("confirm-dialog")?.addEventListener("cancel", () => {
      confirmResolver?.(false);
      confirmResolver = null;
    });
    document.getElementById("confirm-dialog")?.addEventListener("close", () => {
      if (confirmResolver) {
        confirmResolver(false);
        confirmResolver = null;
      }
    });
  }

  function initializeTheme() {
    const stored = localStorage.getItem("weatherTheme");
    const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
    const theme = stored || (prefersDark ? "night" : "day");
    applyTheme(theme);
    document.getElementById("theme-toggle")?.addEventListener("click", () => {
      applyTheme(document.body.classList.contains("theme-night") ? "day" : "night");
    });
  }

  function applyTheme(theme) {
    const night = theme === "night";
    document.body.classList.toggle("theme-night", night);
    localStorage.setItem("weatherTheme", night ? "night" : "day");
    const symbol = document.querySelector("#theme-toggle .theme-symbol");
    const button = document.getElementById("theme-toggle");
    if (symbol) symbol.textContent = night ? "☀" : "◐";
    if (button) button.setAttribute("aria-pressed", night ? "true" : "false");
  }

  window.WeatherApp = {
    aqiLabel,
    applyTheme,
    askConfirm,
    closeDialog,
    dateTime,
    dayLabel,
    escapeHtml,
    fetchJson,
    fullTime,
    hourLabel,
    number,
    openDialog,
    plotlyConfig,
    plotlyLayout,
    setFavoriteState,
    setLoading,
    toast,
    updateMeta,
    weatherClass,
    weatherIcon,
    weatherKind,
  };

  initializeNavigation();
  initializeCityDialog();
  initializeDialogs();
  initializeTheme();

  const bodySlug = body.dataset.citySlug;
  if (bodySlug) localStorage.setItem("weatherCurrentCity", bodySlug);
})();

