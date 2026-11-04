// Орієнтир-А: дашборд на чистому JS + Chart.js.
// Режим аудиторії задається параметром ?view=executive|analyst|demo

const API_BASE_URL = "http://localhost:8000";

const VIEWS = ["executive", "analyst", "demo"];
const params = new URLSearchParams(location.search);
const VIEW = VIEWS.includes(params.get("view")) ? params.get("view") : "executive";

const COLORS = ["#4b5d2a", "#1f4e79", "#8a6d3b", "#6b7b8c", "#a33a2c", "#3f7f6f", "#7a5c8a", "#b08d2f"];

const state = {
  filters: {},
  trendGroup: "day",
  page: 1,
  pageSize: 15,
  sort: "occurred_at",
  order: "desc",
};

const charts = {};

// ------------------------------------------------------------- утиліти
const $ = (sel) => document.querySelector(sel);

function query(extra = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries({ ...state.filters, ...extra })) {
    if (v !== "" && v !== null && v !== undefined) q.set(k, v);
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

async function api(path, extra) {
  const res = await fetch(API_BASE_URL + path + query(extra));
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(`${path}: ${res.status} ${JSON.stringify(body.detail ?? body)}`);
  }
  return res.json();
}

const fmt = (n) => Number(n).toLocaleString("uk-UA");

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function showError(msg) {
  const el = $("#error");
  el.hidden = !msg;
  el.textContent = msg ? `Помилка зв'язку з API (${API_BASE_URL}). Перевірте, що API запущено. ${msg}` : "";
}

function isVisible(el) {
  return el && el.dataset.hidden !== "true";
}

// ------------------------------------------------------------- режими
function applyView() {
  document.body.classList.add(`view-${VIEW}`);
  document.querySelectorAll(".views a").forEach((a) => a.classList.toggle("active", a.dataset.view === VIEW));
  document.querySelectorAll("[data-show]").forEach((el) => {
    const allowed = el.dataset.show.split(" ");
    el.dataset.hidden = String(!allowed.includes(VIEW));
  });
}

// ------------------------------------------------------------- фільтри
async function loadFilterOptions() {
  const f = await fetch(API_BASE_URL + "/filters").then((r) => r.json());
  const fill = (name, values) => {
    const sel = document.querySelector(`[name="${name}"]`);
    for (const v of values) sel.add(new Option(v, v));
  };
  fill("sector", f.sectors);
  fill("direction", f.directions);
  fill("event_type", f.event_types);
  const form = $("#filters");
  form.from.min = form.to.min = f.min_date;
  form.from.max = form.to.max = f.max_date;
}

function readFilters() {
  const data = new FormData($("#filters"));
  state.filters = Object.fromEntries([...data.entries()].filter(([, v]) => v !== ""));
}

// ------------------------------------------------------------- блоки
async function renderKpi() {
  const k = await api("/kpi");
  $("#kpi-total").textContent = fmt(k.total_incidents);
  $("#kpi-sum").textContent = fmt(k.total_intensity);
  $("#kpi-avg").textContent = k.avg_intensity.toFixed(1);
  $("#kpi-top").textContent = k.top_direction ?? "—";
  return k;
}

function lineOrBar(id, type, labels, values, label, extra = {}) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type,
    data: {
      labels,
      datasets: [{
        label,
        data: values,
        backgroundColor: type === "line" ? "rgba(31,78,121,.15)" : labels.map((_, i) => COLORS[i % COLORS.length]),
        borderColor: type === "line" ? "#1f4e79" : undefined,
        fill: type === "line",
        tension: 0.25,
        pointRadius: type === "line" ? 2 : undefined,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
      ...extra,
    },
  });
}

async function renderTrend() {
  const rows = await api("/trend", { group: state.trendGroup });
  lineOrBar("trend-chart", "line", rows.map((r) => r.t), rows.map((r) => r.value), "Кількість подій");
  return rows;
}

async function renderDistributions() {
  const [dirs, types] = await Promise.all([api("/distribution/directions"), api("/distribution/types")]);
  const horizontal = { indexAxis: "y", scales: { x: { beginAtZero: true, ticks: { precision: 0 } } } };
  lineOrBar("dir-chart", "bar", dirs.map((r) => r.label), dirs.map((r) => r.value), "Подій", horizontal);
  lineOrBar("type-chart", "bar", types.map((r) => r.label), types.map((r) => r.value), "Подій", horizontal);
}

async function renderHeatmap() {
  const h = await api("/heatmap");
  const max = Math.max(1, ...h.rows.flatMap((r) => r.values));
  const head = `<tr><th>Сектор</th>${h.columns.map((c) => `<th>${c.slice(5)}</th>`).join("")}</tr>`;
  const body = h.rows.map((r) => {
    const cells = r.values.map((v) => {
      const a = v / max;
      const bg = `rgba(75,93,42,${(0.08 + a * 0.85).toFixed(2)})`;
      const color = a > 0.55 ? "#fff" : "#1f2a1f";
      return `<td style="background:${bg};color:${color}" title="${escapeHtml(r.sector)}: ${v}">${v || ""}</td>`;
    }).join("");
    return `<tr><th>${escapeHtml(r.sector)}</th>${cells}</tr>`;
  }).join("");
  $("#heatmap").innerHTML = h.rows.length ? head + body : "<tr><td>Немає даних для вибраних фільтрів</td></tr>";
}

