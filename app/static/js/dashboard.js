(function () {
  "use strict";

  const app = window.WeatherApp;
  const slug = document.body.dataset.citySlug || "shanghai";
  const dashboard = document.querySelector("[data-dashboard]");
  const errorPanel = document.querySelector("[data-error-panel]");
  const errorMessage = document.querySelector("[data-error-message]");
  const alertBanner = document.querySelector("[data-weather-alert]");
  const alertText = document.querySelector("[data-weather-alert-text]");
  const refreshButtons = document.querySelectorAll("[data-refresh-weather]");
  const favoriteButtons = document.querySelectorAll("[data-toggle-favorite]");
  let currentFavorite = false;
  let loading = false;

  const categoryLabels = {
    upper: "上装",
    lower: "下装",
    outerwear: "外套",
    footwear: "鞋履",
    rain_gear: "雨具",
    accessories: "配件",
  };

  function setText(selector, value) {
    document.querySelectorAll(selector).forEach((node) => {
      node.textContent = value;
    });
  }

  function showError(message) {
    dashboard.classList.add("hidden");
    errorPanel.classList.remove("hidden");
    errorMessage.textContent = message;
    app.setLoading("[data-dashboard]", false);
  }

  function renderComfort(comfort) {
    const score = Number(comfort.score) || 0;
    setText("[data-comfort-score]", app.number(score, 0));
    setText("[data-comfort-level]", comfort.level || "暂无");
    setText("[data-comfort-note]", comfort.method_note || "");
    const ring = document.querySelector("[data-comfort-ring]");
    if (ring) {
      ring.style.setProperty("--score", Math.max(0, Math.min(100, score)));
      const color = score >= 80 ? "#45d6b5" : score >= 60 ? "#5b8ff9" : score >= 40 ? "#ffb86b" : "#e46b60";
      ring.style.setProperty("--score-color", color);
    }
    const factorContainer = document.querySelector("[data-comfort-factors]");
    if (factorContainer) {
      const factors = [...(comfort.components || [])]
        .sort((a, b) => b.effective_weight - a.effective_weight)
        .slice(0, 4);
      factorContainer.replaceChildren();
      factors.forEach((factor) => {
        const row = document.createElement("div");
        row.className = "factor-row";
        const labelMap = {
          apparent_temperature: "体感温度",
          humidity: "湿度",
          wind: "风力",
          precipitation: "降水",
          uv: "紫外线",
          air_quality: "空气质量",
        };
        row.innerHTML = `<div class="factor-meta"><span>${labelMap[factor.name] || factor.name}</span><strong>${app.number(factor.score, 0)}</strong></div><div class="factor-track"><span style="width:${Math.max(0, Math.min(100, factor.score))}%"></span></div>`;
        factorContainer.appendChild(row);
      });
    }
  }

  function renderOutfit(recommendation) {
    setText("[data-thermal-label]", `${recommendation.thermal_level}级 · ${recommendation.thermal_label}`);
    const container = document.querySelector("[data-outfit-items]");
    container.replaceChildren();
    Object.entries(categoryLabels).forEach(([key, label]) => {
      const values = recommendation.items?.[key] || [];
      if (!values.length) return;
      const item = document.createElement("div");
      item.className = "outfit-item";
      item.innerHTML = `<span>${label}</span><strong>${app.escapeHtml(values.join(" / "))}</strong>`;
      container.appendChild(item);
    });
    const reasonList = document.querySelector("[data-recommendation-reasons]");
    reasonList.replaceChildren();
    (recommendation.reasons || []).forEach((reason) => {
      const li = document.createElement("li");
      li.textContent = reason.text;
      reasonList.appendChild(li);
    });
    setText("[data-recommendation-disclaimer]", recommendation.disclaimer || "");
    const notices = [...(recommendation.notices || [])];
    if (!notices.length) {
      (recommendation.impacts || [])
        .filter((impact) => impact.severity >= 2)
        .forEach((impact) => notices.push(impact.message));
    }
    if (notices.length) {
      alertText.textContent = [...new Set(notices)].join(" ");
      alertBanner.classList.remove("hidden");
    } else {
      alertBanner.classList.add("hidden");
    }
  }

  function renderMetrics(data) {
    const current = data.current || {};
    const context = data.weather_context || {};
    setText('[data-metric="humidity"]', `${app.number(context.relative_humidity_pct ?? current.relative_humidity_pct, 0)}%`);
    setText('[data-metric="wind"]', `${app.number(context.wind_speed_kmh ?? current.wind_speed_kmh, 1)} km/h`);
    setText('[data-metric="uv"]', app.number(context.uv_index, 1));
    setText('[data-metric="rain"]', `${app.number(context.precipitation_probability_pct, 0)}%`);
    setText('[data-metric="aqi"]', app.number(context.aqi, 0));
    setText('[data-metric="range"]', `${app.number(Number(context.temp_max_c) - Number(context.temp_min_c), 1)}°C`);
  }

  function renderCurrent(data) {
    const current = data.current || {};
    const context = data.weather_context || {};
    setText("[data-city-name]", data.city?.name || document.body.dataset.cityLabel);
    setText("[data-weather-condition]", current.weather_condition || "天气未知");
    setText("[data-current-temp]", app.number(current.temperature_c, 0));
    setText("[data-feels-like]", `体感温度 ${app.number(context.apparent_temperature_c, 1)} °C`);
    const heroIcon = document.querySelector("[data-weather-icon]");
    if (heroIcon) heroIcon.innerHTML = app.weatherIcon(current.weather_code);
    const hero = document.querySelector(".weather-hero");
    hero?.classList.remove("rainy", "sunny");
    const weatherClass = app.weatherClass(current.weather_code);
    if (weatherClass) hero?.classList.add(weatherClass);
    document.querySelectorAll("[data-weather-center-link]").forEach((link) => {
      link.href = `/weather/${encodeURIComponent(data.city?.slug || slug)}`;
    });
  }

  function renderChart(hourly) {
    const element = document.getElementById("dashboard-hourly-chart");
    if (!element) return;
    if (!window.Plotly) {
      element.innerHTML = `<p class="chart-summary">图表组件加载失败，请刷新页面。</p>`;
      return;
    }
    if (!hourly?.length) {
      element.innerHTML = `<p class="chart-summary">未来24小时暂无可用图表数据。</p>`;
      return;
    }
    const x = hourly.map((item) => app.hourLabel(item.time));
    const temperature = hourly.map((item) => Number(item.temperature_c));
    const apparent = hourly.map((item) => Number(item.apparent_temperature_c));
    const precipitation = hourly.map((item) => Number(item.precipitation_probability_pct));
    const traces = [
      {
        x,
        y: temperature,
        type: "scatter",
        mode: "lines",
        name: "温度",
        line: { color: "#2563eb", width: 3, shape: "spline" },
        fill: "tozeroy",
        fillcolor: "rgba(37,99,235,0.08)",
        hovertemplate: "温度 %{y:.1f} °C<extra></extra>",
      },
      {
        x,
        y: apparent,
        type: "scatter",
        mode: "lines",
        name: "体感",
        line: { color: "#0f766e", width: 2, dash: "dot", shape: "spline" },
        hovertemplate: "体感 %{y:.1f} °C<extra></extra>",
      },
      {
        x,
        y: precipitation,
        type: "bar",
        name: "降水概率",
        yaxis: "y2",
        marker: { color: "rgba(91,143,249,0.32)", line: { width: 0 } },
        hovertemplate: "降水概率 %{y:.0f}%<extra></extra>",
      },
    ];
    const layout = app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.12, font: { size: 11 } },
      yaxis: { title: "°C", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      yaxis2: {
        overlaying: "y",
        side: "right",
        range: [0, 100],
        showgrid: false,
        ticksuffix: "%",
        automargin: true,
        fixedrange: true,
      },
      xaxis: {
        gridcolor: "rgba(217,229,240,0.35)",
        nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 4 : 6,
        fixedrange: true,
      },
      bargap: 0.55,
    });
    window.Plotly.newPlot(element, traces, layout, app.plotlyConfig);
    const first = Number(hourly[0]?.temperature_c);
    const last = Number(hourly[hourly.length - 1]?.temperature_c);
    const delta = last - first;
    const maxRain = precipitation.filter(Number.isFinite).reduce((max, value) => Math.max(max, value), 0);
    const direction = Math.abs(delta) <= 1.5 ? "基本平稳" : delta > 0 ? "小幅升温" : "小幅降温";
    document.querySelector("[data-hourly-summary]").textContent = `未来24小时温度${direction}，累计变化 ${delta >= 0 ? "+" : ""}${delta.toFixed(1)} °C；最高降水概率 ${app.number(maxRain, 0)}%。`;
  }

  async function load(forceRefresh = false) {
    if (loading) return;
    loading = true;
    refreshButtons.forEach((button) => {
      button.disabled = true;
    });
    errorPanel.classList.add("hidden");
    dashboard.classList.remove("hidden");
    dashboard.classList.remove("is-ready");
    try {
      const query = new URLSearchParams({ hours: "24", days: "15" });
      if (forceRefresh) query.set("refresh", "1");
      const payload = await app.fetchJson(`/api/weather/${encodeURIComponent(slug)}?${query}`);
      const data = payload.data;
      const meta = payload.meta;
      app.updateMeta(meta);
      app.setFavoriteState(Boolean(data.city.favorite));
      currentFavorite = Boolean(data.city.favorite);
      renderCurrent(data);
      renderMetrics(data);
      renderComfort(data.comfort || {});
      renderOutfit(data.recommendation || {});
      renderChart(data.hourly || []);
      dashboard.classList.add("is-ready");
      if (forceRefresh) app.toast(meta.mode === "snapshot" ? "在线刷新未成功，已继续显示离线快照。" : "天气数据已刷新。", meta.mode === "snapshot" ? "info" : "success");
    } catch (error) {
      showError(error.status === 404 ? "没有找到该城市。请通过城市搜索选择上海、北京或成都。" : error.message);
    } finally {
      loading = false;
      refreshButtons.forEach((button) => {
        button.disabled = false;
      });
    }
  }

  async function toggleFavorite() {
    const method = currentFavorite ? "DELETE" : "POST";
    try {
      const payload = await app.fetchJson(`/api/favorites/cities/${encodeURIComponent(slug)}`, {
        method,
      });
      currentFavorite = !currentFavorite;
      app.setFavoriteState(currentFavorite);
      app.toast(currentFavorite ? "已收藏当前城市。" : "已取消收藏。", "success");
      if (method === "DELETE" && payload.data?.removed === false) {
        app.toast("该城市原本不在收藏列表中。", "info");
      }
    } catch (error) {
      app.toast(error.message, "error");
    }
  }

  refreshButtons.forEach((button) => button.addEventListener("click", () => load(true)));
  favoriteButtons.forEach((button) => button.addEventListener("click", toggleFavorite));
  document.querySelectorAll("[data-retry]").forEach((button) => {
    button.addEventListener("click", () => load(false));
  });
  document.getElementById("dashboard-date").textContent = new Intl.DateTimeFormat("zh-CN", {
    month: "long",
    day: "numeric",
    weekday: "long",
  }).format(new Date());

  load(false);
})();

