(function () {
  "use strict";

  const app = window.WeatherApp;
  const citySelect = document.getElementById("insight-city");
  const daysSelect = document.getElementById("insight-days");
  const content = document.querySelector("[data-insight-content]");
  const errorPanel = document.querySelector("[data-insight-error]");
  const errorText = document.querySelector("[data-insight-error-text]");

  function renderProfiles(profiles) {
    const container = document.querySelector("[data-cluster-profiles]");
    container.replaceChildren();
    profiles.forEach((profile, index) => {
      const card = document.createElement("article");
      card.className = "cluster-profile";
      const temp = profile.centroid.temp_mean_c;
      const humidity = profile.centroid.humidity_mean_pct;
      const wind = profile.centroid.wind_max_kmh;
      const rain = profile.centroid.precip_sum_mm;
      card.innerHTML = `
        <div class="cluster-profile-head"><span class="cluster-dot c${index % 4}"></span><h3>${app.escapeHtml(profile.label)}</h3><strong>${app.number(profile.percentage, 1)}%</strong></div>
        <div class="cluster-stat"><span>平均温度</span><strong>${app.number(temp, 1)}°C</strong></div>
        <div class="cluster-stat"><span>平均湿度</span><strong>${app.number(humidity, 0)}%</strong></div>
        <div class="cluster-stat"><span>风力中心</span><strong>${app.number(wind, 1)} km/h</strong></div>
        <div class="cluster-stat"><span>降水中心</span><strong>${app.number(rain, 1)} mm</strong></div>`;
      container.appendChild(card);
    });
  }

  function renderCharts(clusters) {
    const profiles = clusters.profiles || [];
    if (!window.Plotly) return;
    const distribution = document.getElementById("cluster-distribution-chart");
    window.Plotly.newPlot(distribution, [{
      labels: profiles.map((profile) => profile.label),
      values: profiles.map((profile) => profile.size),
      type: "pie",
      hole: 0.62,
      marker: {
        colors: ["#2563eb", "#0f766e", "#ffb86b", "#7c4d9d", "#5d8a6a"],
        line: { color: "#ffffff", width: 3 },
      },
      textinfo: "percent",
      hovertemplate: "%{label}<br>%{value} 天 · %{percent}<extra></extra>",
    }], app.plotlyLayout({
      showlegend: true,
      legend: { orientation: "h", x: 0, y: -0.08, font: { size: 10 } },
      margin: { l: 10, r: 10, t: 10, b: 50 },
    }), app.plotlyConfig);

    const tempChart = document.getElementById("cluster-temperature-chart");
    window.Plotly.newPlot(tempChart, [{
      x: profiles.map((profile) => profile.label),
      y: profiles.map((profile) => profile.centroid.temp_mean_c),
      type: "bar",
      marker: { color: ["#2563eb", "#0f766e", "#ffb86b", "#7c4d9d", "#5d8a6a"] },
      text: profiles.map((profile) => `${app.number(profile.centroid.temp_mean_c, 1)}°C`),
      textposition: "outside",
      hovertemplate: "平均温度 %{y:.1f}°C<extra></extra>",
      cliponaxis: false,
    }], app.plotlyLayout({
      yaxis: { title: "°C", gridcolor: "rgba(217,229,240,0.65)", fixedrange: true },
      xaxis: { tickangle: -18, fixedrange: true },
      bargap: 0.48,
    }), app.plotlyConfig);
  }

  function renderAnomalies(anomalies) {
    const container = document.querySelector("[data-anomaly-list]");
    container.replaceChildren();
    if (!anomalies.length) {
      container.innerHTML = '<div class="empty-inline">分析范围内没有触发规则的异常天气日期。</div>';
      return;
    }
    anomalies.forEach((anomaly) => {
      const row = document.createElement("div");
      row.className = "anomaly-row";
      row.innerHTML = `<strong>${app.escapeHtml(anomaly.date)}</strong><span>${app.number(anomaly.temp_min_c, 1)}° / ${app.number(anomaly.temp_max_c, 1)}°</span><span>降水 ${app.number(anomaly.precip_sum_mm, 1)} mm</span><small>${app.escapeHtml(anomaly.reasons.join("；"))}</small>`;
      container.appendChild(row);
    });
  }

  function render(data) {
    const summary = data.summary;
    document.querySelector("[data-insight-temp]").textContent = `${app.number(summary.temp_mean_c, 1)}°C`;
    document.querySelector("[data-insight-range]").textContent = `${app.number(summary.temp_min_c, 1)}° / ${app.number(summary.temp_max_c, 1)}°`;
    document.querySelector("[data-insight-rain]").textContent = `${app.number(summary.precipitation_total_mm, 1)} mm`;
    document.querySelector("[data-insight-anomalies]").textContent = `${summary.anomaly_count} 天`;
    document.querySelector("[data-cluster-k]").textContent = `${data.clusters.k} 类`;
    document.querySelector("[data-silhouette]").textContent = `轮廓系数 ${app.number(data.clusters.silhouette_score, 3)}`;
    document.querySelector("[data-insight-method]").textContent = data.clusters.method_note;
    renderProfiles(data.clusters.profiles || []);
    renderCharts(data.clusters);
    renderAnomalies(data.anomalies || []);
    content.classList.add("is-ready");
  }

  async function run(showToast = false) {
    errorPanel.classList.add("hidden");
    content.classList.remove("is-ready");
    document.querySelectorAll("[data-run-insights]").forEach((button) => { button.disabled = true; });
    try {
      const payload = await app.fetchJson(`/api/insights/${encodeURIComponent(citySelect.value)}?days=${encodeURIComponent(daysSelect.value)}`);
      render(payload.data);
      if (showToast) app.toast("天气洞察已更新。", "success");
    } catch (error) {
      errorText.textContent = error.message;
      errorPanel.classList.remove("hidden");
      content.classList.add("hidden");
    } finally {
      document.querySelectorAll("[data-run-insights]").forEach((button) => { button.disabled = false; });
    }
  }

  citySelect.value = document.body.dataset.citySlug || "shanghai";
  document.querySelectorAll("[data-run-insights]").forEach((button) => {
    button.addEventListener("click", () => run(true));
  });
  run(false);
})();

