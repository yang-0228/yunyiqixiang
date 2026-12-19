(function () {
  "use strict";

  const app = window.WeatherApp;
  const form = document.getElementById("preferences-form");
  const status = document.querySelector("[data-settings-status]");
  const saveButton = document.querySelector("[data-save-preferences]");
  const resetButton = document.querySelector("[data-reset-preferences]");
  const previewCity = document.querySelector("[data-preview-city]");
  const previewTemp = document.querySelector("[data-preview-temp]");
  const previewLevel = document.querySelector("[data-preview-level]");
  const previewOutfit = document.querySelector("[data-preview-outfit]");
  const previewReasons = document.querySelector("[data-preview-reasons]");
  const citySlug = localStorage.getItem("weatherCurrentCity") || document.body.dataset.citySlug || "shanghai";
  let loaded = false;

  const defaults = {
    age_group: "adult",
    sensitivity: "normal",
    activity: "medium",
    outdoor_duration: "short",
    transport: "transit",
    rain_sensitive: false,
    sun_sensitive: false,
  };

  function setForm(values) {
    Object.entries(values).forEach(([name, value]) => {
      const field = form.elements.namedItem(name);
      if (!field) return;
      if (field instanceof RadioNodeList) {
        field.value = String(value);
      } else if (field.type === "checkbox") {
        field.checked = Boolean(value);
      } else {
        field.value = String(value);
      }
    });
  }

  function readForm() {
    return {
      age_group: form.elements.namedItem("age_group").value,
      sensitivity: form.elements.namedItem("sensitivity").value,
      activity: form.elements.namedItem("activity").value,
      outdoor_duration: form.elements.namedItem("outdoor_duration").value,
      transport: form.elements.namedItem("transport").value,
      rain_sensitive: form.elements.namedItem("rain_sensitive").checked,
      sun_sensitive: form.elements.namedItem("sun_sensitive").checked,
    };
  }

  function renderPreview(payload) {
    const data = payload.data;
    previewCity.textContent = data.city?.name || "当前城市";
    previewTemp.textContent = `${app.number(data.weather_context?.temperature_c, 0)}°`;
    previewLevel.textContent = `${data.recommendation?.thermal_level || "—"}级 · ${data.recommendation?.thermal_label || "暂无"}`;
    previewOutfit.replaceChildren();
    const labels = {
      upper: "上装",
      lower: "下装",
      outerwear: "外套",
      footwear: "鞋履",
      rain_gear: "雨具",
      accessories: "配件",
    };
    Object.entries(labels).forEach(([key, label]) => {
      const values = data.recommendation?.items?.[key] || [];
      if (!values.length) return;
      const row = document.createElement("div");
      row.className = "preview-outfit-row";
      row.innerHTML = `<span>${label}</span><strong>${app.escapeHtml(values.join(" / "))}</strong>`;
      previewOutfit.appendChild(row);
    });
    previewReasons.replaceChildren();
    (data.recommendation?.reasons || []).slice(0, 5).forEach((reason) => {
      const li = document.createElement("li");
      li.textContent = reason.text;
      previewReasons.appendChild(li);
    });
  }

  async function loadPreview() {
    try {
      const payload = await app.fetchJson(`/api/recommendations/${encodeURIComponent(citySlug)}`);
      renderPreview(payload);
    } catch (error) {
      previewLevel.textContent = "预览失败";
      previewReasons.innerHTML = `<li>${app.escapeHtml(error.message)}</li>`;
    }
  }

  async function load() {
    status.textContent = "正在读取偏好…";
    saveButton.disabled = true;
    try {
      const payload = await app.fetchJson("/api/preferences");
      setForm(payload.data);
      loaded = true;
      saveButton.disabled = false;
      status.textContent = "偏好已读取。保存后会立即用于穿衣推荐。";
      await loadPreview();
    } catch (error) {
      status.textContent = `读取失败：${error.message}`;
    }
  }

  async function save(event) {
    event.preventDefault();
    if (!loaded) return;
    saveButton.disabled = true;
    status.textContent = "正在保存偏好…";
    try {
      await app.fetchJson("/api/preferences", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(readForm()),
      });
      status.textContent = "偏好已保存，右侧建议已同步更新。";
      app.toast("个性化偏好已保存。", "success");
      await loadPreview();
    } catch (error) {
      status.textContent = `保存失败：${error.message}`;
      app.toast(error.message, "error");
    } finally {
      saveButton.disabled = false;
    }
  }

  form.addEventListener("submit", save);
  resetButton.addEventListener("click", async () => {
    setForm(defaults);
    form.requestSubmit();
  });

  load();
})();

