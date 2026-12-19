(function () {
  "use strict";

  const app = window.WeatherApp;
  const form = document.getElementById("travel-form");
  const error = document.getElementById("travel-error");
  const result = document.querySelector("[data-travel-result]");
  const citySelect = document.getElementById("travel-city");
  const startInput = document.getElementById("travel-start");
  const endInput = document.getElementById("travel-end");
  const rangeHint = document.querySelector(".form-hint");
  let currentTrip = null;
  const activityLabels = {
    casual: "休闲旅行",
    sightseeing: "城市观光",
    outdoor: "户外活动",
    business: "商务出行",
  };

  function localDate(offset = 0) {
    const date = new Date();
    date.setDate(date.getDate() + offset);
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
  }

  function isoLocalDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value).slice(0, 10);
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
  }

  function renderTrip(trip) {
    currentTrip = trip;
    result.classList.remove("hidden");
    document.querySelector("[data-trip-title]").textContent = `${trip.destination_city.name} · ${activityLabels[trip.activity_type] || trip.activity_type}`;
    document.querySelector("[data-trip-meta]").textContent = `${trip.start_date} 至 ${trip.end_date}，可用 ${trip.available_days} 天。`;
    const warning = document.querySelector("[data-trip-warning]");
    warning.classList.toggle("hidden", !trip.warning);
    warning.textContent = trip.warning || "";
    const dayContainer = document.querySelector("[data-trip-days]");
    dayContainer.replaceChildren();
    trip.daily_forecast.forEach((day) => {
      const recommendation = day.recommendation || {};
      const card = document.createElement("article");
      card.className = "trip-day card";
      card.innerHTML = `
        <div class="trip-date">${app.escapeHtml(day.date)}</div>
        <div class="trip-weather-icon">${app.weatherIcon(day.weather_code)}</div>
        <div class="trip-day-main"><h3>${app.escapeHtml(day.weather || "天气未知")}</h3><p>${app.number(day.temp_min_c, 0)}° / ${app.number(day.temp_max_c, 0)}° · 温差 ${app.number(day.temperature_range_c, 1)}° · 降水 ${app.number(day.precipitation_probability_pct, 0)}%</p><small>${app.escapeHtml((day.risk_notes || []).join("；") || "温差和降水风险较低")}</small></div>
        <span class="thermal-badge">${recommendation.thermal_level || "—"}级 · ${app.escapeHtml(recommendation.thermal_label || "暂无")}</span>
        <p class="trip-outfit">${app.escapeHtml((recommendation.items?.upper || []).slice(0, 2).join(" / "))}</p>`;
      dayContainer.appendChild(card);
    });
    renderPacking(trip);
  }

  function renderPacking(trip) {
    const container = document.querySelector("[data-packing-list]");
    container.replaceChildren();
    trip.packing_items.forEach((item) => {
      const label = document.createElement("label");
      label.className = `packing-item ${item.is_checked ? "checked" : ""}`;
      label.dataset.itemId = item.id;
      label.innerHTML = `<input type="checkbox" ${item.is_checked ? "checked" : ""}><span><strong>${app.escapeHtml(item.label)}</strong><small>${app.escapeHtml(item.category)} · ${item.quantity} 件</small></span>`;
      label.querySelector("input").addEventListener("change", (event) => togglePacking(item, event.target.checked, label));
      container.appendChild(label);
    });
    updatePackingProgress(trip);
  }

  function updatePackingProgress(trip) {
    const checked = trip.packing_items.filter((item) => item.is_checked).length;
    document.querySelector("[data-packing-progress]").textContent = `已准备 ${checked} / ${trip.packing_items.length}`;
  }

  async function togglePacking(item, checked, label) {
    try {
      const payload = await app.fetchJson(`/api/trips/${currentTrip.id}/packing/${item.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ checked }),
      });
      item.is_checked = payload.data.is_checked;
      label.classList.toggle("checked", item.is_checked);
      updatePackingProgress(currentTrip);
    } catch (err) {
      label.querySelector("input").checked = !checked;
      app.toast(err.message, "error");
    }
  }

  async function loadTrip(tripId) {
    try {
      const payload = await app.fetchJson(`/api/trips/${tripId}`);
      renderTrip({
        ...payload.data,
        available_days: payload.data.daily_forecast.length,
      });
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      app.toast(err.message, "error");
    }
  }

  async function loadRecent() {
    const container = document.querySelector("[data-recent-trips]");
    try {
      const payload = await app.fetchJson("/api/trips");
      container.replaceChildren();
      if (!payload.data.length) {
        container.innerHTML = '<div class="empty-inline">还没有保存的旅行计划。</div>';
        return;
      }
      payload.data.slice(0, 6).forEach((trip) => {
        const row = document.createElement("button");
        row.type = "button";
        row.className = "recent-trip-row";
        row.innerHTML = `<span><strong>${app.escapeHtml(trip.destination_city.name)}</strong><small>${trip.start_date} 至 ${trip.end_date}</small></span><span>${trip.daily_forecast.length} 天 · 查看 →</span>`;
        row.addEventListener("click", () => loadTrip(trip.id));
        container.appendChild(row);
      });
    } catch (err) {
      container.innerHTML = `<div class="empty-inline error-text">${app.escapeHtml(err.message)}</div>`;
    }
  }

  async function submit(event) {
    event.preventDefault();
    error.classList.add("hidden");
    if (endInput.value < startInput.value) {
      error.textContent = "结束日期不能早于开始日期。";
      error.classList.remove("hidden");
      return;
    }
    const button = document.querySelector("[data-create-trip]");
    button.disabled = true;
    button.textContent = "正在规划…";
    try {
      const payload = await app.fetchJson("/api/trips", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city_slug: citySelect.value,
          start_date: startInput.value,
          end_date: endInput.value,
          activity_type: document.getElementById("travel-activity").value,
        }),
      });
      renderTrip(payload.data);
      app.toast("旅行穿搭和行李清单已生成。", "success");
      loadRecent();
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      error.textContent = err.message;
      error.classList.remove("hidden");
    } finally {
      button.disabled = false;
      button.textContent = "生成旅行计划";
    }
  }

  async function updateAvailableRange() {
    try {
      const payload = await app.fetchJson(`/api/weather/${encodeURIComponent(citySelect.value)}?hours=1&days=15`);
      const daily = payload.data.daily || [];
      if (!daily.length) return;
      const firstDate = isoLocalDate(daily[0].date);
      const lastDate = isoLocalDate(daily[daily.length - 1].date);
      startInput.min = firstDate;
      startInput.max = lastDate;
      endInput.min = firstDate;
      endInput.max = lastDate;
      if (startInput.value < firstDate) startInput.value = firstDate;
      if (endInput.value > lastDate) endInput.value = lastDate;
      rangeHint.textContent = `当前可生成范围：${firstDate} 至 ${lastDate}，共 ${daily.length} 个可用日期。`;
    } catch (err) {
      rangeHint.textContent = `可用日期范围暂未读取：${err.message}`;
    }
  }

  startInput.value = localDate(0);
  endInput.value = localDate(2);
  startInput.min = localDate(0);
  endInput.min = localDate(0);
  citySelect.value = document.body.dataset.citySlug || "shanghai";
  citySelect.addEventListener("change", updateAvailableRange);
  form.addEventListener("submit", submit);
  document.querySelector("[data-export-trip]").addEventListener("click", () => {
    if (currentTrip) window.location.href = `/api/export/trips/${currentTrip.id}?format=xlsx`;
  });
  document.querySelector("[data-new-trip]").addEventListener("click", () => {
    result.classList.add("hidden");
    form.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.querySelector("[data-reload-trips]").addEventListener("click", loadRecent);
  updateAvailableRange();
  loadRecent();
})();

