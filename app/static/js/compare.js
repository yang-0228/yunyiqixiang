(function () {
  "use strict";

  const app = window.WeatherApp;
  const content = document.querySelector("[data-compare-content]");
  const errorPanel = document.querySelector("[data-compare-error]");
  const errorText = document.querySelector("[data-compare-error-text]");
  const metricSelect = document.getElementById("compare-metric");
  const cardsContainer = document.querySelector("[data-comparison-cards]");
  let latestCities = [];

  const metricConfig = {
    comfort: { label: "舒适度", unit: "分", value: (city) => city.comfort?.score },
    temperature: { label: "当前温度", unit: "°C", value: (city) => city.current?.temperature_c },
    precipitation: { label: "降水概率", unit: "%", value: (city) => city.weather_context?.precipitation_probability_pct },
    aqi: { label: "空气质量 AQI", unit: "AQI", value: (city) => city.weather_context?.aqi },
    uv: { label: "紫外线指数", unit: "UV", value: (city) => city.weather_context?.uv_index },
    thermal: { label: "穿衣保暖等级", unit: "级", value: (city) => city.thermal_level },
  };

  function selectedCities() {
    return [...document.querySelectorAll('input[name="compare-city"]:checked')].map((input) => input.value);
  }

  function renderCards(cities) {
    cardsContainer.replaceChildren();
    cities.forEach((city) => {
      const context = city.weather_context || {};
      const card = document.createElement("article");
      card.className = "comparison-card card";
      card.innerHTML = `
        <div class="comparison-card-head">
          <div><p class="eyebrow">${app.escapeHtml(city.city.province || "")}</p><h2>${app.escapeHtml(city.city.name)}</h2></div>
          <span class="thermal-badge">${city.thermal_level}级 · ${app.escapeHtml(city.thermal_label)}</span>
        </div>
        <div class="comparison-temperature"><strong>${app.number(city.current.temperature_c, 0)}°</strong><span>体感 ${app.number(context.apparent_temperature_c, 1)}°</span></div>
        <div class="comparison-stat-grid">
          <div><span>舒适度</span><strong>${app.number(city.comfort.score, 0)}</strong></div>
          <div><span>降水概率</span><strong>${app.number(context.precipitation_probability_pct, 0)}%</strong></div>
          <div><span>空气质量</span><strong>${app.number(context.aqi, 0)}</strong></div>
          <div><span>紫外线</span><strong>${app.number(context.uv_index, 1)}</strong></div>
        </div>
        <div class="outfit-tags">${(city.items.upper || []).concat(city.items.outerwear || []).slice(0, 3).map((item) => `<span>${app.escapeHtml(item)}</span>`).join("")}</div>
        <a href="/weather/${encodeURIComponent(city.city.slug)}">查看完整天气 →</a>`;
      cardsContainer.appendChild(card);
    });
  }

  function renderChart(cities) {
    const element = document.getElementById("compare-chart");
    if (!window.Plotly) {
      element.innerHTML = '<p class="chart-summary">图表组件未加载。</p>';
      return;
    }
    const config = metricConfig[metricSelect.value];
    const x = cities.map((city) => city.city.name);
    const y = cities.map((city) => Number(config.value(city)));
    window.Plotly.react(element, [{
      x,
      y,
      type: "bar",
      text: y.map((value, index) => `${app.number(value, index === 1 ? 1 : 0)}${config.unit}`),
      textposition: "outside",
      marker: {
        color: ["#2563eb", "#0f766e", "#d97706", "#7c4d9d"].slice(0, cities.length),
      },
      hovertemplate: `${config.label} %{y}<extra></extra>`,
      cliponaxis: false,
    }], app.plotlyLayout({
      yaxis: { title: config.unit, gridcolor: "rgba(217,229,240,0.65)", fixedrange: true, rangemode: "tozero" },
      xaxis: { fixedrange: true },
      bargap: 0.48,
    }), app.plotlyConfig);
  }

  async function run(silent = false) {
    const selected = selectedCities();
    errorPanel.classList.add("hidden");
    if (selected.length < 2) {
      errorText.textContent = "请至少选择两个城市。";
      errorPanel.classList.remove("hidden");
      content.classList.add("hidden");
      return;
    }
    content.classList.remove("hidden");
    content.classList.remove("is-ready");
    document.querySelectorAll("[data-run-compare]").forEach((button) => { button.disabled = true; });
    try {
      const payload = await app.fetchJson(`/api/compare?cities=${encodeURIComponent(selected.join(","))}`);
      latestCities = payload.data.cities;
      app.updateMeta(payload.meta);
      renderCards(latestCities);
      renderChart(latestCities);
      content.classList.add("is-ready");
      if (!silent) app.toast("多城市比较已更新。", "success");
    } catch (error) {
      errorText.textContent = error.message;
      errorPanel.classList.remove("hidden");
      content.classList.add("hidden");
    } finally {
      document.querySelectorAll("[data-run-compare]").forEach((button) => { button.disabled = false; });
    }
  }

  document.querySelectorAll("[data-run-compare]").forEach((button) => {
    button.addEventListener("click", () => run(false));
  });
  document.querySelectorAll('input[name="compare-city"]').forEach((input) => {
    input.addEventListener("change", () => {
      if (selectedCities().length > 4) {
        input.checked = false;
        app.toast("最多同时比较四个城市。", "info");
      }
    });
  });
  metricSelect.addEventListener("change", () => {
    if (latestCities.length) renderChart(latestCities);
  });

  run(true);
})();

