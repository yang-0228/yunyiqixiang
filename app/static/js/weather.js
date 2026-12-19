(function () {
  "use strict";

  const app = window.WeatherApp;
  const slug = document.body.dataset.citySlug || "shanghai";
  const errorPanel = document.querySelector("[data-error-panel]");
  const errorMessage = document.querySelector("[data-error-message]");
  const refreshButtons = document.querySelectorAll("[data-refresh-weather]");
  const favoriteButtons = document.querySelectorAll("[data-toggle-favorite]");
  let currentFavorite = false;
  let loading = false;

  function setText(selector, value) {
    document.querySelectorAll(selector).forEach((node) => {
      node.textContent = value;
    });
  }

  function timeOnly(value) {
    if (!value) return "--:--";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value).slice(11, 16) || "--:--";
    return new Intl.DateTimeFormat("zh-CN", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(date);
  }

  function showError(message) {
    document.querySelectorAll("[data-weather-page]").forEach((element) => {
      element.classList.add("hidden");
    });
    errorPanel.classList.remove("hidden");
    errorMessage.textContent = message;
  }

  function markReady() {
    document.querySelectorAll("[data-weather-page]").forEach((element) => {
      element.classList.remove("hidden");
      element.classList.add("is-ready");
    });
  }

  function renderSummary(data) {
    const current = data.current || {};
    const context = data.weather_context || {};
    const today = (data.daily || [])[0] || {};
    setText("[data-city-name]", data.city?.name || document.body.dataset.cityLabel);
    setText("[data-current-time]", `更新于 ${app.fullTime(current.time)}`);
    setText("[data-current-temp]", app.number(current.temperature_c, 0));
    setText("[data-weather-condition]", current.weather_condition || "天气未知");
    setText("[data-feels-like]", `体感温度 ${app.number(context.apparent_temperature_c, 1)} °C`);
    setText("[data-today-low]", `${app.number(today.temp_min_c, 0)}°`);
    setText("[data-today-high]", `${app.number(today.temp_max_c, 0)}°`);
    setText("[data-sunrise]", timeOnly(today.sunrise));
    setText("[data-sunset]", timeOnly(today.sunset));
    const range = Number(today.temp_max_c) - Number(today.temp_min_c);
    setText("[data-diurnal-range]", `${app.number(range, 1)}°C`);
    setText("[data-uv-value]", app.number(context.uv_index, 1));
    setText("[data-rain-value]", `${app.number(context.precipitation_probability_pct, 0)}%`);
    setText("[data-aqi-value]", app.number(context.aqi, 0));
    const aqi = app.aqiLabel(context.aqi);
    setText("[data-aqi-label]", `空气质量：${aqi.label}`);
    const aqiNode = document.querySelector("[data-aqi-label]");
    if (aqiNode) {
      aqiNode.style.color = Number(context.aqi) > 100 ? "#9a5b00" : "#0f766e";
    }
    const icon = document.querySelector("[data-weather-icon]");
    if (icon) icon.innerHTML = app.weatherIcon(current.weather_code);
    const detail = document.querySelector(".current-detail");
    detail?.classList.remove("rainy", "sunny");
    const weatherClass = app.weatherClass(current.weather_code);
    if (weatherClass) detail?.classList.add(weatherClass);
    const daySummary = range >= 8
      ? `昼夜温差约 ${range.toFixed(1)}°C，建议准备方便穿脱的外层。`
      : `昼夜温差约 ${range.toFixed(1)}°C，全天温度变化相对有限。`;
    setText("[data-day-summary]", daySummary);
  }

  function emptyChart(element, message = "暂无可用数据。") {
    if (element) element.innerHTML = `<p class="chart-summary">${app.escapeHtml(message)}</p>`;
  }

  function renderTemperatureChart(hourly) {
    const element = document.getElementById("weather-temperature-chart");
    if (!window.Plotly) return emptyChart(element, "图表组件未加载，请刷新页面。");
    if (!hourly.length) return emptyChart(element);
    const x = hourly.map((item) => app.hourLabel(item.time));
    window.Plotly.newPlot(element, [
      {
        x,
        y: hourly.map((item) => Number(item.temperature_c)),
        type: "scatter",
        mode: "lines+markers",
        name: "温度",
        line: { color: "#2563eb", width: 3, shape: "spline" },
        marker: { size: 5, color: "#ffffff", line: { color: "#2563eb", width: 2 } },
        hovertemplate: "温度 %{y:.1f} °C<extra></extra>",
      },
      {
        x,
        y: hourly.map((item) => Number(item.apparent_temperature_c)),
        type: "scatter",
        mode: "lines",
        name: "体感温度",
        line: { color: "#0f766e", width: 2, dash: "dot", shape: "spline" },
        hovertemplate: "体感 %{y:.1f} °C<extra></extra>",
      },
    ], app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.13, font: { size: 11 } },
      yaxis: { title: "°C", gridcolor: "rgba(217,229,240,0.65)", automargin: true, fixedrange: true },
      xaxis: { gridcolor: "rgba(217,229,240,0.3)", nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 5 : 8, fixedrange: true },
    }), app.plotlyConfig);
  }

  function renderPrecipitationChart(hourly) {
    const element = document.getElementById("weather-precipitation-chart");
    if (!window.Plotly) return emptyChart(element);
    if (!hourly.length) return emptyChart(element);
    window.Plotly.newPlot(element, [{
      x: hourly.map((item) => app.hourLabel(item.time)),
      y: hourly.map((item) => Number(item.precipitation_probability_pct)),
      type: "bar",
      marker: {
        color: hourly.map((item) => Number(item.precipitation_probability_pct) >= 40 ? "#5b8ff9" : "#c7dbf2"),
        line: { width: 0 },
      },
      hovertemplate: "%{x}<br>降水概率 %{y:.0f}%<extra></extra>",
    }], app.plotlyLayout({
      yaxis: { range: [0, 100], ticksuffix: "%", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      xaxis: { nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 4 : 6, fixedrange: true },
      bargap: 0.38,
    }), app.plotlyConfig);
  }

  function renderHumidityChart(hourly) {
    const element = document.getElementById("weather-humidity-chart");
    if (!window.Plotly) return emptyChart(element);
    window.Plotly.newPlot(element, [{
      x: hourly.map((item) => app.hourLabel(item.time)),
      y: hourly.map((item) => Number(item.relative_humidity_pct)),
      type: "scatter",
      mode: "lines",
      fill: "tozeroy",
      fillcolor: "rgba(69,214,181,0.10)",
      line: { color: "#0f766e", width: 2.5, shape: "spline" },
      hovertemplate: "湿度 %{y:.0f}%<extra></extra>",
    }], app.plotlyLayout({
      yaxis: { range: [0, 100], ticksuffix: "%", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      xaxis: { nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 4 : 6, fixedrange: true },
    }), app.plotlyConfig);
  }

  function renderWindChart(hourly) {
    const element = document.getElementById("weather-wind-chart");
    if (!window.Plotly) return emptyChart(element);
    window.Plotly.newPlot(element, [
      {
        x: hourly.map((item) => app.hourLabel(item.time)),
        y: hourly.map((item) => Number(item.wind_speed_kmh)),
        type: "scatter",
        mode: "lines",
        name: "风速",
        line: { color: "#5b8ff9", width: 2.5, shape: "spline" },
        hovertemplate: "风速 %{y:.1f} km/h<extra></extra>",
      },
      {
        x: hourly.map((item) => app.hourLabel(item.time)),
        y: hourly.map((item) => Number(item.wind_gusts_kmh)),
        type: "scatter",
        mode: "lines",
        name: "阵风",
        line: { color: "#9db5cc", width: 1.8, dash: "dot" },
        hovertemplate: "阵风 %{y:.1f} km/h<extra></extra>",
      },
    ], app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.14, font: { size: 10 } },
      yaxis: { title: "km/h", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      xaxis: { nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 4 : 6, fixedrange: true },
    }), app.plotlyConfig);
  }

  function renderAirChart(hourly, airHourly) {
    const element = document.getElementById("weather-air-chart");
    if (!window.Plotly) return emptyChart(element);
    const traces = [];
    if (airHourly?.length) {
      traces.push({
        x: airHourly.map((item) => app.hourLabel(item.time)),
        y: airHourly.map((item) => Number(item.us_aqi)),
        type: "scatter",
        mode: "lines",
        name: "AQI",
        fill: "tozeroy",
        fillcolor: "rgba(124,77,157,0.08)",
        line: { color: "#7c4d9d", width: 2.5, shape: "spline" },
        hovertemplate: "AQI %{y:.0f}<extra></extra>",
      });
    }
    traces.push({
      x: hourly.map((item) => app.hourLabel(item.time)),
      y: hourly.map((item) => Number(item.uv_index)),
      type: "scatter",
      mode: "lines",
      name: "紫外线",
      yaxis: "y2",
      line: { color: "#d97706", width: 1.8, dash: "dot", shape: "spline" },
      hovertemplate: "紫外线 %{y:.1f}<extra></extra>",
    });
    window.Plotly.newPlot(element, traces, app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.14, font: { size: 10 } },
      yaxis: { title: "AQI", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      yaxis2: { title: "UV", overlaying: "y", side: "right", showgrid: false, fixedrange: true },
      xaxis: { nticks: window.innerWidth < 600 ? 3 : window.innerWidth < 1200 ? 4 : 6, fixedrange: true },
    }), app.plotlyConfig);
  }

  function renderDailyChart(daily) {
    const element = document.getElementById("weather-daily-chart");
    if (!window.Plotly) return emptyChart(element);
    if (!daily.length) return emptyChart(element);
    const x = daily.map((item) => app.dayLabel(item.date));
    window.Plotly.newPlot(element, [
      {
        x,
        y: daily.map((item) => Number(item.temp_max_c)),
        type: "scatter",
        mode: "lines+markers",
        name: "最高温",
        line: { color: "#e58c3a", width: 2.5 },
        marker: { size: 5 },
        hovertemplate: "最高 %{y:.1f} °C<extra></extra>",
      },
      {
        x,
        y: daily.map((item) => Number(item.temp_min_c)),
        type: "scatter",
        mode: "lines+markers",
        name: "最低温",
        line: { color: "#2563eb", width: 2.5 },
        marker: { size: 5 },
        hovertemplate: "最低 %{y:.1f} °C<extra></extra>",
      },
      {
        x,
        y: daily.map((item) => Number(item.precip_prob_max_pct)),
        type: "bar",
        name: "降水概率",
        yaxis: "y2",
        marker: { color: "rgba(91,143,249,0.24)" },
        hovertemplate: "降水概率 %{y:.0f}%<extra></extra>",
      },
    ], app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: 1.13, font: { size: 11 } },
      yaxis: { title: "°C", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      yaxis2: { overlaying: "y", side: "right", range: [0, 100], showgrid: false, ticksuffix: "%", automargin: true, fixedrange: true },
      xaxis: { type: "category", tickangle: -32, tickfont: { size: 9 }, fixedrange: true },
      bargap: 0.55,
    }), app.plotlyConfig);
  }

  function renderDailyList(daily) {
    const container = document.querySelector("[data-daily-list]");
    container.replaceChildren();
    daily.forEach((item) => {
      const card = document.createElement("article");
      card.className = "daily-item";
      card.innerHTML = `<span class="daily-date">${app.escapeHtml(app.dayLabel(item.date))}</span><div class="daily-icon">${app.weatherIcon(item.weather_code)}</div><strong>${app.escapeHtml(item.weather_condition || "天气未知")}</strong><span>${app.number(item.temp_min_c, 0)}° / ${app.number(item.temp_max_c, 0)}°</span><p>降水概率 ${app.number(item.precip_prob_max_pct, 0)}% · 紫外线 ${app.number(item.uv_index_max, 1)}</p>`;
      container.appendChild(card);
    });
  }

  function renderCharts(data) {
    const hourly = data.hourly || [];
    const daily = data.daily || [];
    const airHourly = data.air_quality?.hourly || [];
    renderTemperatureChart(hourly);
    renderPrecipitationChart(hourly);
    renderHumidityChart(hourly);
    renderWindChart(hourly);
    renderAirChart(hourly, airHourly);
    renderDailyChart(daily);
    renderDailyList(daily);
  }

  async function load(forceRefresh = false) {
    if (loading) return;
    loading = true;
    refreshButtons.forEach((button) => { button.disabled = true; });
    errorPanel.classList.add("hidden");
    document.querySelectorAll("[data-weather-page]").forEach((element) => element.classList.remove("is-ready"));
    try {
      const query = new URLSearchParams({ hours: "24", days: "15" });
      if (forceRefresh) query.set("refresh", "1");
      const payload = await app.fetchJson(`/api/weather/${encodeURIComponent(slug)}?${query}`);
      const data = payload.data;
      app.updateMeta(payload.meta);
      app.setFavoriteState(Boolean(data.city.favorite));
      currentFavorite = Boolean(data.city.favorite);
      renderSummary(data);
      renderCharts(data);
      markReady();
      if (forceRefresh) {
        app.toast(payload.meta.mode === "snapshot" ? "在线刷新未成功，正在使用离线快照。" : "最新天气已加载。", payload.meta.mode === "snapshot" ? "info" : "success");
      }
    } catch (error) {
      showError(error.status === 404 ? "该城市不存在或尚未加入本地快照目录。" : error.message);
    } finally {
      loading = false;
      refreshButtons.forEach((button) => { button.disabled = false; });
    }
  }

  async function toggleFavorite() {
    try {
      await app.fetchJson(`/api/favorites/cities/${encodeURIComponent(slug)}`, {
        method: currentFavorite ? "DELETE" : "POST",
      });
      currentFavorite = !currentFavorite;
      app.setFavoriteState(currentFavorite);
      app.toast(currentFavorite ? "已收藏当前城市。" : "已取消收藏。", "success");
    } catch (error) {
      app.toast(error.message, "error");
    }
  }

  refreshButtons.forEach((button) => button.addEventListener("click", () => load(true)));
  favoriteButtons.forEach((button) => button.addEventListener("click", toggleFavorite));
  document.querySelectorAll("[data-retry]").forEach((button) => {
    button.addEventListener("click", () => load(false));
  });

  load(false);
})();

