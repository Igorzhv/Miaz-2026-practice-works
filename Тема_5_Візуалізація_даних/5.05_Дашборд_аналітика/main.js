// Дашборд військового аналітика: KPI, 4 графіки, карта і таблиця.
// Усі блоки узгоджені: фільтр (група / категорія) оновлює все одразу.

const { groups, rankOrder } = window.mockData;

const PALETTE = {
  olive: "#4b5d2a",
  blue: "#1f4e79",
  sand: "#b08d2f",
  grey: "#8a9483",
  dim: "rgba(138,148,131,.35)",
};
const CAT_COLORS = {
  "Рядовий склад": "#8a9483",
  "Сержантський склад": "#4b5d2a",
  "Офіцерський склад": "#1f4e79",
};

// Плоский список людей
const people = groups.flatMap((g) => g.students.map((s) => ({
  ...s,
  group_name: g.group_name,
  rank_index: rankOrder.indexOf(s.rank_name),
  age: ageOf(s.birth_date),
})));
const categories = Object.keys(CAT_COLORS);

const state = { group: "", cat: "", search: "", sortKey: "group_name", sortAsc: true };
const charts = {};

// ------------------------------------------------------------ утиліти
function ageOf(iso) {
  const b = new Date(iso);
  const now = new Date();
  let a = now.getFullYear() - b.getFullYear();
  if (now < new Date(now.getFullYear(), b.getMonth(), b.getDate())) a--;
  return a;
}
const mean = (arr) => (arr.length ? arr.reduce((s, x) => s + x, 0) / arr.length : 0);
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function filtered({ ignoreGroup = false } = {}) {
  return people.filter((p) =>
    (ignoreGroup || !state.group || p.group_name === state.group) &&
    (!state.cat || p.rank_category === state.cat));
}

// ------------------------------------------------------------ KPI
function renderKpi() {
  const rows = filtered();
  const all = people;
  $("#kpi-total").textContent = rows.length;
  $("#kpi-total-sub").textContent = state.group || state.cat ? `з ${all.length} загалом` : `у ${groups.length} групах`;
  $("#kpi-age").textContent = rows.length ? mean(rows.map((p) => p.age)).toFixed(1) : "—";
  const off = rows.filter((p) => p.rank_category === "Офіцерський склад").length;
  $("#kpi-off").textContent = rows.length ? `${Math.round((off / rows.length) * 100)}%` : "—";
  $("#kpi-off-sub").textContent = `${off} осіб`;
  const score = mean(rows.map((p) => p.training_score));
  $("#kpi-score").textContent = rows.length ? score.toFixed(1) : "—";
  const overall = mean(all.map((p) => p.training_score));
  const diff = score - overall;
  $("#kpi-score-sub").textContent = state.group || state.cat
    ? `${diff >= 0 ? "+" : ""}${diff.toFixed(1)} до середнього (${overall.toFixed(1)})`
    : "зі 100";
}

// ------------------------------------------------------------ графіки
function makeChart(id, config) {
  if (charts[id]) {
    charts[id].data = config.data;
    charts[id].update();
    return;
  }
  charts[id] = new Chart(document.getElementById(id), {
    ...config,
    options: { responsive: true, maintainAspectRatio: false, ...config.options },
  });
}

function renderCharts() {
  // 1. Чисельність за групами (без фільтра групи — щоб бачити порівняння; вибрана група підсвічена)
  const byGroup = groups.map((g) => filtered({ ignoreGroup: true }).filter((p) => p.group_name === g.group_name).length);
  makeChart("chart-groups", {
    type: "bar",
    data: {
      labels: groups.map((g) => g.group_name),
      datasets: [{
        label: "Осіб",
        data: byGroup,
        backgroundColor: groups.map((g) => (!state.group || state.group === g.group_name ? PALETTE.olive : PALETTE.dim)),
        borderRadius: 4,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
      onClick: (_, els) => { if (els.length) selectGroup(groups[els[0].index].group_name); },
      onHover: (e, els) => { e.native.target.style.cursor = els.length ? "pointer" : "default"; },
    },
  });

  // 2. Структура за категоріями
  const rows = filtered();
  makeChart("chart-cats", {
    type: "doughnut",
    data: {
      labels: categories,
      datasets: [{
        data: categories.map((c) => rows.filter((p) => p.rank_category === c).length),
        backgroundColor: categories.map((c) => CAT_COLORS[c]),
        borderColor: "#fff",
        borderWidth: 2,
      }],
    },
    options: { plugins: { legend: { position: "bottom" } }, cutout: "55%" },
  });

  // 3. Віковий розподіл (кошики по 5 років)
  const bins = ["20–24", "25–29", "30–34", "35–39", "40–44", "45+"];
  const binOf = (a) => Math.min(bins.length - 1, Math.max(0, Math.floor((a - 20) / 5)));
  const ageCounts = bins.map(() => 0);
  rows.forEach((p) => ageCounts[binOf(p.age)]++);
  makeChart("chart-age", {
    type: "bar",
    data: { labels: bins, datasets: [{ label: "Осіб", data: ageCounts, backgroundColor: PALETTE.blue, borderRadius: 4 }] },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { title: { display: true, text: "вік, років" } } },
    },
  });

  // 4. Середня оцінка підготовки за групами (з урахуванням фільтра категорії)
  const base = filtered({ ignoreGroup: true });
  makeChart("chart-score", {
    type: "bar",
    data: {
      labels: groups.map((g) => g.group_name),
      datasets: [{
        label: "Середня оцінка",
        data: groups.map((g) => +mean(base.filter((p) => p.group_name === g.group_name).map((p) => p.training_score)).toFixed(1)),
        backgroundColor: groups.map((g) => (!state.group || state.group === g.group_name ? PALETTE.sand : PALETTE.dim)),
        borderRadius: 4,
      }],
    },
    options: {
      indexAxis: "y",
      plugins: { legend: { display: false } },
      scales: { x: { min: 50, max: 100, title: { display: true, text: "бал (шкала з 50 для наочності різниці)" } } },
      onClick: (_, els) => { if (els.length) selectGroup(groups[els[0].index].group_name); },
    },
  });
}

