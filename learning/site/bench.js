(() => {
  "use strict";
  const root = document.getElementById("bench");
  if (!root) return;
  const get = (id) => document.getElementById("bench-" + id);
  const controls = get("controls");
  const cohorts = {
    rtx5090: ["RTX 5090", "2026-11-15", "paper-hfdft-cold3-rtx5090.svg"],
    h100: ["H100", "2026-11-20", "paper-hfdft-cold3-20261120-h100.svg"],
  };
  const ratio = (n) => n.toFixed(2) + "×";

  function update(data) {
    const gpu = get("gpu").value;
    const method = get("method").value;
    const mode = get("mode").value;
    const atoms = Number(get("atoms").value);
    const cohort = data[gpu];
    const item = cohort.cases.find((c) =>
      c.method === method && c.mode === mode && c.atoms === atoms
    );
    for (const phase of ["cold", "warm"]) {
      const [native, reference] = item[phase];
      const longest = Math.max(native, reference);
      for (const [arm, seconds] of [["gqc", native], ["ref", reference]]) {
        const cell = get(phase + "-" + arm);
        cell.textContent = seconds.toFixed(3);
        cell.nextElementSibling.style.width = (100 * seconds / longest) + "%";
      }
      get(phase + "-ratio").textContent = ratio(reference / native);
      get(phase + "-median").textContent = ratio(cohort[phase]);
    }
    get("qualified").textContent = cohort.passed + " / " + cohort.total;
    // These two exception families are verified in benchmarks.paper_hfdft_replay.
    get("alert").hidden = !((method === "hf" && mode === "df") ||
                            (method === "m06-2x" && atoms === 3));

    const [label, date, file] = cohorts[gpu];
    const figure = get("figure");
    const src = "assets/" + file;
    if (figure.getAttribute("src") !== src) figure.src = src;
    figure.alt = label + " · " + figure.dataset.label;
    get("caption").textContent = label + " · " + date;
    get("original").href = src;
    const base = root.dataset.archive + "paper-hfdft-cold3-" +
                 date.replaceAll("-", "") + "/";
    get("report").href = base + "README.md";
    get("timings").href = base + gpu + "/timings.csv";
    get("evidence").href = base + gpu + "/evidence.json";
  }

  async function start() {
    try {
      const response = await fetch("benchmarks.json");
      if (!response.ok) throw new Error("Benchmark HTTP " + response.status);
      const data = await response.json();
      update(data);
      controls.addEventListener("change", () => update(data));
      controls.disabled = false;
    } catch {
      get("error").hidden = false;
    }
  }
  start();
})();