async function renderIncidents() {
  const data = await api("/incidents", {
    page: state.page, page_size: state.pageSize, sort: state.sort, order: state.order,
  });
  const showSource = VIEW !== "demo";
  $("#incidents-body").innerHTML = data.items.map((it) => `
    <tr>
      <td>${escapeHtml(it.occurred_at.slice(0, 16))}</td>
      <td>${escapeHtml(it.sector)}</td>
      <td>${escapeHtml(it.direction)}</td>
      <td>${escapeHtml(it.event_type)}</td>
      <td class="num">${it.intensity}</td>
      <td class="col-source">${showSource ? escapeHtml(it.source) : ""}</td>
      <td><button type="button" class="secondary" data-id="${it.id}">Деталі</button></td>
    </tr>`).join("") || `<tr><td colspan="7">Немає записів</td></tr>`;

  const pages = Math.max(1, Math.ceil(data.total / data.page_size));
  $("#page-info").textContent = `Сторінка ${data.page} з ${pages} · записів: ${fmt(data.total)}`;
  $("#prev").disabled = data.page <= 1;
  $("#next").disabled = data.page >= pages;

  document.querySelectorAll("th[data-sort]").forEach((th) => {
    const on = th.dataset.sort === state.sort;
    th.classList.toggle("sorted", on);
    th.dataset.arrow = state.order === "asc" ? "▲" : "▼";
  });
}

async function showDetails(id) {
  const rec = await fetch(`${API_BASE_URL}/incidents/${id}`).then((r) => r.json());
  const labels = {
    id: "ID", occurred_at: "Час", sector: "Сектор", direction: "Напрямок",
    event_type: "Тип події", intensity: "Інтенсивність", source: "Джерело", summary: "Опис",
  };
  $("#details-body").innerHTML = Object.entries(labels)
    .filter(([key]) => !(VIEW === "demo" && key === "source"))
    .map(([key, label]) => `<dt>${label}</dt><dd>${escapeHtml(rec[key])}</dd>`).join("");
  $("#details").showModal();
}

// Короткий текстовий висновок для керівника
function renderInsight(kpi, trend) {
  if (!kpi.total_incidents) {
    $("#insight-text").textContent = "За вибраними фільтрами подій немає.";
    return;
  }
  let text = `За вибраний період зафіксовано ${fmt(kpi.total_incidents)} подій із середньою інтенсивністю ${kpi.avg_intensity.toFixed(1)} з 50. `
    + `Найактивніший напрямок — ${kpi.top_direction}. `;
  if (state.trendGroup === "day" && trend.length >= 14) {
    const sum = (arr) => arr.reduce((s, r) => s + r.value, 0);
    const last = sum(trend.slice(-7));
    const prev = sum(trend.slice(-14, -7));
    if (prev > 0) {
      const change = Math.round(((last - prev) / prev) * 100);
      const word = change > 10 ? "зросла" : change < -10 ? "знизилася" : "суттєво не змінилася";
      text += `За останні 7 днів активність ${word} (${last} подій проти ${prev} у попередні 7 днів, ${change > 0 ? "+" : ""}${change}%).`;
    }
  }
  $("#insight-text").textContent = text;
}

// ------------------------------------------------------------- оновлення
async function refresh({ tableOnly = false } = {}) {
  showError("");
  try {
    if (tableOnly) {
      await renderIncidents();
      return;
    }
    const jobs = [renderKpi(), renderTrend()];
    if (isVisible($("#dir-chart").closest("[data-show]"))) jobs.push(renderDistributions());
    if (isVisible($("#heatmap").closest("[data-show]"))) jobs.push(renderHeatmap());
    if (isVisible($("#incidents-body").closest("[data-show]"))) jobs.push(renderIncidents());
    const [kpi, trend] = await Promise.all(jobs);
    renderInsight(kpi, trend);
  } catch (e) {
    showError(e.message);
  }
}

function bindEvents() {
  $("#filters").addEventListener("submit", (e) => {
    e.preventDefault();
    readFilters();
    state.page = 1;
    refresh();
  });
  $("#reset").addEventListener("click", () => {
    $("#filters").reset();
    readFilters();
    state.page = 1;
    refresh();
  });
  document.querySelectorAll(".segmented button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll(".segmented button").forEach((x) => x.classList.toggle("active", x === b));
    state.trendGroup = b.dataset.group;
    refresh();
  }));
  $("#prev").addEventListener("click", () => { state.page--; refresh({ tableOnly: true }); });
  $("#next").addEventListener("click", () => { state.page++; refresh({ tableOnly: true }); });
  document.querySelectorAll("th[data-sort]").forEach((th) => th.addEventListener("click", () => {
    if (state.sort === th.dataset.sort) state.order = state.order === "asc" ? "desc" : "asc";
    else { state.sort = th.dataset.sort; state.order = "desc"; }
    state.page = 1;
    refresh({ tableOnly: true });
  }));
  $("#incidents-body").addEventListener("click", (e) => {
    const id = e.target.dataset.id;
    if (id) showDetails(id).catch((err) => showError(err.message));
  });
}

// ------------------------------------------------------------- старт
applyView();
bindEvents();
loadFilterOptions()
  .then(() => refresh())
  .catch((e) => showError(e.message));