// ------------------------------------------------------------ карта
let map;
const circles = {};

function initMap() {
  map = L.map("map", { scrollWheelZoom: false }).setView([49.7, 29.5], 6);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 18,
  }).addTo(map);
  groups.forEach((g) => {
    circles[g.group_name] = L.circleMarker(g.coords, { weight: 2 })
      .addTo(map)
      .on("click", () => selectGroup(g.group_name));
  });
}

function renderMap() {
  const base = filtered({ ignoreGroup: true });
  groups.forEach((g) => {
    const n = base.filter((p) => p.group_name === g.group_name).length;
    const active = !state.group || state.group === g.group_name;
    circles[g.group_name]
      .setRadius(8 + n * 1.6)
      .setStyle({
        color: active ? PALETTE.olive : PALETTE.grey,
        fillColor: active ? PALETTE.olive : PALETTE.grey,
        fillOpacity: active ? 0.55 : 0.2,
      })
      .bindTooltip(`<strong>${esc(g.group_name)}</strong><br>${esc(g.location)}: ${n} осіб`);
  });
}

// ------------------------------------------------------------ таблиця
function renderTable() {
  const q = state.search.trim().toLowerCase();
  const rows = filtered()
    .filter((p) => !q || p.full_name.toLowerCase().includes(q) || p.position.toLowerCase().includes(q))
    .sort((a, b) => {
      const x = a[state.sortKey], y = b[state.sortKey];
      const cmp = typeof x === "number" ? x - y : String(x).localeCompare(String(y), "uk");
      return state.sortAsc ? cmp : -cmp;
    });
  $("#student-table tbody").innerHTML = rows.map((p) => `
    <tr>
      <td>${esc(p.full_name)}</td>
      <td>${p.birth_date}</td>
      <td>${esc(p.rank_name)}</td>
      <td>${esc(p.position)}</td>
      <td>${esc(p.group_name)}</td>
      <td class="num">${p.training_score}</td>
    </tr>`).join("") || `<tr><td colspan="6">Немає записів</td></tr>`;
  $("#table-count").textContent = `Показано ${rows.length} з ${people.length}`;
  document.querySelectorAll("#student-table th").forEach((th) => {
    th.classList.toggle("sorted", th.dataset.key === state.sortKey);
    th.dataset.arrow = state.sortAsc ? "▲" : "▼";
  });
}

// ------------------------------------------------------------ взаємодія
function render() {
  $("#group-filter").value = state.group;
  $("#cat-filter").value = state.cat;
  renderKpi();
  renderCharts();
  renderMap();
  renderTable();
}

function selectGroup(name) {
  state.group = state.group === name ? "" : name; // повторний клік знімає вибір
  render();
}

function init() {
  groups.forEach((g) => $("#group-filter").add(new Option(g.group_name, g.group_name)));
  categories.forEach((c) => $("#cat-filter").add(new Option(c, c)));

  $("#group-filter").addEventListener("change", (e) => { state.group = e.target.value; render(); });
  $("#cat-filter").addEventListener("change", (e) => { state.cat = e.target.value; render(); });
  $("#reset").addEventListener("click", () => { Object.assign(state, { group: "", cat: "", search: "" }); $("#search").value = ""; render(); });
  $("#search").addEventListener("input", (e) => { state.search = e.target.value; renderTable(); });
  document.querySelectorAll("#student-table th").forEach((th) => th.addEventListener("click", () => {
    if (state.sortKey === th.dataset.key) state.sortAsc = !state.sortAsc;
    else { state.sortKey = th.dataset.key; state.sortAsc = true; }
    renderTable();
  }));

  initMap();
  render();
}

init();
