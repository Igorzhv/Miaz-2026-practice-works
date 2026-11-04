// Навчальні (вигадані) дані для дашборду.
// Структура повторює mock.js із заготовки курсу: групи → військовослужбовці (ПІБ, дата народження, звання),
// і доповнена місцем розташування групи, посадою та показниками підготовки.
// Генерація детермінована (фіксований seed), тому при кожному відкритті дані однакові.

(function () {
  function rng(seed) {
    // mulberry32 — простий детермінований генератор
    return function () {
      seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const rand = rng(2026);
  const pick = (arr) => arr[Math.floor(rand() * arr.length)];
  const between = (a, b) => Math.round(a + rand() * (b - a));

  const surnames = ["Коваленко", "Шевчук", "Бондаренко", "Ткаченко", "Кравчук", "Мельник", "Олійник", "Лисенко",
    "Гончаренко", "Савчук", "Руденко", "Марченко", "Поліщук", "Мороз", "Кравець", "Петренко", "Захарченко",
    "Литвиненко", "Остапчук", "Дяченко", "Гнатюк", "Білоус", "Панченко", "Сидоренко", "Яковенко"];
  const names = ["Андрій", "Олександр", "Сергій", "Дмитро", "Віталій", "Ігор", "Максим", "Тарас", "Юрій",
    "Богдан", "Роман", "Олег", "Василь", "Ярослав", "Микола", "Олена", "Ірина", "Наталія", "Оксана"];

  // Звання з «вагою» (частотою) і категорією
  const ranks = [
    { name: "солдат", w: 6, cat: "Рядовий склад" },
    { name: "старший солдат", w: 5, cat: "Рядовий склад" },
    { name: "молодший сержант", w: 4, cat: "Сержантський склад" },
    { name: "сержант", w: 4, cat: "Сержантський склад" },
    { name: "старший сержант", w: 3, cat: "Сержантський склад" },
    { name: "лейтенант", w: 2, cat: "Офіцерський склад" },
    { name: "старший лейтенант", w: 2, cat: "Офіцерський склад" },
    { name: "капітан", w: 1, cat: "Офіцерський склад" },
  ];
  const rankBag = ranks.flatMap((r) => Array(r.w).fill(r));

  const positions = ["аналітик", "оператор БпЛА", "оператор РЕБ", "зв'язківець", "інженер даних", "картограф"];

  const groups = [
    { group_name: "Група «Альфа»", location: "Київ", coords: [50.4501, 30.5234], size: 16 },
    { group_name: "Група «Браво»", location: "Житомир", coords: [50.2547, 28.6587], size: 12 },
    { group_name: "Група «Чарлі»", location: "Полтава", coords: [49.5883, 34.5514], size: 14 },
    { group_name: "Група «Дельта»", location: "Львів", coords: [49.8397, 24.0297], size: 10 },
  ];

  let id = 1;
  for (const g of groups) {
    g.students = [];
    for (let i = 0; i < g.size; i++) {
      const rank = pick(rankBag);
      const year = between(1980, 2004);
      const month = String(between(1, 12)).padStart(2, "0");
      const day = String(between(1, 28)).padStart(2, "0");
      g.students.push({
        id: id++,
        full_name: `${pick(surnames)} ${pick(names)}`,
        birth_date: `${year}-${month}-${day}`,
        rank_name: rank.name,
        rank_category: rank.cat,
        position: pick(positions),
        // оцінка підготовки, 0–100
        training_score: Math.min(100, between(55, 90) + (rank.cat === "Офіцерський склад" ? 6 : 0)),
      });
    }
    delete g.size;
  }

  window.mockData = { groups, rankOrder: ranks.map((r) => r.name) };
})();
