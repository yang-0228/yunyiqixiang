(function () {
  "use strict";

  const app = window.WeatherApp;
  const cityPanel = document.querySelector('[data-library-panel="cities"]');
  const outfitPanel = document.querySelector('[data-library-panel="outfits"]');
  const historyPanel = document.querySelector('[data-library-panel="history"]');
  const categoryLabels = {
    upper: "上装",
    lower: "下装",
    outerwear: "外套",
    footwear: "鞋履",
    accessory: "配件",
    rain_gear: "雨具",
  };

  function empty(message) {
    return `<div class="empty-inline">${app.escapeHtml(message)}</div>`;
  }

  function activateTab(name) {
    document.querySelectorAll("[data-library-tab]").forEach((button) => {
      const active = button.dataset.libraryTab === name;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
    });
    document.querySelectorAll("[data-library-panel]").forEach((panel) => {
      const active = panel.dataset.libraryPanel === name;
      panel.hidden = !active;
      panel.classList.toggle("active", active);
    });
  }

  async function loadCities() {
    const container = document.querySelector("[data-favorite-cities]");
    try {
      const payload = await app.fetchJson("/api/favorites/cities");
      container.replaceChildren();
      if (!payload.data.length) {
        container.innerHTML = empty("还没有收藏城市，可以在天气详情页点击收藏。");
      } else {
        payload.data.forEach((favorite) => {
          const city = favorite.city;
          const card = document.createElement("article");
          card.className = "favorite-city-card card";
          card.innerHTML = `<p class="eyebrow">${app.escapeHtml(city.province)}</p><h2>${app.escapeHtml(city.name)}</h2><p>${app.escapeHtml(city.country)} · ${app.escapeHtml(city.timezone)}</p><div class="inline-actions"><a class="button secondary" href="/weather/${encodeURIComponent(city.slug)}">查看天气</a><button class="button ghost" type="button" data-remove-city="${city.slug}">取消收藏</button></div>`;
          container.appendChild(card);
        });
      }
      cityPanel.classList.add("is-ready");
    } catch (error) {
      container.innerHTML = empty(error.message);
    }
  }

  async function loadOutfits() {
    const container = document.querySelector("[data-favorite-outfits]");
    try {
      const payload = await app.fetchJson("/api/favorites/outfits");
      container.replaceChildren();
      if (!payload.data.length) {
        container.innerHTML = empty("还没有收藏穿搭。可在数字衣橱中生成并保存搭配。");
      } else {
        payload.data.forEach((outfit) => {
          const card = document.createElement("article");
          card.className = "saved-outfit-card card";
          const items = (outfit.items || []).map((entry) => `${categoryLabels[entry.category] || entry.category}：${entry.item.name}`).join(" / ");
          card.innerHTML = `<div class="saved-outfit-head"><div><p class="eyebrow">Saved outfit</p><h2>${app.escapeHtml(outfit.name)}</h2></div><span class="thermal-badge">${outfit.thermal_level}级</span></div><p>${app.escapeHtml(items || "暂无服饰明细")}</p><div class="saved-outfit-foot"><span>匹配度 ${app.number(Number(outfit.match_score) * 100, 0)}%</span><button class="button ghost" type="button" data-unfavorite-outfit="${outfit.id}">取消收藏</button></div>`;
          container.appendChild(card);
        });
      }
      outfitPanel.classList.add("is-ready");
    } catch (error) {
      container.innerHTML = empty(error.message);
    }
  }

  async function loadHistory() {
    const container = document.querySelector("[data-query-history]");
    try {
      const payload = await app.fetchJson("/api/history?limit=30");
      container.replaceChildren();
      if (!payload.data.length) {
        container.innerHTML = empty("还没有天气查询记录。");
      } else {
        payload.data.forEach((entry) => {
          const row = document.createElement("div");
          row.className = "history-row";
          row.innerHTML = `<span><strong>${app.escapeHtml(entry.city?.name || "未知城市")}</strong><small>${app.fullTime(entry.requested_at)}</small></span><span class="mode-pill">${app.escapeHtml(entry.data_mode)}</span><span>${entry.succeeded ? "成功" : "失败"}</span>`;
          container.appendChild(row);
        });
      }
      historyPanel.classList.add("is-ready");
    } catch (error) {
      container.innerHTML = empty(error.message);
    }
  }

  async function removeCity(slug) {
    const confirmed = await app.askConfirm("确定取消收藏这个城市吗？", "取消收藏");
    if (!confirmed) return;
    try {
      await app.fetchJson(`/api/favorites/cities/${encodeURIComponent(slug)}`, { method: "DELETE" });
      app.toast("已取消收藏城市。", "success");
      loadCities();
    } catch (error) {
      app.toast(error.message, "error");
    }
  }

  async function unfavoriteOutfit(id) {
    try {
      await app.fetchJson(`/api/outfits/${id}/favorite`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ favorite: false }),
      });
      app.toast("已取消收藏穿搭。", "success");
      loadOutfits();
    } catch (error) {
      app.toast(error.message, "error");
    }
  }

  async function download(url, filename) {
    try {
      const response = await fetch(url);
      if (!response.ok) {
        let message = `导出失败（HTTP ${response.status}）。`;
        try {
          const payload = await response.json();
          message = payload.error?.message || message;
        } catch {}
        throw new Error(message);
      }
      const contentType = response.headers.get("Content-Type") || "";
      if (contentType.includes("application/json")) {
        let message = "导出文件生成失败，服务返回了错误信息。";
        try {
          const payload = await response.json();
          message = payload.error?.message || message;
        } catch {}
        throw new Error(message);
      }
      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(link.href);
      app.toast("文件已生成并开始下载。", "success");
    } catch (error) {
      app.toast(`导出失败：${error.message}`, "error");
    }
  }

  document.querySelectorAll("[data-library-tab]").forEach((button) => {
    button.addEventListener("click", () => activateTab(button.dataset.libraryTab));
  });
  document.querySelector("[data-favorite-cities]").addEventListener("click", (event) => {
    const button = event.target.closest("[data-remove-city]");
    if (button) removeCity(button.dataset.removeCity);
  });
  document.querySelector("[data-favorite-outfits]").addEventListener("click", (event) => {
    const button = event.target.closest("[data-unfavorite-outfit]");
    if (button) unfavoriteOutfit(button.dataset.unfavoriteOutfit);
  });
  document.querySelectorAll("[data-export]").forEach((button) => {
    button.addEventListener("click", () => {
      const slug = localStorage.getItem("weatherCurrentCity") || "shanghai";
      const kind = button.dataset.export;
      if (kind === "weather-pdf") download(`/api/export/weather/${slug}?format=pdf`, "天气与穿衣建议.pdf");
      if (kind === "weather-xlsx") download(`/api/export/weather/${slug}?format=xlsx`, "多日天气预报.xlsx");
      if (kind === "wardrobe-xlsx") download("/api/export/wardrobe?format=xlsx", "数字衣橱.xlsx");
    });
  });

  loadCities();
  loadOutfits();
  loadHistory();
})();

