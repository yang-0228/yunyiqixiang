(function () {
  "use strict";

  const app = window.WeatherApp;
  const grid = document.getElementById("wardrobe-grid");
  const emptyPanel = document.getElementById("wardrobe-empty");
  const status = document.querySelector("[data-wardrobe-status]");
  const filter = document.getElementById("wardrobe-filter");
  const dialog = document.getElementById("wardrobe-dialog");
  const form = document.getElementById("wardrobe-form");
  const formError = document.getElementById("wardrobe-form-error");
  const saveButton = document.querySelector("[data-save-wardrobe]");
  const title = document.getElementById("wardrobe-dialog-title");
  const itemIdInput = document.getElementById("wardrobe-item-id");
  const generateButton = document.querySelector("[data-generate-outfit]");
  const saveGeneratedButton = document.querySelector("[data-save-generated-outfit]");
  const outfitResult = document.querySelector("[data-outfit-result]");
  const outfitCitySlug = localStorage.getItem("weatherCurrentCity") || document.body.dataset.citySlug || "shanghai";
  let items = [];

  const categoryLabels = {
    upper: "上装",
    lower: "下装",
    outerwear: "外套",
    footwear: "鞋履",
    accessory: "配件",
    rain_gear: "雨具",
  };
  const seasonLabels = {
    spring: "春季",
    summer: "夏季",
    autumn: "秋季",
    winter: "冬季",
    all: "四季",
  };
  const scenarioLabels = {
    commute: "通勤",
    work: "工作",
    outdoor: "户外",
    sport: "运动",
    casual: "休闲",
    travel: "旅行",
    all: "通用",
  };
  const colorMap = {
    黑: "#242a30",
    黑色: "#242a30",
    白: "#f8fafc",
    白色: "#f8fafc",
    灰: "#8d9aa7",
    灰色: "#8d9aa7",
    米色: "#d8cbb8",
    卡其: "#a98b63",
    藏青: "#243a5a",
    海军蓝: "#243a5a",
    牛仔蓝: "#577da0",
    棕色: "#76513b",
    蓝: "#4c86c6",
    蓝色: "#4c86c6",
    绿: "#5d8a6a",
    绿色: "#5d8a6a",
    红: "#a84b48",
    红色: "#a84b48",
  };

  function setCounts() {
    document.querySelector("[data-wardrobe-count]").textContent = items.length;
    document.querySelectorAll("[data-category-count]").forEach((node) => {
      const key = node.dataset.categoryCount;
      node.textContent = key === "weather-gear"
        ? items.filter((item) => ["footwear", "rain_gear"].includes(item.category)).length
        : items.filter((item) => item.category === key).length;
    });
  }

  function colorValue(name) {
    return colorMap[name] || colorMap[name.replace("色", "")] || "#cbd8e4";
  }

  function render() {
    const selected = filter.value;
    const filtered = selected === "all" ? items : items.filter((item) => item.category === selected);
    grid.replaceChildren();
    emptyPanel.classList.toggle("hidden", items.length !== 0);
    grid.classList.toggle("hidden", items.length === 0);
    if (items.length && !filtered.length) {
      status.textContent = `当前类别没有服饰，共有 ${items.length} 件其他服饰。`;
      return;
    }
    status.textContent = filtered.length
      ? `显示 ${filtered.length} 件服饰。`
      : "衣橱为空。";
    filtered.forEach((item) => {
      const card = document.createElement("article");
      card.className = "wardrobe-card";
      const tags = [
        `${item.warmth_level}级保暖`,
        item.rain_proof === "strong" ? "较强防雨" : item.rain_proof === "light" ? "轻度防雨" : "不防雨",
        ...(item.is_favorite ? ["常用"] : []),
      ];
      const colors = (item.colors || []).map((color) => `<span class="color-dot" title="${app.escapeHtml(color)}" style="--dot-color:${colorValue(color)}"></span>`).join("");
      card.innerHTML = `
        <div>
          <div class="wardrobe-card-head">
            <div><span class="category-label">${app.escapeHtml(categoryLabels[item.category] || item.category)}</span><h2>${app.escapeHtml(item.name)}</h2></div>
            <div class="card-menu">
              <button class="mini-button" type="button" data-edit-item="${item.id}" aria-label="编辑 ${app.escapeHtml(item.name)}">✎</button>
              <button class="mini-button" type="button" data-delete-item="${item.id}" aria-label="删除 ${app.escapeHtml(item.name)}">×</button>
            </div>
          </div>
          <div class="wardrobe-meta">${tags.map((tag) => `<span class="tag">${app.escapeHtml(tag)}</span>`).join("")}</div>
          <p class="wardrobe-note">${app.escapeHtml(item.notes || "暂无备注。")}</p>
        </div>
        <div class="wardrobe-foot">
          <div><span>${(item.seasons || []).map((value) => seasonLabels[value] || value).join(" · ")}</span><br><span>${(item.scenarios || []).map((value) => scenarioLabels[value] || value).join(" · ")}</span></div>
          <div class="color-dots" aria-label="颜色">${colors}</div>
        </div>`;
      grid.appendChild(card);
    });
  }

  async function load() {
    status.textContent = "正在读取衣橱…";
    try {
      const payload = await app.fetchJson("/api/wardrobe");
      items = payload.data || [];
      setCounts();
      render();
    } catch (error) {
      status.textContent = `读取失败：${error.message}`;
      app.toast(error.message, "error");
    }
  }

  function resetForm() {
    form.reset();
    itemIdInput.value = "";
    formError.classList.add("hidden");
    formError.textContent = "";
    title.textContent = "添加服饰";
  }

  function openAdd() {
    resetForm();
    app.openDialog(dialog);
    window.setTimeout(() => document.getElementById("wardrobe-name").focus(), 40);
  }

  function openEdit(item) {
    resetForm();
    itemIdInput.value = item.id;
    title.textContent = "编辑服饰";
    document.getElementById("wardrobe-name").value = item.name || "";
    document.getElementById("wardrobe-category").value = item.category || "upper";
    document.getElementById("wardrobe-warmth").value = String(item.warmth_level || 5);
    document.getElementById("wardrobe-rain").value = item.rain_proof || "none";
    document.getElementById("wardrobe-colors").value = (item.colors || []).join("，");
    document.getElementById("wardrobe-notes").value = item.notes || "";
    form.querySelectorAll('input[name="seasons"]').forEach((input) => {
      input.checked = (item.seasons || []).includes(input.value);
    });
    form.querySelectorAll('input[name="scenarios"]').forEach((input) => {
      input.checked = (item.scenarios || []).includes(input.value);
    });
    app.openDialog(dialog);
  }

  function formPayload() {
    const seasons = [...form.querySelectorAll('input[name="seasons"]:checked')].map((input) => input.value);
    const scenarios = [...form.querySelectorAll('input[name="scenarios"]:checked')].map((input) => input.value);
    const colors = document.getElementById("wardrobe-colors").value
      .split(/[，,]/)
      .map((value) => value.trim())
      .filter(Boolean);
    if (!seasons.length) throw new Error("请至少选择一个适合季节。");
    if (!scenarios.length) throw new Error("请至少选择一个使用场景。");
    if (!colors.length) throw new Error("请至少填写一个颜色。");
    return {
      name: document.getElementById("wardrobe-name").value.trim(),
      category: document.getElementById("wardrobe-category").value,
      warmth_level: Number(document.getElementById("wardrobe-warmth").value),
      rain_proof: document.getElementById("wardrobe-rain").value,
      colors,
      seasons,
      scenarios,
      notes: document.getElementById("wardrobe-notes").value.trim(),
    };
  }

  async function submit(event) {
    event.preventDefault();
    formError.classList.add("hidden");
    let payload;
    try {
      payload = formPayload();
    } catch (error) {
      formError.textContent = error.message;
      formError.classList.remove("hidden");
      return;
    }
    const id = itemIdInput.value;
    saveButton.disabled = true;
    saveButton.textContent = "保存中…";
    try {
      await app.fetchJson(id ? `/api/wardrobe/${id}` : "/api/wardrobe", {
        method: id ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      app.closeDialog(dialog);
      app.toast(id ? "服饰已更新。" : "服饰已添加。", "success");
      await load();
    } catch (error) {
      formError.textContent = error.message;
      formError.classList.remove("hidden");
    } finally {
      saveButton.disabled = false;
      saveButton.textContent = "保存服饰";
    }
  }

  async function deleteItem(item) {
    const confirmed = await app.askConfirm(
      `确定从衣橱中停用“${item.name}”吗？已保存的历史穿搭仍会保留引用。`,
      "确认停用",
    );
    if (!confirmed) return;
    try {
      await app.fetchJson(`/api/wardrobe/${item.id}`, { method: "DELETE" });
      app.toast("服饰已从当前衣橱移除。", "success");
      await load();
    } catch (error) {
      app.toast(error.message, "error");
    }
  }

  function renderGeneratedOutfit(data, cityLabel) {
    outfitResult.classList.remove("hidden");
    const outfit = data.outfit || {};
    const selections = outfit.selections || [];
    document.querySelector("[data-match-score]").textContent = `${Math.round(Number(outfit.match_score || 0) * 100)}%`;
    document.querySelector("[data-outfit-summary]").textContent = outfit.summary || "暂无搭配说明。";
    document.querySelector("[data-outfit-city-label]").textContent = `适用城市：${cityLabel}`;
    const selectedContainer = document.querySelector("[data-selected-outfit]");
    selectedContainer.replaceChildren();
    selections.forEach((selection) => {
      const row = document.createElement("div");
      row.className = "selected-outfit-row";
      row.innerHTML = `<span>${app.escapeHtml(selection.category_label)}</span><strong>${app.escapeHtml(selection.item.name)}</strong><small>${app.escapeHtml(selection.reason)}</small>`;
      selectedContainer.appendChild(row);
    });
    const missingContainer = document.querySelector("[data-outfit-missing]");
    const missing = outfit.missing_labels || [];
    missingContainer.classList.toggle("hidden", !missing.length);
    missingContainer.textContent = missing.length
      ? `建议补充：${missing.join("、")}。仍可保存当前可用部分。`
      : "";
    const reasonContainer = document.querySelector("[data-outfit-reasons]");
    reasonContainer.replaceChildren();
    (data.recommendation_reasons || []).forEach((reason) => {
      const li = document.createElement("li");
      li.textContent = reason.text;
      reasonContainer.appendChild(li);
    });
    saveGeneratedButton.disabled = selections.length === 0;
  }

  async function generateOutfit(save = false) {
    generateButton.disabled = true;
    if (save) saveGeneratedButton.disabled = true;
    generateButton.textContent = save ? "正在保存…" : "正在匹配…";
    try {
      const payload = await app.fetchJson("/api/wardrobe/outfit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city_slug: outfitCitySlug,
          save,
          favorite: save,
          name: `今日天气搭配 ${new Date().toLocaleDateString("zh-CN")}`,
        }),
      });
      renderGeneratedOutfit(payload.data, document.body.dataset.cityLabel || "当前城市");
      if (save) {
        app.toast(payload.data.persisted_id ? "搭配已保存到收藏穿搭。" : "当前搭配没有可保存的服饰。", payload.data.persisted_id ? "success" : "info");
      } else {
        app.toast("已根据当前天气生成衣橱搭配。", "success");
      }
    } catch (error) {
      outfitResult.classList.add("hidden");
      app.toast(error.message, "error");
    } finally {
      generateButton.disabled = false;
      generateButton.textContent = "生成搭配";
      saveGeneratedButton.disabled = false;
    }
  }

  document.querySelectorAll("[data-add-item]").forEach((button) => button.addEventListener("click", openAdd));
  filter.addEventListener("change", render);
  form.addEventListener("submit", submit);
  generateButton.addEventListener("click", () => generateOutfit(false));
  saveGeneratedButton.addEventListener("click", () => generateOutfit(true));
  grid.addEventListener("click", (event) => {
    const editButton = event.target.closest("[data-edit-item]");
    if (editButton) {
      const item = items.find((value) => String(value.id) === editButton.dataset.editItem);
      if (item) openEdit(item);
      return;
    }
    const deleteButton = event.target.closest("[data-delete-item]");
    if (deleteButton) {
      const item = items.find((value) => String(value.id) === deleteButton.dataset.deleteItem);
      if (item) deleteItem(item);
    }
  });

  load();
})();

